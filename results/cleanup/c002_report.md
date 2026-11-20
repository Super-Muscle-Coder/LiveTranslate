# C-002 — report, phase 2 (ui/, wave 59), 20/11/2026

Phase 2 done as approved. Only `ui/` and `results/cleanup/c002_*` were written. No git add/commit/push/rm/stash/checkout/reset/clean, no worktree, no `npm install`.

## 1. Deleted (approved D-1, D-2)

| File | How |
|---|---|
| `ui/src/kit/components/EditableTable/EditableTable.tsx` | tracked file, ordinary deletion |
| `ui/src/kit/components/EditableTable/EditableTable.module.css` | same; the now-empty folder was removed |

Paired edits: `kit/index.ts` lost the two export lines (`EditableTable`, `EditableRow`/`EditableTableProps`); `src/tests/kit_components_u003.test.tsx` lost the `describe('EditableTable')` block (7 tests) and its two imports. The file stays.

## 2. Test arithmetic

| | Files | Tests |
|---|---|---|
| Baseline (before) | 98 | 1628 |
| Removed with the `EditableTable` `describe` | 0 | −7 |
| Removed by itself: `u017_no_raw_colors.test.ts` makes one `it.each` test per CSS file; the deleted `EditableTable.module.css` took its test with it | 0 | −1 |
| Expected | 98 | **1620** |
| Measured after | 98 | **1620 passed, 0 failed** |

The plan expected 1621 (1628 − 7). The one extra test is the per-file colour check of the deleted CSS file (`u017_no_raw_colors.test.ts` now reports 54 tests). No test was edited to make it pass and no threshold changed.

## 3. After-run (raw: `results/cleanup/c002_after.txt`)

`typecheck` rc 0 · `lint` rc 0 · `lint:style` rc 0 · `lint:deps` rc 0 (`check_deps: ok`) · `test` 98 files, 1620 passed · `build` built in 1.70 s.

## 4. Level-2 fixes (checkpoint blocks, text only)

Scan of all blocks after the change: `results/cleanup/c002_checkpoint_scan_after.txt` (16 blocks, 16 files). Every block now parses as YAML, has all five header fields and four sections; no block has an EVIDENCE entry without `claim`/`how`/`result`/`recorded_at`; no duplicate frames.

| Item | What was done |
|---|---|
| B-1..B-3 invalid YAML (`main.tsx`, `connect_engine`, `export_diagnostics_ui`) | NOTES items were plain scalars with `: ` inside; every NOTES item is now `content: >` (a block scalar), which parses. Text unchanged. |
| EVIDENCE reshape (kit 4, check_machine 2, choose_session 3, connect_engine 2, export 2, packs 4, settings 5, native 3, scaffold 2, show_subtitles 2, main 11, screens 5 = 45 entries) | Each entry: `claim` = the original text unchanged, prefixed with its old id in brackets (e.g. `[kit-EV-003]`, so cross references still resolve); `how` = "written before the four-field form, the command, data and setup are in the claim text, not re-derived"; `result` = "as stated in the claim"; `recorded_at` = the date written in the text (ISO), else `unknown`. I did not invent dates or split prose into steps. Entries with no date in their text got `unknown` (17 of the 45; `grep -rn "recorded_at: unknown" ui/src`). |
| Misplaced entries | Four EXPERIENCES that sat under EVIDENCE (`kit-index-EXP-U017`, `choose_session-EXP-007`, `-EXP-U007a`, `-EXP-U007b`) were put back, unchanged, under EXPERIENCES; `kit-EV-004`, an evidence entry sitting in EXPERIENCES, was moved to EVIDENCE (reshaped, `recorded_at: 2026-11-01`). |
| NOTES `written_at` | Added only where the text carries a date (main 7 of 11, connect_engine 1, export_diagnostics_ui 1); all other notes have no date in them, so none was invented. New notes written today carry `2026-11-20`. |
| Ids | Existing ids not renamed, with one forced exception: merging the two `scaffold_ui` blocks produced two entries called `scaffold_ui-EXP-002`; the former Services one is now `scaffold_ui-EXP-004` with `derived_from: scaffold_ui-EXP-002`. |
| B-7 merge | `scaffold_ui/adapters.ts` block removed; its three experiences and two evidence entries live in the block of `scaffold_ui/services.ts` with the launch-values experience; a note records the merge. Nothing dropped. The sentence "This file is the only place…" now names `scaffold_ui/adapters.ts`. |
| B-9/B-10 stale blocks | `last_updated_by` / `last_updated_at` set to `coding-agent@2026-11-20#C002` / `2026-11-20T12:00:00+07:00` in the 13 blocks I edited. New content: `choose_session-EXP-008` (U-013, maxLanes 3), `-EXP-009` (U-015, `sessionId`), `connect_engine-EXP-008` (U-013), `screens-EXP-009` (what changed in screens in U-013..U-017). Sources: `git show bd56f48 513cb9d be5fcf7`, `results/ui/u013..u017_report.md`. |
| Kit | A note records the `EditableTable` removal; the older entries that mention it are kept as history. |
| Contract version tags (C-2) | Every `api_contract.yaml vX.Y.Z` / `data_schema.yaml vX.Y.Z` in non-test comments under `ui/src` now says `v2.3.0` (32 + 29 occurrences, 19 files: configs, entities, `frames.ts`, `results.ts`). Comments only; the conformance tests still compare the shapes with the 2.3.0 YAML and pass. Test files were not touched. |

Not fixed, by decision (left as found): extra blocks in `mic_access.ts`, `language_summary.ts`, `use_board_mode.ts`, `translator.ts` (B-8), non-formula ids such as `kit-index-EXP-U007a` (ids not renamed), block size (B-11), and the `main` block contradiction (B-12, lines about `check_machine_ui`). `last_updated_*` of those four blocks were not touched.

## 5. Reported only (no change) — for a v5 session

A-1 to A-4: decision logic inside the screens zone (`mic_access.ts`, `session_clock.ts`, `record_state.ts`, `language_summary.ts`, `listen_keys.ts`, `use_board_mode.ts`). Recorded in the `screens` block as a NOTES entry dated 2026-11-20. Also unchanged: A-5..A-8, C-1 (contract text says the copies live in `ui/src/configs`; they live in the workflow Configs), the stale `glossary` comment in `layer_configs.ts`, and `docs/i1_decomposition.md` (still lists `subtitles_only`).

## 6. Left alone

`ui/docs/evidence/*.jpg`, the hidden pages (`packs`, `diagnostics`, `connection_status`), every file outside `ui/` and `results/cleanup/c002_*`.

## 7. Git state

`git status --short ui`: 2 deleted files, modified files (36 entries in total with the deletions, all under `ui/`); `results/cleanup/c002_*` untracked. Nothing staged or committed.
