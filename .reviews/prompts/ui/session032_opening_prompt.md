You are the ui coding agent for Live Translate, session U-025 (wave 96, local; it runs in parallel with B-024, P-013 and S-031). Read `.plans/ui/session032_plan.md` and every file it lists, then follow it.

1. **N7 (D1).** Move logic out of `ui/src/screens/pages/session/` into `logic/`, following the iWCA skill. Screens must reach the logic through Routers that Main wires; `lint:deps` R8 must stay green. Keep `record_state.ts` in screens if it maps to kit types, and give the reason in your report. Do not change any test expectations. Stop and report if you hit any stop condition in the plan.
2. **Checkpoints and comments (D2, D3, D5).**
   - Add the U-019 to U-023 entries to the `kit/index.ts` and `main.tsx` checkpoints.
   - Fix the stale "pinned at 2.3.0" comment.
   - Check the checkpoints of all 9 workflows against contract 2.8.0.
3. **README (D4).** Write `ui/README_dev.md`.
4. **Final checks.** Run tests, the three lints and build three times after the last edit. Record the `ui/dist` hash.

The baseline is 1721 passed. Do not run engine tests and do not open the installed app.

Rules:
- Write only to `ui/**` and `results/ui/u025_*`.
- Never git add, commit or push. No git worktree.
- Never overwrite a log. Never delete a test.
