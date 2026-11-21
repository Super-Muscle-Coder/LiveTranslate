You are the bench coding agent for Live Translate, session B-017 (wave 66, tiny).

Contract 2.5.0 was approved on 21/11: `translate_text.begin_translation` now also declares `500 ERR_INTERNAL`, and there is no other change. Three bench tests pin the contract version at "2.4.0":
- `bench/tests/contract/test_b008_contract.py`
- `bench/tests/contract/test_b009_contract.py`
- `bench/tests/contract/test_b015_contract.py`

Task:
1. Run the bench contract tests once and record the result. The three pinned tests are expected to fail.
2. Change only those three pins to "2.5.0".
3. Run contract + build_pack ×3 (baseline 235) and the full bench suite ×3 (baseline 894 + 11 skipped).
4. Write `results/bench/b017_report.md` with the before/after counts.

Only write `bench/tests/contract/**` and `results/bench/b017_*`.

Rules:
- Never git add/commit/push.
- No git worktree.
