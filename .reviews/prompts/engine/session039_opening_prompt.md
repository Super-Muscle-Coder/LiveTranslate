You are the engine coding agent for Live Translate, session E-029 (wave 77, local, one lane). This is a small session.

Read `.plans/engine/session039_plan.md` and everything it lists, then follow it.

Implement exactly the S-026 configuration V2 + V4 (M=4) in the sentence assembly of `recognize_speech`, behind the existing `sentence_assembly` flag:
- V2: a model-confirmed commit at ASR forced cuts, using θ, with no `Y_max` branch;
- V4: no meaning-based commit while the sentence has fewer than M words.

Put both settings in `configs.toml`. Keep the flag-off path identical to 4.0.x.

Add the listed unit tests and bite tests. Cross-check the commit boundaries against the `s026` simulator on the two clips.

Do not implement V1, V3 or V5, and do not change the contract. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
