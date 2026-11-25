You are the bench coding agent for Live Translate, session B-021 (wave 87, local; lanes U-022, P-009 and S-028 run in parallel). This is a small session.

Read `.plans/bench/session023_plan.md`, then follow it. Two tasks:
1. Move every bench contract version pin to 2.8.0.
2. Make `bench/tests/models/test_installed_packs.py` take its expected packs from data instead of four hard-coded v1 packs. Prove it with the `packs`, `packs_release_v4` and `packs_v5` pack sets.

Run the full bench three times after your last edit. Report when done.

Rules:
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
