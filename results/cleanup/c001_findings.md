# C-001 — Engine cleanup review, Phase 1 (read-only findings)

Wave 59, lane C-001, layer `engine/`. Written 20/11/2026 by the coding agent. Contract 2.3.0. Phase 1 only: nothing in `engine/` was changed or deleted. Two checks needed a temporary change (9 files renamed; one property removed). Both were restored; `git status --short` afterwards shows only `?? results/cleanup/`.

## 0. Baseline

Command (run once, before any change, from `E:\LiveTranslate`, no `LT_MODELS_DIR` / `LT_PACKS_DIR`):

```
engine\.venv\Scripts\python -m pytest engine\tests -q --ignore=engine\tests\e2e -p no:cacheprovider
```

Result: **2556 passed, 16 skipped, 0 failed** in 214.82 s (exit 0). This is lower than the 2600 + 3 of 19/11 because e2e and the real-model tests are excluded in this wave. The 16 skips are all conditional (`LT_HARDWARE_TESTS`, `LT_MODELS_DIR`, packs zip, Windows-only API); there is no unconditional `skip` or `xfail` anywhere in `engine/tests`.

Method note: every number below comes from scripts I wrote and ran against the working tree (AST import graph, YAML parse of the checkpoint blocks, comparison of `api_contract.yaml` / `data_schema.yaml` with `routes.py`, the Router classes and `entities.py`). The scripts live in my scratchpad, not in the repo.

## 1. Architecture (WCA)

Overall: sound. No hard violation found. Evidence and observations:

| # | Result | Evidence |
|---|---|---|
| 1.1 | **No workflow imports another workflow's internals.** | AST over all 13 workflows + `cross_cutting` + `main.py`: 0 cross-workflow imports. Workflows talk only through Router methods that `main.py` hands them as callables (`build_pipeline_routers`, [main.py:477](engine/main.py:477)). |
| 1.2 | **No upward import inside a workflow** (configs → entities → adapters → services → routers). | AST: 0 hits. |
| 1.3 | **`cross_cutting` never imports `workflows`, and `workflows` never import `cross_cutting` or `main`.** | AST: 0 hits both ways. |
| 1.4 | **Layer split per workflow is complete.** 12 business workflows have configs/entities/adapters/services/routers; `prepare_runtime` (foundation) has no `routers.py`, as the contract says ([api_contract.yaml:148](.contracts/api_contract.yaml:148)). | `git ls-files engine/workflows`. |
| 1.5 | **Main is a composition root.** `build_pipeline_routers` ([main.py:477](engine/main.py:477)), `build_web_routers` ([main.py:553](engine/main.py:553)) and `build_text_translation_router` ([main.py:710](engine/main.py:710)) only construct and wire; the late-bound loop between translate_live and recognize/capture is isolated in `_LateBound` ([main.py:463](engine/main.py:463)). Late imports keep `import-pack` and `translate-text` from loading audio/model libraries. | Read of `main.py:455-760`. |
| 1.6 | **Observation (low, no action proposed): Main contains small non-wiring helpers and invokes Routers when running the CLI commands.** `detect_system_locale` ([main.py:322](engine/main.py:322)), `find_forbidden_modules` ([main.py:366](engine/main.py:366)), `write_ready_file` ([main.py:790](engine/main.py:790)) are infrastructure, not business logic. `import_pack_command` ([main.py:675](engine/main.py:675)), `replay_command` ([main.py:686](engine/main.py:686)), `translate_text_command` ([main.py:756](engine/main.py:756)) call `router.import_pack_cli` / `run_file_session` / … at runtime. `CLAUDE.md` §2 says Main does "not call a workflow at runtime"; the contract's `cli` form (`engine import-pack`, `engine replay`, `engine translate-text`) requires exactly this entry. I read it as the intended exception, but the wording is ambiguous. Orchestrator to decide if `CLAUDE.md` should say so. | `main.py` as cited; `api_contract.yaml` `form: cli` endpoints. |
| 1.7 | **Observation (low): `PublishSubtitlesRouter` has three public methods the contract does not list as endpoints:** `subscribe`, `unsubscribe`, `last_seq` ([routers.py:97](engine/workflows/publish_subtitles/routers.py:97), [:103](engine/workflows/publish_subtitles/routers.py:103), [:107](engine/workflows/publish_subtitles/routers.py:107)). They are the machinery behind `WS /ws/subtitles` (`subtitle_stream`, which the contract declares with `ref: stream_message` and no in-process method name), called only from `cross_cutting/web_server/subtitles_ws.py`. Not a boundary breach (same process, the web gate is the declared external entry); noted because a strict reader of `api_contract.yaml` finds no address for them. | AST scan of Router public methods vs contract keys/addresses. |
| 1.8 | **Observation (low): `cross_cutting` components are not declared in `api_contract.yaml`, except `native_dialogs`.** `web_server`, `desktop_shell`, `process_qos`, `safe_io` have no entry (`grep` of both contracts). Level 2 below uses their checkpoint `workflow:` names; the protocol says the name must be "as declared in `cross_cutting` of the API Contract". | `grep -n "web_server\|desktop_shell\|process_qos\|safe_io" .contracts/api_contract.yaml` → no hit. |

