# B-020 report: A2 test sets, one run each (wave 80, local)

Date 24/11/2026. Plan: `.plans/bench/session022_plan.md` (updated to 6 orders). Contract 2.7.0. **No scoring was done (by design, see below). No test-set text was printed or quoted.**

## Orders and diff
- 6 orders in `results/bench/b020_orders/` (`order_{vi,en,ru}_{off,on}.json`), built by `b020_make_orders.py` from `b015_orders/v3_order_*` (flag off) and `b019b_orders/order_*_on` (flag on).
- Changed fields only: `dataset_dir`, `clip_ids` (`*-dev-NNN` -> `*-test-NNN`, taken from the 40 `.wav` file names; 40 ids = 40 files per set, ids checked equal to 001..040), `engine_data_root`, `out_dir`, `label` (prefix `b020`). All other parameters, packs and tuning identical to dev orders. Flag-off: `packs_release_v4`, no punct pack; flag-on: + punct pack, `LT_SENTENCE_ASSEMBLY=1`.
- Diff: `results/bench/b020_order_diff.txt`. `manifest` and `answer_key` exist for all 3 sets; never opened.

## Runs (one each, no re-run)
| Run | Start | End | Exit | BG CPU before (5 x 1 s, %) | RAM WS peak MB | Commit peak MB | Priority |
|---|---|---|---|---|---|---|---|
| vi_off | 10:36:58 | 11:23:28 | 0 | 25.7 24.3 13 5.3 25.1 (avg 18.7 > 15) -> waited 5 min -> 5 11.3 7.6 5.9 15 | 711.7 | 2570.8 | Normal |
| vi_on | 11:23:28 | 12:04:53 | 0 | avg 1.8 | 1042.3 | 2895.4 | Normal |
| en_off | 12:04:53 | 12:52:14 | 0 | avg 5.0 | 1668.6 | 3492.5 | Normal |
| en_on | 12:52:14 | 13:39:37 | 0 | 2.5 17.9 1.1 3.3 0.8 (avg 5.1) | 1668.3 | 3492.3 | Normal |
| ru_off | 13:39:37 | 14:24:22 | 0 | avg 4.8 | 690.8 | 1533.1 | Normal |
| ru_on | 14:24:22 | 15:09:09 | 0 | 20.2 3.8 4.8 3.9 3.6 (avg 7.3) | 1029.0 | 1864.7 | Normal |

- Peaks are the max over all sampled `engine replay` processes (1 s sampler `b019b_sampler.ps1`). For ru runs the sampler also saw an empty priority value (process exited between reads); all valid readings are Normal.
- No run failed or crashed; stderr files are empty (0 bytes). Nothing re-run.
- Background load: only `vi_off` was above 15 % (avg 18.7); it waited 5 min, the re-measure was 5-15 % (avg 9.0), then it ran. Single samples above 15 % in `en_on` and `ru_on` (avg below 15) were not treated as high.

## Scoring: intentionally skipped
`bench longform-score` was run once per run and refused all 6 with `ERR_VALIDATION: dataset is a one-time test set` (guard `forbidden_dataset_id_prefixes`). Per Orchestrator: do not score here and do not touch the guard; all test-set gate metrics are computed by S-027 from the logs behind its own opt-in. The time-level score is reference-only.
The 6 files below are kept as they are (error message only, 93 bytes each): **blocked by the test-set guard, by design**:
`b020_scores_vi_off.json`, `b020_scores_vi_on.json`, `b020_scores_en_off.json`, `b020_scores_en_on.json`, `b020_scores_ru_off.json`, `b020_scores_ru_on.json`.
No F1, latency or rate numbers are reported. No pass/fail on any gate.

## Log index
`results/bench/b020_log_index.json`: for each run, real paths of run dir, `log_events.jsonl`, `resource_samples.jsonl`, `run_manifest.json`, runs json, stderr, memory CSV, order, blocked score file (all existence-checked), plus RAM peaks and priority.

## Bench tests (no `LT_PACKS_DIR`)
- contract + build_pack x3: 247 passed each (`b020_tests_prefix_{1,2,3}.txt`); target 247.
- full bench x3: 906 passed, 11 skipped each (`b020_tests_{1,2,3}.txt`); target 906 + 11.

## Not checked (chua kiem)
- **en-l2vi:** no `v5test-en-l2vi-longform-v3` set exists; not run (Orchestrator approved; no test-set gate needs it).
- All quality and latency metrics, V2 commit checks, and the "en flag-on has a commit by V2" stop condition: not evaluated (needs log analysis in S-027); not checked.
- Whether the 6 runs covered all 40 clips with no dropped audio block: not checked here beyond exit code 0 and empty stderr.
- RAM is the sampler's reading, not the engine's own.

## Created files (all `results/bench/b020_*`)
`b020_make_orders.py`, `b020_orders/`, `b020_order_diff.txt`, `b020_run_one.sh`, `b020_run_all.sh`, `b020_run_all.log`, `b020_runs_*.json`, `b020_stderr_*.txt`, `b020_mem_*.csv`, `b020_score_all.py`, `b020_scores_*.json`, `b020_log_index.py/.json`, `b020_tests_*.txt`, `b020_tests_prefix_*.txt`, this report. Nothing outside `results/bench/b020_*` was written; no git add/commit.

## Checkpoint
- Done: 6 orders + diff, 6 runs once each (exit 0), log index, RAM/priority, tests 247 / 906+11 x3, report.
- Not done by design: scoring.
- Next: S-027 computes test-set gate metrics from the logs listed in `b020_log_index.json`.
