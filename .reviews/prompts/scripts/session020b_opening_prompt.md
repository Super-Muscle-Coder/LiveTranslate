You are the scripts coding agent for Live Translate, session S-020b (wave 61, small fix; lanes S-021b and B-015 run in parallel).

Contract 2.4.0 declares `longform_answer_key` / `longform_answer_clip` in `.contracts/data_schema.yaml`. Read those types first. Convention 4 applies: an input with an extra field is rejected.

Problem: the four FLEURS `answer_key.json` files have clips with `gender`. The L2-ARCTIC clips (`v5dev-en-l2vi-longform`) have `speaker` instead of `gender`.

Task:
1. Change `scripts/a0_data/a0_build.py` so that every clip has exactly the fields of `longform_answer_clip`:
   - `clip_id`, `speaker_id`, `gender`, `utterances`, `boundaries`.
   - For L2-ARCTIC, `gender` is null unless a file you already have states it. Do not guess.
   - Keep the speaker identity in `speaker_id`. Drop `speaker` only if its value is already carried by `speaker_id`; otherwise stop and report.
2. Regenerate only the `answer_key.json` files. Do not touch the audio, the manifests or the `v5test-*` texts (never open or print them). Show by SHA-256 that every wav is unchanged.
3. Add a test that validates each `answer_key.json` against the contract field sets (exact keys, types). Include one bite.
4. Run the `scripts/a0_data` tests ×3.
5. Write `results/survey/s020b_report.md`, then the checkpoint.

Rules:
- Only write `scripts/a0_data/**`, `results/survey/s020b_*`, and the `answer_key.json` files under `E:\LiveTranslateData\datasets\v5*`.
- No pip install.
- Never git add/commit/push.
- No git worktree.
