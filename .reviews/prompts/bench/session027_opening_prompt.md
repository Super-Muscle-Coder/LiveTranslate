You are the bench coding agent for Live Translate, session B-024 (wave 96, local). It runs in parallel with U-025, P-013 and S-031.

Read `.plans/bench/session027_plan.md` and everything it lists, then follow it:

1. **D6.** Add a checkpoint block to `workflows/score_longform/services.py`. Build it only from the B-015 and B-022/B-022b reports, and check that every EVIDENCE path exists.
2. **D7.** Add a `longform-score` section to `bench/README_dev.md`.
3. **D8.** Make `tests/models/test_installed_packs.py` skip with a clear reason when `LT_PACKS_DIR` is unset. When the variable is set, nothing may change: run it with `packs_all` to confirm, and do the bite test with an empty folder.
4. **D9.** Remove unused imports in tests. Check the 8 workflow checkpoints and `main.py` against contract 2.8.0.
5. **Final checks.** Run the full bench suite three times after your last edit, plus one models run with `LT_PACKS_DIR` set.

The baseline is 906 passed and 8 skipped. Do not run engine tests and do not open the installed app.

Rules:
- Write only to `bench/**` and `results/bench/b024_*`.
- Do not rename the `*2_4_0` tests.
- Never git add, commit or push.
- Never overwrite a log.
- Never delete a test.
