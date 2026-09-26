# Proof: early-warning flag accuracy

Measured on 4 independently generated cohorts (60 students each, seeds 42, 1, 2, 3).
Each cohort has planted patterns with known answers; baselines are anchored to real rural students (UCI dataset).

| Flag | Precision | Recall |
|---|---|---|
| repeated decline | 0.75–0.94 | 0.94–1.00 |
| sudden change | 0.86–1.00 | 1.00 |
| missing participation | 0.86–1.00 | 1.00 |
| conduct concern | 1.00 | 0.83–1.00 |
| improved after intervention | 1.00 | 1.00 |

Calm students (steady / noisy-but-normal) wrongly flagged: 2–5 of 32.

## Lines for the pitch
- "Across 4 test cohorts, our flags caught 94–100% of planted declines, and 75–94% of decline flags were correct."
- "Only 2–5 of 32 students with normal ups and downs were flagged."
- "Every flag shows its rule, months and values, so a mentor can check it in seconds."
- Honest caveat: the data is synthetic (real Avlokan records are private); the patterns were planted, so this shows the rules work as designed, not real-world accuracy.

| Seed | repeated P/R | sudden P/R | missing P/R | conduct P/R | improved P/R | calm flagged |
|---|---|---|---|---|---|---|
| 42 | 0.941/1.0 | 0.857/1.0 | 0.857/1.0 | 1.0/1.0 | 1.0/1.0 | 3/32 |
| 1 | 0.882/0.938 | 1.0/1.0 | 1.0/1.0 | 1.0/1.0 | 1.0/1.0 | 2/32 |
| 2 | 0.8/1.0 | 1.0/1.0 | 1.0/1.0 | 1.0/0.833 | 1.0/1.0 | 4/32 |
| 3 | 0.75/0.938 | 1.0/1.0 | 1.0/1.0 | 1.0/0.833 | 1.0/1.0 | 5/32 |
