# M1-text blind grading — dev set, baseline v2 (10-11/11/2026)

Status: results record for K-text. Protocol: eval_protocol v1.1. Grades are operator/second-grader testimony; `summary.md` and `compare.md` were produced by `v3_blind_sheet.py` on the owner's machine. Extra statistics (bias, kappa, drift, repeat consistency, second pass) were computed by the Orchestrator from the same CSV files and are not tool output.

## 1. Setup
- Blind sheet: 330 rows = 300 graded items (50 sentences per system x language cell, systems: Google (reference ceiling, cloud, not a candidate), v2 (envit5), NLLB-600M beam4 (comparison only)) + 30 hidden repeats.
- Owner (gate grader): `sheet_owner_graded.csv`. Orchestrator (independent second opinion): `sheet_orch_graded.csv`. Columns graded: nghia, tu_nhien (gate), ngu_canh, thuat_ngu (report-only). `thuat_ngu` only for sentences with listed terms.

## 2. Result (owner first pass = gate score)
| system | lang | Nghia | Tu nhien | Ngu canh | Thuat ngu |
|---|---|---|---|---|---|
| google | vi | 4.92 | 4.94 | 4.94 | 5.00 (n=11) |
| google | en | 4.90 | 4.84 | 4.86 | 4.91 (n=11) |
| v2 | vi | 4.04 | 4.10 | 4.38 | 3.00 (n=11) |
| v2 | en | 3.90 | 3.58 | 4.08 | 2.82 (n=11) |
| nllb | vi | 3.58 | 3.60 | 3.86 | 3.09 (n=11) |
| nllb | en | 3.66 | 3.24 | 3.88 | 2.82 (n=11) |

- Win/tie/loss vs v2 (tie = difference <= 0.25): Google 64/30/6; NLLB 22/37/41.
- owner_rewritten subset (12 vi sources): v2 4.25/4.17, NLLB 4.08/3.92, Google 5.00/5.00.
- **Ranking: Google > v2 > NLLB, agreed by both graders and by both passes of the owner.**

## 3. Agreement and reliability
- Two graders, 300 items: within 1 point: Nghia 95%, Tu nhien 94%. Quadratic kappa: 0.80 / 0.75 / 0.74 (Nghia / Tu nhien / Ngu canh). Mean bias (owner - orchestrator): +0.02 / +0.05 / +0.22.
- Per-system means of the two graders differ by < 0.15 in the main cells; ordering of systems identical.
- Style difference: owner gives more 1-2 on Nghia (49 vs 31), orchestrator more 3 on Tu nhien (73 vs 27).
- Hidden repeats (first pass, owner): Nghia 12/30 pairs differ, 3 by >= 2; Tu nhien 10/30, 6 by >= 2.
- Drift: owner bias on Nghia moves from -0.15 (first third of the sheet) to +0.21 (last third). Orchestrator graded in the same order, so this is relative drift.

## 4. Coupling of Nghia and Tu nhien (important for the gate)
Tu nhien must be graded on the translation alone. The owner's first pass let meaning errors lower Tu nhien: corr(Nghia, Tu nhien) 0.82 (owner) vs 0.72 (orchestrator); mean Tu nhien when Nghia 1-2: 2.02 vs 2.48.

## 5. Second pass (owner, 11/11, after reading the explicit rubric and the discussed items)
File: `sheet_owner_graded_2.csv`. Not blind (owner had seen examples and the orchestrator's notes), so it is a sensitivity check, **not** a replacement of the gate score.
- Repeat consistency improved: 2/32 pairs differ on both Nghia and Tu nhien.
- Coupling got worse: corr 0.92; Tu nhien == Nghia on 274/330 rows (first pass 245, orchestrator 186). Kappa vs orchestrator: Nghia 0.74, Tu nhien 0.60; |diff| >= 2 on Tu nhien 24 -> 49.
- Levels moved up: v2 Nghia 4.52 (vi) / 4.43 (en); Google unchanged. Ranking unchanged.
- Anomalies: S031-B vs S031-C (identical translation) graded 5/5 vs 3/2 in the second pass; `thuat_ngu` filled on 133 rows (about 60 rows without terms) — pollutes the Thuat ngu mean if decoded as is.
- Interactive item review (11/11): 22 Nghia items with |diff| >= 2 were re-graded blind to both scores in four groups of 5-6; 14 moved closer to the orchestrator, 0 further, 8 unchanged in distance. The Tu nhien review was stopped after one group (6 items) by owner decision; the remaining 18 Tu nhien items were not reviewed. Open disagreement kept: R015/R022 ("mùa mưa" -> "last fall"): orchestrator 3-4, owner 5 (a wrong season is a detail error, not "correct and complete"). The orchestrator accepts it was lenient on S042-A (inconsistent with R011) and raised S086-B/R006 from 3 to 4.

## 6. Findings for K-text
1. v2 gap to the ceiling (Google): about 0.9-1.3 on Nghia/Tu nhien (first pass), about 0.4-0.5 on Nghia in the second pass.
2. Weakest: Thuat ngu (about 3.0 vi, 2.8 en vs about 5.0) and Tu nhien en->vi (3.58).
3. NLLB is below v2 in every cell on both graders, although chrF++/COMET showed them close; human grading is the decision signal.
4. Absolute scores move up to 0.5 between two passes of one grader.

## 7. Decisions and rules
- Gate score for the dev set = owner first pass. Second pass and orchestrator are reported as sensitivity.
- **For Khoa A:** state thresholds relative to v2 on the same sheet (paired difference) rather than absolute scores. Proposal only; to be written in `thresholds.md` after owner approval.
- Rules for the final test sheet (S5): grade Tu nhien first with the source column hidden, then Nghia; restrict `thuat_ngu` to rows flagged with terms; grade in blocks of 50-60 rows with breaks; keep hidden repeats.
- Not re-run by the Orchestrator: M1-text machine numbers (still operator testimony; re-run on a quiet machine before they count as the official baseline).
