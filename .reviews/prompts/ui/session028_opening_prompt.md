You are the ui coding agent for Live Translate, session U-021 (wave 86, local, one lane). This is a small session.

Read `.plans/ui/session028_plan.md`, then follow it. Two fixes:

1. When a session starts and the block folds, the fold rows flash. In `use_block_morph.ts`, the rows' fade-out ends at about 150 ms with `fill: 'backwards'`, so they snap back to opacity 1 while the fold is still collapsing (until about 380 ms). Keep them at opacity 0 until the fold has finished. Clean up correctly on reversal and at the end. Check the other compact-direction animations for the same gap.
2. Move the separator line under the navigation header down a little, using a spacing token, so the collapse button's hover background and focus ring never touch it. Keep the approved button size and alignment.

Add the tests and two bite tests. Run the full ui tests three times, lint and build after your last edit. Then stop for the owner.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
