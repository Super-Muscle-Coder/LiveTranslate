# U-022 report (ui, wave 87)

**Baseline (before edits):** 104 files, 1713 passed (`u022_baseline.log`).

## N8: button "Mở trang Gói ngôn ngữ"
- Static trace: the button and its target already work (goTo(settings, settingsAdvanced) opens Advanced; SettingsPage reads requestedSection; the existing u014 tests pass). It shows only when (a) no recognition pack is installed or (b) Start was refused with ERR_PACK_MISSING. Neither happens in a normal install (packs ship with the app; the UI only offers installed languages), so it "never" appears. The Packs page is not re-enabled; no navigation change.
- Fix: also show it when Start is refused with ERR_PACK_INVALID (damaged pack; Settings > Advanced is where packs are verified). Change: `SessionPage.tsx` (one condition). New test in `u014_items.test.tsx` (button appears, click goes to settings + advanced).
- Bite: removing the ERR_PACK_INVALID condition makes the new test red (1 failed / 4 passed, `u022_bite.log`); restored.
- Not a hint-text fallback: the button route works without restructuring.

## N9: u007b_listen Space test
20 consecutive runs of the file: 20/20 green, 16 tests each, 0 red (`u022_n9_runs.log`). No change made. Caveat: I could not verify that other lanes were idle during the runs.

## Tests
Full ui tests x3: 1714 passed each (`u022_test_run1..3.log`). Lint exit 0, build exit 0 (`u022_lint.log`, `u022_build.log`).

## Not checked
Real engine / real browser (no run showing the button with a real damaged pack); lane idleness during the N9 runs; npm run lint:deps / lint:style separately.
