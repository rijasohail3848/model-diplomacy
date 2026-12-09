"""Company -> country facts for the second knowledge-gap case study, English only.

Companies: Wikidata items that are a business, enterprise, company or public company, with exactly one
country (P17), an English Wikipedia page and at least 12 Wikipedia language editions (so models have a
chance to know them). Names containing a comma are skipped, and the gap test also drops names that
contain the country ("Bank of China").
Output: data/companies_en.json
"""
import json, pathlib, re, urllib.parse, urllib.request

EP = "https://query.wikidata.org/sparql"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "companies_en.json"


def q(sparql):
    url = EP + "?" + urllib.parse.urlencode({"query": sparql, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "model-diplomacy-research/0.1"})
    return json.load(urllib.request.urlopen(req, timeout=300))["results"]["bindings"]


qid = lambda u: u.rsplit("/", 1)[1]
COMPANIES = """
SELECT ?co ?cty ?enT WHERE {
  ?co wdt:P31 wd:TYPE ; wdt:P17 ?cty ; wikibase:sitelinks ?n . FILTER(?n >= 12)
  ?enT schema:about ?co ; schema:isPartOf <https://en.wikipedia.org/> .
}"""
COUNTRY_NAMES = """
SELECT ?c ?l WHERE { ?c wdt:P31 wd:Q3624078 . FILTER NOT EXISTS { ?c wdt:P576 [] }
  { ?c rdfs:label ?l } UNION { ?c skos:altLabel ?l } FILTER(lang(?l)='en') }"""

cos = {}
for r in [r for t in ("Q4830453", "Q891723", "Q783794", "Q6881511") for r in q(COMPANIES.replace("TYPE", t))]:
    c = qid(r["co"]["value"])
    title = urllib.parse.unquote(r["enT"]["value"].rsplit("/", 1)[1]).replace("_", " ")
    d = cos.setdefault(c, {"en": re.sub(r"\s*\(.*?\)\s*$", "", title), "ctys": set()})
    d["ctys"].add(qid(r["cty"]["value"]))
names = {}
for r in q(COUNTRY_NAMES):
    names.setdefault(qid(r["c"]["value"]), set()).add(r["l"]["value"])

facts = []
for c, d in cos.items():
    if len(d["ctys"]) != 1 or "," in d["en"]:
        continue
    cty = next(iter(d["ctys"]))
    if cty not in names:
        continue
    ans = sorted(a for a in names[cty] if len(a) >= 4)
    if ans:
        facts.append({"rel": "company_country", "subj_id": c, "en": d["en"], "fx": d["en"], "ans_id": cty, "answers": ans})
json.dump(facts, open(OUT, "w"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(facts), "company facts; top countries:", Counter(names[f["ans_id"]] and sorted(names[f["ans_id"]])[0] for f in facts).most_common(8))
