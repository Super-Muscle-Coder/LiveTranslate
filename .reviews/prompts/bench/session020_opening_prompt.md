You are the bench coding agent for Live Translate, session B-019 (wave 74, local, one lane). This session measures the A2 gate on the real engine.

Read `.plans/bench/session020_plan.md` and everything it lists, then follow it.

Steps:
1. Update the bench contract version pins to 2.7.0.
2. Find how to run `bench run` with `sentence_assembly` on and the punct pack loaded, without changing the contract or `engine/`. Prove it on one short dev clip. Stop and report if that is not possible.
3. Do the quick flag-off check on 2 vi clips against the B-015v3 log. Then run the 4 `v5dev-*-longform-v3` sets with the flag on, one run each, on a quiet machine. The flag-off baseline is the existing B-015v3 runs; do not re-run them. Record background CPU, peak RAM, and the log paths.
4. Score each run with `bench longform-score`.

Do not decide pass/fail; S-025 computes the gate metrics from your logs. Never touch `v5test-*`. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
