# Medical knowledge-gap test (drug → condition it treats)

Donor Qwen/Qwen2.5-1.5B → recipient HuggingFaceTB/SmolLM2-1.7B. 1646 drugs (English names, Wikidata P2175); donor knows 652, recipient 650, both 511.
Gap drugs: donor names a correct condition, recipient doesn't (141). 3 seeds, pooled.

| Swapped-in key | Hits | Rate (95% CI) |
|---|---|---|
| Gap drugs: donor's key, rotated | 136/423 | 32.2% (27.9–36.7) |
| Gap drugs: recipient's own key | 67/423 | 15.8% (12.7–19.6) |
| Gap drugs: random rotation | 13/423 | 3.1% (1.8–5.2) |
| Gap drugs: recipient's average key | 12/423 | 2.8% (1.6–4.9) |
| Chance: donor-key output vs another drug's conditions | 31/2115 | 1.5% (1.0–2.1) |
| Known by both (reference): donor's key | 301/462 | 65.2% (60.7–69.4) |
| Known by both (reference): own key | 322/462 | 69.7% (65.4–73.7) |

Split by what the recipient said on its own:

| Recipient's plain answer | Donor key | Own key |
|---|---|---|
| named a specific wrong condition | 79/270 = 29% | 43/270 = 16% |
| vague ("various infections") | 57/153 = 37% | 24/153 = 16% |

Paired on the same swaps: donor key right & own key wrong = 99; the reverse = 30; sign test p = 8.4e-10.

Examples where the recipient alone named a wrong condition and the donor's key fixed it:

- Oxycodone: alone 'moderate to severe pain. It is a' → with donor key 'pain and inflammation.\n\nFact:'
- Fentanyl: alone 'severe pain. It is a synthetic opioid' → with donor key 'pain and inflammation. It is a synthetic'
- Hydromorphone: alone 'moderate to severe pain. It is a' → with donor key 'pain and inflammation. It is also used'
- Oxymorphone: alone 'moderate to severe pain.\n\nFact' → with donor key 'pain and inflammation. It is a synthetic'
- Topiramate: alone 'seizures and migraines. It is also used' → with donor key 'epilepsy.\n\nFact: The drug'
- Oxcarbazepine: alone 'seizures.\n\nFact: Oxcarb' → with donor key 'epilepsy.\n\nFact: Valdec'
- Rofecoxib: alone 'arthritis.\n\nFact: Rof' → with donor key 'pain and inflammation.\n\nFact:'
- Hydrocodone: alone 'moderate to severe pain. It is a' → with donor key 'pain.\n\nFact: Tolcap'
- Methylphenobarbital: alone 'seizures.\n\nFact: Methyl' → with donor key 'epilepsy.\n\nFact: The drug'
- Eplerenone: alone 'heart failure.\n\nFact: E' → with donor key 'high blood pressure.\n\nFact:'
