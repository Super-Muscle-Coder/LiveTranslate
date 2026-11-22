You are the engine coding agent for Live Translate, session E-026 (wave 71, local, one lane).

Read `.plans/engine/session036_plan.md` and everything it lists, then follow it.

This session prepares the ground for sentence assembly. It does **not** implement assembly. Tasks:
- Add onnxruntime and tokenizers, pinned, with no torch and no huggingface_hub.
- Sync the `shared_values` copy and the contract pins to 2.6.0.
- In `manage_packs`, accept punct packs and route `punct_pack`. Prove that punct packs never add session languages.
- In `translate_text`, log `pack_load_failed`.
- In `recognize_speech`, load the punct model behind an adapter, without using it yet.
- In `translate_live`, add the `sentence_assembly` flag (default false) and pass `punct_pack` only when the flag is on.

Update the checkpoint blocks. Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
