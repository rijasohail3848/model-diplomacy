"""Bigger, harder fact set for the knowledge-gap test: city -> country, English only.

Cities: Wikidata instances of city (Q515) with population over 100,000, in a current sovereign state.
Small models know the big ones and miss many of the smaller ones, which is what we need: facts the
donor knows and the recipient does not.
Output: data/cities_en.json
"""
import json, pathlib, re, urllib.parse, urllib.request

EP = "https://query.wikidata.org/sparql"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "cities_en.json"


def q(sparql):
    url = EP + "?" + urllib.parse.urlencode({"query": sparql, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "model-diplomacy-research/0.1"})
    return json.load(urllib.request.urlopen(req, timeout=300))["results"]["bindings"]


qid = lambda u: u.rsplit("/", 1)[1]
CITIES = """
SELECT ?city ?cty ?enT WHERE {
  ?city wdt:P31 wd:Q515 ; wdt:P17 ?cty ; wdt:P1082 ?pop . FILTER(?pop > 100000)
  ?a schema:about ?city ; schema:isPartOf <https://en.wikipedia.org/> .
  BIND(?a AS ?enT)
}"""
COUNTRY_NAMES = """
SELECT ?c ?l WHERE { ?c wdt:P31 wd:Q3624078 . FILTER NOT EXISTS { ?c wdt:P576 [] }
  { ?c rdfs:label ?l } UNION { ?c skos:altLabel ?l } FILTER(lang(?l)='en') }"""

cities = {}
for r in q(CITIES):
    c = qid(r["city"]["value"])
    title = urllib.parse.unquote(r["enT"]["value"].rsplit("/", 1)[1]).replace("_", " ")
    d = cities.setdefault(c, {"en": re.sub(r"\s*\(.*?\)\s*$", "", title), "ctys": set()})
    d["ctys"].add(qid(r["cty"]["value"]))
names = {}
for r in q(COUNTRY_NAMES):
    names.setdefault(qid(r["c"]["value"]), set()).add(r["l"]["value"])

facts = []
for c, d in cities.items():
    if len(d["ctys"]) != 1 or "," in d["en"]:  # skip "Springfield, Illinois": the name gives hints
        continue
    cty = next(iter(d["ctys"]))
    if cty not in names:  # keep only current sovereign states (the country query lists them)
        continue
    ans = sorted(a for a in names.get(cty, ()) if len(a) >= 4)
    if ans:
        facts.append({"rel": "country", "subj_id": c, "en": d["en"], "fx": d["en"], "ans_id": cty, "answers": ans})
json.dump(facts, open(OUT, "w"), ensure_ascii=False, indent=1)
print(len(facts), "city facts")
