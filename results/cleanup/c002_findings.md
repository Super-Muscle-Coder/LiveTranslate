# C-002 — cleanup review of `ui/` (wave 59, phase 1, read-only)

Written 20/11/2026 by the coding agent of lane C-002. Contract 2.3.0. Nothing in `ui/` was changed or deleted. The only
temporary change was one rename of `EditableTable.tsx` for check (b) of candidate D-1; it was restored at once
(`git status --short ui` empty afterwards, only `results/cleanup/` is untracked).

## 0. Baseline (before any change), Windows, Node 24.14.1

Raw output: `results/cleanup/c002_baseline.txt`.

| Command | Result |
|---|---|
| `npm run typecheck` | clean |
| `npm run lint` (`--max-warnings 0`) | clean |
| `npm run lint:style` | clean |
| `npm run lint:deps` | `check_deps: ok` |
| `npm run test` | **98 files, 1628 tests passed** (matches CLAUDE.md, 19/11) |
| `npm run build` | `tsc --noEmit && vite build` built in 3.27 s |

Phase-2 arithmetic target: 1628 minus the tests removed with approved rows, 0 new failures.

Method notes. Scripts I used live outside the repo (scratchpad), read-only: a checkpoint parser (regex frame + `js-yaml`),
an import-graph reachability walk from `src/main.tsx` (plus tests), an exported-symbol usage scan, a token usage scan
(`var(--x)` references), and an endpoint table extracted from `api_contract.yaml`. `git ls-files` = 333 tracked files in `ui/`.

---

## 1. Architecture (iWCA)

Machine-checked rules R1, R2, R3, R6, R8, R9, R10 (style files), R14 pass (`lint:deps`), and R4, R5, R7, R11, R12 pass through
ESLint/stylelint. The findings below are what the machine cannot see (I6.2, "read by eye").

| # | Where | Finding | Evidence |
|---|---|---|---|
| A-1 | `src/screens/pages/session/mic_access.ts:1-128` | The screens zone holds a decision engine: `micFactsReducer` (a table "fact -> what clears it"), `micIssueOf`, `startNoticeOf`, `probeNoticeOf`. iWCA §4/§5: screens "gọi, giữ, chuyển"; they do not decide. The test "if the hook/file is deleted, does a decision vanish with it?" answers yes. Belongs to `choose_session` Services (or Routers view). The file even carries a non-standard checkpoint (see B-8). | file read; reducer cases at lines ~63-90 |
| A-2 | `src/screens/pages/session/session_clock.ts:1-27` | Screens parse the contract format `formats.id` (`SESSION_CODE` regex `^s(\d{4})...`) and format `hh:mm:ss`. That is format knowledge of the engine contract plus formatting inside the screens zone (§5: formatting is a Services decision). | file read |
| A-3 | `src/screens/pages/session/record_state.ts:1-22` | `recordStateOf` derives Start/Stop state from `SessionView`, `ViewResult`, board `phase` and `noticeSeverity`: a display decision made in screens (Routers/Services should hand over a ready `RecordState`). | file read |
| A-4 | `src/screens/pages/session/language_summary.ts`, `listen_keys.ts`, `use_board_mode.ts` | Same family: small pure functions with rules (`MAX_SUMMARY_CODES`, key to action, board mode choice) inside screens. Each looks harmless alone; together screens/session has 8 non-component `.ts` files holding rules (≈ 420 lines). `use_session_setup.ts` is 292 lines. Smell from I6.2: understanding the session page needs jumping hook ↔ helper ↔ Services. | wc -l, file reads |
| A-5 | `src/main.tsx` (410 lines) | Main is a composition root and is mostly that, but it is long and wires ten-plus resources by hand; step 4 "wire each workflow" is ~120 lines. Not a violation (no business logic found); noted only for size. Also `FragmentHost` / `reloadWhenFragmentArrives` are exported only for a test. | main.tsx:261-380 |
| A-6 | `src/configs/layer_configs.ts:3-5` | The comment still lists a `glossary` page as hidden "kept, not removed". The glossary page and workflow were removed (U-006e/U-014; `docs/i1_decomposition.md` line 19 says so). Stale comment (text only). | file read |
| A-7 | `src/logic/shared/i18n/translator.ts` | A shared (non-workflow) unit carrying its own checkpoint block with `component: i18n`. Protocol 07 has no place for a block in `logic/shared`; the knowledge belongs to `scaffold_ui` or `main` (B-8). | checkpoint parse |
| A-8 | `docs/i1_decomposition.md:11` | The I1 table still lists a `subtitles_only` page ("cửa sổ chỉ có phụ đề", bố cục `bare`). It was removed in U-006e (contract 1.3.0 dropped the `view=subtitles_only` key). `docs/i1_decomposition.md` is also still headed "bản 1.2.0" (line 3) while the layer pins 2.3.0. | file read |

