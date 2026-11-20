# C-005 findings — cleanup review of `scripts/` (wave 59, Phase 1, read-only)

Written 20/11/2026 by the coding agent of lane C-005. Contract 2.3.0 (not touched). Nothing was deleted or edited in Phase 1; the only write is this file.

## 0. Baseline and method

Tests run once before any change (`-p no:cacheprovider`, `PYTHONDONTWRITEBYTECODE=1`; suites that have no own venv use `scripts\survey\.venv`, Python 3.11.9, pytest 9.2.0; `dataset_tools` uses its own venv, pytest 9.1.1):

| Subfolder | Venv | Passed |
|---|---|---|
| survey | survey | 36 |
| asr_survey | survey | 25 |
| baseline | survey | 16 |
| context_survey | survey | 18 |
| core_survey | survey | 21 |
| l2arctic_t7 | survey | 5 |
| log_tools | survey (stdlib-only code) | 20 |
| ru_survey | survey | 6 |
| soak | survey (stdlib-only code) | 40 |
| dataset_tools | dataset_tools | 43 |
| **Total** | | **230 passed, 0 failed, 0 skipped** |

`survey_review/` has no tests. Tracked files under `scripts/`: 104 (`git ls-files scripts`), of which 83 are `.py` (15 under `tests/`, 68 others).

Tools I used (kept in the session scratchpad, not in the repo): an `ast` import graph of every tracked `.py` file; a whole-repo text search for each module name (all tracked `.py/.md/.toml/.yaml/.json/.txt/.spec/.ts` files, plus `results/*.md` for provenance); a YAML parser run over every checkpoint block; an `ast` scan for top-level definitions that are referenced nowhere.

