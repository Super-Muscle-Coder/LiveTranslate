You are the ui coding agent for Live Translate, session U-022 (wave 87, local; lanes B-021, P-009 and S-028 run in parallel). This is a small session.

Read `.plans/ui/session029_plan.md`, then follow it. Two tasks:
1. The "open the Language packs page" button on the session page never shows. Find why. Make it appear when packs are missing and take the user to Settings › Advanced at the packs section. If that is not possible without restructuring navigation, replace it with a text hint.
2. Run the `u007b_listen` Space test 20 times in a row while no other lane is building or measuring. If it ever fails, make it deterministic without loosening expectations.

Do not move logic out of `screens`. Run the full ui tests three times, lint and build after your last edit. Report when done.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
