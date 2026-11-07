# E-017 report

Diff: `engine/configs/engine.toml`: `app_version` "0.1.0" -> "2.0.0" (only change). `engine_version` unchanged.

No test in `engine/tests/**` hardcodes `app_version`; nothing else edited.

Files listing `0.1.0` outside the lane (not edited):
- `packaging/tests/test_installer_logic.py:145,172` (test data `app_version="0.1.0"`)
- `engine/README_dev.md:101` (`min_engine_version`, README)
- `engine/requirements.txt:35` (`proxy_tools==0.1.0`, unrelated)

pytest (engine/tests, sequential, log in `e017_pytest.txt`):
`2395 passed, 39 skipped, 1 warning in 137.32s`

NOT MATCHING baseline: the last known run was 2431 passed + 3 skipped. This run has 36 more skips and 36 fewer passes, in 137 s. Likely the real packs were not found, so pack-dependent tests skipped. Not verified; "0 failures" holds but the real-pack condition of the plan is not met.
