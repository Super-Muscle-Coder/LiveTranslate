# v3 reinforcement plan (core kept: envit5)

> **Trạng thái 13/11/2026: đã xong.** R1 = E-020 (giữ) ∥ S-014 (ngữ cảnh bỏ); E-021 không mở. Kết quả: `.reviews/audits/engine/audit_wave41_e020_s014.md`.

11/11/2026, Orchestrator v3, agreed with the owner. Supersedes waves 40-42 of `implementation_plan.md` section 1 (H2 closed, H4 folded into E-020 retry). Thresholds: `thresholds.md` (Lock A, core selection rule).

## Decision so far
- S-013 screening (`results/survey/s013_report.md`): MADLAD-400-3B and NLLB-200-1.3B both fail rule S2 (COMET gain >= +0.010 in each direction); both are 5-10x slower (S1 likely fails). **Core stays envit5.** MADLAD vi->en (+0.013 COMET) is recorded as a v4 direction.
- The 11/11 blind sheet is a **grader calibration pass**, not the official baseline (`m1_text_grading_v2.md`).

## Work, in order
| Step | Who | What | Depends on |
|---|---|---|---|
| R1 | E-020 (engine, wave 41) | Post-processing in `translate_text`: English detokenisation rules (data in config), sentence-initial capital, one retry for untranslated output | — |
| R1 | S-014 (scripts, wave 41, parallel) | Context experiment on envit5: previous sentence(s) of the same speaker as decoder prefix; automatic metrics + latency | — |
| R2 | operator | Dev-set text-eval of "v3-candidate" = envit5 + E-020 (+ multiword glossary, see below); score | R1 E-020 |
| R3 | E-021 (engine) | Only if S-014 passes its screen: per-lane previous-sentence context inside `translate_text` (contract impact decided when writing the plan) | S-014 |
| R4 | owner + Orchestrator | **One combined blind sheet**: v2, NLLB-600M (b4), MADLAD-3B (b4, report-only), v3-candidate; 50 sentences per direction per system + ~10% hidden repeats. Official baseline for the report **and** the Lock A decision for v3 (v2 vs v3, same sheet) | R2 (+R3) |
| R5 | operator | M1-audio (`runbook_m1.md` B) whenever the machine is free; full-pipeline error split | — |
| R6 | owner | Test set written by 29/11, recorded 30/11-01/12 (`.plans/owner/v3_test/`) | — |
| R7 | S5 then P-005 | Final A/B on the test set; package 3.0.0 | R4, R6 |

## Glossary rule (fixed before re-measuring)
The 11/11 glossary run showed masking helps en->vi and hurts vi->en, mostly through generic single-word entries ("pin", "luu tru"). Rule written now, before any new number: the user glossary used for v3-candidate keeps **only term pairs whose English side has two or more words** (hyphen counts as a word break; same pair list in both directions), built mechanically from the four topic `terms:` lines (`E:\LiveTranslate_work\engine_data_v3\glossary.json`). Counting words on the Vietnamese side was rejected because ordinary Vietnamese words are multi-syllable. User guidance for the report: put multi-word domain terms in the glossary, not ordinary words. No entry is added or removed by looking at outputs.

## Context screen for S-014 (fixed before measuring)
A context variant goes forward to E-021 only if, against envit5 without context on the same dev set: COMET >= +0.005 in at least one direction and not lower than -0.002 in the other, and translate_ms p95 <= 1000 ms (A6). Otherwise context is reported (criterion C4: "use or drop, with numbers") and dropped.
