You are the engine coding agent for Live Translate, session E-033 (wave 97, local). You are the only lane in this wave.

The machine must stay quiet for the whole session, about 3.5 hours. Do not run any other test suite or session, and do not open the installed Live Translate app or its web tab.

Read `.plans/engine/session043_plan.md` and every file it lists, then follow it. Do not run a baseline: the baseline is 2772 passed + 3 skipped at commit `db9cd0a`. Confirm that `engine/` has not changed since then.

1. **D16.** In the 67 test files, fix docstrings that wrongly claim the test checks an old contract version. Keep the sentences that record history. Do not change assertions, and do not rename tests.
2. **D17a.** Check all 13 workflow checkpoints against contract 2.8.0 and the code, and fix false statements.
3. **D17b.** Remove commented-out dead code from production code, and list what you keep.
4. **D17c.** Report duplicate tests. Report only; do not delete them.
5. **D17d.** Do the K5 check on each workflow's `configs.toml`.
6. **D17e.** Build the K8 route table, with token, Host and Origin checks and the tests that cover them. Stop at once if any route lacks a check.
7. **D17f.** Follow `engine/README_dev.md` from scratch in a temporary venv at `E:\LiveTranslate_work\e033_venv`, and fix the README wherever it is wrong.
8. Run the full `engine\tests` three times in sequence after your last edit, with `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all` and `LT_MODELS_DIR=E:\LiveTranslate_models`.

Rules:
- Write only to `engine/**`, `results/engine/e033_*` and the temporary venv.
- Never git add, commit or push.
- Never overwrite a log.
- Never delete a test.
- Never kill processes by name.

Part B (D19 measurement) comes after the three final runs, while the machine is still quiet. Add the opt-in test `engine/tests/recognize_speech/test_d19_late_gate_real.py`; it runs only when `LT_D19_MEASURE=1`. It measures how many words are lost when the lane gate opens Δ = 100–1200 ms after speech starts, in vi and en. Then read the code and assess pre-roll option F1, including its contract wording and costs. Do not change product code. Stop at once if Δ = 300 ms loses half a sentence or more in both languages.
