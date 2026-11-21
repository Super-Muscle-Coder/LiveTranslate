## Baseline (engine cut points, tol +-1 word)

| set | engine segments | ref boundaries | P | R | F1 | F1 gap150 | F1 gap250 | F1 gap350 | F1 gaps 150-350 pooled |
|---|---|---|---|---|---|---|---|---|---|
| vi | 716 | 215 | 0.223 | 0.702 | 0.339 | 0.055 | 0.072 | 0.089 | 0.072 |
| en | 429 | 273 | 0.456 | 0.641 | 0.533 | 0.113 | 0.139 | 0.243 | 0.167 |
| ru | 402 | 239 | 0.327 | 0.494 | 0.393 | 0.054 | 0.091 | 0.076 | 0.073 |
| en-l2vi | 547 | 586 | 0.569 | 0.490 | 0.527 | 0.067 | 0.048 | 0.170 | 0.098 |

Pooled vi+en+ru, tol +-0: P 0.296 R 0.579 F1 0.392 (tp 421, pred 1421, ref 727)

Pooled vi+en+ru, tol +-1: P 0.312 R 0.611 F1 0.413 (tp 444, pred 1421, ref 727)

Pooled vi+en+ru, tol +-2: P 0.331 R 0.646 F1 0.438 (tp 470, pred 1421, ref 727)

## Candidates, per language (tol +-1 word): boundary F1 | '.' F1 | ',' F1 | F1 at gaps 150-350

| runner | lang | in card | boundary F1 (P/R) | . F1 | , F1 | gaps150-350 F1 | pred sentences |
|---|---|---|---|---|---|---|---|
| xlmr47_bad_code | vi | no (not run) | - | - | - | - | - |
| xlmr47_bad_code | en | yes | 0.822 (0.73/0.95) | 0.873 | 0.691 | 0.513 | 397 |
| xlmr47_bad_code | ru | yes | 0.899 (0.84/0.97) | 0.888 | 0.870 | 0.693 | 317 |
| xlmr47_bad_code | en-l2vi | yes | 0.811 (0.82/0.80) | - | - | 0.605 | 608 |
| xlmr47_bad_code | vi | NO (informational) | 0.707 (0.60/0.87) | 0.734 | 0.580 | 0.361 | 354 |
| sherpa_online_punct_en | vi | no (not run) | - | - | - | - | - |
| sherpa_online_punct_en | en | yes | 0.734 (0.70/0.77) | 0.761 | 0.594 | 0.461 | 339 |
| sherpa_online_punct_en | ru | no (not run) | - | - | - | - | - |
| sherpa_online_punct_en | en-l2vi | yes | 0.680 (0.76/0.62) | - | - | 0.459 | 516 |
| sherpa_online_punct_en | vi | NO (informational) | 0.009 (0.33/0.00) | 0.007 | 0.128 | 0.000 | 43 |
| sherpa_online_punct_en | ru | NO (informational) | 0.000 (0.00/0.00) | 0.000 | 0.000 | 0.000 | 40 |
| sherpa_ct_transformer_zh_en_int8 | vi | no (not run) | - | - | - | - | - |
| sherpa_ct_transformer_zh_en_int8 | en | yes | 0.546 (0.57/0.52) | 0.620 | 0.504 | 0.311 | 287 |
| sherpa_ct_transformer_zh_en_int8 | ru | no (not run) | - | - | - | - | - |
| sherpa_ct_transformer_zh_en_int8 | en-l2vi | yes | 0.612 (0.78/0.51) | - | - | 0.448 | 421 |
| sherpa_ct_transformer_zh_en_int8 | vi | NO (informational) | 0.000 (0.00/0.00) | 0.000 | 0.000 | 0.000 | 40 |
| sherpa_ct_transformer_zh_en_int8 | ru | NO (informational) | 0.000 (0.00/0.00) | 0.000 | 0.000 | 0.000 | 40 |
| horizon_small | vi | yes | 0.723 (0.71/0.74) | 0.736 | 0.594 | 0.452 | 265 |
| horizon_small | en | yes | 0.824 (0.76/0.90) | 0.869 | 0.660 | 0.556 | 362 |
| horizon_small | ru | yes | 0.792 (0.70/0.92) | 0.842 | 0.844 | 0.487 | 354 |
| horizon_small | en-l2vi | yes | 0.783 (0.87/0.71) | - | - | 0.633 | 524 |
| horizon_base | vi | yes | 0.743 (0.71/0.78) | 0.752 | 0.593 | 0.446 | 277 |
| horizon_base | en | yes | 0.825 (0.76/0.90) | 0.862 | 0.649 | 0.544 | 366 |
| horizon_base | ru | yes | 0.851 (0.77/0.95) | 0.887 | 0.888 | 0.576 | 332 |
| horizon_base | en-l2vi | yes | 0.749 (0.89/0.65) | - | - | 0.629 | 469 |

## Candidates: pooled P1-P4, P9, P5-P7 (tol +-1 word; P1 pooled only over the languages in the model card)

| runner | P1 pooled F1 (langs) | P2 F1 | P3 . F1 | P4 , F1 | P9 de . F1 | P5 p95 ms | P6 extra RAM MB | P7 zip MB |
|---|---|---|---|---|---|---|---|---|
| xlmr47_bad_code | 0.857 (en+ru) | 0.594 | 0.880 | 0.870 | 0.915 | 186.4 | 1116 | 928.1 |
| sherpa_online_punct_en | 0.734 (en) | 0.460 | 0.761 | 0.000 | no | 11.0 | 35 | 1.9 |
| sherpa_ct_transformer_zh_en_int8 | 0.546 (en) | 0.390 | 0.620 | 0.000 | no | 20.0 | 125 | 59.2 |
| horizon_small | 0.785 (vi+en+ru) | 0.568 | 0.822 | 0.767 | 0.927 | 106.9 | 353 | 231.6 |
| horizon_base | 0.810 (vi+en+ru) | 0.588 | 0.839 | 0.796 | 0.920 | 252.9 | 698 | 545.4 |
