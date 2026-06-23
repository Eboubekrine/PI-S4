# Strict 520 ML Comparison

- Dataset: `outputs\datasets\strict_520_seed_42`
- Train/Test: 364 / 156
- Seed: 42
- Tolerance: 1.0%
- XGBoost: 3.3.0

| Config | Macro P | Macro R | Macro F1 | Micro F1 | Hamming | Exact Match | Jaccard | Hit Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0.6022 | 0.5349 | 0.5601 | 0.5186 | 0.1882 | 0.2115 | 0.3488 | 0.5385 |
| B | 0.5951 | 0.5117 | 0.5415 | 0.5144 | 0.1871 | 0.2564 | 0.3785 | 0.5385 |
| C | 0.5425 | 0.4433 | 0.4809 | 0.4779 | 0.1999 | 0.1923 | 0.3496 | 0.5449 |

Selected model: `A` because it had the highest macro F1.

MSLF and MNSLK remain documented as ambiguous priority rules; no scientific distinction is claimed here.
