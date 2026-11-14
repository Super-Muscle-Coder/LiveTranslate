# Blind grading summary

| system | source lang | subset | n | nghia | tu_nhien | ngu_canh | thuat_ngu |
|---|---|---|---|---|---|---|---|
| nllb | en | all | 80 | 3.90 (n=80) | 3.89 (n=80) | - | - |
| nllb | vi | all | 73 | 2.66 (n=73) | 3.64 (n=73) | - | - |
| v2 | en | all | 80 | 4.72 (n=80) | 4.76 (n=80) | - | - |
| v2 | vi | all | 73 | 3.89 (n=73) | 4.21 (n=73) | - | - |
| v3 | en | all | 80 | 4.72 (n=80) | 4.76 (n=80) | - | - |
| v3 | vi | all | 73 | 3.89 (n=73) | 4.27 (n=73) | - | - |

## Win / tie / loss against `v2` (mean of the graded criteria per candidate)

| system | win | tie | loss |
|---|---|---|---|
| nllb | 18 | 37 | 98 |
| v3 | 4 | 149 | 0 |

A difference of at most 0.25 counts as a tie.

## Consistency on hidden repeats

| criterion | pairs | same | differ by 1 | differ by >=2 |
|---|---|---|---|---|
| nghia | 46 | 46 | 0 | 0 |
| tu_nhien | 46 | 46 | 0 | 0 |
