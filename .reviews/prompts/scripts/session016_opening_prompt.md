# Opening prompt — S-016 (restore Moonshine test fixture, local)

> Paste into a Claude Code session in `E:\LiveTranslate`. Short task; finish it before opening S-014.

You are a coding agent. Do exactly **`.plans/scripts/session016_plan.md`**: download `sherpa-onnx-moonshine-base-en-int8.tar.bz2` from the URL named in the plan, verify size and SHA-256, extract it under `E:\LiveTranslate_models\moonshine_base_en_int8\`, and write the record to `E:\LiveTranslate_work\restore_moonshine.json`. Write nothing inside `E:\LiveTranslate`. Do not run pytest or any benchmark. Report "done" only with real command output pasted (size, sha256, `0.wav` present); otherwise "not checked". No `git add/commit/push`.
