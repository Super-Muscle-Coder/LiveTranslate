# Audit wave 59: codebase cleanup after v4 (C-001..C-005), 20/11/2026

**Conclusion: PASS for all five lanes.** Full engine and ui re-runs on Windows are still pending, to be run by the owner (see the end).

## What the Orchestrator re-checked
- **`git status --short`.** The only deletions are the approved ones:
  - `ui/src/kit/components/EditableTable/EditableTable.{tsx,module.css}`;
  - `scripts/survey/test_unicode_path.py`, renamed (as approved) to `s001_unicode_path_probe.py`.
  - No `results/**` file was deleted or modified.
  - No untracked file was deleted.
- **Diff filter.** I filtered out comment and checkpoint lines; the only remaining code lines removed are the approved ones:
  - `CONVERT_NONE` (bench);
  - `Guard.own_origins` (engine);
  - `import os` and the `LockedApp` message (packaging);
  - `extra_sets()` (scripts);
  - the EditableTable CSS and component (ui).
  - Everything else is comment or checkpoint text.
- **Contract 2.3.0.** All five lanes report no mismatch between code and contract.

## Results per lane (as declared by the agents; arithmetic checked)
| Lane | Before | After | Note |
|---|---|---|---|
| C-001 engine (no e2e) | 2556 passed, 16 skipped | same | D-3 removed; `desktop_shell`/`native_dialogs` merged into one block each; 4 problems marked resolved by the owner's ruling, not by new evidence |
| C-002 ui | 1628 | **1620** | 1628 − 7 (EditableTable `describe`) − 1 (`u017_no_raw_colors` generates one test per CSS file) = 1620; 98 files; build and three lints green |
| C-003 packaging | 135 OK | 135 OK | D-1, D-2, D-4, D-5; D-3 deferred to v5; PROB-001/002 recorded in `build_installer.py` |
| C-004 bench | 228 / 861 + 11 skipped | same | D1 `CONVERT_NONE`; `shared_values.toml` keys 7/7 match (the stale text was only in comments); real EVIDENCE recorded for 3 workflows |
| C-005 scripts | 230 | 230 | `test_unicode_path.py` renamed (it overwrote `results/` on pytest import); 3 new blocks summarising S-017/018/019 |

## Exceptions accepted (recorded here so they are not raised again)
- `packaging/`: 16 checkpoint blocks with `workflow: packaging` and `clause_b_engine`/`cross_cutting` labels. Packaging is outside the layer table.
- `bench/configs/shared_values.toml`: a second checkpoint block kept in place.
- `scripts/`: `clause: none` and free workflow names (accepted in S-001).
- `launcher_desktop.py` imports `engine/main.py` directly. This is not a layer boundary, so no contract change.
- C-002 renamed one id, `scaffold_ui-EXP-002` → `-004`, because the merge left two entries with the same id. It carries `derived_from` back to the old id.

## Notes
1. C-001 closed 4 `UNSOLVED_PROBLEMS` by the Orchestrator's ruling, without new evidence. Each block says so; there is no claim of a real-hardware check. Protocol 07 would move them to EXPERIENCES; left for a later pass.
2. C-005 attempt 2 in `s001b_main.py` says the phase-003 run "included the OpenMP wait-policy variants", but the block's own notes do not name the variants. Treat it as unverified and correct it when that file is next touched.
3. C-004 overwrote the old test counts in bench EVIDENCE with the counts from a single run. Acceptable: the old counts remain in history.
4. **Report only, for v5:**
   - ui: logic sits in screens (`mic_access.ts`, `session_clock.ts`, `record_state.ts`);
   - bench F1-1..F1-6: small architecture deviations;
   - `test_installed_packs.py` is hardcoded to the 4 v1 packs;
   - the `web_server/app.py` block is stale;
   - the stale `glossary` comment and `ui/docs/i1_decomposition.md`.

## Pending (owner)
- Run the engine full suite once, with `LT_MODELS_DIR` and `LT_PACKS_DIR=...\packs`. Expected: 2600 passed + 3 skipped (no test was removed).
- Run ui `npm test`. Expected: 1620. **Done 20/11: 1620 passed, 98 files.**
- `check_scope --lanes-file .plans\lanes\wave59.toml check`. Expected to flag only `.plans/` and `.reviews/` moves (Orchestrator zone) and `results/cleanup/`.

## Engine full re-run (owner, 20/11)
- **Result:** 2599 passed, 1 failed, 3 skipped (30 min 49 s).
- **The failure:** `test_translate_text_real_models.py::test_two_hops_on_one_pack_load_once_and_log_the_time`, which got `(422, RuntimeError)` instead of 200.
- **Re-run alone, on a quiet machine:** PASSED (2.15 s). The same test passed in the 19/11 full run.
- **Judgement:** not caused by wave 59. The engine changes are comments, checkpoints and `Guard.own_origins` (web only), none on the translation path.
- **v5 debt:** a two-hop translation can return 422/RuntimeError when the machine is loaded, instead of being slow. Find the root cause: a timeout or a lock inside CT2/translate_text. If it is a product behaviour, it matters to the user.
