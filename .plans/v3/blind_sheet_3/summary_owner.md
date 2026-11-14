# Blind grading summary

| system | source lang | subset | n | nghia | tu_nhien | ngu_canh | thuat_ngu |
|---|---|---|---|---|---|---|---|
| nllb | en | all | 80 | 3.81 (n=80) | 3.52 (n=80) | - | - |
| nllb | vi | all | 73 | 3.05 (n=73) | 3.34 (n=73) | - | - |
| v2 | en | all | 80 | 4.76 (n=80) | 4.64 (n=80) | - | - |
| v2 | vi | all | 73 | 4.07 (n=73) | 4.37 (n=73) | - | - |
| v3 | en | all | 80 | 4.79 (n=80) | 4.66 (n=80) | - | - |
| v3 | vi | all | 73 | 4.05 (n=73) | 4.32 (n=73) | - | - |

## Win / tie / loss against `v2` (mean of the graded criteria per candidate)

| system | win | tie | loss |
|---|---|---|---|
| nllb | 20 | 35 | 98 |
| v3 | 12 | 133 | 8 |

A difference of at most 0.25 counts as a tie.

## Consistency on hidden repeats

| criterion | pairs | same | differ by 1 | differ by >=2 |
|---|---|---|---|---|
| nghia | 46 | 32 | 9 | 5 |
| tu_nhien | 46 | 32 | 9 | 5 |
