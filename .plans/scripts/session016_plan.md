# S-016 — Restore the Moonshine-base test fixture (no repo writes)

**Why:** the model directory `E:\LiveTranslate_models\moonshine_base_en_int8` was removed in the 11/2026 cleanup. Eleven engine tests (`recognize_speech/test_gate_close_real.py`, e2e calibration/subtitles_ws/transcript/web) read `...\sherpa-onnx-moonshine-base-en-int8\test_wavs\0.wav` as a real English speech fixture. It is a test fixture only, never part of the engine or the installer.

**Source (named here, per prohibition 8 as relaxed):** the same file recorded in `results/survey/s001_models.jsonl` line 16.
- URL: `https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-moonshine-base-en-int8.tar.bz2`
- Size: 250 807 309 bytes
- SHA-256: `21870cecaa2e44e4e2bf63e02d1072bed183ccd10284871353bd9d24dad14e5e`

**Do (in order):**
1. Download the archive to `E:\LiveTranslate_models\moonshine_base_en_int8\` (create the folder). Use the system Python or `curl.exe`; no `pip install`, no venv change.
2. Verify size and SHA-256 against the values above. If either differs: stop, delete nothing, report both values.
3. Extract in place so that `E:\LiveTranslate_models\moonshine_base_en_int8\sherpa-onnx-moonshine-base-en-int8\test_wavs\0.wav` exists (same layout the tests expect). Keep the archive next to it.
4. Write a short record (URL, bytes, sha256, UTC time, file list of `test_wavs`) to `E:\LiveTranslate_work\restore_moonshine.json`.

**Write only:** `E:\LiveTranslate_models\moonshine_base_en_int8\**` and `E:\LiveTranslate_work\restore_moonshine.json`. **Do not write anything inside `E:\LiveTranslate`** (a wave is open; `check_scope.py` would flag it).

**Do not:** run pytest or any benchmark (the machine must stay quiet for S-014 timing); download the tiny model or anything else; touch other model folders; delete anything.

**Report:** the three checks (size, sha256, `0.wav` exists with its byte size), pasted from real command output. Otherwise "not checked". No `git add/commit/push`.

## Amendment 12/11 (S-016b): also restore Moonshine-tiny

`recognize_speech/test_gate_close_real.py` line 34 also reads the tiny model's `test_wavs\0.wav`. Same steps, same rules, for:
- URL: `https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-moonshine-tiny-en-int8.tar.bz2`
- Size: 107 600 538 bytes; SHA-256 `d5fe6ec4334fef36255b2a4010412cad4c007e33103fec62fb5d17cad88086f2` (both from `results/survey/s001_models.jsonl` line 15)
- Target: `E:\LiveTranslate_models\moonshine_tiny_en_int8\` so that `...\sherpa-onnx-moonshine-tiny-en-int8\test_wavs\0.wav` exists.
- Record: append a second object to `E:\LiveTranslate_work\restore_moonshine.json` (or write `restore_moonshine_tiny.json`).
