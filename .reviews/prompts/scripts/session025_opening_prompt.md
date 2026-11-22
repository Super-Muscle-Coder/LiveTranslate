You are the survey coding agent for Live Translate, session S-025 (wave 75, local, one lane). This session scores the A2 gate from the B-019 logs.

Read `.plans/scripts/session025_plan.md` and everything it lists, then follow it.

Reuse the S-024 code in `scripts/punct_survey/` to compute, for the 4 flag-on B-019 runs and the 4 flag-off B-015v3 runs:
- text-level boundary F1;
- finalisation latency in the two pause groups;
- fragmentation;
- clip-level chrF++ against FLORES;
- flicker;
- punct p95.

Then fill the G1–G11 gate table with the locked thresholds from `.plans/v5/lock_a2_v5.md`. Do not change thresholds, do not tune parameters, and never read `v5test-*`. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
