You are the engine coding agent for Live Translate, session E-024 (wave 66, local; lane S-023 runs in parallel).

Read `.plans/engine/session034_plan.md` and the files it lists, then follow it. The task is D-6: a two-hop translation returns 422 `ERR_PACK_INVALID` (RuntimeError) under heavy load.

Steps:
1. Reproduce it under controlled load.
2. Find the root cause.
3. Fix it within contract 2.4.0, using existing error codes only. If no existing code fits, stop and report.

Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never kill processes by name.
- Never overwrite a log.
