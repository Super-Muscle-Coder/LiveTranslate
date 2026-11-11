# S-015: independent review of the S-012/S-013 screening

11/11/2026, reviewer acting as scripts coding agent, owner's machine (i5-12450HX, 32 GB, Windows, CPU). Libraries as in `s013_env.txt` (ctranslate2 4.8.3, transformers 5.20.2, sentencepiece 0.2.2). I did not write S-012/S-013. Review scripts: `scripts/survey_review/` (`check_runs.py`, `check_format.py`, `run_envit5.py`, `compare_envit5.py`, `retime.py`, `analyze.py`). Raw outputs: `results/survey/s015_*`. Nothing outside the allowed paths was written (see "Scope" at the end).

**Headline:** no finding changes the S2 outcome. Input, token formats, output handling and quantisation are the same and correct across the four systems. envit5 run through the S-013 runner logic reproduces the M1 engine translations exactly (344/344 sentences, COMET difference 0.0000). The one weak point is **timing**: the S-013 timings were noisy and my re-timing was also **not on a quiet machine** (see item 7), but every candidate also misses S1 (p95 <= 1000 ms) by a wide margin in every measurement we have.

## Checklist

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Same input | **OK** | `python -I scripts/survey_review/check_runs.py`: all 12 S-013 run dirs, 4 NLLB-600M and 6 envit5 M1 run dirs have `sentences.jsonl` with sha256 prefix `5f3abf07e3d55e59` (= `eval_sentences.jsonl`); `ids_match_order: true` and `items_match_ids: true` for every run (170 vi, 174 en); `score_meta.jsonl` is one file (`11f0b90929984d8c`, used by every order file); every `text_score.json` has `comet_model = Unbabel/wmt22-comet-da@2760a223ac957f30acfb18c8aa649b01cf1d75f2`. chrF++ settings are bench's (`text-score` was run unmodified for all systems, including my envit5 runs). |
| 2 | Model input format | **OK** | `s015_format_check.json`. NLLB (1.3B and 600M tokenizers, src_lang set): runner tokens `['vie_Latn', ...pieces, '</s>']` are **identical** to the tokenizer's own `tok(text).input_ids` for both directions; `target_prefix=['eng_Latn']` / `['vie_Latn']` (both in vocab); the forced first output token is dropped by `hyp[1:]` (`core_baseline.py:186`). MADLAD: `tok.encode("<2en> text")` equals both `tok(...)` and raw sentencepiece `encode(...)+['</s>']`; the direction token is the piece `<2en>`/`<2vi>` preceded by a bare `▁` piece (tokenizer's own behaviour, same as the model-card usage `"<2pt> text"`); not a runner artefact. envit5: engine encodes `"vi: " + text` plus `</s>`; output prefixes `vi: `/`en: ` stripped, max 2 (`engine/.../entities.py:179-189`); reproduced exactly in `run_envit5.py` (item 4). Not tested: whether dropping the stray `▁` before `<2xx>` would change MADLAD quality (see not-checked). |
| 3 | Output handling | **OK** | Detokenisation via each tokenizer's `decode(skip_special_tokens=True)`. Tag-leak grep (`<2xx>`, `xxx_Latn`, `</s>`, `<pad>`, `<unk>`, `vi:`/`en:` prefix) over all runs: 0 hits (`check_runs.py`, `tag_leaks: []`, `empty: []`). Artefact counts (space before punctuation, double spaces, edge whitespace, U+FFFD, `<...>`): 0 for every system and for the references (`s015_paired.json`). Longest output, re-tokenised: MADLAD <= 50 tokens, NLLB-1.3B <= 47, so nothing near `max_decoding_length = 256` (0 sentences >= 250 tokens in any run). Longest source 202 chars / 51 envit5 tokens, so the engine's 400-token split never triggers and is not a difference. |
| 4 | Same pipeline for baseline | **OK** | `run_envit5.py` (envit5 family inside `core_baseline.run`, same dev set, greedy, 2 threads, `model.bin` sha256 equals the pack manifest `e8a3d9be...`), scored with unmodified `bench text-score` (rc 0). `s015_envit5_compare.json`: vi->en **170/170** identical translations, chrF++ 52.861 vs 52.861, COMET 0.8439 vs 0.8439, terms 12/27 both; en->vi **174/174** identical, chrF++ 52.159, COMET 0.8738, terms 18/37 both. Difference 0.0000 (threshold for a finding: 0.003). Conclusion: the S-013 runner path and the engine path are equivalent for envit5; M1 numbers are reproduced. |
| 5 | Quantisation | **OK** | All runs: `environment.json` `compute_type: int8`, `device: cpu`; `core_baseline.py:203` loads with `compute_type="int8"`; models converted with `--quantization int8` (`s013_report.md`); envit5 pack is int8 (the runner logged `compute_type=int8`). No model uses a different compute type. Note (not a defect): no float reference was run, so the cost of int8 per model is unknown. |
| 6 | Decoding | **OK, with one asymmetry** | The runner passes only `beam_size` and `max_decoding_length=256` to `translate_batch` for all families (`core_baseline.py:230-231`); CTranslate2 defaults for length/repetition penalty and n-gram blocking are therefore identical, and envit5 uses the same call (`run_envit5.py`). Asymmetry: candidates were tried at beam 1 **and** 4 while v2 is greedy only (H4, envit5 beam, is a later step). This favours the candidates, so it cannot explain a miss. |
| 7 | Timing | **Method OK; numbers unreliable (finding: changes numbers, not the decision)** | Method: monotonic clock, warm-up discarded, one sentence at a time (`core_baseline.py:125-133`). **Resolution:** `time.monotonic` is 15.625 ms on this Windows (`s015_retime_*.json` `clock_info`), so every `translate_ms` is a multiple of ~15.6 ms; this matters for envit5 (p50 ~100 ms, about +-16%) and little for the larger models. Re-timing (vi->en, 3 full passes each, perf_counter and monotonic both recorded, first sentence excluded, outputs identical across repeats): see table. **The machine was not quiet:** Edge (up to 116% CPU of one core, ~0.5-1 GB), `WmiPrvSE`, and AVG (`AVGSvc.exe` 37% in one snapshot) were running, plus my own Claude session; system CPU 14-43% in the 3 s snapshots. Also, a stray `find` process of my own (from an earlier mistaken command) ran at ~100% of a core until ~20:07 and overlapped the envit5 *scoring-run* timings in `s015_runs` (those timings are not used anywhere). I cannot close the owner's browser, so the timing below is a **noisy upper bound, not a quiet-machine measurement**. |
| 8 | External sanity | **OK (directions agree, one mixed)** | See below. |
| 9 | Spot check | done | `results/survey/s015_spotcheck.md` (15 per direction, seed 20261111, no judgement). |

