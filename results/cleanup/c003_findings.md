# C-003 findings — `packaging/` (wave 59, Phase 1, read-only)

Written 20/11/2026 by the coding agent of lane C-003. Contract 2.3.0 unchanged. Nothing in `packaging/` was changed.

**Baseline before any change:** `py -3.11 -m unittest discover packaging\tests` → `Ran 135 tests in 169.589s — OK`.
Extra run (read-only experiment, see D-1): `test_iss_data_root.py` on a scratch copy of the `.iss`, 18 tests OK in 64.7 s.
Scratch files lived only in the session scratchpad; nothing was renamed or edited in the repo.

**Scope note.** `packaging/` is *outside the layer table* of the contract (`api_contract.yaml:63, 277`: "bộ cài (packaging, ngoài layer, không có Clause)").
It has no Main, no workflows, no five-layer split; it is a set of build and smoke scripts. Levels 1–3 therefore apply by analogy and are judged against that.

---

## 1. Architecture (WCA)

| # | File:line | Finding | Evidence |
|---|---|---|---|
| A-1 | whole layer | WCA's Main / Configs / Entities / Adapters / Services / Routers split does not apply: no workflow, no Main, no routers. The layer is flat scripts plus pure-logic modules (`build_guard.py`, `installer_logic.py`, `pip_license_dump.py`) that are unit tested. The split "pure logic in a module, IO in the script" is consistent across the layer. | file listing; imports |
| A-2 | `build_installer.py:56-58` | Reuses `build_portable` (`bp.*`) as a library: `bp.step_source`, `step_venv`, `step_ui`, `step_pyinstaller`, `step_post`, `step_vc_provenance`, `step_clean_check`, `die`, `run`, `powershell_file_info`, `dist_fingerprint`. This is the intended design (checkpoint: "nhập lại các bước"), not a cross-workflow import. Side effect: `bp.step()` prints `[n/8]` while the installer prints `[n/5]` (`build_installer.py:66`, `:97`), so the log of an installer build mixes two numbering schemes. Cosmetic. | `build_portable.py:80,97`; `build_installer.py:66,69,97` |
| A-3 | `build_portable.py:68` | `build_portable` imports `smoke_portable` (to call `probe_audio_devices`), so a *build* script depends on a *smoke test* module. Not a cycle (`smoke_portable` imports only `build_guard`), but the dependency direction is odd. Keep; moving `web_session` is a later session. | `smoke_portable.py:47` |
| A-4 | `smoke_installer.py:49` | Same pattern: `smoke_installer` imports `smoke_portable` (`splice`, `PACKS`, `VI_WAVS`, `TUNING`). | file |
| A-5 | `launcher_desktop.py:35` | `import main` is the engine's `engine/main.py` and works only through `engine.spec` (`pathex=[SRC]`, `hiddenimports=["main", ...]`). Packaging therefore calls engine's `main.run` as a Python function, not via a declared contract point. The contract notes only the `engine import-pack` CLI call (`api_contract.yaml:277`). Not a violation of a rule that exists today, but it is an undeclared coupling to `engine/main.py`. Report for the Orchestrator. | `engine.spec:37,41`; `launcher_desktop.py:40` |
| A-6 | `build_portable.py:70,73`, `build_installer.py:60-62`, `smoke_*.py` | Hard-coded machine paths (`E:\LiveTranslate_build\...`, `E:\LiveTranslate_models\...`, Inno Setup install dirs) as module constants, and `test_build_guard.py:39` has `PYBASE = Path(r"C:\Users\A\...\Python311")` (used only as a string in pure-logic tests, no disk access). Acceptable for a single-owner project; named constants, overridable by `--out`/`--packs-dir`/env. Note only. | grep |

No level-1 *violation* found that I would call a defect. A-5 is a decision item.

---

## 2. Protocols 07 and 08 (checkpoint, operation)

Parsed every block with PyYAML after stripping the comment prefix (script in scratchpad). **All 16 blocks parse, all have the five header fields and the four sections.** Findings are about position, count, header values and staleness.

