# Audit — wave 41: E-020 (translate_text post-processing) ∥ S-014 (context experiment); S-016/S-016b (fixture restore)

Date: 12/11/2026. Auditor: Orchestrator. Contract 2.2.0 unchanged.

## Scope
`check_scope.py --lanes-file .plans/lanes/wave41.toml check`: `ok: true`; E-020 6 files, S-014 7 files, nothing outside lanes, nothing forbidden. Orchestrator zone: only `session016_plan.md` and its prompt (written by the Orchestrator).

## E-020 — Pass
- Diff read: five English detokenisation rules as data in `configs.toml` (`[[detokenise_rules.en]]`), none for `vi`; sentence-initial capital (Unicode-aware); one retry at beam 4 when normalised output equals source with ≥ 2 words; `beam_size` stays 1.
- Re-run by owner on Windows with real packs: `engine/tests/translate_text` **206 passed** (real-model tests included; agent's 209 passed + 8 skipped counted the contract test and ran without packs — consistent).
- Bites: 4/4 red after the agent fixed the retry-twice bite (first version survived because of the per-sentence memo; redefined at a different beam). Accepted.
- Harness change in `tt_support.py` (retry off by default for old tests whose fake model only changes case): legitimate; no product value or threshold touched.
- Known side effect, accepted by plan: `(\w) - (\w)` and `(\d): (\d{2})` also rewrite legitimate text ("wait - what", "Note 2: 30"). To be checked on the dev set in the v3-candidate run.
- Full suite: the agent's run showed 1 failed + 10 errors, all caused by a missing fixture (see below), not by E-020. After the restore, owner re-ran `recognize_speech/test_gate_close_real.py` + `e2e`: **31 passed, 1 skipped** (28 min 58 s). A first re-run before the tiny model was restored showed an e2e cascade (second `/machine/assess` timed out, then ERR_CONFLICT) with calibration rating the machine `below_minimum` (finalize_ms 1529); it did not recur on a quiet machine. Recorded as load-sensitive, not a regression.

## S-014 — Pass; context screen fails, E-021 not opened
- X0 equals engine v2 output exactly: 170/170 vi→en, 174/174 en→vi (pipeline sound).
- COMET X0/X1/X2: vi→en 0.8439 / 0.7367 / 0.8028; en→vi 0.8738 / 0.7302 / 0.8398. X1/X2 also produce empty outputs (46/49, 19/17). Both variants are far below X0 in every metric; the screen in `.plans/v3/reinforce_plan.md` fails by a wide margin. **Decision: previous-sentence context as a forced decoder prefix is dropped for envit5; E-021 is not opened.**
- Timing: all runs started with CPU < 15%. X0 p95 = 187 ms (vi→en), 203 ms (en→vi), greedy, 2 threads — the first clean latency figure for envit5 in v3 (well under A6's 1000 ms).
- Note: the agent said E-020 was running tests in parallel; E-020 had finished. The pre-run CPU samples are the evidence that matters and they are below threshold.

## S-016 / S-016b — fixture restore (my error)
The 11/2026 cleanup removed `moonshine_base_en_int8` and `moonshine_tiny_en_int8`, which engine tests use as real English speech fixtures (`e2e/machine_support.py`, `recognize_speech/test_gate_close_real.py` line 34). I misjudged them as unused survey models, and at first missed that the tiny model is also used outside spikes. Both restored from the URLs, sizes and SHA-256 recorded in `results/survey/s001_models.jsonl` lines 15–16; hashes re-checked by the Orchestrator on the device. Records: `E:\LiveTranslate_work\restore_moonshine*.json`. Lesson: before deleting a model folder, grep `engine/tests` for its name.

## Next
Dev-set text-eval of v3-candidate (envit5 + E-020 + multi-word glossary at `E:\LiveTranslate_work\engine_data_v3`), including a check of the hyphen/colon rule side effects; then the combined blind sheet.
