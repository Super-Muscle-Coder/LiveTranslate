# E-033 report (wave 97, engine, local, only lane)

Date: 2026-11-28. Base: commit `db9cd0a` (last engine commit; `engine/` was clean at start). Baseline not run (per plan): 2772 passed + 3 skipped.

## Final runs (after the last Part A edit)

Command: `engine\.venv\Scripts\python -m pytest engine\tests -q -rs -p no:cacheprovider`, `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all`, `LT_MODELS_DIR=E:\LiveTranslate_models`.

| Run | Log | Result | Ended (mtime) |
|---|---|---|---|
| 1 | `results/engine/e033_final_run1_20261128_134315.log` | 2772 passed, 3 skipped, 0 failed (40:32) | 2026-11-28 14:23:52 |
| 2 | `results/engine/e033_final_run2_20261128_142352.log` | 2772 passed, 3 skipped, 0 failed (39:37) | 2026-11-28 15:03:30 |
| 3 | `results/engine/e033_final_run3_20261128_150330.log` | 2772 passed, 3 skipped, 0 failed (39:50) | 2026-11-28 15:43:22 |

Skips: `test_e2e_desktop.py:83` (LT_DESKTOP_E2E), `test_inspect_audio_input_hardware.py:14` (LT_HARDWARE_TESTS), plus one more listed in the logs. All Part A edits were made before run 1 started. The Part B test file was added after run 3, so these counts do not include it (it adds 1 skipped when `LT_D19_MEASURE` is unset).

## D16 – test docstrings

15 files edited (docstring text only; no assert, no test name changed): 12 `tests/contract/test_*_contract.py`, `contract/test_log_event_semantics.py`, `translate_live/test_translate_live_sentence_assembly.py`, `spikes/e030_measure.py`. Pattern: "với hợp đồng X" → "với hợp đồng hiện hành (test viết từ X)". `sentence_assembly` docstring now says the shipped default is true (engine.toml, E-030) while the dataclass default in the test is still false. History sentences kept. Note: the plan said 67 files; the plan's regex matched only about 36–37, and 15 of those needed a change.

## D17a – checkpoints vs contract 2.8.0 and code

9 of 13 checkpoints edited (capture_audio, export_diagnostics, inspect_audio_input, manage_glossary, manage_packs, manage_settings, recognize_speech, translate_live, translate_text); header `last_updated_by: coding-agent@2026-11-28#E033`, plus an "E-033" NOTE. Main fixes: test paths corrupted by `\t`/`\r` restored (manage_packs, recognize_speech, translate_text); E-026 claims in recognize_speech annotated as superseded (500 on punct load → E-031 `pack_load_failed`, "chưa ghép câu" → E-027, "ném tiếp" → swallowed); translate_live E-014a "một làn / chưa có lane_id" marked as at-the-time; translate_text `pack_load_failed` detail format `<pack_id>@<version>;attempt=<n>/<m>;<Loại lỗi>: <thông điệp>`; manage_settings key counts 9/12/13; finished "việc để lại" notes marked done. All 13 checkpoints parse as YAML. Not reviewed: main.py and cross_cutting checkpoints (outside the 13).

## D17b – commented-out dead code

0 blocks found in production code; nothing removed, nothing to keep-list.

## D17c – duplicate tests (report only)

No identical-body duplicates. Same-named tests across files are per-workflow parallels. Nothing deleted.

## D17d – K5 (configs.toml)

No unread keys and no orphan Config fields in the 13 workflows.

## D17e – K8 route table

25 HTTP routes + 1 WebSocket route, all behind `GuardMiddleware` (Host → Origin → Sec-Fetch-Site → token), bind 127.0.0.1; covered by `tests/web/test_web_guard.py`. **Flag for Orchestrator:** the static catch-all (UI pages) checks Host only, by design since E-007a, with its own tests. It is not a contract endpoint. I did not stop on it; please confirm.

## D17f – README from scratch

Followed `engine/README_dev.md` in `E:\LiveTranslate_work\e033_venv` (kept). Logs: `e033_readme_pip_step1.log`, `e033_readme_quick_before_nodeps.log`, `e033_readme_pip_step2_nodeps.log`. Found: the `requirements-nodeps.txt` step was missing. README fixed: nodeps install line, Python 3.11 note, pytest from repo root (`-rs -p no:cacheprovider`), cli subcommands, route count, 13 settings keys, a tab-mangled path.

## K1–K12 for touched items

Only docstrings, checkpoint comments and README changed: no behavior, assert, test name, config or contract-shaped data changed (K1–K4, K6–K7, K9–K12 not affected). K5: checked above (D17d). K8: checked above (D17e). `requirements*.txt` not edited (no finding to report).