Scope note on the layer: `scripts/` is "ngoài layer" (CLAUDE.md §2). It has no Main, no workflows, no contract Clause. Levels 1-3 are therefore applied by analogy (what the skills' intent would require of a tool folder), and every place where the skill's rule cannot apply literally is called out as such.

## 1. Architecture (level 1)

No finding below is fixed in this wave (plan: level-1 items become later sessions unless approved).

| # | File / place | What | Evidence | Sev. |
|---|---|---|---|---|
| A1 | `CLAUDE.md` §4 (row `scripts/`) | The inventory is stale (Orchestrator file, not mine to edit). It says "Chín thư mục con" and "S-001..S-011". Disk has **11** subfolders: `survey`, `baseline`, `core_survey`, `context_survey`, `survey_review`, `asr_survey`, `dataset_tools`, `log_tools`, `soak`, **`ru_survey`** (S-018), **`l2arctic_t7`** (S-019). The last two are missing from the list and from the shared-venv sentence. Sessions run up to S-019 | `ls scripts`; `.plans/scripts/session018_plan.md`, `session019_plan.md`; `git ls-files` | low |
| A2 | `scripts/asr_survey/asr_core.py:18`, `scripts/ru_survey/ru_core.py:12` | Reach into another folder with `sys.path.insert(... "scripts" / "survey")` to import `s002_common`. `scripts/context_survey/context_runner.py:29` does the same into `core_survey`; `survey_review/retime.py` and `run_envit5.py` import `core_baseline`. Direction is acyclic (later session -> earlier session) and documented in each docstring as "read-only, not copied". It is a coupling a rename of `s002_common.py` or `core_baseline.py` would break silently. Importers of `s002_common`: 15 files; of `core_baseline`: 4 | import graph (section 0) | info |
| A3 | `scripts/survey/` | 40 `.py` files in one flat folder mixing four sessions (S-001, S-001b, S-002, S-006) and shared libs (`survey_common`, `s001b_common`, `s002_common`, `s006_common`), by file-name prefix only. No sub-structure, one README per session | `ls scripts/survey` | info |
| A4 | 16 files, ~35 lines (e.g. `survey_common.py`, `s002_common.py`, `ru_fetch.py`, `survey_review/check_runs.py`, `compare_envit5.py`) | Absolute paths hard-coded in code (`E:\LiveTranslate_models`, `E:\LiveTranslate_work\...`, `E:\LiveTranslateData\...`). Newer folders (S-012+: `baseline`, `core_survey`, `context_survey`, `asr_survey`, `ru_survey`, `l2arctic_t7`) put values in a `*.toml` as the WCA "Configs" rule would want; the S-001..S-006 folders and `survey_review/` do not. `survey_review/*` points at `E:\LiveTranslate_work\out` and `...\script\eval_sentences.jsonl`, which are outside the repo, so the S-015 checks cannot be re-run from a clean clone | `git grep -n -E "E:\\\\"` over `scripts/**/*.py` | low |
| A5 | `scripts/dataset_tools/dt.py` (1315 lines), `scripts/log_tools/latency_from_log.py` (578), `scripts/soak/analyze_soak.py` (529) | Single-module tools that hold CLI, IO and logic together; no Entities/Adapters/Services split. Acceptable for a tool outside the layers (the plans say so), but `dt.py` is the one with real growth risk (S-004, S-005, S-006 each added commands) | `wc -l` | info |
| A6 | `log_tools/configs.toml`, `soak/configs.toml`, `dataset_tools/dt.py:131-137` | Constants are **copied by hand** from bench or engine (`score_run/configs.toml`, `run_replay/configs.toml`, `dataset_clip` keys), each with a "nguồn:" comment. I re-checked every copied value today and **all match** (see section 3), but nothing in the test suites compares them: the only comparison lives in `results/log_tools/s005_crosscheck.md` (a one-off). Drift is possible after any change in bench | section 3 | low |
| A7 | `scripts/survey/test_unicode_path.py` | **Pytest collection hazard.** The name matches `test_*.py`; the file has no test function and runs all its work at import: `shutil.copytree` of the Zipformer-vi model into `E:\LiveTranslate_models\_test_Nghĩa_đường_dẫn`, then **overwrites `results/survey/s001_unicode_path.json`**. `pytest scripts/survey` (without `/tests`) or `pytest scripts` would import it. I did not run a collection to avoid exactly that. It is also a deletion candidate (section 4, row D1) | file read, lines 1-35 | medium |
| A8 | `scripts/survey/convert_ct2.py` vs `bench/workflows/build_pack/convert_ct2.py` | Two different tools with the same file name; the survey copy already carries a header "one-off, kept as history, do NOT use to build packs". Not a defect; recorded because the v3 hand-over lists it as an open item | `sed -n 1,5p`; `.reviews/prompts/orchestrator/v3_handover_prompt.md:57` | info |

## 2. Protocols 07 / 08 — checkpoint blocks (level 2)

How the rule applies here: protocol 07 requires one block per workflow, cross-cutting component and Main, and lists `clause` / `component` values (`none` and the `survey`/tool names are not in the table; "a value not in the table is a block off-frame", `07` line 142). The S-001 plan (`.plans/scripts/session001_plan.md:221`) explicitly accepted `workflow: survey / clause: none / component: main` as a deliberate deviation for the survey sessions; `dataset_tools` follows it and its own test (`test_dt.py:747`) asserts those values. I therefore list the deviation once (B0) and judge the rest against the frame otherwise.

Parsed all 12 blocks found in tracked `scripts/` files with a YAML parser: **all 12 parse**, all have the five header fields.

| # | File:line | What | Evidence | Fix in Phase 2 (text only) |
|---|---|---|---|---|
| B0 | all blocks of `survey/`, `dataset_tools/dt.py` | `clause: none`, `component: main`/free-text names are outside the protocol-07 value table. Accepted by the Orchestrator for S-001 (plan line 221). `log_tools` and `soak` use another free form (`clause: không thuộc hợp đồng...`, `component: latency_from_log`) | `cp.py` parse; plan S-001 | Orchestrator decision: either add a one-line "scripts" row to the extension table (`07` is a skill file, not mine) or keep the deviation. No edit by me |
| B1 | `scripts/log_tools/latency_from_log.py:33` | The EVIDENCE `how` contains a literal **TAB** character: `scripts\log_tools<TAB>ests` (`\t` of `...\tests` was typed as an escape). The command cannot be re-run as written | Python scan: only line with `\t` in the file | Replace the TAB by `\t` text: `scripts\log_tools\tests` |
| B2 | `scripts/log_tools/latency_from_log.py:30-33` | EVIDENCE says "18 test xanh 3 lần"; the suite has **20** tests today (20 passed, section 0) | pytest today | Update the claim and result to 20 and today's run (I re-ran it: 20 passed) |
| B3 | `scripts/log_tools/latency_from_log.py:2`, `scripts/soak/analyze_soak.py:2` | `workflow:` is `log_tools (ngoài layer, scripts/)` / `soak (ngoài layer, scripts/)`. Protocol ids are `<workflow>-EXP-n`; the ids use `log_tools-EXP-001` / `soak-EXP-001`, so id prefix and `workflow` value do not match literally | parsed block | Set `workflow: log_tools` / `soak` and move the "(ngoài layer)" remark into NOTES, or leave per B0 (Orchestrator) |
| B4 | `scripts/dataset_tools/dt.py:61-81` | EVIDENCE keeps two entries for the same claim "Bộ test qua hết": 27 passed (22/10) and 43 passed (23/10). Protocol: keep only the newest per claim (`07` line 106). Today's run: 43 passed | parsed block | Drop the 27-test entry; refresh the 43 entry with today's run |
| B5 | `scripts/dataset_tools/dt.py:84-88` (NOTES) | Says session 006 ran on Linux / Python 3.13 and that the Windows 3.11 run is still needed. Stale: 43 passed today on Windows, Python 3.11.9 (dataset_tools venv) | pytest today | Replace the sentence by today's fact (keep `written_at`, add the new date) |
| B6 | `scripts/dataset_tools/dt.py:49-55` PROB-001 | Open problem "every test recording is near-zero level (-90 dBFS)". Cannot tell if it was solved after the owner's D-001 recordings. Only the solver may delete it (`07` line 78) | text | **Orchestrator to say**; I will not touch |
| B7 | `scripts/survey/s001b_main.py:84-86` | Last item of NOTES is `- last_updated_by cập nhật: ...` with no `content` and no `written_at`: not a note | parser: "NOTE no written_at" | Delete the stray line (the header already carries the values); text only |
| B8 | `scripts/survey/s001b_main.py:63-86` | Three NOTES items are really EVIDENCE for sessions 003/004 ("EVIDENCE phiên 004 ... Lệnh ... Kết quả"): they carry `how`/`result` text but sit in NOTES | text | Move them into EVIDENCE with `claim/how/result/recorded_at` (content unchanged) |
| B9 | `scripts/survey/s001b_main.py:26-33` PROB-001 | `next_suggested` says "Phiên 003 đo dịch với OMP_WAIT_POLICY=PASSIVE...". NOTES in the same block say phase 003 is done (`best_variant = default`). Stale pointer, but the problem itself is not solved (rule: attempts only added) | text | Add an attempt 2 with the phase-003 outcome and rewrite `next_suggested` (allowed by `07`); need the Orchestrator to confirm the outcome wording |
| B10 | `scripts/survey/survey_main.py:2-99` + `s001b_main.py` + `s002_main.py` + 5 `s006_*.py` | Eight blocks all declare `workflow: survey`. Protocol: one block per workflow. Ids repeat across blocks (`survey-EXP-001` exists in `survey_main.py` **and** `s001b_main.py`, with different content). Ids in `s002_main.py` (`survey-S002-EXP-001`) and `s006_*.py` (`survey-EXP-S006-00n`) do not follow `<workflow>-EXP-<number>` | parser output | Needs a decision: either rename `workflow` per session (`survey_s001b`, `survey_s002`, `survey_s006`) and renumber ids, or keep as is (B0). Not done without approval |
| B11 | `scripts/survey/s006_common.py`, `s006_contractions.py`, `s006_fetch.py`, `s006_librispeech.py`, `s006_report.py` (lines 1-17) | Five blocks, each with a single EXP and **no `NOTES:` section** (protocol: all four sections always present, even `[]`). Also `EVIDENCE: []` for all five, though S-006 results exist (`results/survey/`) | parser: "missing section NOTES" ×5 | Add `# NOTES: []` to the five (text only) |
| B12 | `scripts/asr_survey/`, `baseline/`, `core_survey/`, `context_survey/`, `survey_review/`, `ru_survey/`, `l2arctic_t7/` | **No checkpoint block in any file.** The plans for S-017/S-018 and S-019 ask for one ("Khối checkpoint theo giao thức 07"); plans S-012..S-016 do not ask. S-017 and S-018: the block sits in `results/survey/s017_report.md:90-104` and `s018_report.md:93-107` (a place the protocol does not allow; results are read-only for me). S-019: `results/survey/s019_report.md:42` has a heading "Checkpoint (giao thức 07)" with two bullet lines and **no block** (no tags, not YAML) | `git grep WCA-CHECKPOINT`; the three plans | Proposal: add a real block at the top of `asr_survey/asr_runner.py`, `ru_survey/ru_runner.py`, `l2arctic_t7/build_t7.py`, copying the content of the S-017/S-018 report blocks (text moved, not invented) and, for S-019, built only from what the report and tests prove (EVIDENCE = today's 5 passed). The S-012..S-016 folders: **no block added** unless the Orchestrator asks (plans did not require one) |
| B13 | `scripts/dataset_tools/tests/test_dt.py:747` | The test `test_checkpoint_block_is_valid_yaml` pins `clause: none`, `component: main`. If B0 is changed the test must change too (a test edit: prohibition 11 says never to loosen a test to pass; this would be a contract-of-block change, so needs explicit approval) | file read | None now |

Protocol 08: I did not find any `contract_state`/`status` content in scripts. 08 applies to the Orchestrator side; nothing to check in `scripts/`.

## 3. Contract match (level 3)

Result: **no mismatch found.** `scripts/` declares no endpoint, no workflow status and no `shared_values` of its own; the contract has no Clause for it (`grep -n -i "scripts\|survey"` over both contract files: no hit). What `scripts/` does is mirror a few contract types and bench constants. I compared each mirror with contract 2.3.0 today:

| Mirror in scripts | Contract / source | Result |
|---|---|---|
| `dt.py:133-136` `CLIP_KEYS`, `MANIFEST_KEYS` | `data_schema.yaml:433,435` `dataset_clip`, `dataset_manifest` | Same keys, same order (12 clip keys, 4 manifest keys) |
| `dt.py:139` `SUPPORTED_KINDS`, `soak/configs.toml` `kind = "long_session"`, `l2arctic_t7/config.toml` `natural_speech`, `scripted_speech` | `data_schema.yaml:425` `dataset_kind` | All values are members of the contract enum (dt supports 4 of the 7 by design) |
| `baseline_config.toml [keys]`, `core_config.toml [keys]` (`sentence`, `manifest`) | `text_eval_sentence` (l.399), `text_eval_manifest` (l.406) | Same keys, same order (5 and 10 keys) |
| `log_tools/configs.toml [events]` (7 names) | `shared_values.log_event_names` (l.565-577) | All 7 names exist (`partial_emitted`, `final_emitted`, `translate_done`, `message_sent`, `clock_offset_estimated`, `ui_rendered`, `session_start`) |
| `log_tools/configs.toml [session_detail].keys` (9 keys) | `data_schema.yaml:553` `session_start.detail` | Same 9 keys, same order |
| `log_tools/configs.toml` `p95_percent`, `first_partial_update_index`, `clock_tolerance_ms`, `max_unacked_ratio`, `decode_ms_pattern`, message kinds | `bench/workflows/score_run/configs.toml` lines 14, 29-44, 48-49 | Identical values and regex |
| `soak/configs.toml [timing]` `lead_silence_ms = 1000`, `gap_ms = 2000` | `bench/workflows/run_replay/configs.toml:17-18` | Identical |
| `soak/configs.toml [order].assess_machine_configs` | `engine/workflows/assess_machine/configs.toml` | File exists |

Not an issue but worth knowing: `dt.py` `SPLIT_VALUES = ("selection","test")` is narrower than the contract `split` enum, which also has `'none'` (used for silence/noise through `NO_SPEAKER`); this is by design.
`max_lanes` 3 (contract 2.3.0): `scripts/` has no code reading it. Status `đã_hoàn_thiện` of the 20 workflows: nothing in `scripts/` depends on it.

No product bug was found, so nothing to stop-and-report under that rule.

## 4. Dead code and stale tests (level 4)

### 4.1 Result of the scan

* `ast` + text scan for top-level functions, classes and constants with **no use anywhere** (own file included): the only non-test hit is `scripts/survey/s001b_common.py:53 extra_sets()`. (Test classes/functions appear in the raw output only because pytest/unittest discover them by name; not dead.)
* Tests: all 230 pass. I found **no test for removed behaviour** and no orphan fixture: `dataset_tools/examples/*.jsonl` are used by `conftest.py`/`test_dt.py`/README; every `*.toml` config is read by its script (checked by name); `requirements*.txt` are named in READMEs.
* Files that no other file imports: about half of the 68 non-test `.py` files. All but D1 and D2 are **command-line entry points** that the READMEs, plans, audits or `results/survey/sNNN_report.md` name as the way a recorded result was produced. Deleting them would remove the "how it was made" for numbers that stay in `results/`. They go in the keep table (4.3).
* Untracked leftovers (**not eligible**, only reported): `scripts/.pytest_cache/` (ignored); `scripts/__pycache__/cuda_dlls.cpython-311.pyc` (ignored; no `cuda_dlls.py` exists in the repo, an orphan bytecode file from an old session). Neither is tracked, so neither can be deleted under this plan.
* Cross-layer: `git grep` over `engine/ bench/ packaging/ ui/` finds only prose mentions of `scripts/survey` and `scripts/dataset_tools/dt.py` (comments/README). **No code, spec, config or test outside `scripts/` imports or runs anything in `scripts/`**, and `packaging/` does not list `scripts/`.

### 4.2 Deletion candidate table

Both checks per row: (a) reference search by module name, file name and symbol over every tracked text file of the repo (also configs, `engine.spec`/`packaging`, Vite/ESLint config, test discovery, string and `importlib`/`subprocess` loads inside `scripts/`); (b) the 10 suites were run with the file temporarily renamed (`*.py.cleanup_tmp`) and the file restored; `git status --short scripts` was empty afterwards.

| Row | File | Why believed unused | Check (a): references | Check (b): rename run | Risk |
|---|---|---|---|---|---|
| D1 | `scripts/survey/test_unicode_path.py` | One-off S-001 "plan trap" check (sherpa-onnx loads a model from a path with Vietnamese characters). Its result is already kept in `results/survey/s001_unicode_path.json` (untouched). Also the pytest hazard A7 | 0 importers (AST graph); 0 hits for the name in code, config, README, spec; prose only in `.reviews/prompts/orchestrator/v3_handover_prompt.md:57` ("unused ... kept as history"). No `importlib`/`subprocess` string load of it in `scripts/` | Renamed: survey 36, asr 25, baseline 16, context 18, core 21, l2arctic 5, log_tools 20, ru 6, soak 40, dataset_tools 43 = **230 passed**, same as baseline. No importer of the module remains broken (scan: none). Restored | low |
| D2 | `scripts/survey/smoke_asr.py` | One-off smoke harness for `bench_asr.child` with 2 runs; "does NOT write results"; replaced by the real `bench_asr` runs | 0 importers; prose only in the same v3 hand-over line | Same run as D1: **230 passed**. Restored | low |
| D3 (symbol, not a file) | `scripts/survey/s001b_common.py:53-54` `def extra_sets(): return SETS` | Never called. `SETS` is used directly (`apply_affinity`, line 58). The only mention is plan prose `.plans/scripts/session002_plan.md:98` describing the data, not the function | `git grep -n extra_sets` -> only `derive_extra_sets` (different name) and the definition | Not run with removal (it is a code edit, not a rename): shown unreachable by the whole-repo symbol scan above: 1 occurrence in all tracked `.py` | low |

Both D1 and D2 are inside the layer, tracked (`git ls-files --error-unmatch` ok for each: they appear in `git ls-files scripts`), and the Orchestrator's own v3 hand-over says they were "kept as history". Your call on whether "history" is worth keeping now; the evidence says they are unreachable. If you prefer to keep D1 for history, the alternative that removes hazard A7 without deletion is renaming it to something that does not start with `test_` (a rename inside `scripts/survey`, needs approval too).

### 4.3 Keep — unsure (not proposed for deletion)

| File(s) | Why kept |
|---|---|
| `scripts/survey/hash_converted.py` | Wrote three of the 20 lines of `results/survey/s001_models.jsonl` (audit_scripts_session001 line 51). Only trace of how those records came to be |
| `scripts/survey/fetch_github.py`, `fetch_hf.py`, `fetch_licenses.py`, `make_ca_bundle.py`, `verify_models.py`, `verify_logmel.py`, `convert_envit5.py`, `env_report.py`, `make_report.py`, `survey_main.py` | Named in `README_survey.md` / `survey_main.py` as the S-001 pipeline |
| `scripts/survey/convert_ct2.py` | Header says "history, do not use"; same name as the bench tool. Keep (Orchestrator already listed the two copies as an open item) |
| `scripts/survey/s001b_*`, `s002_*`, `s006_*`, `sentences.py`, `bench_*.py`, `whisper_logmel.py`, `cpu_topology.py`, `survey_common.py` | Imported or run per `README_s001b/s002/s006`; `s002_common`, `s006_common` are imported by 15 / 5 files |
| `scripts/baseline/prepare_nllb.py`, `scripts/core_survey/prepare_core.py`, `core_survey/run_matrix.py`, `context_survey/run_s014.py` | Entry points of S-012/S-013/S-014; cited by `audit_wave39`, `s014_report.md`, `r004_findings.md` |
| `scripts/asr_survey/s017_fetch.py`, `s017_env.py`, `asr_runner.py`, `asr_summary.py` | S-017 pipeline (`session017_plan.md`, `s017_report.md`) |
| `scripts/ru_survey/ru_fetch.py`, `ru_fetch_ranges.py`, `ru_runner.py`, `ru_tables.py` | S-018 pipeline (`s018_report.md` names `ru_fetch_ranges`) |
| `scripts/survey_review/*.py` (6 files) | S-015 checks cited by `s015_report.md`; they read paths outside the repo (A4), so they cannot be re-run from a clean clone, but they are the record of the review |
| `scripts/l2arctic_t7/`, `log_tools/`, `soak/`, `dataset_tools/` | Live tools with tests, READMEs and callers (`bench`, owner recordings) |

## 5. What I need from the Orchestrator (answers, not actions)

1. Approve or reject rows **D1, D2, D3**. If D1 is rejected, say whether the rename-away-from-`test_*` fix for A7 is wanted.
2. Level 2 (text only, Phase 2): approve which of **B1, B2, B4, B5, B7, B8, B9, B11, B12** to apply. B0, B3, B10, B13 need your decision on the frame (extension table vs. keep); B6 and the wording of B9 need your answer.
3. Report-only items for your own documents: **A1** (CLAUDE.md §4 inventory, 11 not 9 subfolders), **A6** (copied constants without a machine check), **B12** (S-017/S-018 blocks live in `results/`).
4. Not decided by me: whether the S-012..S-016 folders should get checkpoint blocks (their plans did not require them).

After the deletions and text edits I will re-run all 10 suites; expected count: 230 (D1/D2 are not collected by any suite), 0 new failures.