### Item 7 table (vi->en, 170 sentences, 2 threads, ms, first sentence excluded)

| Config | Repeat 1 p50/p95 | Repeat 2 | Repeat 3 | S-013 / M1 value | Peak WS |
|---|---|---|---|---|---|
| envit5 greedy | 210 / 551 | 241 / 463 | 235 / 465 | 94 / 188 (M1) | 510 MB |
| NLLB-1.3B b1 | 863 / 1792 | 1250 / 2323 | 1246 / 2299 | 953 / 2235 | 2699 MB |
| MADLAD-3B b1 | 2189 / 4471 | 2039 / 4266 | 1947 / 3884 | 859 / 1641 | 5444 MB |

(perf_counter columns; monotonic values within 1.5% except for the 15.6 ms quantisation; both in the json files.) The same envit5 build ran **2.5x slower** now than in M1 (210-241 ms vs 94 ms), so the machine state differs strongly from M1 and S-013; absolute timings from any of these sessions should not be compared across sessions. Ratios against envit5 in the same session: re-time MADLAD/envit5 ~8.3x, NLLB-1.3B/envit5 ~5x; S-013: MADLAD/M1 envit5 ~9x, NLLB-1.3B ~10x (cross-session). Both sessions agree that the candidates are several times slower than envit5 and that their vi->en p95 is above 1000 ms at beam 1 and 2 threads (1641 and 2235 in S-013; >= 1792 and >= 3884 now). A quiet-machine re-run is still needed if timing ever matters for a decision; it does not for S2.