## Not verified (chưa kiểm)

- Checkpoints of main.py and cross_cutting; app.py "22 dòng" statement.
- Historical notes kept unchanged on purpose.
- README on a machine without the g11 packs.
- Part B ran on the dev machine, CPU, not a throttled simulation; only 3 vi and 5 en real sentences.

## Part B – D19 (late gate opening)

Test: `engine/tests/recognize_speech/test_d19_late_gate_real.py` (opt-in, `LT_D19_MEASURE=1`). Data: `results/engine/e033_d19_measure.json` (written 15:48:10, never overwritten). Product code unchanged. 1 passed in 4:32. Method: 600 ms silence + real sentence + 1500 ms silence; reference = gate open from start; test = gate closed, opened Δ ms after speech starts (rounded to 30 ms chunks). Lost words = reference words − words with late gate.

| Lang | Δ ms | Sentences | Lost words median / max | Lost fraction median / max |
|---|---|---|---|---|
| en | 100 | 5 | 0 / 0 | 0.00 / 0.00 |
| en | 200 | 5 | 0 / 2 | 0.00 / 0.04 |
| en | 300 | 5 | 0 / 0 | 0.00 / 0.00 |
| en | 500 | 5 | 0 / 3 | 0.00 / 0.06 |
| en | 800 | 5 | 2 / 4 | 0.09 / 0.11 |
| en | 1200 | 5 | 4 / 6 | 0.17 / 0.17 |
| vi | 100 | 3 | 0 / 1 | 0.00 / 0.08 |
| vi | 200 | 3 | 1 / 1 | 0.08 / 0.25 |
| vi | 300 | 3 | 1 / 2 | 0.15 / 0.25 |
| vi | 500 | 3 | 3 / 3 | 0.38 / 0.75 |
| vi | 800 | 3 | 2 / 4 | 0.31 / 0.50 |
| vi | 1200 | 3 | 4 / 6 | 0.46 / 1.00 (1 sentence with a different number of finals) |

**Stop rule (Δ=300 loses half a sentence in both languages): not triggered** (en median 0, vi median 0.15, max 0.25).

### F1 – pre-roll assessment (no code changed)

- **Cause:** a closed gate drops chunks in `recognize_speech/services.py:798` (`_process`: `if not self.gate_open`); `set_gate_open` (:727) / `_settle` (:771) start a fresh VAD and buffer, so anything before the open is gone. Vietnamese loses more because short syllable-words at the start are dropped; English at Δ≤500 loses almost nothing.
- **Contract wording:** `api_contract.yaml:813` says only the lane "đang nghe (lane_gate)" receives new audio and other lanes finish their pending sentence, then idle. Line 450–458 declares `set_lane_gate` (in_process, called by translate_live, 200/404/409); `data_schema.yaml:555` defines `lane_gate` as `{session_id, active_lane_id|null}`. The contract says nothing about audio before the gate opens, so a pre-roll buffer inside recognize_speech does not change any type or endpoint and looks compatible, but it does touch the wording "chỉ … nhận âm thanh mới" (a closed lane would keep reading audio for the buffer). Orchestrator should decide whether that needs a note in the contract.
- **Two lanes, same audio?** Capture feeds one stream with one shared `stream_ms` (api_contract multi-lane clause), so a pre-roll replay would give the opening lane the same samples the other lane already received. The lane that just closed would have finished its sentence from the same audio; no sample would be heard by two lanes that are both open, only replayed to the lane that opens. Risk: the previous lane's tail words could appear in the new lane at the switch moment if the pre-roll is longer than the silence between speakers.
- **Cost:** 16 kHz int16 mono = 32 KB/s per closed lane, so 300–800 ms is about 10–26 KB per lane (negligible RAM). CPU: buffering is a copy; on open one extra VAD/ASR pass over 0.3–0.8 s, below the cost of normal streaming. No new model load.
- **Estimate only, not measured:** no pre-roll was implemented.

## Checkpoint block

```yaml
session: E-033 (wave 97, engine, local)
status: done
EXPERIENCES:
  - D16 needed a narrower regex than the plan stated (15 files, not 67); writing Windows paths into Python strings without raw/escaped backslashes corrupts \t and \r.
UNSOLVED_PROBLEMS:
  - Static catch-all route is Host-only (design E-007a); Orchestrator to confirm.
  - Late gate opening loses up to ~0.25 of words at 300 ms in vi (F1 pre-roll is an option; contract wording to decide).
EVIDENCE:
  - 3 final runs 2772 passed + 3 skipped each (logs above).
  - D19 json: results/engine/e033_d19_measure.json
NOTES:
  - venv E:\LiveTranslate_work\e033_venv kept. Nothing committed.
```