## 2. Protocols 07 and 08 (checkpoint blocks)

Parsed every `# ===WCA-CHECKPOINT-START===` block in `engine/` (not tests): 24 files carry a block. All 24 parse as YAML after removing the `# ` prefix; no file has two blocks; all 13 workflows and `main.py` have exactly one block in `services.py` / `main.py`. The malformations are concentrated in `cross_cutting` and in ID wording.

### 2.1 Findings

| # | File | Problem (against protocol 07) | Severity |
|---|---|---|---|
| 2.1 | [desktop_shell/adapters.py](engine/cross_cutting/desktop_shell/adapters.py), [config.py](engine/cross_cutting/desktop_shell/config.py), [services.py](engine/cross_cutting/desktop_shell/services.py) | **Three blocks for one cross-cutting component.** 07 §"Vị trí bắt buộc": exactly one block per cross-cutting component, at the head of its main file. Here one block per file, `component:` = `adapters` / `config` / `services`. `config` is not an allowed value (allowed: `services`, `adapters`, `cross_cutting`, `main`). | medium |
| 2.2 | [native_dialogs/adapters.py](engine/cross_cutting/native_dialogs/adapters.py), [config.py](engine/cross_cutting/native_dialogs/config.py), [routers.py](engine/cross_cutting/native_dialogs/routers.py), [services.py](engine/cross_cutting/native_dialogs/services.py) | **Four blocks for one component**; `component:` = `adapters` / `config` / `routers` / `services` (`config` and `routers` not allowed). | medium |
| 2.3 | all `cross_cutting` blocks | `workflow:` is `cross_cutting.desktop_shell`, `cross_cutting.native_dialogs`, `cross_cutting.web_server`, plain `cross_cutting` (process_qos, safe_io); the protocol wants the name declared in the contract (`native_dialogs` is the only declared one) and `component: cross_cutting`. `process_qos.py` uses `component: process_qos`, `safe_io.py` `component: safe_io`, `web_server/app.py` `component: app`. | medium |
| 2.4 | [desktop_shell/adapters.py](engine/cross_cutting/desktop_shell/adapters.py), [native_dialogs/adapters.py](engine/cross_cutting/native_dialogs/adapters.py), [native_dialogs/routers.py](engine/cross_cutting/native_dialogs/routers.py), [process_qos.py](engine/cross_cutting/process_qos.py) | **`UNSOLVED_PROBLEMS` entries have the wrong shape.** They use `problem:` + `status: open`; protocol needs `id` (`<name>-PROB-<n>`), `description`, `attempts[]`, `next_suggested`. No attempt trail exists, so a successor agent cannot tell what was tried. | medium |
| 2.5 | same four files | **Open problems against a "done" component.** Per 07 §"Gom", a block with open `UNSOLVED_PROBLEMS` next to a contract status of `đã_hoàn_thiện` is a contradiction to raise, not to settle. Open items: native_dialogs origin check "not verified with a real window navigating to a foreign page"; process_qos "not verified on a real machine whether self-applied ProcessPowerThrottling equalises hidden-cmd vs side-by-side measurement". Possibly overtaken by later work (the desktop shell shipped in 4.0.x), but the blocks do not say so. Raised for the Orchestrator; I did not judge which side is right. | medium |
| 2.6 | [process_qos.py:14-18](engine/cross_cutting/process_qos.py:14) | `EVIDENCE.result` is "xem báo cáo phiên 014" — a pointer, not a result. 07 wants claim / how / result / recorded_at with a `how` anyone can re-run; `how` is fine, `result` is not. | low |
| 2.7 | [main.py](engine/main.py), [translate_live/services.py](engine/workflows/translate_live/services.py), [recognize_speech/services.py](engine/workflows/recognize_speech/services.py), [manage_packs/services.py](engine/workflows/manage_packs/services.py), [manage_settings/services.py](engine/workflows/manage_settings/services.py), [publish_subtitles/services.py](engine/workflows/publish_subtitles/services.py) | **EXPERIENCES ids not in `<name>-EXP-<number>` form:** `main-EXP-E014b`, `-E015`, `-E018`; `translate_live-EXP-E014a/E014b/E018`; `recognize_speech-EXP-E016/E014b`; `manage_packs-EXP-E014b`; `manage_settings-EXP-E014b`; `publish_subtitles-EXP-E014b`. They use the session code as the suffix. Unique within each block, so no collision, but not the numeric scheme. | low |
| 2.8 | [web_server/app.py](engine/cross_cutting/web_server/app.py) | EXPERIENCES ids are `web_server-EXP-001/002` while `workflow:` says `cross_cutting.web_server` (07 §ID: prefix must equal the `workflow` value). | low |
| 2.9 | [assess_machine/services.py](engine/workflows/assess_machine/services.py) | **Stale header fields, current body.** `last_updated_by: …2026-11-06#E015`, `last_updated_at: 2026-11-06T18:00`, but the block already records D-1 and D-3 (18/11) and the code changed in `5b3894e` (18/11). The content matches the code; only the two header fields were not bumped. | low |
| 2.10 | [cross_cutting/web_server/app.py](engine/cross_cutting/web_server/app.py) | Header says `2026-10-27`; the component's other files changed later (`launcher.py` 31/10, `routes.py` 05/11, `subtitles_ws.py` 30/10). Block lives only in `app.py`, so one cannot tell if the later work was recorded. Not verified line by line. | low |
| 2.11 | all blocks | NOTES have `written_at` everywhere. No expiry threshold is defined in `CLAUDE.md`, so no stale note was flagged. `main.py` carries 20 notes and 6 EVIDENCE entries; long, but within protocol. | info |

