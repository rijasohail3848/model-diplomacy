# Science terms: drug names across languages

Donor Qwen2.5-1.5B → recipient SmolLM2-1.7B. Relation: drug → condition it treats (Wikidata P2175).
Pooled over 3 seeds; 95% Wilson intervals. Arabic was started but stopped before finishing (too slow), so it is not reported.

## Chinese

1108 drugs; donor knows 462, recipient knows 487, both 381.

| Condition | Hit rate |
|---|---|
| Recipient's own key (ceiling) | 65.4% (62–69) [528/807] |
| Donor key from English name | 57.7% (54–61) [466/807] |
| Donor key from foreign name | 44.2% (41–48) [357/807] |
| Recipient reads foreign name itself | 1.1% (1–2) [9/807] |
| Random vector | 4.1% (3–6) [33/807] |
| Wrong drug's key | 3.7% (3–5) [30/807] |
| Average key | 2.7% (2–4) [22/807] |
| Chance: output matched against a random other drug's answers | 3.2% (3–4) [131/4035] |

Translate-then-ask, on the same 201 test drugs (805 swaps, same weighting):

| Method | Hit rate |
|---|---|
| Recipient reads the foreign name itself | 1.1% (1–2) [9/805] |
| Cross-lingual key | 44.2% (41–48) [356/805] |
| Donor translates the name, recipient answers | 71.1% (68–74) [572/805] |

Donor's translation exactly right: 108/201. Key hit rate where translate-then-ask succeeded: 54.5% (50–59) [312/572]; where it failed: 18.9% (14–24) [44/233].

## Japanese

1141 drugs; donor knows 486, recipient knows 489, both 390.

| Condition | Hit rate |
|---|---|
| Recipient's own key (ceiling) | 71.2% (68–74) [632/888] |
| Donor key from English name | 60.4% (57–64) [536/888] |
| Donor key from foreign name | 4.6% (3–6) [41/888] |
| Recipient reads foreign name itself | 3.4% (2–5) [30/888] |
| Random vector | 5.9% (4–8) [52/888] |
| Wrong drug's key | 4.5% (3–6) [40/888] |
| Average key | 5.1% (4–7) [45/888] |
| Chance: output matched against a random other drug's answers | 2.4% (2–3) [106/4440] |

Translate-then-ask, on the same 224 test drugs (885 swaps, same weighting):

| Method | Hit rate |
|---|---|
| Recipient reads the foreign name itself | 3.4% (2–5) [30/885] |
| Cross-lingual key | 4.5% (3–6) [40/885] |
| Donor translates the name, recipient answers | 44.1% (41–47) [390/885] |

Donor's translation exactly right: 77/224. Key hit rate where translate-then-ask succeeded: 7.2% (5–10) [28/390]; where it failed: 2.4% (1–4) [12/495].

## Reading

- Chinese: the foreign-name key moves the recipient well above every control, so the effect is not limited to place names.
- Japanese: the foreign-name key is at control level. The English-name key still works, so the map is fine; the donor's key for a katakana drug name does not carry the drug's meaning at the layers chosen. (Untested explanation.)
- In both languages, translating the name first and then asking beats the key. Where translation fails, the key rarely rescues it.
- Practical conclusion: for foreign-language technical terms, translate. The key is evidence about shared meaning between models, not a better translation tool.
