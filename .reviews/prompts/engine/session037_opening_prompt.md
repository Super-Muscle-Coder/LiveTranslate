You are the engine coding agent for Live Translate, session E-027 (wave 72, local, one lane). This is the main A2 session.

Read `.plans/engine/session037_plan.md` and everything it lists, then follow it.

First, fix the two E-026 leftovers:
- create `requirements-nodeps.txt`;
- correct the `pack_load_failed` detail format.

Then implement the word ledger and meaning-based sentence assembly inside `recognize_speech`, behind the `sentence_assembly` flag. Use exactly the S-024b rules: source S, K, θ, `Y_max`, N and W from `configs.toml`, one `segment_id` per sentence, and the new events.

With the flag off, the engine must behave exactly like 4.0.x. Prove it with tests, add the listed bite tests, and do the simulation cross-check.

Do not change the contract. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
