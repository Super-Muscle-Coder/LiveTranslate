# Plan P-005 — packaging, ON THE MACHINE (installer 3.0.0)

Orchestrator v3, 15/11/2026 · v1.0 · Contract 2.2.0 · Lane P-005 (`.plans/lanes/wave42.toml`) · ~2-4 h. **Open when:** B-010 audited Pass; `git status --short` empty; snapshot taken; no real Live Translate installed (uninstall if present); ≥ 5 GB free; Inno Setup present; `E:\LiveTranslate_models\packs_v3\` has the four zips from B-010. Read first: `CLAUDE.md` (2, 4, 5, 6, 9), `.plans/packaging/p004_plan.md`, `results/packaging/p004_report.md`, `results/bench/b010_report.md`, `.plans/v3/s5_results.md`.

## Why
v3 passed S5 (Lock A/B → 3.0.0 "non-inferior with targeted fixes"). Ship it: engine with E-020, translation pack `mt-envit5-1.1.0` carrying the v3 glossary as its default. Contract, ui and installer logic unchanged.

## Work
1. **Version:** set `app_version = "3.0.0"` in `engine/configs/engine.toml` (the only engine line this lane may touch; `engine_version` unchanged). Grep `packaging/` and `engine/tests` for tests pinning `2.0.0` as the app version; update only those that pin the release number, and list them.
2. **Static checks:** `py -3.11 -m unittest discover packaging\tests` x3 green.
3. **Commit stop:** stop and report "done with 1-2, waiting for commit" with the file list; the owner commits `CAC:`, pushes, `git status --short` empty, re-snapshots, then tells you to continue.
4. **Build `--release`** from the clean tree: `py -3.11 packaging\build_installer.py --release --packs-dir E:\LiveTranslate_models\packs_v3` with `--out E:\LiveTranslate_build\p002` (same folder as before; `index.jsonl` append only). Expect `app_version=3.0.0`, `dirty_tree=false`, fresh `ui_dist`, 4 packs with **mt-envit5 1.1.0**, size ~1.07 GB (warn if > 1.3 GB), SHA-256 in the report.
5. **Smoke:** `smoke_installer.py app` PASSED; `smoke_installer.py installer --clean-work` 3 times in a row, raw logs `results/packaging/p005_smoke_installer_{1,2,3}.txt`; 3/3 PASSED (the P-003/P-004 first-run FAIL: if it happens, stop, keep `unins000.dat` and `setup*.log`, report).
6. **Upgrade from 2.0.0** (`E:\LiveTranslate_build\p002\LiveTranslate-Setup-1373a82-20261109.exe`): install 2.0.0 into a test folder with a test `/DataRoot`, upgrade with the new installer (silent), check: one uninstall entry; `LiveTranslate.exe` starts; the installed pack list shows `mt-envit5` **1.1.0** and not 1.0.0; a translation through the running app (or `engine replay`/`translate-text` from the installed copy) returns a result; then uninstall. If a check needs new smoke code, keep it small with a test.
7. **Glossary in the installed app:** on a fresh install (step 5 work dir is fine), translate two vi→en test sentences that contain a glossary term from the pack (pick from the dev-set term list in `score_meta`, not the test set) and confirm the term's target form appears. Paste source ids and output.

## Deliver
`results/packaging/p005_report.md`: one-line conclusion; version change and tests touched; installer path + SHA-256 + size; `BUILD_INFO` (key fields, pack versions, `ui_dist` source); smoke app; smoke installer x3; upgrade from 2.0.0; glossary check; unittest x3; `check_scope`; **not checked** (installer windows by eye, AVG, minimum machine). No `git add/commit/push`.

## Do not
Write outside `packaging/**`, `results/packaging/p005_*` and the one line of `engine/configs/engine.toml`. No contract, ui, bench, other engine changes. No deletes outside `build_guard.safe_remove`; **no `taskkill /IM`**; no signing; no downloads beyond what `build_installer.py` already does.

## Stop and report when
Tree dirty at open; packs_v3 missing or not 1.1.0; ISCC missing; any smoke FAIL; installer > 1.3 GB; upgrade leaves 1.0.0 or two uninstall entries; glossary term not applied.