### 2.2 What is right

- 13 / 13 workflow blocks and the Main block: 5 required header fields present, 4 sections present, `clause: clause_b_engine`, `component` valid (`services` / `main`).
- All EVIDENCE entries of the 13 workflows + Main have `claim`, `how`, `result`, `recorded_at`.
- No duplicate ids, no PROB entries in any of the 13 workflows or in Main.

## 3. Contract match (api_contract.yaml and data_schema.yaml 2.3.0)

Result: **no mismatch between code and contract in the engine layer.** Details:

| # | Check | Result |
|---|---|---|
| 3.1 | HTTP / upload / download routes | `ROUTES` in [routes.py:35](engine/cross_cutting/web_server/routes.py:35) has 25 rows. Every `http`, `http_upload`, `http_download` endpoint of Clause B (25 of the 55 engine endpoints) maps to exactly one row with the same `METHOD path`, the same router/method key and the same label set (0 missing, 0 address diff, 0 label diff). The WebSocket pair (`subtitle_stream`, `acknowledge_render`) is in `WS_ROUTES`. No route lacks a contract entry. Existing test `tests/web/test_contract_coverage.py` also asserts this and passes. |
| 3.2 | `in_process` endpoints | Every `in_process` address of Clause B exists as a method on the Router class (0 missing). |
| 3.3 | `cli` endpoints | `engine import-pack`, `replay`, `replay-web`, `translate-text` exist in `CLI_COMMANDS` ([main.py:694](engine/main.py:694), [:860](engine/main.py:860)) and on `ManagePacksRouter` / `TranslateLiveRouter`. |
| 3.4 | `native_dialogs` entries | Three bridge methods exist on `NativeDialogsBridge` ([routers.py:57](engine/cross_cutting/native_dialogs/routers.py:57)); public surface is exactly the three contract names (checkpoint note, and tests pass). |
| 3.5 | Object types of Clause A | 110 `object {…}` types. For the 30 types that have a same-name dataclass in `entities.py`, field names equal contract keys, except `user_settings`: the entity flattens `direction` into `source_lang` + `target_lang` ([manage_settings/entities.py:64](engine/workflows/manage_settings/entities.py:64)) and rebuilds the nested object at the boundary ([entities.py:80](engine/workflows/manage_settings/entities.py:80), parse at [:158](engine/workflows/manage_settings/entities.py:158)). Wire shape is correct; internal shape differs on purpose. For the 80 types built as plain dicts at Routers I checked that every key name appears in engine source (excluding the 30 bench-only types): **0 contract keys missing**. This is a weak check (name presence, not placement); the field-by-field shape of dict-built payloads is guarded by `tests/contract/*`. |
| 3.6 | Fields sent that are not declared | Not independently proven for dict-built payloads (would need a runtime capture of every response). Delegated to the existing contract tests, which passed in the baseline. Stated here so the gap is visible. |
| 3.7 | Error codes | Codes used in engine source ⊆ declared codes. The only declared codes absent from engine source are `ERR_DATASET_INVALID` and `ERR_ENGINE_FAILED`, which are bench codes. |
| 3.8 | `shared_values` copy | [shared_values.toml](engine/configs/shared_values.toml) is covered by `test_shared_values_toml_matches_contract_verbatim` (passes). `max_lanes = 3` matches 2.3.0. **Stale comment:** first line still says "(2.0.0)" ([shared_values.toml:1](engine/configs/shared_values.toml:1)). Text only. |
| 3.9 | Log event names | `EventLog._validate` rejects any event not in `log_event_names` ([prepare_runtime/services.py:240](engine/workflows/prepare_runtime/services.py:240)), so an undeclared name cannot be emitted silently. Declared but never emitted in engine source: `fallback_model_switched` (`mt` stage). The contract itself marks the matching notice codes `partials_paused_overload` and `mt_fallback_active` as "giữ chỗ" (placeholder), so this looks intentional. |
| 3.10 | Workflow status | All 13 engine workflows are `đã_hoàn_thiện` in `data_schema.yaml`. Code, tests and level-2 checkpoints agree for all 13 except the four cross-cutting blocks in 2.5, which belong to components not listed as workflows. |

