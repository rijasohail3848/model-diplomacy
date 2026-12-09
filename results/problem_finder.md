# Problem-finder test: does foreign-key transfer catch errors a 3-shot check misses?

Pair: Qwen2.5-1.5B → SmolLM2-1.7B. Rotation fit on English only. 3 seeds pooled.

## A. Language level

| Language | 3-shot capital recall | 0-shot capital recall | English key | Foreign key | Kept share | Recipient reads foreign name |
|---|---|---|---|---|---|---|
| Arabic | 42/188 = 22% | 17/178 = 10% | 73.8% | 42.7% | 58% | 7.5% |
| Chinese | 124/188 = 66% | 116/178 = 65% | 74.0% | 53.1% | 72% | 12.4% |
| Japanese | 29/188 = 15% | 22/178 = 12% | 69.8% | 40.2% | 58% | 9.5% |
| German | 132/188 = 70% | 123/178 = 69% | 71.6% | 54.4% | 76% | 56.2% |
| French | 128/188 = 68% | 2/178 = 1% | 72.0% | 57.2% | 79% | 58.4% |

Spearman rank correlation, 3-shot recall vs kept share, across 5 languages: 0.90 (n=5, descriptive only).

## B. Fact level (capitals)

Error = donor gets the capital wrong with a 0-shot prompt in that language.
Transfer signal = share of swaps where the foreign key worked, among swaps where the English key worked.
AUC = how well a LOW transfer signal ranks errors above non-errors (0.5 = no information).

Excluded from part B: French: 0-shot French prompt does not elicit a capital name (2/178), so the error target is invalid.

| Subset | Facts | 0-shot errors | Error rate if transfer ≥ 0.5 | Error rate if transfer < 0.5 | AUC (95% CI) |
|---|---|---|---|---|---|
| **All languages, 3-shot passes** | 138 | 23 | 19/107 = 18% | 4/31 = 13% | 0.50 (0.40–0.61) |
| All languages, 3-shot passes, names differ from English | 121 | 23 | 19/91 = 21% | 4/30 = 13% | 0.49 (0.38–0.60) |
| All languages, 3-shot fails | 129 | 123 | 50/53 = 94% | 73/76 = 96% | 0.58 (0.33–0.80) |
| All languages, all facts (no 3-shot filter) | 267 | 146 | 69/160 = 43% | 77/107 = 72% | 0.67 (0.61–0.73) |
| Arabic, 3-shot passes | 21 | 15 | 13/19 = 68% | 2/2 = 100% | 0.61 (0.42–0.77) |
| Chinese, 3-shot passes | 50 | 4 | 3/38 = 8% | 1/12 = 8% | n/a (under 5 of one class) |
| Japanese, 3-shot passes | 17 | 3 | 2/15 = 13% | 1/2 = 50% | n/a (under 5 of one class) |
| German, 3-shot passes | 50 | 1 | 1/35 = 3% | 0/15 = 0% | n/a (under 5 of one class) |
| German, 3-shot passes, same spelling as English | 17 | 0 | 0/16 = 0% | 0/1 = 0% | n/a (under 5 of one class) |
