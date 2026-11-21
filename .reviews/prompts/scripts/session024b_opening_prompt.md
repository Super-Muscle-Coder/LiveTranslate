You are the scripts coding agent for Live Translate, session S-024b (wave 69, local, one lane).

Read `.reviews/audits/scripts/audit_wave68.md`, then the section "Bổ sung 21/11: S-024b" at the end of `.plans/scripts/session024_plan.md`, and follow it.

Task: re-run the S-024 simulation with a model-confirmed pause rule. Grid: θ, `Y_max`, K, and sources F/S. Report pooled and Vietnamese F1, p50/p95 latency for both silence groups, and the share of pauses that wait until `Y_max`. Write `results/survey/s024b_report.md`.

Do not conclude or pick parameters. Never read `v5test-*`.

Report when done or blocked. Do not poll on a timer.

Rules:
- No pip install.
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
