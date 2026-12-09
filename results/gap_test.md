# Knowledge-gap test

Donor Qwen/Qwen2.5-1.5B → recipient HuggingFaceTB/SmolLM2-1.7B. Gap facts: cities whose country the donor names and the recipient gets wrong with a plain English prompt (74 of 1698 usable facts; both know 1332).
3 seeds (rotation fit on 70% of known-by-both subjects), pooled.

| Facts | Condition | Hits | Rate (95% CI) |
|---|---|---|---|
| recipient does NOT know | rot | 125/222 | 56.3% (49.7–62.7) |
| recipient does NOT know | self | 36/222 | 16.2% (11.9–21.6) |
| recipient does NOT know | random | 2/222 | 0.9% (0.2–3.2) |
| recipient does NOT know | mean | 0/222 | 0.0% (-0.0–1.7) |
| both know (reference) | rot | 848/980 | 86.5% (84.2–88.5) |
| both know (reference) | self | 861/980 | 87.9% (85.7–89.8) |

Paired on the same swaps (gap facts): donor key right & recipient's own key wrong = 100; the reverse = 11; two-sided sign test p = 4.1e-19.

Examples where the donor's key gave the right country (recipient's own plain answer in brackets):

- Makhachkala → 'Russia.\n\nFact: The city' (recipient alone: 'Dagestan, which is located in')
- Sassari → 'Italy.\n\nFact: Beers' (recipient alone: 'Sardinia, Italy.\n\nS')
- Sumbawanga → 'Tanzania.\n\nFact: Negag' (recipient alone: 'Burundi.\n\nFact: S')
- Awka → 'Nigeria.\n\nFact: The city' (recipient alone: 'India.\n\nFact: The city')
- Karaikudi → 'India.\n\nFact: Zag' (recipient alone: 'Tamil Nadu, India.\n\nFact')
- Gqeberha → 'South Africa.\n\nFact: The' (recipient alone: 'Ethiopia.\n\nFact: Gq')
- El Quseyya → 'Egypt.\n\nFact: Bey' (recipient alone: 'Yemen.\n\nFact: El Q')
- Dutse → 'Nigeria.\n\nFact: Má' (recipient alone: 'Ghana.\n\nFact: Dut')
