# Knowledge-gap test

Donor Qwen/Qwen2.5-1.5B → recipient allenai/OLMo-2-0425-1B. Gap facts: cities whose country the donor names and the recipient gets wrong with a plain English prompt (138 of 1698 usable facts; both know 1261).
3 seeds (rotation fit on 70% of known-by-both subjects), pooled.

| Facts | Condition | Hits | Rate (95% CI) |
|---|---|---|---|
| recipient does NOT know | rot | 198/414 | 47.8% (43.1–52.6) |
| recipient does NOT know | self | 34/414 | 8.2% (5.9–11.3) |
| recipient does NOT know | random | 2/414 | 0.5% (0.1–1.7) |
| recipient does NOT know | mean | 7/414 | 1.7% (0.8–3.4) |
| both know (reference) | rot | 762/913 | 83.5% (80.9–85.7) |
| both know (reference) | self | 763/913 | 83.6% (81.0–85.8) |

Paired on the same swaps (gap facts): donor key right & recipient's own key wrong = 173; the reverse = 9; two-sided sign test p = 1.7e-40.

Examples where the donor's key gave the right country (recipient's own plain answer in brackets):

- Nabatieh → 'Lebanon.\nAnswer: yes' (recipient alone: 'Iran.\nAnswer: yes')
- Machala → 'Ecuador.\nAnswer: yes' (recipient alone: 'Brazil.\nAnswer: yes')
- Ilesa → 'Nigeria.\nAnswer: yes' (recipient alone: 'Brazil.\nAnswer: yes')
- Cumaná → 'Venezuela.\nAnswer: yes' (recipient alone: 'Colombia.\nAnswer: yes')
- Jalingo → 'Nigeria.\nAnswer: yes\n\nPremise' (recipient alone: 'Zambia.\nAnswer: yes')
- Lafia → 'Nigeria.\nAnswer: yes' (recipient alone: 'Niger.\nAnswer: yes')
- Guatire → 'Venezuela.\nAnswer: yes' (recipient alone: 'Guatemala.\nAnswer: yes')
- Carora → 'Venezuela.\nAnswer: yes' (recipient alone: 'Canada.\nAnswer: yes')
