You are the scripts coding agent for Live Translate, session S-023 (wave 66, local; lane E-024 runs in parallel and may load the CPU, so record background CPU before your runs).

Read `.plans/scripts/session023_plan.md` and the files it lists, then follow it: run an offline Silero VAD parameter sweep on the four `v5dev-*-v3` sets to see how much of the Vietnamese over-segmentation per-language VAD settings would remove. Never read `v5test-*`, and read `engine/` only, without editing it.

Report when done or blocked. Do not poll on a timer.

Rules:
- No pip install.
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
