You are the scripts coding agent for Live Translate, session S-022 (wave 65, local, one lane).

Read `.plans/scripts/session022_plan.md` and the files it lists, then follow it exactly.

The plan has two parts:
- Survey CPU punctuation-restoration models against the locked thresholds in `.plans/v5/lock_a1_v5.md`. Measure only, do not conclude.
- Diagnose why Vietnamese over-segments.

Use only the four `v5dev-*-v3` sets. Never read `v5test-*`.

Report when done or blocked. Do not poll on a timer.

Rules:
- `onnxruntime` may be installed only into `scripts\survey\.venv`, once, with its version recorded. Nothing goes into the engine.
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
