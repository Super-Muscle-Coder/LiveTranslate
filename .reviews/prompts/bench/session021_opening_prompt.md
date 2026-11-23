You are the bench coding agent for Live Translate, session B-019b (wave 78, local, one lane). This session re-measures the A2 gate after E-029.

Read `.plans/bench/session021_plan.md` and everything it lists, then follow it.

Repeat the B-019 flag-on runs exactly: the 4 `v5dev-*-longform-v3` sets, one run each, on a quiet machine.
- If `Get-Counter` fails, retry it once.
- Confirm that the forced-cut confirmation (V2) fires on en.
- Record RAM, priority and log paths.
- Score each run with `bench longform-score`, and table the results next to B-015v3 and B-019.

Do not decide pass/fail. Never touch `v5test-*`. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite any log, including your own.
