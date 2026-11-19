# Audit U-017 (ui, visual theme: depth, light, lines) — 19/11/2026

**Conclusion: PASS with notes.**

## Process
1. **Phase A.** The agent produced 3 directions. The owner rejected all three: the problem was flat surfaces, not hue.
2. **A2.** References from 6 real products, then a tuner page. The owner tuned it by hand for about 30 minutes. Result: smoke black → navy light at the top left, ivory lines, rim and shadow, status style (b).
3. **Phase B.** The agent applied the tuned values to tokens and component CSS. Rim uses 3 fixed levels; no JS.

## Checks re-run by the Orchestrator
- **ui tests:** the owner ran them on Windows, 1628 passed, 98 files (19/11 14:04). The agent declared 1628 ×3; 1573 old plus 55 new.
- **Contrast:** recomputed independently on the tuner values. Found 5 failing control outlines and corrected them: `--color-line-control` 0.40.
- **Screenshots:** viewed the real-app screenshots for Settings, mic blocked and Session at 1366×768, before and after.
- **No raw colour in component CSS:** test `u017_no_raw_colors`, bite confirmed (the agent injected a raw hex and the test failed).

## Notes
1. **Grain removed.** It was too expensive per frame. Variants tried:
   - (a) `mix-blend-mode`: up to 44 frames > 32 ms;
   - (b) plain opacity;
   - (d) `will-change`: blocked by `motion_budget.test.ts` (U-006c); this test was not changed;
   - (e) noise in the body background stack: median 23 vs 8.5 slow frames.

   All measured interleaved. Consequence: the light zone may show slight banding, and it is about 3/255 darker than the approved image. The owner can raise the light core one step; muted text has headroom at 5.17:1.
2. **Values changed to meet AA** (raised, never loosened):
   - progress-track outline on the page: alpha 0.66;
   - `--color-text-muted`: `#cccbc6`;
   - `--base-light-core`: `#374f74`, the brightness compensation.
3. **`Notice` is now `display: flex` + `gap`** so the icon sits next to the text. This is an internal layout change; under the plan the agent should have stopped and asked. Accepted: style (b) was approved, and the screenshots show no overflow or shift.
4. **Small additions to the kit:**
   - `rim` prop on `Card` and `DataTable`;
   - 3 glyphs: info, success, error;
   - `--color-accent-hover` and `--color-accent-busy`.
5. **Owner decision:** the subtitle panel stays default `system`. Not changed.
6. **Not themed separately:** `EditableTable`, `DropdownChecklist`, `ConfirmDialog`, `AlertDialog`. They pick up the new tokens but have no own rim or shadow. Possible later work.
7. **Screenshots from before the grain was removed.** The other screens and the vi set were shot while the grain was still there; only the background differs. The 10 final screenshots are in `results/ui/u017_shots/after_final/`.
8. **Leftover on disk.** `%TEMP%\u017_before_build` holds a junction to `ui\node_modules`. Remove the junction with `rmdir` first.
9. **Lesson.** Contrast for a lit background must be sampled at the brightest patch. The agent's first report sampled 22 px below the peak and missed two failing pairs.