No finding here looks like a product bug.

## 4. Dead code and stale tests

### 4.1 Method

- (a) Reference scan: every `.py/.toml/.md/.spec/.json/.yaml/.ts/.tsx/.pyproj/.ini/.iss` tracked file outside `.plans`, `.reviews`, `results`, `.docs` searched for the module stem and the file name; `.plans/.reviews/results/.docs` searched separately and reported as "record references" (these records are never deleted, so they do not keep a file alive, but they say why it exists).
- (b) Full suite re-run with the candidate files temporarily renamed to `*.renamed_c001`, then restored.
- Symbol level: every top-level function / class / method in production engine code searched by name across production code, tests, other layers and TOML.
- Test discovery: `pytest.ini` has `testpaths = tests`, default `python_files` (`test_*.py`), so a helper not named `test_*.py` is only used when another file imports it.

### 4.2 Production code

Production code is clean at file level: every module under `engine/workflows` and `engine/cross_cutting` is imported by another production module or by `main.py` (`cross_cutting.native_dialogs.*` and `desktop_shell.*` are imported late inside `desktop_command`, [main.py:620](engine/main.py:620)). Symbol level: one unreferenced symbol.

- `Guard.own_origins` ([guard.py:36-38](engine/cross_cutting/web_server/guard.py:36)): property returning the origin set. 0 references in production code, tests, other layers, docs, TOML; the class uses `self._origins` directly. See row D-3.

### 4.3 Test-side files that are not tests

38 tracked non-`test_` files live under `engine/tests`. Used by tests (keep): all `*_support.py`, `conftest.py`, `contract_types.py` (also used by bench), `machine_support.py`, and `memprobe_*` (imported by `test_memprobe.py`; documented in `README_dev.md`). Documented standalone tools referenced by checkpoint blocks or README (keep): `calibration_experiment.py`, `calibration_analysis.py`, `measure_f4.py`, `placeholder_experiment.py` + `placeholder_sentences.json`. The rest are listed in the table.

### 4.4 Deletion candidate table

Legend for (b): "suite renamed" = full `pytest engine\tests --ignore=engine\tests\e2e` with those files renamed, result below.

