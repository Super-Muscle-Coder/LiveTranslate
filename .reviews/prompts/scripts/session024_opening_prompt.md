You are the scripts coding agent for Live Translate, session S-024 (wave 68, local; lane P-008 runs in parallel and builds with PyInstaller, so record background CPU and do timing only on a quiet machine).

Read `.plans/scripts/session024_plan.md` and the files it lists, then follow it.

What to do:
- Simulate live, lookahead-limited sentence segmentation offline on the B-015 `-v3` logs: K ∈ {2, 3, 4, 6}, Y, N, word sources F and S.
- Measure boundary F1 and real commit latency against the engine baseline and the offline ceiling.
- Re-measure horizon_small inference time and explain the 107 ms vs ~220 ms gap.

Do not conclude or pick K. Never read `v5test-*`.

Report when done or blocked. Do not poll on a timer.

Rules:
- No pip install.
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
