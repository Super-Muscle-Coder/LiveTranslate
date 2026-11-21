You are the engine coding agent for Live Translate, session E-025 (wave 67, local, one lane). This is a **design-only** session: no product code changes.

Read `.plans/engine/session035_plan.md` and everything it lists under "Đọc trước", then follow it.

Deliverable: `results/engine/e025_design.md`, containing:
- 2–3 integration options for live, meaning-based sentence segmentation with the `horizon_small` punctuation model;
- a draft of the contract 2.6.0 changes;
- the real install size of onnxruntime, measured in a throwaway venv outside the repo;
- the FLEURS↔FLORES id check;
- a proposed A2 measurement;
- one recommendation.

Do not edit `engine/`, `ui/`, `bench/` or the contract. Do not set thresholds.

Report when done or blocked. Do not poll on a timer.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