| ID | File(s) | Why believed unused | Check (a): references | Check (b): independent check | Risk | Recommendation |
|---|---|---|---|---|---|---|
| D-1 | `engine/tests/spikes/e013_summary.py`, `spikes/lane_spike.py`, `spikes/spike_env.py`, `g0/g0_ct2_threads.py`, `g0/g0_lanes.py`, `g1/g1_lanes_http.py` (6 files) | Measurement harnesses of the E-013 spike and the G0 / G1 gates (lane design, Nov 2026). Not tests (`pytest` does not collect them), not imported by any test, any production module, packaging, bench, ui or scripts. They only import each other. | Only importers are inside the cluster (`g0_*` → `lane_spike`, `spike_env`; `g1` → `spike_env`, `web/ws_support`; `e013_summary` → `spike_env`). `README_dev.md`, checkpoint blocks, packaging, bench, scripts: no reference. Record-only references: `.plans/engine/session021_plan.md`, `session025/026_plan.md`, `.reviews/audits/engine/audit_engine_session020/021g/026.md`, `results/engine/*` (they cite `how` commands). | Suite renamed (all 9 files of D-1 + D-2 together): **2556 passed, 16 skipped, 0 failed** (219.65 s) = baseline, identical counts. Also unreachable from collection (`python_files = test_*.py`) and from `main.py`. | medium | **Owner decision.** The code is dead, but these are the only way to re-run the evidence behind the lane decisions in `results/engine/e013_*`, `g0`, `g1`. History keeps them (`git ls-files --error-unmatch` ok for all 6). If the owner does not need re-runnable lane evidence: approve. |
| D-2 | `engine/tests/assess_machine/occlusion_analysis.py`, `occlusion_experiment.py`, `occlusion_launcher.py` (3 files) | Experiment from the E-009d investigation (occluded console window affecting calibration). Not collected, not imported by tests or production. | `occlusion_analysis` → 0 code refs; `occlusion_experiment` ← `occlusion_launcher` only; `occlusion_launcher` ← `occlusion_experiment` only, plus **a provenance sentence in the `process_qos.py` checkpoint NOTE** ([process_qos.py:28](engine/cross_cutting/process_qos.py:28): "chép ý từ tests/assess_machine/occlusion_launcher.py"). Records: 1-2 refs in `.plans` / `.reviews` / `results`. | Same renamed run as D-1: 2556 passed, 16 skipped, 0 failed = baseline. | low-medium | **Keep — unsure.** Nothing breaks, but a checkpoint note names `occlusion_launcher.py` as the origin of the ctypes code. Deleting it orphans that sentence; I may not edit checkpoint comments that record a decision (plan "Never delete"). Approve only if the Orchestrator accepts the note pointing at history. |
| D-3 | symbol `Guard.own_origins` in `engine/cross_cutting/web_server/guard.py:36-38` (an edit, not a file delete) | Property never read. | `git grep own_origins` over the whole repo: only the definition. No string / `getattr` use. | Property temporarily removed, then `pytest engine\tests\web engine\tests\main engine\tests\contract engine\tests\desktop`: **957 passed, 0 failed** (114 s); property restored, `git diff -- engine` empty. Only a slice was run, not the full suite: `Guard` is used by `web_server` and `main.py`, so these four folders are where it would show. | low | Propose: remove the 3-line property. Not a file deletion, so it needs an explicit yes (plan Phase 2 step 1 says "delete exactly the approved rows"). |

### 4.5 Looked at and kept (not candidates)

| File | Reason to keep |
|---|---|
| `tests/assess_machine/calibration_experiment.py`, `calibration_analysis.py` | Cited in `README_dev.md` and in `translate_live/services.py:75` (EVIDENCE `how`), `process_qos.py:29`. Re-runnable evidence tool. |
| `tests/translate_text/placeholder_experiment.py`, `placeholder_sentences.json` | Cited as EVIDENCE `how` in `translate_text/services.py:93`; JSON used by the script. |
| `tests/publish_subtitles/measure_f4.py` | Cited in `README_dev.md:277` and `publish_subtitles/services.py:66`. |
| `tests/memprobe/*` | Imported by `test_memprobe.py`; documented in `README_dev.md`. |
| `tests/web/web_support.py`, `ws_support.py`, `tests/e2e/*` | Used by web/e2e tests; `ws_support` is also imported by the G1 harness; e2e loaded by bench / packaging smoke by path. Never delete (plan). |
| `calibration/cal_en.wav`, `cal_vi.wav`, `engine.pyproj` | Required by `assess_machine`; Visual Studio frame ("do not touch"). |

### 4.6 Stale tests

No test for removed behaviour found. Evidence: no unconditional skip / xfail (grep); the 16 skips are environment-gated; the baseline has 0 failures; every test module imports names that exist (suite collects and passes). A test file with no relation to current code would need semantic review, not a mechanical scan; I did not find a candidate and list none. A failing test would be a finding (prohibition 11), and there is none.

## 5. Summary for the Orchestrator

- Architecture: clean; two wording questions (1.6, 1.8), no defect.
- Checkpoints: the real work for Phase 2 is **text-only** in `cross_cutting` (2.1-2.6, 2.9, 2.10) and the EXPERIENCES ids (2.7, 2.8). Item 2.5 (open problems vs "done") needs an Orchestrator ruling before I touch it. Merging the 3 + 4 per-file blocks into one block per component moves text between files, so I need an explicit yes on that too.
- Contract: no mismatch. One stale comment (3.8).
- Dead code: one cluster of six harness files (D-1, owner decision), three occlusion files (D-2, keep — unsure), one 3-line property (D-3).
- Nothing was fixed or deleted in this phase.

STOP: waiting for the approved rows.
