"""Honest baseline for the drug test: translate the foreign name to English first, then ask the recipient.

If a plain translate-then-ask pipeline beats the cross-lingual key, the key is not the practical tool.
Translator = the same donor model, 3-shot ("Chinese: 阿司匹林 / English: Aspirin"). The recipient then
answers the normal English prompt with the translated name (no swap). Scored on the same test drugs
the key was tested on (pooled over seeds), with the same loose drug matching.

Usage: python src/translate_baseline.py results/drugs_zh__Qwen2.5-1.5B__to__SmolLM2-1.7B
Writes <run>/translate_baseline.json and prints a comparison.
"""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

SHOTS = {
    "zh": ("Chinese", [("阿司匹林", "Aspirin"), ("布洛芬", "Ibuprofen"), ("青霉素", "Penicillin")]),
    "ja": ("Japanese", [("アスピリン", "Aspirin"), ("イブプロフェン", "Ibuprofen"), ("ペニシリン", "Penicillin")]),
    "ar": ("Arabic", [("أسبرين", "Aspirin"), ("إيبوبروفين", "Ibuprofen"), ("بنسلين", "Penicillin")]),
}
SHOT_EN = {"Aspirin", "Ibuprofen", "Penicillin"}

d = pathlib.Path(sys.argv[1])
R = json.load(open(d / "results.json"))
L = R["meta"]["lang"]
lang_name, shots = SHOTS[L]
facts = {f["en"]: f for f in R["facts"]}

# test drugs, with how often each appeared as y and how often the foreign key moved it
cnt, key_hit, self_fx_hit = {}, {}, {}
for r in R["runs"]:
    for c, store in (("rot_fx", key_hit), ("self_fx", self_fx_hit)):
        for p in r["res"][f"en_selected/{c}"]["per"]:
            if c == "rot_fx": cnt[p["y"]] = cnt.get(p["y"], 0) + 1
            store[p["y"]] = store.get(p["y"], 0) + p["hit"]
ys = [y for y in cnt if y not in SHOT_EN]

head = "".join(f"{lang_name}: {fx}\nEnglish: {en}\n\n" for fx, en in shots)
tok, model = run.load(R["meta"]["donor"])
tr = run.generate(tok, model, [head + f"{lang_name}: {facts[y]['fx']}\nEnglish:" for y in ys], n_new=12)
tr = [t.strip().split("\n")[0].strip() for t in tr]
del model
tok, model = run.load(R["meta"]["recipient"])
ans = run.generate(tok, model, [run.TEMPL["treats"].format(s=t) for t in tr])
hit = {y: run.match(a, facts[y]["answers"], True) for y, a in zip(ys, ans)}

w = lambda dct: sum(dct[y] for y in ys)  # per-swap counts, same weighting as the key test
n = sum(cnt[y] for y in ys)
out = {"lang": L, "n_drugs": len(ys), "n_swaps": n,
       "translation_exact": sum(t.lower() == y.lower() for t, y in zip(tr, ys)),
       "key_rot_fx": [w(key_hit), n], "recipient_reads_foreign": [w(self_fx_hit), n],
       "translate_then_ask": [sum(hit[y] * cnt[y] for y in ys), n],
       "per": [{"y": y, "fx": facts[y]["fx"], "translated": t, "answer": a, "hit": hit[y]} for y, t, a in zip(ys, tr, ans)]}
json.dump(out, open(d / "translate_baseline.json", "w"), ensure_ascii=False, indent=1)
pc = lambda hn: f"{hn[0]}/{hn[1]} = {100*hn[0]/hn[1]:.1f}%"
print(f"{lang_name} drugs: {len(ys)} test drugs, {n} swaps")
print("  donor translates the name exactly:", f"{out['translation_exact']}/{len(ys)}")
print("  recipient reads the foreign name itself:", pc(out["recipient_reads_foreign"]))
print("  cross-lingual key (rot_fx):           ", pc(out["key_rot_fx"]))
print("  translate first, then ask:            ", pc(out["translate_then_ask"]))
print("  examples:", [(p["fx"], p["translated"], p["y"]) for p in out["per"][:6]])
