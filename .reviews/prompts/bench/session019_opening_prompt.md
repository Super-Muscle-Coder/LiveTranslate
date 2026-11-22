You are the bench coding agent for Live Translate, session B-018 (wave 70, local; lane U-018 runs in parallel).

Read `.plans/bench/session019_plan.md` and everything it lists, then follow it.

Tasks:
- Extend `build_pack` for the contract 2.6.0 punct kind and the `onnx_token_classifier` layout.
- Update the bench `shared_values.toml` copy and the 3 contract-version pins.
- Build `punct-horizon-small-1.0.0` into `packs_v5`.
- Verify the pack outside the engine.

Report when done or blocked. Do not poll on a timer.

Rules:
- No pip install into the bench venv.
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
