You are the survey coding agent for Live Translate, session S-027 (wave 81, local, one lane). This session scores the A2 gate on the test sets, once.

Read `.plans/scripts/session028_plan.md` and everything it lists, then follow it.

Steps:
1. Add one explicit opt-in flag that lets the scorer read the test sets. Keep the guards blocking them when the flag is not set, and test the opt-in with fake data only.
2. Run the tests three times.
3. Score the B-020 runs once with the S-025b code against the locked test thresholds:
   - G1 ≥ 0.58;
   - G2 ≥ 0.45;
   - G4 and G5 as on dev;
   - G7 not lower.

Report aggregate numbers only. Never print test-set text. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
