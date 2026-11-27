You are the ui coding agent for Live Translate, session U-023 (wave 93, local, one lane). This is a small session.

Read `.plans/ui/session030_plan.md`, then follow it.

In light mode, the selected conversation lane chip has a lapis fill and white language code, but its key-hint number stays muted dark and disappears. The cause is in `ChoiceToggles.module.css`: `.hint` sets `color: var(--color-text-muted)`, so it never picks up `.on`'s `--color-on-selected`.

1. Fix the hint and the waiting marker inside `.on` (≥ 4.5:1 on the selected fill, both modes).
2. Check `SegmentedControl` and `SideNav` for child elements with their own colour inside a selected fill, and fix those too.
3. Add contrast and CSS-rule tests plus a bite test.

Run the full ui tests three times, lint and build after your last edit. Then stop for the owner.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
