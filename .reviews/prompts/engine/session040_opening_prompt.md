You are the engine coding agent for Live Translate, session E-030 (wave 82, local, one lane).

Read `.plans/engine/session040_plan.md` and everything it lists, then follow it.

1. Turn `sentence_assembly` on by default in the place E-027 put the default. `LT_SENTENCE_ASSEMBLY=0` must still turn it off. A missing punct pack must not stop the engine. Make every test that relies on the flag being off say so explicitly.
2. Measure G10 on a quiet machine: RAM of a 3-lane vi/en/ru session, flag off against flag on, using an existing path and no contract change. Also record how many punctuation-model sessions are loaded.
3. D-7: measure punctuation latency in the foreground and in the background. Only if the background run is clearly slower, disable Windows execution-speed power throttling for the engine process, then measure again.

Do not tune sentence-assembly parameters and never use the test sets. Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite any log.
