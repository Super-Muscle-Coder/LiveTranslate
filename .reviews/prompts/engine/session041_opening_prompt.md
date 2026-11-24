You are the engine coding agent for Live Translate, session E-031 (wave 83, local, one lane). This is a small session.

Read `.plans/engine/session041_plan.md` and everything it lists, then follow it.

Under contract 2.8.0, a punct pack that fails to load must no longer stop `begin_recognition`. Failure cases are a corrupt model, a missing tokenizer, an onnxruntime import error, a session-creation error, or an error on the first run. In each case:
- log `pack.pack_load_failed`;
- run that lane exactly as with `punct_pack = null` (the 4.0.x path), consistently in `translate_live`;
- leave VAD and ASR errors unchanged.

Also update the engine contract pins to 2.8.0. Add the fault-injection tests, the golden comparison and the bite tests.

After your very last edit, run the four named test folders once more, so the final log is newer than every changed file.

Report when done or blocked.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
