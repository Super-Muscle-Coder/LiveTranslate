# P-007 — Installer 4.0.1 (U-017 visual theme)

Layer: packaging · Wave 58 (local, one lane) · Contract 2.3.0 unchanged · Written 19/11/2026 by the Orchestrator.

## Why

U-017 changed the UI theme after the audited 4.0.0 build (`c40092c`), and the owner tested it in web mode and approved it. ITM must receive a build with the new UI under its own version number.

## Scope

- `engine/configs/engine.toml`: `app_version = "4.0.1"`.
- Rebuild the release installer from the current clean `master`. The pack set is unchanged: `E:\LiveTranslate_models\packs_release_v4\` (7 zips, SHA-256 as in `results/packaging/p006_report.md`).
- Nothing else changes: no code, no `.iss` text, no packs.

## Steps

1. Set `app_version` to 4.0.1. Run `unittest discover packaging\tests` ×3, all OK.
2. **STOP** for the owner to commit (`CAC:`), push, confirm `git status --short` is empty, and take the `check_scope` snapshot.
3. Build with `build_installer.py --release`. `ui/dist` must be rebuilt by the build (`npm run build`). Check:
   - `BUILD_INFO`: `app_version=4.0.1`, `dirty_tree=false`, all 7 packs;
   - installer size ≤ 1.8 GB;
   - record its SHA-256.
4. Smoke app ×1, then smoke installer ×3 on the same exe.
   - If the first installer run of the new exe fails with several uninstallers (known issue, P-003/P-004/P-006), keep its log under a **new file name** and continue with 3 more runs. Do not overwrite any log.
   - Pass = 3 consecutive clean runs.
5. Overinstall from 4.0.0 (`E:\LiveTranslate_build\p002\LiveTranslate-Setup-c40092c-20261118.exe`):
   - one uninstall entry, `DisplayVersion` 4.0.1;
   - 7 packs present;
   - app starts;
   - one translation (vi→en) works;
   - clean uninstall.
6. Visual check: start the installed app once and confirm the new theme is shown (the page light and ivory lines). Describe it in text only.
7. Report `results/packaging/p007_report.md`, then checkpoint.

## Rules

- **No screenshots are committed.** Images are ignored by git in `results/` (`.gitignore`); keep them local if any.
- Every run writes to a new log file name (`p007_<step>_<n>.txt`). Never overwrite a log.
- Never `git add/commit/push`. No `git worktree`. Do not kill processes by name.
- Do not touch the owner's real `%LOCALAPPDATA%\LiveTranslate`.

## Stop and report

- Any smoke failure that repeats.
- Size > 1.8 GB.
- The app does not show the new theme.

## Allowed paths

`packaging/**`, `engine/configs/engine.toml`, `results/packaging/p007_*` and its subfolders.
