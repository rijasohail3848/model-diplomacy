# Knowledge-gap test

Donor Qwen/Qwen2.5-1.5B → recipient HuggingFaceTB/SmolLM2-1.7B. Gap facts (company_country): subjects whose answer the donor names and the recipient gets wrong with a plain English prompt (347 of 2665 usable facts; both know 1213).
3 seeds (rotation fit on 70% of known-by-both subjects), pooled.

| Facts | Condition | Hits | Rate (95% CI) |
|---|---|---|---|
| recipient does NOT know | rot | 261/1041 | 25.1% (22.5–27.8) |
| recipient does NOT know | self | 81/1041 | 7.8% (6.3–9.6) |
| recipient does NOT know | random | 8/1041 | 0.8% (0.4–1.5) |
| recipient does NOT know | mean | 3/1041 | 0.3% (0.1–0.8) |
| both know (reference) | rot | 505/1092 | 46.2% (43.3–49.2) |
| both know (reference) | self | 531/1092 | 48.6% (45.7–51.6) |

Paired on the same swaps (gap facts): donor key right & recipient's own key wrong = 212; the reverse = 32; two-sided sign test p = 9.4e-34.

Examples where the donor's key gave the right country (recipient's own plain answer in brackets):

- TotalEnergies → 'France.\n\nFact: Sanofi' (recipient alone: 'the same name.\n\nFact:')
- Baume et Mercier → 'Switzerland.\n\nFact: The compan' (recipient alone: 'France.\n\nFact: Baume')
- Steiff → 'Germany.\n\nFact: Sval' (recipient alone: 'Austria.\n\nFact: The company')
- Axa → 'France.\n\nFact: Voza' (recipient alone: 'Luxembourg.\n\nFact: Axa')
- DZ Bank → 'Germany.\n\nFact: Equin' (recipient alone: 'DZ.\n\nFact: D')
- Jack Wolfskin → 'Germany.\n\nFact: Seoul Broadcas' (recipient alone: 'Switzerland.\n\nFact: Jack Wolf')
- Jungheinrich → 'Germany.\n\nSeverstal' (recipient alone: 'Switzerland.\n\nJunghein')
- Sartorius AG → 'Germany.\n\nFact: Sony is' (recipient alone: 'Switzerland.\n\nSartorius')
