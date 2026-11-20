# C-005 report — cleanup of `scripts/` (wave 59, Phase 2)

20/11/2026, coding agent of lane C-005. Contract 2.3.0 untouched. Nothing was committed, added, stashed or reset. Only `scripts/` and `results/cleanup/c005_*` were written.

## Result in one line

All approved rows done; **230 passed, 0 failed** (baseline 230; no test was deleted, so the arithmetic is 230 − 0 = 230).

## What was done (exactly the approved rows)

| Row | Action | File |
|---|---|---|
| D1 | Renamed (not deleted) to `s001_unicode_path_probe.py`; first line is a comment saying why. `pytest scripts/survey --collect-only` now collects 36 tests and no longer imports the probe | `scripts/survey/test_unicode_path.py` → `scripts/survey/s001_unicode_path_probe.py` |
| D2 | Kept as history, untouched | `scripts/survey/smoke_asr.py` |
| D3 | Removed the unused `extra_sets()` (2 lines + spacing) | `scripts/survey/s001b_common.py` |
| B1 | TAB → `\t` in the test path (no TAB left in the file) | `scripts/log_tools/latency_from_log.py:33` |
| B2 | 18 → 20 tests. The old figures are kept with their dates (31/10: 18 tests ×3, four bite tests); today's rerun (20 passed, one run) is added; `recorded_at` set to 20/11/2026 | same block |
| B4 | The two "tests pass" evidence entries merged into one (43 passed; both the 23/10 Linux/3.13 and the 20/11 Windows/3.11.9 runs are in `result`); the old 27-test entry removed | `scripts/dataset_tools/dt.py` |
| B5 | The Linux/3.13 note stays, now prefixed "[Lịch sử, 22/10]" with "rerun done 20/11: 43 passed" | `dt.py` NOTES |
| B7 | Stray non-note line removed from NOTES | `scripts/survey/s001b_main.py` |
| B8 | The two "EVIDENCE phiên 003/004" notes moved into EVIDENCE as proper `claim/how/result/recorded_at` entries (same commands and numbers) | `s001b_main.py` |
| B9 | PROB-001 got attempt 2 (phase 003: `best_variant = default` at P2HT, P4, E4) and a rewritten `next_suggested`; attempt 1 untouched; the problem stays open | `s001b_main.py` |
| B11 | `# NOTES: []` added | `scripts/survey/s006_{common,contractions,fetch,librispeech,report}.py` |
| B12 | One new block at the top of each of `asr_survey/asr_runner.py`, `ru_survey/ru_runner.py`, `l2arctic_t7/build_t7.py`, summarising the S-017/S-018/S-019 blocks. The originals in `results/survey/*_report.md` are untouched | three files |

Headers (`last_updated_by/at`) were updated to `coding-agent@2026-11-20#C-005` in the blocks I edited (`dt.py`, `s001b_main.py`, the three new blocks). The `log_tools` block header was not changed.

Not done on purpose, as instructed: no blocks for `baseline`, `core_survey`, `context_survey`, `survey_review`; `clause: none` and the free workflow names left as accepted in S-001 (B0, B3, B10, B13); B6 (`dt.py` PROB-001) untouched.

## Points you should look at

1. **B9 wording.** Attempt 2 says the phase-003 run "gồm biến thể OMP_WAIT_POLICY / KMP_BLOCKTIME theo kế hoạch". The block's own NOTES say 18 variant configs were planned and `best_variant = default`; they do not name the variants measured. If the wording is wrong, only that attempt line needs a change.
2. **New blocks use my wording for the structure, the sources' words for the facts.** The S-017/S-018 originals were flow-style lists with no attempts. The protocol requires `attempts` for each open problem, so each problem has one attempt ("ghi nhận trong phiên khảo sát; chưa thử cách khác") with the original session as `agent`, and `next_suggested` says the source block gave none. Nothing was invented about results. The S-019 block has `UNSOLVED_PROBLEMS: []`, EXP built from the report (no reference text printed), and a NOTES line saying it was built at C-005 because S-019 left only a bullet list.
3. **Evidence I re-ran today:** pytest only (25 / 6 / 5 / 20 / 43). Numbers inside `results/` files were not re-checked; the new blocks say so.
4. **Slip caught by the tests.** My first edits put `: ` inside two plain YAML scalars, so the blocks in `dt.py` and `s001b_main.py` stopped parsing (`test_checkpoint_block_is_valid_yaml` failed, 1 failed + 42 passed). Fixed by rewording; no test or threshold was changed. Final run is clean.
5. **Git shows a rename as `D` + `??`** (`test_unicode_path.py` deleted, `s001_unicode_path_probe.py` untracked). I did not `git add`; the owner's `CAC:` commit will pick up both.
6. Git warns that LF will become CRLF in 8 files I touched; that is the repo's existing line-ending setting, not something I changed. Files that already used CRLF (`s006_common.py`, `s006_contractions.py`) kept CRLF.
7. The other lanes' changes in `engine/`, `bench/` and others show up in `git status`; I did not touch them.

## Tests (after all edits)

| Suite | Passed |
|---|---|
| survey | 36 |
| asr_survey | 25 |
| baseline | 16 |
| context_survey | 18 |
| core_survey | 21 |
| l2arctic_t7 | 5 |
| log_tools | 20 |
| ru_survey | 6 |
| soak | 40 |
| dataset_tools | 43 |
| **Total** | **230 passed, 0 failed** |

All 12+3 checkpoint blocks in tracked `scripts/` files parse as YAML with the five header fields and four sections (checked with the same parser as in Phase 1; remaining findings are the accepted deviations B0/B3/B10).

## Checkpoint of this session (C-005)

```
workflow: scripts (cleanup wave 59, lane C-005)
done: D1 rename, D3 removal, level-2 text fixes B1 B2 B4 B5 B7 B8 B9 B11 B12; tests 230 = baseline
open, for the Orchestrator:
  - CLAUDE.md §4 `scripts/` row lists 9 folders; there are 11 (ru_survey, l2arctic_t7 missing) [A1]
  - constants copied from bench into log_tools/soak/dt have no machine check [A6]
  - frame deviations B0/B3/B10/B13 and dt.py PROB-001 (B6) await a decision
  - folders without a block by decision: baseline, core_survey, context_survey, survey_review
  - level-1 items A2-A5, A8 are future sessions (hard-coded E:\ paths, survey_review reads outside the repo)
files not committed; owner commits as CAC:
```