| # | File:line | Finding | Evidence |
|---|---|---|---|
| K-1 | all 16 files (10 source + 6 tests) | Protocol 07: *one block per workflow / cross-cutting component / Main*. `packaging` has **16 blocks, all `workflow: packaging`** (build_guard, build_installer, build_portable, engine.spec, LiveTranslate.iss, installer_logic, launcher_desktop, pip_license_dump, smoke_installer, smoke_portable + six test files). That is not "exactly one block". The per-file notes are useful, but the shape is not what 07 describes. Decision for the Orchestrator: (a) keep as is and record the exception in the plan, or (b) later merge into one block. I did not merge. | `grep WCA-CHECKPOINT packaging` |
| K-2 | every block, lines 3–4 (iss: lines 3–4) | `clause: clause_b_engine`, `component: cross_cutting`. Per 07 the only valid `clause` values are a contract clause key or an extension in the 07 table; `component` is `services/adapters/cross_cutting/main` or an extension. Packaging "không có Clause" (contract `:277`) and is not declared under `cross_cutting` in `api_contract.yaml:112-146` (only `native_dialogs` is). So both header values are labels that match nothing in the contract. There is no extension value for packaging in the 07 table, and `.claude/` cannot be edited by me. Decision item. | `07-checkpoint-protocol.md` "Giá trị mở rộng"; `api_contract.yaml:112,277` |
| K-3 | `installer_logic.py:16-19` | **Stale.** Note says the pack set needs "asr phủ vi+en, mt phủ hai chiều vi<->en" and "đủ BỐN loại". Code: `REQUIRED_LANGUAGES = ("vi","en","ru")`, `PIVOT_LANGUAGE`, route-through-English rule (`installer_logic.py:34-35,99-121`). Last code change `c40092c` (18/11); block still dated 2026-10-31 by `P002`. | file |
| K-4 | `smoke_installer.py:16-21` | **Stale.** "bốn gói đã nạp"; code has seven (`EXPECTED_PACKS`, line 63, 4.0.0 set). Block says P-002, file last changed `c416db6` (18/11). | file; `git log` |
| K-5 | `engine.spec:17-23` | **Self-contradictory.** First lines say "Không hidden-import, không collect-all…"; the same note then says (P-002) pywebview/pythonnet/clr_loader are in `hiddenimports`, and the spec has `hiddenimports=[…7 names…]` (line 41). The reader gets two answers. | file |
| K-6 | `LiveTranslate.iss:16-24` | Accurate for P-002/P-002b, but does not mention 3.x–4.0.x changes: English-only wizard (`[Languages] en` only, `[Messages]`), `[InstallDelete]` of the old Vietnamese licence shortcut, WebView2 bootstrapper, 7-pack list. Last change `c40092c` (18/11). Under-dated rather than wrong. | `.iss:58-90` |
| K-7 | `build_installer.py:15-21`, `build_portable.py:15-21` | Dated 2026-10-31 `P002`; code changed through P-003…P-007 (`--reuse-ui-dist`, `DEFAULT_PACKS` v4, release rules). `--reuse-ui-dist` is in code (`:211`) and in no docstring or block. | `build_installer.py:23-36` vs `:211` |
| K-8 | `smoke_portable.py:25` (docstring) | Usage shows `[--skip-engine-run]`; `argparse` defines only `--out` and `--results` (`:304-305`). Stale text. | file |
| K-9 | all blocks | `UNSOLVED_PROBLEMS: []` and `EVIDENCE: []` everywhere, `EXPERIENCES: []` everywhere. But `CLAUDE.md` mục 7 lists open packaging problems: (1) `build_installer.py` reuses `ui/dist` by mtime (so a release can ship a stale UI), (2) the first run of a fresh installer exe failed 4/4 (P-003/004/006/007), cause unknown. By 07 these belong in `UNSOLVED_PROBLEMS` of the packaging block, which agents read first. They live only in CLAUDE.md. EVIDENCE is empty although real evidence exists in `results/` (smoke app/installer PASSED). | `CLAUDE.md` mục 7 "Tồn đọng"; `build_portable.py:263-287` |
| K-10 | all | Protocol 08 (read order, Plan format) is a process protocol; checked only that the lane followed it. Nothing in `packaging/` to fix. | — |

