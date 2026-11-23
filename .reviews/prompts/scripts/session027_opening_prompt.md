You are the survey coding agent for Live Translate, session S-025b (wave 79, local, one lane). This session re-scores the A2 gate from the B-019b logs.

Read `.plans/scripts/session027_plan.md` and everything it lists, then follow it.

Steps:
1. Fix the two red guard tests by changing the string in `s025_tables.py`, not the tests.
2. Re-score the gate with the S-025 code: B-019b is the flag-on side, B-015v3 the flag-off side, against the locked thresholds.
3. Compare the results with the s026 prediction and with B-019.
4. Count the forced-cut confirmations (V2).

Run the tests three times after your last code edit; they must show 0 failed. Do not change thresholds or parameters, and never read the test sets. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
