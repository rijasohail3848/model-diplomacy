"""Confound check for the medical gap test: were the 'gap' drugs really unknown to the recipient,
or did it give a correct answer worded differently ("moderate to severe pain" vs "pain")?
Strict gap: no accepted condition (or its first word stem) appears anywhere in the recipient's
first sentence, and the recipient's answer is not a known synonym family of an accepted one.
Re-scores the saved swaps on strict gaps only. -> results/med_gap_checks.md"""
import json, math, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402
ROOT = run.ROOT
R = json.load(open(ROOT / "results" / "med_gap_test" / "results.json"))
ans = {}
for L in ("zh", "ja", "ar"):
    for f in json.load(open(ROOT / "data" / f"drugs_{L}.json")): ans.setdefault(f["en"], f["answers"])
SYN = [{"seizure", "seizures", "epilepsy", "epileptic", "convulsion"}, {"pain", "analgesia", "ache"},
       {"hypertension", "high blood pressure"}, {"heart failure", "cardiac failure"},
       {"depression", "depressive"}, {"arthritis", "rheumatoid", "osteoarthritis"},
       {"anxiety", "anxious"}, {"cancer", "tumor", "tumour", "carcinoma", "neoplasm", "leukemia", "lymphoma"},
       {"diabetes", "blood sugar", "hyperglycemia"}, {"infection", "infections", "bacterial"}]
def stems(a): return {w[:5] for w in re.findall(r"[a-z]{4,}", a.lower())}
def lenient_known(plain, answers):
    t = run.norm(plain).split("\n")[0]
    tw = stems(t)
    for a in answers:
        if tw & stems(a): return True               # shares a content word stem ("pain", "migra", "seizu")
        for fam in SYN:
            if any(s in t for s in fam) and any(s in a.lower() for s in fam): return True
    return False
def wilson(h, n, z=1.96):
    p = h / n; d = 1 + z*z/n; c = p + z*z/(2*n); r = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)); return ((c-r)/d, (c+r)/d)
rows, strict_ys = {}, set()
for c in ("rot", "self", "random", "mean"):
    es = [e for r in R["runs"] for e in r["res"][f"gap/{c}"]["per"]]
    for e in es:
        e["strict"] = not lenient_known(e["recipient_plain"], ans[e["y"]])
        if e["strict"]: strict_ys.add(e["y"])
    rows[c] = [(sum(e["hit"] for e in es if e["strict"] == s), sum(e["strict"] == s for e in es)) for s in (True, False)]
# rot vs self paired on strict
b = cc = 0
for r in R["runs"]:
    for a_, s_ in zip(r["res"]["gap/rot"]["per"], r["res"]["gap/self"]["per"]):
        if not lenient_known(a_["recipient_plain"], ans[a_["y"]]):
            b += a_["hit"] and not s_["hit"]; cc += s_["hit"] and not a_["hit"]
n = b + cc; p = min(1.0, 2*sum(math.comb(n, i) for i in range(min(b, cc)+1))/2**n) if n else float("nan")
lab = {"rot": "Donor's key, rotated", "self": "Recipient's own key", "random": "Random rotation", "mean": "Average key"}
L = ["# Medical gap test: confound check", "",
     f"Of {R['meta']['n_gap']} 'gap' drugs, {len(strict_ys)} are strict gaps: the recipient's own answer shares no content word "
     "(or synonym family) with any accepted condition. The rest were likely right, worded differently.", "",
     "| Swapped-in key | Strict gaps | Reworded (probably known) |", "|---|---|---|"]
for c in rows:
    (h1, n1), (h2, n2) = rows[c]
    lo, hi = wilson(h1, n1)
    L.append(f"| {lab[c]} | {h1}/{n1} = {100*h1/n1:.1f}% ({100*lo:.0f}–{100*hi:.0f}) | {h2}/{n2} = {100*h2/max(n2,1):.1f}% |")
L += ["", f"Strict gaps, paired: donor key right & own key wrong = {b}; reverse = {cc}; sign test p = {p:.2g}.", "",
      "Strict-gap examples fixed by the donor key (recipient alone → with donor key; accepted answers):", ""]
seen = set()
for r in R["runs"]:
    for e in r["res"]["gap/rot"]["per"]:
        if e["hit"] and e["strict"] and e["y"] not in seen and len(seen) < 12:
            seen.add(e["y"])
            L.append(f"- {e['y']}: {e['recipient_plain'].strip()[:35]!r} → {e['gen'].strip()[:35]!r}  [{'; '.join(ans[e['y']][:3])}]")
(ROOT / "results" / "med_gap_checks.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
