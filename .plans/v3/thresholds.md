# v3 thresholds (internal text gate, advanced tier, final gate)

Status: **Lock A LOCKED 11/11/2026, amended same day (A6/A7, owner decision on scope)** (approved by the owner, Trương Gia Nghi). Lock B: not yet. Sequence: `implementation_plan.md` section 1b. No loosening after a lock (`v3_scope` section 3). The SHA-256 of this file at lock time is recorded in the OAC commit of the lock.

## Lock A — text gate on the development set (applies to every translation-side variant: glossary, H1, H4, H2)

A variant passes the internal gate only if all rows hold:

| # | Rule |
|---|---|
| A1 | Comparison: variant and v2 on the **same blind sheet**, same sentences, graded by the owner (gate grader). The Orchestrator grades independently as second opinion. |
| A2 | Non-inferiority, Nghia: variant mean >= v2 mean − 0.10, **in each direction** (vi→en and en→vi separately). |
| A3 | Non-inferiority, Tu nhien khi noi: variant mean >= v2 mean − 0.10, in each direction. |
| A4 | Superiority: on Nghia **or** Tu nhien, pooled over both directions, variant mean − v2 mean >= +0.25 **and** one-sided sign test on per-sentence paired differences (ties dropped) p < 0.05. |
| A5 | Automatic metrics must agree in direction: COMET of the variant not lower than v2 by more than 0.005 in either direction. |
| A6 | Latency (any variant, base or replacement model): translate_ms p95 <= 1000 ms on the owner's machine (i5-12450HX, 8 cores / 12 threads, 32 GB), CPU only, first sentence excluded, thread count recorded. **Amended 11/11/2026 by the owner**: project is non-commercial research; ordinary 4-6 core machines are no longer a target. Original A6 (<= 300 ms, base pack) and A7 (advanced tier <= 1000 ms on 8-core 16 GB) superseded. |
| A7 | Memory: peak working set of the whole engine (ASR + MT) <= 12 GB on the owner's machine; reported with every result. |
| A8 | Report-only (never decide): Thuat ngu, Ngu canh, chrF++, terms-correct counts. |

Rationale: 0.25 equals the tie band of `v3_blind_sheet.py decode`; 0.10 is below the inter-grader difference observed on the M1 sheet (~0.15). Absolute levels moved by up to 0.5 between two passes of one grader (`m1_text_grading_v2.md`), so all rules are paired differences against v2.

Final v3 gate (S5, test set used once): the same rules A2-A5 applied to v3 vs v2 on the test set, graded blind by both graders; C2 roles as in `implementation_plan.md` 1b.

## Lock B — full pipeline (after K-audio)
_(not filled)_ C2/C3 on the full pipeline, C5 (subtitle latency, stability, RAM).

## Disclosed before locking
- 10/11/2026: NLLB-200-distilled-600M numbers on the draft script (comparison system, not a variant).
- 10-11/11/2026: envit5 v2 numbers (M1-text, `m1_text_results_v2.md`) and the blind grading of v2 / NLLB / Google (`m1_text_grading_v2.md`). No number of any improvement variant had been seen when Lock A was set.
