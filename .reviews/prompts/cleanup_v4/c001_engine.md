You are the coding agent for lane C-001 of wave 59 (local): **cleanup review of the `engine/` layer** of Live Translate. Four other lanes run at the same time, each on another layer.

Read, in order:
1. `CLAUDE.md`.
2. The skill `.claude/skills/wca-implementation/` in full, including `07` (checkpoint) and `08` (operation).
3. `.contracts/api_contract.yaml` and `.contracts/data_schema.yaml` (2.3.0).
4. `.plans/cleanup_v4/cleanup_plan.md`. This is your task; follow it exactly.

Scope:
- Write only inside `engine/` and `results/cleanup/c001_*`.
- Tests to use: engine\.venv\Scripts\python -m pytest engine\tests -q --ignore=engine\tests\e2e (no LT_MODELS_DIR/LT_PACKS_DIR in this wave). Run them once **before** any change and record the count.

Do Phase 1 only: the read-only review, with `results/cleanup/c001_findings.md` covering four sections and the deletion candidate table with two independent checks per row. Then STOP and report.

Do not delete anything until the Orchestrator replies with the approved rows.

Never:
- delete logs, notes, results, checkpoint blocks or untracked files;
- run git add/commit/push/rm/stash/checkout/reset/clean;
- use git worktree;
- kill processes by name.