Phase 2 proposal for level 2 (text only, no behaviour change; will do only after approval): refresh K-3, K-4, K-5, K-6, K-7, K-8 wording and `last_updated_*`; add K-9 problems as `UNSOLVED_PROBLEMS` entries. K-1 and K-2 wait for a decision.

---

## 3. Contract match (2.3.0)

Packaging declares no endpoint and no type, so "missing in code" does not apply. I compared what packaging *calls or assumes*.

| # | Item | Result |
|---|---|---|
| C-1 | `engine --mode cli --data-root D import-pack --archive_path P` (iss `ImportPacks` :353-356, `smoke_*`, `portable_kit/import_packs.cmd`) | Matches `import_pack_cli` (`api_contract.yaml:276-285`, `import_order { archive_path }`, data_schema :489). Exit 0 = success is what the iss checks. The contract note at :277 covers this caller. OK. |
| C-2 | `engine replay --input F` with `{source{kind,device_name,host_api,file_path,realtime_factor}, direction, log_text, tuning}` (`smoke_portable.py:240`, `smoke_installer.py:284`) | Matches `file_session_request` (data_schema :334) and `audio_source` (:237) and `session_tuning` (:231, 5 keys, same as `TUNING`). Summary keys read (`ended_reason, final_segment_count, translated_segment_count, chunks_dropped`) exist in `session_summary` (:340). OK. |
| C-3 | cli without subcommand → exit 2 + `ERR_VALIDATION` single line (`smoke_portable.py:233`) | Matches `engine/main.py:37` and the cli rule (`api_contract.yaml:84`). OK. |
| C-4 | `GET /`, `GET /settings` (401 without token, 200 with), `GET /machine/hardware`, `GET /audio/devices`, `WS /ws/subtitles` bad token → 403, header `X-LT-Token`, stderr line `listening: …#…token=…`, `process_qos:` prefix | All declared or documented: `/machine/hardware` still declared (`:157`; the 16/11 note says only that *ui* no longer calls it), WS 403 per `api_contract.yaml:81`, `listening: ` in `engine/cross_cutting/web_server/launcher.py:22`, `process_qos:` in `engine/cross_cutting/process_qos.py:156`. OK. |
| C-5 | Calibration clip names | `build_portable.calibration_names` reads `calibration_clips` from `engine/workflows/translate_live/configs.toml` (no hard-coded names), fallback `CALIBRATION_WAVS`. `smoke_installer.REQUIRED_FILES` still lists `cal_vi.wav` and `cal_en.wav` by name (line 65-66) and `smoke_portable.ALLOWED_WAV` likewise; the config has the same two clips today. If a third clip is added, the smoke list is stale; not a defect now. |
| C-6 | `shared_values` copies / error codes | Packaging holds no copy of `shared_values` or error codes. Nothing to sync. |
| C-7 | Pack set rule | `installer_logic.REQUIRED_LANGUAGES = ("vi","en","ru")` and the pivot rule mirror the engine's `resolve_route` rule (one hop through English). That rule is a *comment* in packaging, not a contract text; if the engine rule changes, packaging will not notice. Note. |
| C-8 | Workflow status | No packaging workflow in the contract, so no `đã_hoàn_thiện` to compare. |
| C-9 | `data_root.txt` | Written by the iss (`DataRootFileName`), read only by the uninstaller (`UninstallDataRoot`). The engine never reads it (`git grep data_root.txt engine` → no hit). It is an installer-private file, so nothing to declare. `smoke_installer.REQUIRED_FILES` expects it. Consistent. |

No contract mismatch and no sign of a real product bug in this layer.
Items worth an Orchestrator look: A-5 (launcher imports `engine/main.py`), K-2 (header labels).

