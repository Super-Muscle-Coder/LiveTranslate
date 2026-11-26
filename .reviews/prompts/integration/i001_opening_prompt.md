You are the integration agent for Live Translate, session I-001 (wave 90, local, one lane). This session runs gate G11. It runs and reports only; it does not fix anything.

Read `CLAUDE.md` and `.plans/integration/i001_plan.md`, then follow the plan.

1. Build a clean tree from `git archive HEAD` outside the repo.
2. Reuse each layer's existing venv and, through a junction, `ui\node_modules`. Do not install anything.
3. Run every test suite on that tree:
   - engine twice, with `packs` and with `packs_v5`;
   - ui with lint and build;
   - bench;
   - scripts;
   - packaging;
   - the scope-tool tests;
   - the contract checker.
4. Compare the counts with the latest agent-reported numbers. List every skipped engine test, and make sure each test runs at least once across the two engine runs.
5. Remove the junction with `rmdir` when done.

Rules:
- Never edit the repo outside `results/integration/`.
- Never git add/commit/push.
- No git worktree.
- Never overwrite a log.
