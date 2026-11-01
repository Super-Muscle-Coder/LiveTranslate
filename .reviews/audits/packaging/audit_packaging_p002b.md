# Audit P-002b — fix C1, C2, F1, F2 of audit P-002

Orchestrator, 01/11/2026. Verdict: **Đạt** (passed). Conditions C1 and C2 of `audit_packaging_p002.md` are closed.

## Evidence reviewed (agent report = testimony)
- `packaging/installer/LiveTranslate.iss` read in full at the relevant parts (lines 142-260, 290-300, 390-480).
- `results/packaging/p002_report.md` section "P-002b".
- Not re-run by Orchestrator: the 117 unittest ×3, ISCC mini-installer tests, smoke 77/0 (Windows + ISCC + 1 GB packs; Orchestrator has no Windows shell this session). Owner can re-run `py -3.11 -m unittest discover -s packaging/tests` once.

## C2 — source review (the critical one)
- `DataRootIsAcceptable`: non-empty dir without marker is rejected; the `packs\`/`settings.json` heuristic is gone. Default root always accepted. Correct.
- `ComputeCreatedFlag` is evaluated at startup (line 294) before the installer touches the dir: new/empty → `1`, else `0`. Re-install keeps the existing marker. Correct.
- `MarkerCreatedFlag`: missing line or unknown value → `0` (fail-safe, never delete). Correct.
- Uninstall: no marker → keep; `1` → silent delete / GUI ask default Yes; `0` → silent keep / GUI ask default **No**; `/KEEPDATA` always keeps. Matches plan.
- Accepted residual: an empty pre-existing dir chosen via `/DataRoot` gets flag `1` and is removed on uninstall (it held nothing of the user's at install time). Acceptable.

## C1
- Real build hit the mixed case (14.38 + 14.52) and unified to System32 14.52.37025.0, signature Valid, recorded in BUILD_INFO; stop path if no consistent set. 7/7 mutants reported caught. Accepted.

## Observations (no condition)
- O1: smoke run 1 failed on the agent's own new check (Inno also removes empty parent dir it created); the check was corrected and run 2 = 77/0. Both JSON kept. The correction is plausible (documented Inno behaviour), not a threshold relaxation.
- O2: the `created_by_installer=0` path on the **real default root** is only source-checked. It will be exercised for real when the owner installs the release build on the dev machine (which already has `%LOCALAPPDATA%\LiveTranslate`): added to owner's short manual check — after install, open `%LOCALAPPDATA%\LiveTranslate\.lt_data_root` and confirm `created_by_installer=0`; uninstall from Settings and confirm the prompt defaults to "No" and data stays.
- O3: F3 still holds — test build used `--from-head --reuse-ui-dist`; not a release build.
