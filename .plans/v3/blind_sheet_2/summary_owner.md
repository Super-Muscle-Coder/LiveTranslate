# Blind grading summary

| system | source lang | subset | n | nghia | tu_nhien | ngu_canh | thuat_ngu |
|---|---|---|---|---|---|---|---|
| nllb600b4 | en | all | 50 | 3.98 (n=50) | 3.74 (n=50) | - | 2.71 (n=7) |
| nllb600b4 | vi | all | 50 | 4.00 (n=50) | 4.38 (n=50) | - | 3.67 (n=9) |
| nllb600b4 | vi | owner-source | 10 | 4.30 (n=10) | 4.10 (n=10) | - | 4.67 (n=3) |
| v2 | en | all | 50 | 4.34 (n=50) | 4.12 (n=50) | - | 3.14 (n=7) |
| v2 | vi | all | 50 | 4.58 (n=50) | 4.62 (n=50) | - | 4.33 (n=9) |
| v2 | vi | owner-source | 10 | 4.60 (n=10) | 3.90 (n=10) | - | 4.67 (n=3) |
| v3c | en | all | 50 | 4.50 (n=50) | 4.14 (n=50) | - | 4.57 (n=7) |
| v3c | vi | all | 50 | 4.60 (n=50) | 4.56 (n=50) | - | 4.33 (n=9) |
| v3c | vi | owner-source | 10 | 4.70 (n=10) | 3.80 (n=10) | - | 5.00 (n=3) |

## Win / tie / loss against `v2` (mean of the graded criteria per candidate)

| system | win | tie | loss |
|---|---|---|---|
| nllb600b4 | 24 | 33 | 43 |
| v3c | 9 | 82 | 9 |

A difference of at most 0.25 counts as a tie.

## Consistency on hidden repeats

| criterion | pairs | same | differ by 1 | differ by >=2 |
|---|---|---|---|---|
| nghia | 30 | 26 | 1 | 3 |
| tu_nhien | 30 | 23 | 4 | 3 |
| thuat_ngu | 3 | 3 | 0 | 0 |