---

## 4. Dead code and stale tests

### 4.1 Method

* (a) For every top-level function, class and constant of every non-test file I counted references by name across the whole of `packaging/` (script in scratchpad). Result: **no unreferenced top-level symbol**. Each helper is used by another file or a test, or by its own file.
* (a2) AST scan for unused imports and unused locals: 3 hits (rows below). `BUILD_ROOT` at `smoke_portable.py:316` is a `global` assignment, false positive.
* (a3) `git grep` of every file name and the non-Python files (`portable_kit/*`, `requirements-build.txt`, `fixtures/collect_sample.toc`, `engine.spec`, `LiveTranslate.iss`) for string references.
* (b) Reachability from the entry points (`build_portable.py`, `build_installer.py`, `smoke_portable.py`, `smoke_installer.py`, `launcher_desktop.py` via `engine.spec`, `installer/LiveTranslate.iss` via `build_installer.py`) and, for the two row types below, a run with the item removed in a scratchpad copy.

### 4.2 Files: none is a deletion candidate

| File | Used by | Check (a) references | Check (b) reachable | Verdict |
|---|---|---|---|---|
| `build_guard.py` | build_portable, build_installer, smoke_portable, tests | many | imported at top of all three scripts | keep |
| `build_portable.py` | build_installer (`bp.*`), `test_build_portable.py` | `build_installer.py:57` | entry point | keep |
| `build_installer.py` | entry point (4.0.x deliverable) | CLAUDE.md, plans | entry point | keep |
| `installer_logic.py` | build_installer, test | `:58` | yes | keep |
| `pip_license_dump.py` | `build_installer.collect_pip` (subprocess by file path, string reference) | `build_installer.py:107` | yes | keep (string reference; a plain import grep would miss it) |
| `launcher_desktop.py` | `engine.spec:34,53,75` (string reference by file name) | spec + test | yes | keep |
| `smoke_portable.py` | build_portable, smoke_installer, entry point | `:68`, `:49` | yes | keep |
| `smoke_installer.py` | entry point, `test_smoke_installer.py` | test | yes | keep |
| `engine.spec` | `build_portable.step_pyinstaller` (`str(HERE / "engine.spec")`) | `:299` | yes | keep |
| `installer/LiveTranslate.iss` | `build_installer.py:289`, `test_iss_data_root.py:36` | both | yes | keep |
| `portable_kit/run_web.cmd`, `import_packs.cmd`, `README_TESTMACHINE.md` | `build_portable.KIT_FILES`, `build_installer.KIT_EXCLUDED` | both | yes | keep. The installer deliberately strips them; the portable build still ships them. Whether the portable build stays a supported product is the owner's call, not dead code. |
| `requirements-build.txt` | `build_portable.step_venv:236` | yes | yes | keep |
| `tests/fixtures/collect_sample.toc` | `test_build_guard.FIXTURE` | yes | yes | keep |
| six `tests/test_*.py` | unittest discovery | 135 tests, all pass | — | keep (no test is for removed behaviour: every one calls code that still exists) |

### 4.3 Deletion candidate table (sub-file items; whole-file candidates: none)

All rows are *edits inside* a tracked file, not file deletions. Every file named is git-tracked (`git ls-files` above). None of them is a log, note, checkpoint block or decision comment.

