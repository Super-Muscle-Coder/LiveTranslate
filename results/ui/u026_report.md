# U-026 report (wave 96b): logo in the side navigation

**Method: mask, not two images.** `BrandMark` is a span with `mask-image: url(livetranslate_mark_blue_128.png)` and `background-color: var(--color-brand-mark)`. The colour follows the theme (light, dark, follow Windows) with no script and no second file. Unprefixed `mask-image` works in Chromium/WebView2 (checked in the browser pane: light computes `rgb(32, 124, 199)`). No `-webkit-` prefix (stylelint standard forbids it, and Edge needs none).

## Files touched (all under `ui/**`)
- new: `src/kit/assets/livetranslate_mark_blue_128.png` (copy of the brand file; there was no assets folder in the kit, so this is the new one), `src/kit/components/BrandMark/BrandMark.tsx`, `BrandMark.module.css`, `src/tests/u026_brand_mark.test.tsx`
- changed: `src/kit/tokens/tokens.css` (+`--color-brand-mark` `#207cc7` light / `#fff` dark; +`--base-brand-mark` 2rem, `--size-brand-mark`; no existing token changed), `src/kit/components/SideNav/SideNav.tsx` + `.module.css` (`title` prop removed, `brand: ReactNode` added, `.title` rule replaced by `.brand`; no parallel path), `src/kit/components/AppShell/AppShell.tsx` + `.module.css` (new optional `hiddenBrand`, shown beside the show button while the navigation is hidden), `src/kit/index.ts` (export + checkpoint entry `kit-index-EXP-U026`), `src/screens/layouts/main_layout/MainLayout.tsx`
- No i18n change: the name `Live Translate` is a name literal, allowed by the i18n scan.

## Tests
- New (`u026_brand_mark.test.tsx`, 7 incl. 1 conditional): mark is `img` named "Live Translate" and the words are not text; nameless mark is `aria-hidden`; mark shows when navigation is hidden; token has both values; mask uses the token and a local image file; `dist/assets` holds the png (runs once `dist` was built with the mark, otherwise skipped, so it does not fail on a stale `dist`).
- Changed (none deleted), all `getByText('Live Translate')` → `getByRole('img', { name: 'Live Translate' })`, same meaning "app name is at the top of the bar":
  - `src/screens/tests/app_root.test.tsx` (line 55)
  - `src/tests/main_u003.test.tsx` (line 290)
  - `src/tests/kit_components_u006a.test.tsx` (SideNav test: `title=` → `brand=`, import `BrandMark`, lookup by name)
  - `src/tests/nav_u009.test.tsx` (`title=` → `brand=`, import `BrandMark`)
  - `src/tests/u020_selected_nav_slider.test.ts` (line 58: "title starts the row" asserted `.title` `text-align: start`; `.title` no longer exists. Now asserts `.brand` `padding-inline-start: var(--space-field)` (mark starts the row, in line with the button icons) and `.hiddenBrand` block-size = toggle size. Same intent, new element. Flagged because it is not a pure text-lookup change.)

## Screenshots (outside the repo)
`E:\LiveTranslate_work\u026_screens\`: `1_dark.jpg`, `2_light.jpg`, `3_collapsed_light.jpg`, `4_collapsed_dark.jpg` (web mode, built-in browser, theme switched via `data-theme`; engine run with a throwaway data root `E:\LiveTranslate_work\u026_data`, stopped afterwards). Mark is blue in light, white in dark, visible when collapsed.

## Final check ×3 (`NO_COLOR=1`, last source edit 09:3x, last build log mtime 09:36:35)
Run 1, 2, 3: test 1730 passed (1730), lint, lint:style, lint:deps, build all exit 0. Logs `results/ui/u026_check_<step>_<n>.log`. An earlier ×3 that failed one test (`u020`, above) was kept, not overwritten, in `results/ui/u026_superseded/`.

**`ui/dist` hash** (same method as U-025): `38a795be9ff8b301d133ddc8ce0266b0248a531c2e2568b209d30286f945c3ff`, identical after all three builds.

## Not checked
- Installed app / desktop shell (WebView2) not opened, per plan.
- Follow-Windows theme only through `data-theme`, not by changing the OS setting.
- Drawer mode (very narrow window): `hiddenBrand` is shown there too, not looked at.
- Engine tests not run.
- Layout change beyond the head: the hidden-navigation mark is a small addition in `AppShell` (needed for "logo shows when collapsed", since collapsing slides the whole bar out); the plan said to stop if the layout changed beyond the head, so please confirm this reading.

## Fix after owner review (28/11)
Owner decision: keep the logo in the side navigation; remove the logo beside the menu button while the navigation is hidden (it scrolled with the page and floated over the content).
- **Removed `hiddenBrand` completely:** the prop and its use in `AppShell.tsx`, the `.hiddenBrand` rule in `AppShell.module.css`, the call site in `MainLayout.tsx`, and its test in `u026_brand_mark.test.tsx` (the test "mark is still shown when the navigation is hidden"; unused imports `AppShell`, `fireEvent` dropped). `AppShell.tsx` and `AppShell.module.css` now have no diff against git, so the hidden layout is exactly as before U-026: only the menu button.
- **`u020_selected_nav_slider.test.ts`:** the `.hiddenBrand` block-size check is dropped; the `.brand` `padding-inline-start` check stays.
- **Checkpoint** `kit-index-EXP-U026` in `kit/index.ts` updated (no `hiddenBrand`; notes the removal).
- **Nothing else floats over the page:** in the collapsed state, scrolled, the only `position: fixed` element in the DOM is the menu button (`_outerToggle`), checked by script in light and dark.
- **Screenshots** (old ones kept): `E:\LiveTranslate_work\u026_screens\5_collapsed_light_scrolled.jpg`, `6_collapsed_dark_scrolled.jpg`. The page was made scrollable for the shot by adding a 2000 px spacer in the browser (not in the code), scrolled 300 px.
- **Final check ×3** (`NO_COLOR=1`, logs `results/ui/u026_fix_<step>_<n>.log`, last build log mtime 10:04:48 after the last edit): test 1729 passed (1729) in each run (one fewer than before: the removed test), lint, lint:style, lint:deps, build all exit 0.
- **`ui/dist` hash:** `e7b5eb23e3836de644d530d1d41e9eeb0447e25d7389cf6e338e3ea6e5b2e66e`, identical after all three builds.
- **Not checked:** as before (installed app, OS follow-Windows theme); drawer mode no longer has a floating logo because the code is gone.
