# B-018 report: `build_pack` builds the `punct` pack (contract 2.6.0)

Date 22/11/2026 · Windows, Python 3.11 (bench venv) · nothing committed, no git worktree, no pip install, no log overwritten.

## 1. What changed (bench only)

- `bench/workflows/build_pack/configs.toml`: `pack_kinds` + `punct`; `kind_engine_types.punct = ["onnx_token_classifier"]`; new `[engine_types.onnx_token_classifier]`: role file `model.onnx` <- `onnx/model_quantized.onnx` (rename), plain files `tokenizer.json`, `config.json` (source names already equal the target names, no rename), and new optional key `extra_files = ["NOTICE"]`.
- `entities.py`: `EngineTypeSpec.extra_files` (default `()`). `services.py`: `KIND_PUNCT` constraints in `_check_order` (languages non-empty, directions empty, commit_mode null, needs_punctuation false, convert_from none; glossary already rejected for non-mt) -> 400 `ERR_VALIDATION`; role pattern may now carry a sub-folder (`onnx/...`); `extra_files` copied like plain files (missing -> 404).
- `bench/configs/shared_values.toml`: added `pack_file_layouts.onnx_token_classifier`; also synced `log_event_names` (`pack_load_failed`, `sentence_committed`, `punct_applied`), which 2.6.0 changed and the verbatim test caught. Header says 2.6.0.
- 3 pins 2.5.0 -> 2.6.0: `test_b008_contract.py`, `test_b009_contract.py`, `test_b015_contract.py`.
- New: `bench/orders/punct-horizon-small.json`, `tests/build_pack/test_punct_pack.py` (+ helpers in `bp_support.py`).

## 2. Pack

`E:\LiveTranslate_models\packs_v5\punct-horizon-small-1.0.0.zip`
- SHA-256 `b13657af5d95294a6657ba8a12995b78368188d64656fbb5f54ebfe1e5a55caf`, 273 897 506 B (rebuilt twice, identical hash).
- Files: `model.onnx`, `tokenizer.json`, `config.json`, `LICENSE` (Apache-2.0, copy at `results/survey/licenses/punct_horizon_small/2026-11-21/`), `NOTICE` (mmBERT, MIT), `manifest.json`.
- languages `[vi, en, ru, de]`, directions `[]`, commit_mode null, needs_punctuation false, min_tier `below_minimum`, recommended_threads 1, min_engine_version 0.1.0.
- `upstream_revision` is **not a commit**: S-022 fetched from `resolve/main` and recorded no commit. Written as `main (sha256 model_quantized.onnx a732af17...ec57)` (same precedent as the vad pack).
- Tokenizer needs nothing beyond the three required files (`tokenizer_config.json`, `special_tokens_map.json`, `truecase.py` not packed) -> the "stop and report" condition did not occur.

## 3. Pack check outside the engine

Script `...\scratchpad\code\verify.py` (not in the repo), `scripts\survey\.venv` (onnxruntime), 1 thread: extracted the zip, every file hash matches the manifest; for 3 sentences (vi, en, ru) `model.onnx` of the pack gives logits **bit-identical** (`np.array_equal`) and identical labels to `onnx/model_quantized.onnx` in the source folder. Result: ALL IDENTICAL. (This compares labels/logits, the layer below punctuation placement; placement code was not re-run.)

## 4. Tests

| run | before | after |
|---|---|---|
| contract + build_pack | 235 | 247 (x3 green) |
| whole bench | 894 + 11 skipped | 906 passed + 11 skipped (x3 green) |

Bite check: removing the `directions` constraint in `_check_order` -> `test_punct_constraint_violation_is_400[over0]` red; restored, green.

## 5. Not checked

- Engine import of the pack (engine does not know the kind yet: E-026).
- Pack on the weakest machine / `min_tier` is the plan's value, not re-measured here.
- `upstream_revision` commit pin (see 2). `NOTICE` is required in the source folder of any punct order (design choice: `extra_files`).
