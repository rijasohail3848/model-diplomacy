"""Can the donor name capitals IN THE FOREIGN LANGUAGE itself? 3-shot prompt in that language.

Usage: python src/donor_recall_3shot.py --lang zh --donor Qwen/Qwen2.5-1.5B
Writes results/<lang>__<donor>__to__*/donor_recall_3shot.json (for every matching run folder).
"""
import argparse, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402

# (template, three solved examples). Example countries are excluded from scoring.
SHOTS = {
    "ar": ("عاصمة {c} هي", [("فرنسا", "باريس"), ("اليابان", "طوكيو"), ("مصر", "القاهرة")]),
    "zh": ("{c}的首都是", [("法国", "巴黎"), ("日本", "东京"), ("埃及", "开罗")]),
    "de": ("Die Hauptstadt von {c} ist", [("Frankreich", "Paris"), ("Japan", "Tokio"), ("Ägypten", "Kairo")]),
    "fr": ("La capitale de {c} est", [("la France", "Paris"), ("le Japon", "Tokyo"), ("l'Égypte", "Le Caire")]),
    "ja": ("{c}の首都は", [("フランス", "パリ"), ("日本", "東京"), ("エジプト", "カイロ")]),
}
NOSPACE = {"zh", "ja"}  # no space between words
SHOT_EN = {"France", "Japan", "Egypt"}

ap = argparse.ArgumentParser()
ap.add_argument("--lang", default="ar")
ap.add_argument("--donor", default="Qwen/Qwen2.5-1.5B")
a = ap.parse_args()
tmpl, shots = SHOTS[a.lang]
sep = "。" if a.lang in NOSPACE else "."
head = "\n".join(tmpl.format(c=c) + ("" if a.lang in NOSPACE else " ") + ans + sep for c, ans in shots) + "\n"
facts = [f for f in json.load(open(run.ROOT / "data" / f"facts_{a.lang}.json"))
         if f["rel"] == "capital" and f.get("answer_fx") and f["en"] not in SHOT_EN]
tok, model = run.load(a.donor)
gen = run.generate(tok, model, [head + tmpl.format(c=f["fx"]) for f in facts], n_new=8)
out = {f["subj_id"]: {"en": f["en"], "fx": f["fx"], "want": f["answer_fx"], "got": g,
                      "ok": f["answer_fx"].split()[0] in g} for f, g in zip(facts, gen)}
for d in (run.ROOT / "results").glob(f"{a.lang}__{a.donor.split('/')[-1]}__to__*"):
    json.dump(out, open(d / "donor_recall_3shot.json", "w"), ensure_ascii=False, indent=1)
print(f"3-shot {a.lang} capital recall: {sum(v['ok'] for v in out.values())}/{len(out)}")
print("examples:", [(v["fx"], v["got"][:12]) for v in list(out.values())[:4]])
