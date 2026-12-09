"""Science-term facts: drug -> condition it treats (Wikidata P2175), English + one other language.

Why: tests whether the cross-lingual key works for technical terms (the kind of name a non-English paper
uses), not just place names. Foreign names = that language's Wikipedia title (zh: simplified label first).
Answers = English labels and aliases of every condition the drug is listed as treating (any one counts).

Usage: python src/fetch_drugs.py zh   -> data/drugs_zh.json
"""
import json, pathlib, re, sys, urllib.parse, urllib.request

LANG = sys.argv[1] if len(sys.argv) > 1 else "zh"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / f"drugs_{LANG}.json"
PREF = {"zh": "zh-hans"}.get(LANG, LANG)


def q(sparql):
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": sparql, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "model-diplomacy-research/0.1"})
    return json.load(urllib.request.urlopen(req, timeout=300))["results"]["bindings"]


qid = lambda u: u.rsplit("/", 1)[1]
title = lambda u: urllib.parse.unquote(u.rsplit("/", 1)[1]).replace("_", " ")
strip = lambda s: re.sub(r"\s*[\(（].*?[\)）]\s*$", "", s).strip()

DRUGS = f"""
SELECT ?d ?c ?enT ?fxT ?prefL WHERE {{
  ?d wdt:P2175 ?c .
  ?a schema:about ?d ; schema:isPartOf <https://en.wikipedia.org/> . BIND(?a AS ?enT)
  ?b schema:about ?d ; schema:isPartOf <https://{LANG}.wikipedia.org/> . BIND(?b AS ?fxT)
  OPTIONAL {{ ?d rdfs:label ?prefL FILTER(lang(?prefL)='{PREF}') }}
}}"""
drugs = {}
for r in q(DRUGS):
    d = drugs.setdefault(qid(r["d"]["value"]), {"en": strip(title(r["enT"]["value"])), "conds": set(),
                                                "fx": strip(r["prefL"]["value"] if "prefL" in r else title(r["fxT"]["value"]))})
    d["conds"].add(qid(r["c"]["value"]))

conds = sorted({c for d in drugs.values() for c in d["conds"]})
names = {}
for i in range(0, len(conds), 200):
    vals = " ".join("wd:" + c for c in conds[i:i + 200])
    for r in q(f"""SELECT ?c ?l WHERE {{ VALUES ?c {{ {vals} }}
                 {{ ?c rdfs:label ?l }} UNION {{ ?c skos:altLabel ?l }} FILTER(lang(?l)='en') }}"""):
        names.setdefault(qid(r["c"]["value"]), set()).add(r["l"]["value"])

facts = []
for d_id, d in drugs.items():
    # plain-word answers only: drops coded labels like "(Chancroid [& bubo]) or ..." and "Ca tail of pancreas"
    ans = sorted({a for c in d["conds"] for a in names.get(c, ())
                  if re.fullmatch(r"[A-Za-z][A-Za-z' -]{3,40}", a) and not a.isupper()})
    if not ans or not d["fx"] or d["en"].lower() == d["fx"].lower():
        continue
    facts.append({"rel": "treats", "subj_id": d_id, "en": d["en"], "fx": d["fx"],
                  "ans_id": "|".join(sorted(d["conds"])), "answers": ans})
json.dump(facts, open(OUT, "w"), ensure_ascii=False, indent=1)
print(len(facts), "drug facts for", LANG, "| examples:", [(f["en"], f["fx"], f["answers"][:3]) for f in facts[:4]])
