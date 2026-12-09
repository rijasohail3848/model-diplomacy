"""Pull parallel English/<LANG> facts from Wikidata (default LANG=ar, Arabic).

No hand translation: every foreign name is the Wikipedia article title in that language
(or the Wikidata label if there is no article). English names are English Wikipedia titles.

Relations (all subject-first so the key at the last subject token sees only a fixed prefix):
  capital   country -> capital city
  language  country -> official language
  country   city    -> country it is in   (cities = big cities + national capitals)
Output: data/facts_<LANG>.json
"""
import json, pathlib, re, sys, urllib.parse, urllib.request

LANG = sys.argv[1] if len(sys.argv) > 1 else "ar"

EP = "https://query.wikidata.org/sparql"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data"


def q(sparql):
    url = EP + "?" + urllib.parse.urlencode({"query": sparql, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "model-diplomacy-research/0.1"})
    return json.load(urllib.request.urlopen(req, timeout=180))["results"]["bindings"]


def v(r, k):
    return r[k]["value"] if k in r else None


def wiki_title(url):
    return urllib.parse.unquote(url.rsplit("/", 1)[1]).replace("_", " ") if url else None


NAMES = """
SELECT ?x ?enT ?fxT ?fxL ?prefL WHERE {
  VALUES ?x { %s }
  OPTIONAL { ?a schema:about ?x ; schema:isPartOf <https://en.wikipedia.org/> . BIND(?a AS ?enT) }
  OPTIONAL { ?b schema:about ?x ; schema:isPartOf <https://%(lang)s.wikipedia.org/> . BIND(?b AS ?fxT) }
  OPTIONAL { ?x rdfs:label ?fxL FILTER(lang(?fxL)='%(lang)s') }
  OPTIONAL { ?x rdfs:label ?prefL FILTER(lang(?prefL)='%(pref)s') }
}"""
# Chinese: Wikipedia titles mix simplified and traditional characters, so prefer the simplified label.
PREF = {"zh": "zh-hans"}.get(LANG, "none")
ALIASES = """
SELECT ?x ?l WHERE { VALUES ?x { %s }
  { ?x rdfs:label ?l } UNION { ?x skos:altLabel ?l } FILTER(lang(?l)='en') }"""

COUNTRIES = """
SELECT ?c ?cap ?lang WHERE {
  ?c wdt:P31 wd:Q3624078 . FILTER NOT EXISTS { ?c wdt:P576 [] }
  OPTIONAL { ?c wdt:P36 ?cap } OPTIONAL { ?c wdt:P37 ?lang }
}"""
CITIES = """
SELECT ?city ?cty WHERE {
  VALUES ?cls { wd:Q1637706 wd:Q200250 wd:Q208511 }
  ?city wdt:P31 ?cls ; wdt:P17 ?cty . ?cty wdt:P31 wd:Q3624078 .
}"""

qid = lambda u: u.rsplit("/", 1)[1]
countries, cities = {}, {}
for r in q(COUNTRIES):
    d = countries.setdefault(qid(v(r, "c")), {"capital": set(), "language": set()})
    if v(r, "cap"): d["capital"].add(qid(v(r, "cap")))
    if v(r, "lang"): d["language"].add(qid(v(r, "lang")))
for r in q(CITIES):
    cities.setdefault(qid(v(r, "city")), set()).add(qid(v(r, "cty")))
for c, d in countries.items():  # national capitals are cities too
    if len(d["capital"]) == 1:
        cities.setdefault(next(iter(d["capital"])), set()).add(c)

ids = set(countries) | set(cities) | {x for d in countries.values() for k in d for x in d[k]}
names, aliases = {}, {}
ids = sorted(ids)
for i in range(0, len(ids), 150):
    chunk = " ".join("wd:" + x for x in ids[i:i + 150])
    for r in q(NAMES.replace("%(lang)s", LANG).replace("%(pref)s", PREF) % chunk):
        n = names.setdefault(qid(v(r, "x")), {})
        n["en"] = n.get("en") or wiki_title(v(r, "enT"))
        n["fx"] = n.get("fx") or v(r, "prefL") or wiki_title(v(r, "fxT")) or v(r, "fxL")
    for r in q(ALIASES % chunk):
        aliases.setdefault(qid(v(r, "x")), set()).add(v(r, "l"))


def clean_en(t):  # "Georgia (country)" -> "Georgia"
    return re.sub(r"\s*\(.*?\)\s*$", "", t) if t else t


def ans(x):
    """All acceptable English strings for an answer entity."""
    a = {clean_en(names.get(x, {}).get("en"))} | aliases.get(x, set())
    return sorted(s for s in a if s and (len(s) >= 4 or s == clean_en(names.get(x, {}).get("en"))))


def subj(x):
    n = names.get(x, {})
    en, fx = clean_en(n.get("en")), n.get("fx")
    if fx: fx = re.sub(r"\s*\(.*?\)\s*$", "", fx)
    return (en, fx) if en and fx else None


facts = []
for c, d in countries.items():
    s = subj(c)
    if not s: continue
    if len(d["capital"]) == 1:
        cap = next(iter(d["capital"]))
        facts.append({"rel": "capital", "subj_id": c, "en": s[0], "fx": s[1], "ans_id": cap,
                      "answers": ans(cap), "answer_fx": names.get(cap, {}).get("fx")})
    if len(d["language"]) == 1:
        lg = next(iter(d["language"]))
        facts.append({"rel": "language", "subj_id": c, "en": s[0], "fx": s[1], "ans_id": lg, "answers": ans(lg)})
for city, ctys in cities.items():
    s = subj(city)
    if not s or len(ctys) != 1: continue
    cty = next(iter(ctys))
    facts.append({"rel": "country", "subj_id": city, "en": s[0], "fx": s[1], "ans_id": cty, "answers": ans(cty)})

facts = [f for f in facts if f["answers"]]
json.dump(facts, open(OUT / f"facts_{LANG}.json", "w"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(facts), "facts", Counter(f["rel"] for f in facts))