### Item 8: published figures vs our ordering (direction only)
- NLLB-1.3B above NLLB-600M, en->vi: published (quickmt card) chrF2 59.04 vs 57.27 and COMET 0.8811 vs 0.8695; ours beam 1 chrF++ 52.18 vs 49.11, COMET 0.8758 vs 0.8542; beam 4 52.55 vs 50.60, 0.8764 vs 0.8686. **Agrees.**
- envit5 above NLLB-600M, en->vi: published envit5 chrF2 60.9 (300 sentences, beam 1) vs 57.27; ours 52.16 vs 49.11 (b1) / 50.60 (b4). **Agrees** (different test sets; the published envit5 figure is on a 300-sentence subset).
- envit5 vs NLLB-1.3B, en->vi: published envit5 60.9 vs 59.04 (envit5 ahead by 1.9 chrF2, different subsets); ours 52.16 vs 52.18 (b1) / 52.55 (b4): a tie or a slight NLLB lead. **Mixed**: smaller envit5 advantage than published, within what a different domain can do; COMET in ours is 0.8738 vs 0.8758 / 0.8764 (NLLB +0.002 to +0.003, inside the paired noise below).
- vi->en: the Orchestrator supplied only the envit5 figure (chrF2 64.9); no published comparator for the other systems was supplied, so no direction check was possible.

## S2 margins with sampling noise (`s015_paired.json`, paired per-sentence COMET vs envit5 greedy, bootstrap 4000, seed 20261111)

| Candidate | vi->en diff (95% CI) | en->vi diff (95% CI) | S2 (>= +0.010 both) |
|---|---|---|---|
| MADLAD-3B b1 t2 | +0.0124 (-0.0016, +0.0263) | +0.0002 (-0.0113, +0.0124) | fails en->vi |
| MADLAD-3B b4 t2 | +0.0132 (-0.0003, +0.0267) | +0.0040 (-0.0056, +0.0145) | fails en->vi |
| NLLB-1.3B b1 t2 | +0.0020 (-0.0123, +0.0166) | +0.0020 (-0.0093, +0.0139) | fails both |
| NLLB-1.3B b4 t2 | +0.0044 (-0.0086, +0.0167) | +0.0026 (-0.0058, +0.0144) | fails both |

Standard error of a paired COMET difference is about 0.006-0.007 per direction (n = 170/174), so no candidate-vs-envit5 difference is distinguishable from zero except possibly MADLAD vi->en (CI touching 0). Win/loss counts are near 50/50 for all (e.g. MADLAD b4 en->vi 84 vs 85).

## Does any finding change the S2 outcome?
**No.** Findings are: timing unreliable (item 7; affects S1 numbers only; every candidate's measured p95 is still >= 1109 ms in all S-013 rows and >= 1792 ms in the re-timing, versus the 1000 ms limit), and the beam-1 vs greedy asymmetry (favours candidates). Inputs, formats, decoding, quantisation, output handling and pipeline equivalence all check out, and envit5 is reproduced to the last digit. On COMET, the best candidate in the en->vi direction (MADLAD b4, +0.0040) is 0.0060 short of the +0.010 margin, with a bootstrap CI that reaches +0.0145; so the miss is a "not demonstrated", not a proven deficit. Under the locked rule as written, no candidate passes S2 (and none passes S1 either).

## Not checked
- A quiet-machine timing (item 7): the machine could not be made quiet from this session (browser, AV and WMI running).
- Whether the stray `▁` before `<2xx>` in the MADLAD source (identical to the model-card path) affects quality; no float32/bfloat16 reference to measure the int8 loss per model; MADLAD or NLLB with other generation options (length/repetition penalty tuning).
- NLLB-3.3B (not run in S-013); vi->en published comparators beyond envit5.
- Absolute COMET/chrF++ correctness: bench `text-score` was treated as a black box (same one for all systems).
- Quality of translations beyond metrics: spot check is printed only, not judged.

## Scope
Written: `scripts/survey_review/**` (6 scripts), `results/survey/s015_*` (report, spotcheck, 3 retime jsons, format check, envit5 compare, paired), plus run directories outside the repo in `E:\LiveTranslate_models\s015_runs\`. `check_scope.py ... wave40b.toml check` reports `ok: false` solely because its snapshot predates the S-013 commit (`488727f`): the listed `outside_lanes` files (`results/survey/s013_*`, `scripts/core_survey/**`) are committed and `git status --short` shows them unchanged; my 13 files are the only changes in lane S-015.
