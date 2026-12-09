"""Confound checks for the knowledge-gap test (reads results/gap_test[SUFFIX]/results.json).
Usage: python src/gap_checks.py [__OLMo-2-0425-1B | ""] [name data rel]
       e.g. python src/gap_checks.py "" company_gap companies_en company_country

1. Why did the recipient fail? Split gap facts by the recipient's own plain answer:
   knows (format)  its answer mentions the right country (e.g. "Sardinia, Italy")
   wrong country   it starts with a different country (a real knowledge gap)
   other           anything else
2. Chance baseline: score the donor-key outputs against SHUFFLED gap answers (200 shuffles per seed).
   If the donor key only pushed common countries (India, Nigeria), this would be high.
Writes results/gap_checks.md.
"""
import json, pathlib, random, statistics, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

ROOT = run.ROOT
SUFFIX = sys.argv[1] if len(sys.argv) > 1 else ""  # e.g. __OLMo-2-0425-1B
NAME, DATA, REL = (sys.argv[2:5] if len(sys.argv) > 4 else ("gap_test", "facts_zh,cities_en", "country"))
R = json.load(open(ROOT / "results" / f"{NAME}{SUFFIX}" / "results.json"))
ans = {}
for f in [f for n in DATA.split(",") for f in json.load(open(ROOT / "data" / f"{n}.json"))]:
    if f["rel"] == REL: ans.setdefault(f["en"], f["answers"])
countries = {a for v in ans.values() for a in v}


def why(y, plain):
    if any(a.lower() in plain.lower() for a in ans[y]): return "knows (format)"
    if any(run.norm(plain).startswith(run.norm(a)) for a in countries): return "wrong country"
    return "other"


split = {}
for r in R["runs"]:
    for a, s in zip(r["res"]["gap/rot"]["per"], r["res"]["gap/self"]["per"]):
        d = split.setdefault(why(a["y"], a["recipient_plain_answer"]), {"rot": 0, "self": 0, "n": 0, "facts": set()})
        d["rot"] += a["hit"]; d["self"] += s["hit"]; d["n"] += 1; d["facts"].add(a["y"])

rng = random.Random(0); shuf = []
for r in R["runs"]:
    per = r["res"]["gap/rot"]["per"]; ys = [p["y"] for p in per]
    for _ in range(200):
        perm = ys[:]; rng.shuffle(perm)
        shuf.append(sum(run.match(p["gen"], ans[q]) for p, q in zip(per, perm)) / len(per))

L = ["# Knowledge-gap test: confound checks", "",
     "## Why the recipient failed, and what the donor's key did", "",
     "| Recipient's own answer | Facts | Swaps | Donor key right | Recipient's own key right |", "|---|---|---|---|---|"]
for k in ("wrong country", "other", "knows (format)"):
    d = split.get(k)
    if d:
        L.append(f"| {k} | {len(d['facts'])} | {d['n']} | {d['rot']}/{d['n']} = {100*d['rot']/d['n']:.0f}% | "
                 f"{d['self']}/{d['n']} = {100*d['self']/d['n']:.0f}% |")
L += ["", "## Chance baseline", "",
      f"Donor-key outputs scored against shuffled gap answers: mean {100*statistics.mean(shuf):.1f}%, "
      f"95th percentile {100*sorted(shuf)[int(.95*len(shuf))]:.1f}% (vs the real answers: see results/{NAME}{SUFFIX}.md)."]
(ROOT / "results" / (f"gap_checks{SUFFIX}.md" if NAME == "gap_test" else f"{NAME}_checks{SUFFIX}.md")).write_text("\n".join(L) + "\n")
print("\n".join(L))