Level-1 items are reported only. Per plan they are not fixed in this wave unless the Orchestrator approves a specific item.

Not violations (checked): workflows import only themselves and `logic/shared` (R2, tool and `grep`); `screens` import logic only as
`import type` from `routers` (R8); no `className`/`style` prop in screens (ESLint); `localStorage` absent (sessionStorage only in
`scaffold_ui/adapters.ts`).

---

## 2. Protocols 07 and 08 (checkpoint blocks)

Parser: frame `// ===WCA-CHECKPOINT-START===` … `END`, strip `// `, parse YAML, check the five header fields, four sections, id
format `<workflow>-(EXP|PROB)-<n>`, EVIDENCE keys (`claim`, `how`, `result`, `recorded_at`), NOTES `written_at`.
There are **17 blocks in 17 files**. Required ones: 9 workflows (services.ts) + `main` + `kit` + `screens` = 12, all present, none missing.

| # | File:line | Defect | Evidence |
|---|---|---|---|
| B-1 | `src/main.tsx:135` | Block is **not valid YAML** (parse error, a `: ` inside a plain scalar of the NOTES item "U-006c (01/11/2026): Main also hands…"). A tool that extracts blocks (protocol 07 "một công cụ trích xuất duy nhất") fails on the Main block. | `js-yaml`: "can not read an implicit mapping pair; a colon is missed (134:135)" |
| B-2 | `src/logic/workflows/connect_engine/services.ts:71` | Not valid YAML (NOTES item "U-006b evidence, 2026-11-01: …"). | "bad indentation of a mapping entry (70:34)" |
| B-3 | `src/logic/workflows/export_diagnostics_ui/services.ts:55` | Not valid YAML (NOTES "U-005 evidence: 2026-10-31, …"). | "bad indentation of a mapping entry (54:96)" |
| B-4 | 9 blocks (all except scaffold_ui/services, translator, language_summary, use_board_mode, mic_access): `kit/index.ts`, `check_machine_ui`, `choose_session`, `manage_packs_ui`, `manage_settings_ui`, `native_dialogs_ui`, `scaffold_ui/adapters`, `show_subtitles`, `screens/navigation.ts` (+ the three non-parsing ones) | EVIDENCE entries use `id` + `content` instead of the required `claim` / `how` / `result` / `recorded_at` (counts: kit 4, check_machine 2, choose_session 6, packs 4, settings 5, native 3, scaffold adapters 2, show_subtitles 2, navigation 5). Each entry also mixes claim, command and result in one prose field, so "how" cannot be re-run from it. | parser `evBad` |
| B-5 | 9 blocks | NOTES entries have no `written_at` (kit 1, choose_session 1, packs 1, native 1, show_subtitles 1, translator 1, navigation 4 …). Without a date the mechanical expiry rule cannot apply, so notes never expire (kit/navigation notes date back to 24/10). | parser `noteNoDate` |
| B-6 | 10 blocks | EXPERIENCES ids off the formula `<workflow>-<EXP|PROB>-<n>`: `kit-index-EXP-U007a`, `kit-index-EXP-U007c`, `kit-EXP-U008`, `kit-EXP-U009`, **`kit-EV-004` (an EV id inside EXPERIENCES)**, `choose_session-EXP-U006b/U006c/U008`, `check_machine_ui`/`manage_settings_ui`/`native_dialogs_ui`: `logic-workflows-<name>-services-EXP-U007a`, `manage_settings_ui-EXP-U007b`, `manage_packs_ui-EXP-U007b`, `show_subtitles-EXP-U006e/U006c/U006b/U007b/U008/U010` and `logic-workflows-show_subtitles-services-EXP-U007a`, `screens-EXP-U006e`, `screens-navigation-EXP-U007a/U007c`, `shared-i18n-EXP-001..003` (workflow `shared`). Numbers are session codes, not counters; ids are not unique-by-number. | parser `WRONGID` |
| B-7 | `src/logic/workflows/scaffold_ui/services.ts:1` and `scaffold_ui/adapters.ts:1` | **Two blocks for one workflow** (protocol 07: exactly one, in Services; Adapters only when there is no Services). `services.ts` has a 1-experience block with no evidence; `adapters.ts` carries 3 experiences and 2 evidence entries. | parser |
| B-8 | `src/screens/pages/session/mic_access.ts:1`, `language_summary.ts:1`, `use_board_mode.ts:1`, `src/logic/shared/i18n/translator.ts:1` | Extra blocks outside the allowed places. `mic_access.ts` is also malformed: header uses `layer: ui` / `zone: screens` / `component: mic_access (pure, no React)`; missing `workflow`, `clause`, `last_updated_at`, `UNSOLVED_PROBLEMS`, `EVIDENCE`, `NOTES`. The other three have `workflow: session (screen helper)` / `shared` and `component: screens` / `i18n` (values not in the allowed table). The 07 table lists only services/adapters/cross_cutting/main + kit/screens. Their content should move to the `screens` / `scaffold_ui` blocks. | parser `MISSING`, `EXTRA` |
| B-9 | headers | `last_updated_at` is older than the date inside `last_updated_by` in every block (e.g. `choose_session`: by `…2026-11-08#U008`, at `2026-10-25T02:00`; `main`: at `2026-10-25T12:00` vs by `…2026-11-05#U007b`). The timestamp is not refreshed when the block is edited. Also all `last_updated_by` use `coding-agent@<date>#U<id>` (protocol default is `#<n>`; project may define, acceptable). | parser |
| B-10 | staleness vs code (`git log -- <dir>` last code commit vs block's `last_updated_by`) | `choose_session`: code changed 18/11 (U-015) and 17/11 (U-013 three lanes); block last by U008 (08/11), no mention of U-013 `maxLanes` 3 or U-015. `connect_engine`: code 17/11 (U-013); block by U007b (05/11). `show_subtitles`: code 09/11; block U008 (08/11) with `…EXP-U010` added later without date. `screens` (navigation.ts block): code last 19/11 (U-017, U-015, U-014, U-013); block U007c (07/11), nothing about U-013..U-015 or the single layout tree. `kit`: current (U017, 19/11). `check_machine_ui`, `manage_*`, `native_dialogs_ui`, `export_diagnostics_ui`, `scaffold_ui`: code last touched 02-05/11, match their blocks. `main`: code last 05/11 — current in date. | `git log -1 --format='%cs %h'` per dir |
| B-11 | Not a bare "decision vs lesson" but size: blocks are long and history-like (kit 148 lines, main 171, navigation 116, choose_session 97, show_subtitles 92) with per-session "evidence" prose; 07 says the block is condensed, not an accumulating diary. | `awk` line counts |
| B-12 | `main.tsx:133` vs `main.tsx:149` | Contradictory statements inside the Main block: line 133 "check_machine_ui lost its page: its Routers take no tier list any more" and line 149 "check_machine_ui gets the tier list". The earlier one is an old note never rewritten. | file read |

Protocol 08 (operation): nothing to check in code. `walkthrough.yaml` exists for all 5 pages in the navigation table
(connection_status, diagnostics, packs, session, settings) and `screens/tests/walkthrough_format.test.ts` validates them;
`ui/docs/evidence/` holds 4 screenshots from early walkthroughs (see D-keep-3).

Level-2 fixes that phase 2 could do (text only): repair the three YAML-invalid blocks (B-1..B-3), fold B-8 extra blocks and the
B-7 duplicate into the one block each unit may have, rewrite EVIDENCE entries into the four required keys, add `written_at`
to NOTES, rename ids to `<workflow>-EXP-<n>` (keep a `derived_from` to the old id), refresh `last_updated_*`, and bring
choose_session / connect_engine / screens blocks in step with U-013..U-017. Number of blocks touched: 17.

---

## 3. Contract match (api_contract 2.3.0, data_schema 2.3.0)

Scope of what I could verify by reading: endpoint table, error codes, shared_values copies, version tags, the `user_settings`
shape. I did not diff every one of the ~124 types field by field (the eight `contract_conformance.test.ts` files do that against the
YAML at test time and all pass; `scaffold_ui` has none and does not call a contract point by itself).

Endpoints with `called_by: external` (28):

| Contract point | In ui code | Note |
|---|---|---|
| `GET /audio/devices`, `POST /audio/probe` | `choose_session/configs.ts` | ok |
| `POST /machine/assess`, `GET /machine/profile` | `check_machine_ui/configs.ts` | ok |
| `GET /packs/languages` | `choose_session` | ok |
| `GET /packs`, `/packs/verify`, `/packs/import`, `/packs/upload`, `/packs/remove`, `/packs/licenses` | `manage_packs_ui/configs.ts` (import path used by the desktop dialog route) | ok |
| `GET /settings`, `PUT /settings` | `manage_settings_ui` | ok; the 12 `user_settings` keys match the adapter and the entity |
| `POST /diagnostics/export`, `GET /diagnostics/download` | `export_diagnostics_ui` | ok |
| `GET /session/current`, `POST /session/start`, `/session/stop`, `/session/lane` | `choose_session`, `connect_engine` | ok |
| `WS /ws/subtitles`, `WS-MSG render_ack`, `POST /clock/probe`, `GET /subtitles/transcript` | `connect_engine` | ok |
| `pick_pack_archive`, `pick_save_path`, `open_system_settings` (js_bridge) | `native_dialogs_ui` | ok |
| `GET /machine/hardware`, `PUT /machine/tier`, `GET /glossary`, `PUT /glossary` | **not in any Configs** | declared external but ui no longer calls them; the contract itself says so (clarified 16/11). Not a defect. Only comments (`check_machine_ui/services.ts:22`) and test fakes (`src/tests/main_u003.test.tsx:175-182` serves `GET/PUT /glossary`; `scaffold_ui/tests/adapters.test.ts:52` uses `/glossary` as a sample path). |

No path in code is absent from the contract (all 21 paths in the Configs are declared). Error codes: the 11 codes of `error_codes` are
in `shared/messages.ts`, `shared/results.ts` and both text tables (`texts_vi.ts`, `texts_en.ts`) one for one.

| # | Where | Finding |
|---|---|---|
| C-1 | `choose_session/configs.ts:83`, `connect_engine/configs.ts:6`, `manage_settings_ui/configs.ts:30`, `connect_engine/configs.ts:60` | The copies of `max_lanes`, `subtitle_font_scale_range` and `subtitle_stream_close_codes` are compared with the YAML by tests (ok) but they live **in the workflow Configs**, while the contract (data_schema.yaml line 537) says "trong `ui/src/configs`". `ui/src/configs/layer_configs.ts` holds none of them. `max_lanes` is copied twice (`choose_session` and `connect_engine`) and both tests would need to agree. Documentation mismatch between contract text and code, not a behaviour issue → report to the Orchestrator. |
| C-2 | `[CONTRACT]` tags in Configs | Version labels are stale: `check_machine_ui` pins `api_contract v1.3.0`; `connect_engine`, `export_diagnostics_ui`, `manage_packs_ui` pin `v1.2.0`; `choose_session`, `manage_settings_ui` pin `v2.0.0`; only the `max_lanes` tags say `v2.3.0`. The layer is on 2.3.0 (no shape changed in these endpoints since, per changelog), so the labels are out of date, not wrong (I6.1 asks to "trỏ đúng phiên bản hiện hành"). Text only. |
| C-3 | `docs/i1_decomposition.md:3` | Heads the table "bản 1.2.0" (see A-8). |
| C-4 | workflow status | The contract says 20/20 workflows `đã_hoàn_thiện`; the ui is outside the contract clauses, so there is no ui status to compare. The I1 table's per-page "hoàn_tất" state is stale in one row (`subtitles_only`) only. |

No field sent across a boundary that is not in the declared type was found by reading (`session_request`, `lane_request`,
`user_settings` write path, `render_ack`, `subscribe_request`). No real product bug found.

---

## 4. Dead code and stale tests

Findings: the dead-code scan is clean except one component. The graph (static imports from `src/main.tsx`; every non-test file in
`src` is reachable, only `src/vite-env.d.ts` is not — and it is needed by `tsc` for `import.meta`/css modules). No test helper
(`tests/*.ts` without `.test`) is orphaned (each is imported by a test). No unused design token: all 342 custom properties are
used through `var(--x)` somewhere. All 50 kit components have a production consumer except `EditableTable`. The hidden pages
(`packs`, `diagnostics`, `connection_status`) are deliberately kept (comment in `layer_configs.ts`, test `hidden_pages.test.tsx`).

Unused exported symbols that are only type or test seams (not file-level dead code, not proposed for deletion):
`LayerConfigs`, `RejectedResult`, `PackOperation`, `LaunchValues`, `LaunchResult`, `AppRootProps`, `MainLayoutProps`,
`NavigationEntry`, `DiagnosticsOperation`, `PacksOperation`, `MAX_SUMMARY_CODES`, `ListenKeyAction`, `ProbeFact`, `StartFact`,
`MicBlocked`, `startFailedOnMic`, `probeCannotOpen`, `SetupOperation`, `OperationNoticeProps` (exported, never named elsewhere);
and seams used only by tests: `cssTimeMs`, `UI_LANGUAGES`, `initialLanguage`, `fillParams`, `SocketClosure`, `AudioSource`,
`buildConversationLanes`, `FragmentHost`, `reloadWhenFragmentArrives`, `MicFacts`, `MicEvent`. Removing an `export` keyword would
change nothing at runtime; left for a later session (not file deletion).

### Deletion candidate table

Only **tracked** files (`git ls-files --error-unmatch` OK) are listed. Check (a) = reference grep over the whole repo (`git grep`,
by file name, module name and symbol, including `vite.config.ts`, `eslint.config.js`, `package.json`, the HTML entry, CSS, test
discovery `include: ['src/**/*.test.{ts,tsx}']`; no string-based import of kit components exists). Check (b) = either the rename
experiment or the import-graph unreachability.

| # | File | Why believed unused | (a) reference grep | (b) independent check | Risk |
|---|---|---|---|---|---|
| D-1 | `src/kit/components/EditableTable/EditableTable.tsx` (152 lines) | Built for the glossary page (removed U-006e). No page, layout or kit component uses it. CLAUDE.md §7 already lists it among 4 components that did not get the U-017 theme. | `git grep -w EditableTable` outside its own folder: `src/kit/index.ts:39,127` (comments), `:202-203` (the re-export), `src/tests/kit_components_u003.test.tsx:5-6,79,90-91` (its `describe('EditableTable')`, lines 78-166, 7 tests). Zero hits in `screens/`, `main.tsx`, `logic/`, configs, `package.json`, `vite.config.ts`. Same for `EditableRow` / `EditableTableProps`. | Rename `EditableTable.tsx` to `.bak` then `npx tsc --noEmit`: exactly 3 errors, all in the two places above (`kit/index.ts(202,31)`, `kit/index.ts(203,54)`, `kit_components_u003.test.tsx(151,45)`); no error in screens, main or logic. Restored (`git status --short ui` empty). The import-graph walk shows no non-test path from `main.tsx` to the file except through the `kit/index` re-export. | medium (a kit public export; needs a paired edit of `kit/index.ts` lines 39, 127, 202-203 and removal of the 7-test `describe` plus the `EditableRow` import in `kit_components_u003.test.tsx`; the file `kit_components_u003.test.tsx` itself stays) |
| D-2 | `src/kit/components/EditableTable/EditableTable.module.css` (87 lines) | Only imported by D-1. | `git grep EditableTable.module` : only `EditableTable.tsx`. Not referenced by `stylelint` glob beyond `src/**/*.css`. | Goes with D-1: deleted file D-1 leaves it with no importer (graph: sole edge is from D-1). | low (if D-1 is approved) |

If the Orchestrator approves D-1/D-2, the test arithmetic is **1628 − 7 = 1621 passed**, 98 files unchanged (no test file is deleted), 0 failures.

### Candidates examined and kept

| File(s) | Why kept |
|---|---|
| `ui/docs/evidence/*.jpg` (4 files: `session_setup-S1…`, `session_setup-S2-S6…`, `session_setup-S9…`, `subtitles_only-S1-empty`) | Referenced by nothing by name (`git grep` of the stems: no hit), and `session_setup` / `subtitles_only` are pages that no longer exist. But they are walkthrough evidence (I6 screenshots) — covered by "never delete results/notes/evidence". **keep — unsure**; Orchestrator/owner decide. |
| `src/screens/pages/{packs,diagnostics,connection_status}/**` + their tests and walkthroughs | Hidden from the menu on purpose (`enabledPages` in `layer_configs.ts`; `hidden_pages.test.tsx` proves they are kept). In the build. **keep.** |
| `src/vite-env.d.ts` | Unreachable by imports but needed by `tsc` (included through `tsconfig.json`). **keep.** |
| `src/logic/workflows/check_machine_ui` | Page removed, workflow still used (`ensureProfile`, `reassess` by `use_app_startup.ts`, `use_session_setup.ts`). **keep.** |
| Test seams listed above (`FragmentHost`…) | Used by tests; removing would change tests. **keep.** |
| `scripts/check_deps.mjs`, `.stylelintrc.json`, `eslint.config.js` | Called by `npm run lint:deps/lint:style/lint`. **keep.** |
| Tests named after sessions (`main_u003…u007b`, `kit_components_u003…u008`, `u008_*`, `u017_*`, `nav_u009`) | Each still passes and covers current behaviour (e.g. the `view=subtitles_only` tests check that an old link is ignored). None tests removed behaviour. **keep.** |
| `dist/` | Untracked build output, not touched. |

Stale-test finding (not for deletion): `src/tests/main_u003.test.tsx:175-182` keeps a fake for `GET/PUT /glossary` and a `glossary`
store that no code path calls any more; harmless leftover scaffolding inside a kept test (can be trimmed in a later session).

---

## Stop

Phase 1 is complete. Waiting for the Orchestrator's approved rows. Nothing else will be changed.
