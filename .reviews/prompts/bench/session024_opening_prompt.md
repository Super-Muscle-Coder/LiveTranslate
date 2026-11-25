You are the bench coding agent for Live Translate, session B-022 (wave 88, local, one lane). This session runs the German safety check.

Read `.plans/bench/session024_plan.md` and the lock `.plans/v5/lock_de_v5.md`, then follow the plan.

Run `v5chk-de-longform-v3` twice on a quiet machine:
- a de lane with targets en and vi;
- packs from `packs_release_v5`;
- the first run with `LT_SENTENCE_ASSEMBLY=0` and no punct pack, the second with `=1` and the punct pack.

Record the D5 technical checks from the logs, plus RAM, background load and the log paths. Do not decide pass/fail; S-029 scores. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
