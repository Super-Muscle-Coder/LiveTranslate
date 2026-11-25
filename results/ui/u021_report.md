# U-021 report

## Fix 1: flash when the block folds
`use_block_morph.ts`: the fade of the folded rows now uses `fill: 'both'` (new `hold` flag of `go`). Reason: the compact CSS gives the rows no opacity, and `foldInner` is held visible until 380 ms, so with `backwards` the rows returned to opacity 1 at 150 ms and flashed until the fold ended. `both` is the smallest change (no token or timing change, opening untouched). Held animations are tracked in a WeakSet; they are cancelled when the motion ends (same generation) and with all the others on a reversal/unmount (`running` list), so no opacity stays hung when the block opens.

Other animations of the closing branch: extras (CSS compact: opacity 0, visibility hidden, absolute: safe); `foldInner` visibility (covers 0..fold end: safe); fold grid rows (ends at 0fr = CSS); slot slides, Start/Stop glyph fade and `enter` parts (end on their CSS state: safe). No other gap.

## Fix 2: line under the nav head
`SideNav.module.css` `.head`: `padding-block-end` `--space-sm` -> `--space-md` (tokens). Button size, top and alignment untouched.

## Tests
New `src/tests/u021_fold_flash_rule.test.ts` (7). Full ui: 104 files, 1712 passed, x3 (runs 1-3 logs). Lint 0 warnings; build OK.
Bites (both failed as expected, then restored): fill back to `'backwards'` -> rows test failed; padding back to `--space-sm` -> line test failed.

## Files / time
Logs in `results/ui/u021_*.log` (new, all later than the last edit; see mtimes in the session output).

## Not checked
Not seen in a browser/web build: the flash is gone and the line/hover gap look right (the owner is to check). The 12 px threshold in the line test is a geometric estimate (ring <= 4 px), not measured.

## U-021 round 2 (separator redo)
Owner finding: with border-box, `padding-block-end` inside `.head` (min-block-size = toggle) did not move the line and shrank the content box, lifting the title ~4 px against the button. Reverted.

`SideNav.module.css` `.head`: no padding-block, no border, no min-block-size; `block-size: var(--size-nav-toggle)`, so the row is exactly one button high with the title centred in it (title start-aligned; button size, top and alignment with the expand button untouched). The line is `.head::after` (absolute, `inset-block-start: calc(100% + var(--head-rule-gap))`, `border-block-start` = rule token, lapis light / white dark unchanged). `--head-rule-gap = calc(var(--border-width-focus) * 2 + var(--space-xs))` (outline width + offset + small token = 8 px). `margin-block-end = gap + rule width + --space-sm`, so the page buttons below move down by gap + line (the old space-sm stays).

Tests: `u021_fold_flash_rule.test.ts` line section replaced by geometric checks from the tokens ((a) title centre = button centre, (b) line top >= button bottom + outline + offset + space-xs, (c) button top unchanged, plus margin pushes content down); `u020_selected_nav_slider.test.ts` updated to the new selectors (`.head` block-size, `.head::after` border). Bites, both failed as required: padding-block-end put back -> (a) failed; gap 0 -> (b) failed; file restored afterwards.
Full ui x3: 104 files, 1713 passed each; lint 0; build OK.

mtimes (2026-11-25): SideNav.module.css 15:12:48 (last edit = bite restore); u020 test and u021 test 15:12:17; logs `u021r2_test_run1..3.log` 15:13:37, 15:14:24, 15:15:10; `u021r2_lint.log` 15:15:13; `u021r2_build.log` 15:15:48.

Not checked: not seen in a browser. The tests read CSS/tokens, not real layout, so (a)-(b) restate the stylesheet's arithmetic; the owner's visual check is the real proof.