| ID | Item | Why believed unused | Check (a) | Check (b) | Risk |
|---|---|---|---|---|---|
| D-1 | `installer/LiveTranslate.iss:75` — `[CustomMessages] LockedApp=…` | Defined, never referenced: no `CustomMessage('LockedApp')`, no `{cm:LockedApp}`, no `[Code]` use. Inno does not look up this name by itself. | `grep LockedApp` over the whole repo (tracked files): the definition is the only hit. | Copied the `.iss` to scratchpad without that line, `LT_ISS_OVERRIDE=<copy>`, ran `test_iss_data_root.py` (it compiles with ISCC and does real silent install/uninstall into temp dirs): **18 tests OK**. Repo file untouched. | low |
| D-2 | `build_installer.py:44` — `import os` | Nothing in the file uses `os.` | `grep "\bos\." build_installer.py` → no hit; AST scan flags it | Scratch copy without the line: `import build_installer` works and `main(["--help"])` prints usage with all options | low |
| D-3 | `build_installer.py:261` — `app_bytes = stage_app(out)` | The value is overwritten at `:268` before any read. The *call* is needed (it creates `stage/app`); only the assignment is dead. Edit would be `stage_app(out)`. | `grep app_bytes`: reads only at `:279` and `:300`, both after `:268` | Static trace of lines 259-279 only; a full build was not run (too heavy with five lanes running). Behaviour identical by inspection. | low (**keep — unsure** if you want a run-based check; say so and I leave it) |
| D-4 | `tests/test_build_guard.py:285` — `recs, bad = bg.read_index(out)` | `bad` is not used in that test | AST scan | Would be `recs, _ =`; the test body is unchanged. Run of the file after the edit is part of Phase 2. | low |
| D-5 | `smoke_portable.py:25` — `[--skip-engine-run]` in the usage docstring | No such option in `argparse` (`:304-305`) | grep `skip-engine-run` over `packaging/`: only this line | Reading `main()` | low (doc text; it is a level-2 fix, listed here so nothing is hidden) |
| D-6 | `smoke_portable.py:282` — parameter `_replay` of `non_ascii_data_root_finding` | Never used in the body; the caller passes `replay` | grep in file | needs the caller edit at `:275` too; the smoke needs the real built `engine.exe` and packs, which I cannot run now | medium → **keep — unsure** unless approved with the caller edit |
| D-7 | `smoke_portable.py:208` — `parts[:2] == ("data",) or (parts and parts[0] == "data")` | First clause is a subset of the second | reading | `dist_data_findings` has no unit test; the smoke is not run in this wave | low-medium → **keep — unsure** |
| D-8 | `build_installer.py:191-196` — `run_iscc` returns the ISCC stdout, always discarded at `:290` (`seconds, _log = …`) | unused value | grep `_log` | not run | low-medium → **keep — unsure** (changing the return shape is a signature change) |

Recommended approval: **D-1, D-2, D-4, D-5** (and D-3 if static trace is enough). D-6, D-7, D-8 stay.

### 4.4 Other level-4 observations (no action proposed)

* `__pycache__/` directories exist under `packaging/` and `packaging/tests/`; both are `.gitignore`d (rule line 14), untracked, left alone.
* The `.iss` `[InstallDelete]` entry for the old Vietnamese licence shortcut (`:88-90`) looks like leftover but is deliberate (test `test_install_delete_removes_exactly_the_old_license_shortcut` locks it). Keep.
* `build_guard.SCRIPT_VERSION = "P-002"` is written into `index.jsonl` / BUILD_INFO as `build_script_version`. It was not bumped through P-003…P-007. Changing it alters build metadata, so not a cleanup item; I mention it for the Orchestrator.
* `smoke_portable.PACK_NAMES` (4 packs, `-1.0.0.zip`) and `MODELS` default paths reflect the v1 pack set, while `smoke_installer.EXPECTED_PACKS` has 7. Both work (different pack folders). Not dead.
* Known backlog, re-confirmed in code, **not fixed** (level 1/3, out of this wave): `build_portable.step_ui:263-278` reuses `ui/dist` by mtime (`:272`), and `build_installer` calls it unchanged (`:248`).

---

## Summary

* Tests before: **135 OK**. Nothing changed, so nothing to re-run. Phase 2 arithmetic: no test is proposed for deletion, so expected count after = **135** (no deletions of tests).
* Whole-file deletion candidates: **0**. Sub-file edits proposed: D-1, D-2, D-4, D-5 (+ D-3 if accepted); D-6…D-8 kept.
* Level-2 problems: K-3…K-9 (text-only fixes, proposed for Phase 2). Decision needed: K-1, K-2, and A-5.
* No contract mismatch; no sign of a product bug.
