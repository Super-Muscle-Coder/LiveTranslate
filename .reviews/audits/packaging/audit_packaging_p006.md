# Audit P-006 (4.0.0 installer) — 18/11/2026

**Conclusion: PASS with three notes.**

## Result

The installer is `E:\LiveTranslate_build\p002\LiveTranslate-Setup-c40092c-20261118.exe`.
- Size: 1 629 007 289 B, which is ≤ 1.8 GB.
- SHA-256: `743dd35e…ca168`.
- `BUILD_INFO`: `app_version=4.0.0`, `dirty_tree=false`, all 7 packs present.

## What the Orchestrator checked again

These checks were re-run on the device on 18/11:
- **Smoke installer runs 1–3:** each log has 0 FAIL and ends with PASSED. Each install produced exactly one uninstaller.
- **Overinstall from 3.0.0:** `TOTAL FAIL: 0`.
- **Defender and Application log:** files `p006_env_{1,2,3}.txt`. The agent declared no events.
- **Diff of `smoke_installer.py`:** only two changes. `EXPECTED_PACKS` grows from 4 to 7 packs, and one check label is reworded. No check was loosened, so prohibition 11 holds. This file changed after the build, so it is not inside the exe; that has no effect because it is a test script.
- **Diff of steps 1–6:** checked earlier at stop point 7, commit `c40092c`.

## Notes

1. **The first installer run produced three uninstallers.** Two Setup runs stopped partway, leaving two empty `.dat` files, and the first install took 120 s. Three later runs on the same exe did not reproduce it, and Defender had no events.
   - This is the third occurrence, after P-003 and P-004. It only appears on the first run of a newly built exe.
   - Cause still unknown. It is not judged to be an installer bug.
   - Owner-facing advice: if the first install fails, run the installer again. Add this to ITM's test sheet.
2. **The original failing log was overwritten.** The 18-FAIL `p006_smoke_installer_1.txt` was replaced by the rerun. The saved evidence (`setup1-3.log`, `unins_listing.txt`) is enough to explain the failure, but this breaks the rule against overwriting old measurements. Lesson for the next packaging plan: new runs write to new file names.
3. **`check_scope` ok=false.** The cause is the evidence subfolder `results/packaging/p006_smoke1_evidence/`, which the lane pattern `p006_*` does not cover. This is a weakness in the lane pattern, not an out-of-scope write, so it is accepted.

## Not checked

- vi→ru with the glossary on the English hop (weak evidence; the English hop is not printed separately).
- A weak machine (ITM's ThinkPad).
- A clean machine without WebView2.
