# U-023 report: secondary text inside a chosen cell follows the on-selected colour

Layer ui, wave 93, local. Contract 2.8.0 untouched. Nothing was staged, committed or pushed. No git worktree.

## Cause
In `ui/src/kit/components/ChoiceToggles/ChoiceToggles.module.css`, `.hint` and `.hintHidden` (the key-hint number) set `color: var(--color-text-muted)`. `.marker` (the waiting marker) had no colour of its own, but was drawn in the hint slot. Inside `.on` the parent's `--color-on-selected` did not reach the number, so a muted dark number sat on the lapis fill (light mode).

## Fixed
1. `ChoiceToggles`: new grouped rule `.on .hint, .on .hintHidden, .on .marker { color: var(--color-on-selected) }`, placed after the base rules and before `@keyframes spin` (an earlier position failed stylelint `no-descending-specificity`). No new token and no design change.
2. Audit of the other components (nothing else needed a change):
   - `SegmentedControl`: `.selected` already uses `--color-on-selected`; `.thumb` is only a fill; the buttons have no children with their own colour.
   - `SideNav`: `.active` and `.iconActive` already use `--color-on-selected`; `.label` sets no colour and inherits.
   - `Select`: uses `--color-surface-option-selected`, a different token, not the lapis fill; not in scope.

## Contrast (asserted by the test, both modes, threshold 4.5:1)
| Mode | Text token | Fill token | Values | Result |
|---|---|---|---|---|
| light | `--color-on-selected` | `--color-selected-fill` | `#fffcf4` on `#3164a3` | test passes (>= 4.5) |
| dark | `--color-on-selected` | `--color-selected-fill` | `#fcfbf7` on `#2f6db5` | test passes (>= 4.5) |

The hint and marker use the same token, so the same pair applies. The report does not state the numeric ratios because they were not printed in any log.

## Tests
- New: `ui/src/tests/u023_selected_children.test.ts` (4 tests): contrast in both modes; hint, hidden hint and marker in `.on` use on-selected; a scan of ChoiceToggles, SegmentedControl and SideNav CSS that fails if a child rule of a chosen state (`.on`, `.selected`, `.active`, `.iconActive`) sets a colour other than `--color-on-selected*`.
- Full ui suite, owner's runs after my last edit: `u023_final_test_1..3.log` each show **105 files, 1718 passed, 0 failed** (baseline 1714, +4 new).
- `u023_final_lint.log` and `u023_final_stylelint.log`: header only, no errors or warnings listed. Exit codes are not recorded in the logs.
- `u023_final_build.log`: tsc and vite build finished ("built in 2.19s"), no error text.
- The `NativeCommandError` line in the test logs is PowerShell wrapping vitest's stderr, not a failure; the result lines are green.
- **Bite test** (run by me before the final edit, not in the final logs): with `.on .hint` reverted to `--color-text-muted` the new tests went red (2 failed); with `.on .marker` reverted, also red (2 failed of 4). The fix was restored each time.

## mtimes
| File | mtime (local) |
|---|---|
| `ui/src/kit/components/ChoiceToggles/ChoiceToggles.module.css` (last edited source) | 2026-11-27 08:19:56 |
| `ui/src/tests/u023_selected_children.test.ts` | 2026-11-27 08:19:50 |
| `u023_final_test_1.log` | 08:32:36 |
| `u023_final_test_2.log` | 08:33:17 |
| `u023_final_test_3.log` | 08:34:04 |
| `u023_final_lint.log` | 08:34:26 |
| `u023_final_stylelint.log` | 08:34:40 |
| `u023_final_build.log` | 08:34:54 |

All final logs are newer than the last edit.

## Not verified
- Not checked visually in the browser (light and dark, the real "RU 1" chip, the waiting marker); that is the owner's acceptance on the web build.
- Numeric contrast ratios are not recorded.
- Lint and stylelint exit codes are not in the logs.
- Earlier `u023_test_run*.log`, `u023_lint.log`, `u023_build.log` and `u023_stylelint.log` in `results/ui/` come from before the fix and are not evidence; they were kept, not deleted.
- `ui/dist` was rebuilt by the owner's `npm run build`; not inspected.
