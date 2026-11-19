# Audit P-007 (4.0.1 installer, U-017 theme) — 19/11/2026

**Conclusion: PASS with notes. 4.0.1 is the build to deliver.**

## Result

- **Installer:** `E:\LiveTranslate_build\p002\LiveTranslate-Setup-9f9f53e-20261119-2.exe`, 1 629 005 342 B.
- **SHA-256:** `b9bf99e623c886dbc4478501612d4198a2c82bc2605942fd7083fcf4e365b361`.
- **BUILD_INFO:** `app_version=4.0.1`, `dirty_tree=false`, 7 packs with the same SHA-256 as in P-006.

## Checks

- **unittest packaging:** 135 OK ×3.
- **Smoke app:** PASSED.
- **Smoke installer:** the first run of the new exe failed (3 uninstallers). Evidence was kept under new names. After that, 3 consecutive clean runs passed.
- **Overinstall from 4.0.0:**
  - one uninstall entry, version 4.0.1;
  - 7 packs present;
  - vi→en translation works;
  - uninstall is clean.

  One FAIL came from the agent's own hash method. A file-by-file comparison against the repo `ui/dist` shows the files are identical, so the FAIL is accepted as a test-method artefact.
- **Step 6, visual check:** done by the owner on 19/11. He installed 4.0.1 over his 4.0.0 and confirmed the U-017 theme is shown.

## Notes

1. **First-run installer failure, 4th time** (after P-003, P-004 and P-006): two Setup starts stop partway, and a rerun is clean. Cause unknown. It goes on ITM's test sheet: if the first install fails, run the installer again.
2. **Stale UI risk.** `build_installer.py` reused an old `ui/dist` because it judged it "newer than sources". This time the content was identical (dist hash `4031b8cb…` in both builds). The agent deleted the ignored `ui/dist` and rebuilt. To do in v5: release builds must always run `npm run build`.
3. **Wording error in the plan, Orchestrator's fault.** "page light" meant the page light source, not a light page. The agent asked instead of guessing, which was correct.
4. **Leftover exe.** The first exe (`…-20261119.exe`, SHA `dd00a060…`) was not used and may be deleted.
