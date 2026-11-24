You are the bench coding agent for Live Translate, session B-020 (wave 80, local, one lane). This session runs the A2 test sets exactly once.

Read `.plans/bench/session022_plan.md` and everything it lists, then follow it.

Steps:
1. Build 8 orders for the 4 `v5test-*-longform-v3` sets, flag off and flag on. Copy them from the dev orders and change only the data path and the prefix.
2. Diff each order against its dev order.
3. Run the 8 runs once each on a quiet machine.
4. Score them with `bench longform-score`.

Report aggregate numbers only. Never print or quote any test-set text. Do not re-run a run because of its result. Do not decide pass/fail. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite any log.
