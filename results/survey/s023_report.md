# S-023 report: offline Silero VAD sweep (vi over-segmentation)

Measure only. Data: dev sets `v5dev-{vi,en,ru,en-l2vi}-longform-v3` (`v5test-*` never opened; guard `assert_dev_only`). Code `scripts/punct_survey/vad_sweep.py`; raw `results/survey/s023_vad_sweep_20261121T120339Z.json` (all 12 configs x 4 sets x gap levels); run log `s023_sweep_run_20261121T120338.log`.
Machine: i5-12450HX, CPU, VAD 1 thread, sherpa-onnx Silero ONNX, window 512. **Background CPU** (whole machine, mean of 5 x 1 s): **48.7 % before, 16.0 % after** (lane E-024 running); affects wall time only (2591 s), not the VAD output.

## Method
- Grid: threshold {0.40, 0.50, 0.60, 0.70} x min_silence {450, 600, 800} ms; min_speech 250 ms; **max_speech 30 s** (engine value; the S-022 replay left sherpa's 20 s default).
- Predicted boundary = end of a VAD segment (clip time). Reference boundary = `end_ms` of a source utterance followed by another utterance in the same clip. Match +-500 ms, greedy one-to-one, nearest first. Per-gap-level recall uses the gap inserted before the next utterance.
- Fragment rate = share of VAD segments shorter than 1.5 s. **Mid-sentence cut** = segment end strictly inside a source utterance, >= 300 ms from both its edges (same rule as S-022). Estimated end-of-sentence detection delay = `min_silence` (not measured in a real engine).
- Cuts/min per minute of clip audio (silence gaps included).

## 1. Current config (0.50 / 450) vs best by F1 and by mid-sentence cuts

| set | cfg | cuts/min | F1 (P/R) | fragment rate | mid-sentence cuts (per min) |
|---|---|---|---|---|---|
| vi | 0.50/450 (now) | 15.19 | 0.245 (0.16/0.50) | 0.336 | 579 (13.4) |
| vi | 0.40/450 | 14.72 | 0.247 | - | 557 |
| vi | 0.40/800 | 6.17 | 0.208 (0.19/0.23) | 0.121 | 231 (5.3) |
| en | 0.50/450 (now) | 5.92 | 0.461 (0.48/0.45) | 0.085 | 161 (3.7) |
| en | 0.40/800 | 2.48 | 0.268 (0.48/0.19) | 0.007 | 66 (1.5) |
| ru | 0.50/450 (now) | 5.02 | 0.389 (0.42/0.36) | 0.057 | 128 (3.1) |
| ru | 0.40/800 | 1.98 | 0.206 (0.40/0.14) | 0.016 | 54 (1.3) |
| en-l2vi | 0.50/450 (now) | 10.24 | 0.496 (0.58/0.43) | 0.181 | 182 (4.3) |
| en-l2vi | 0.40/800 | 3.96 | 0.310 (0.70/0.20) | 0.067 | 51 (1.2) |

VAD segments at 0.50/450: vi 697 (reproduces S-022's 697), en 296, ru 248, en-l2vi 475. Reference boundaries: 215 / 273 / 239 / 586.

## 2. Full grid: cuts/min | F1 | mid-sentence cuts

| cfg | vi | en | ru | en-l2vi |
|---|---|---|---|---|
| 0.40/450 | 14.7 / 0.247 / 557 | 5.5 / 0.443 / 147 | 4.8 / 0.389 / 120 | 10.0 / 0.492 / 177 |
| 0.40/600 | 10.0 / 0.213 / 389 | 3.4 / 0.366 / 87 | 3.1 / 0.332 / 73 | 6.5 / 0.410 / 101 |
| 0.40/800 | 6.2 / 0.208 / 231 | 2.5 / 0.268 / 66 | 2.0 / 0.206 / 54 | 4.0 / 0.310 / 51 |
| 0.50/450 | 15.2 / 0.245 / 579 | 5.9 / 0.461 / 161 | 5.0 / 0.389 / 128 | 10.2 / 0.496 / 182 |
| 0.50/600 | 10.5 / 0.206 / 412 | 3.7 / 0.394 / 93 | 3.2 / 0.343 / 76 | 6.8 / 0.421 / 104 |
| 0.50/800 | 6.3 / 0.213 / 237 | 2.6 / 0.291 / 65 | 2.1 / 0.228 / 54 | 4.0 / 0.314 / 52 |
| 0.60/450 | 15.5 / 0.244 / 593 | 6.2 / 0.462 / 171 | 5.2 / 0.391 / 135 | 10.6 / 0.498 / 193 |
| 0.60/600 | 10.7 / 0.206 / 423 | 3.9 / 0.399 / 101 | 3.3 / 0.345 / 79 | 7.0 / 0.430 / 108 |
| 0.60/800 | 6.4 / 0.211 / 243 | 2.6 / 0.300 / 66 | 2.2 / 0.277 / 52 | 4.1 / 0.321 / 53 |
| 0.70/450 | 15.9 / 0.239 / 611 | 6.3 / 0.457 / 178 | 5.4 / 0.398 / 140 | 10.9 / 0.504 / 199 |
| 0.70/600 | 11.0 / 0.208 / 431 | 4.0 / 0.400 / 106 | 3.5 / 0.349 / 84 | 7.2 / 0.441 / 110 |
| 0.70/800 | 6.5 / 0.205 / 247 | 2.7 / 0.309 / 66 | 2.3 / 0.298 / 53 | 4.1 / 0.323 / 53 |

## 3. Recall by gap inserted before the next sentence (0.50/450 vs 0.40/800)

| set | cfg | 0 ms | 150 | 250 | 350 | 600 | 900 |
|---|---|---|---|---|---|---|---|
| vi | 0.50/450 | 0.00 | 0.17 | 0.25 | 0.45 | 0.76 | 0.83 |
| vi | 0.40/800 | 0.00 | 0.02 | 0.00 | 0.05 | 0.22 | 0.80 |
| en | 0.50/450 | 0.00 | 0.10 | 0.11 | 0.25 | 0.87 | 0.89 |
| en | 0.40/800 | 0.00 | 0.00 | 0.04 | 0.02 | 0.19 | 0.69 |
| ru | 0.50/450 | 0.00 | 0.04 | 0.05 | 0.08 | 0.70 | 0.96 |
| ru | 0.40/800 | 0.00 | 0.00 | 0.02 | 0.00 | 0.16 | 0.50 |
| en-l2vi | 0.50/450 | 0.00 | 0.00 | 0.00 | 0.11 | 0.97 | 1.00 |
| en-l2vi | 0.40/800 | 0.00 | 0.03 | 0.03 | 0.00 | 0.04 | 0.95 |

(Full per-level F1/P/R for every config are in the JSON.)

## 4. Reading
- **Threshold barely matters** (0.40-0.70 changes vi cuts/min by about 1 at fixed min_silence; higher threshold gives slightly more cuts, not fewer). **min_silence is the lever.**
- Raising min_silence 450 -> 800 cuts vi mid-sentence cuts 579 -> 237 (-59 %), but that is also what other languages do (en 161 -> 65, -60 %): it is not vi-specific. vi still has 5.3 mid-sentence cuts/min at 800 ms vs 1.5 en, 1.3 ru: the **vi excess persists at every setting**.
- Cutting the false cuts costs the true ones: vi recall falls 0.50 -> 0.23 and F1 0.245 -> 0.21 (en F1 0.46 -> 0.29). No cell of the grid improves vi F1 meaningfully over the current setting (best 0.247 at 0.40/450, +0.002, within noise of the tolerance and merge choices). The 600 and 900 ms gap levels are the only ones VAD finds at 450 ms; gaps <= 350 ms are mostly not findable by a silence VAD at these settings in any language.
- Latency: each +150 ms of min_silence adds at least 150 ms to end-of-sentence detection.

## 5. Proposed config per language (measure-based, decision belongs to the Orchestrator)
- **vi / en / ru / en-l2vi: keep 0.50 / 450.** No grid cell gives vi a clear F1 gain; the cells that remove vi false cuts do it at the cost of recall and +350 ms detection delay, and they do so equally in en/ru, so a per-language VAD value is not supported by this sweep. Per-language VAD settings alone leave vi at about 2x the en rate of mid-sentence cuts even at 800 ms; A2 (punctuation/merge) must carry most of the correction.
- Possible lever only if the owner prefers fewer, longer vi segments over boundary recall: vi 0.50/600 (10.5 cuts/min, mid cuts -29 %, F1 0.245 -> 0.206). Not recommended on this evidence.

## 6. Not checked
- Real engine behaviour: forced cut (9 s), pause/flush logic, `min_decode_ms`, ASR text and translation, real end-of-sentence latency. VAD offline only.
- Matching tolerance (500 ms) and the 300 ms edge are my choices; the boundary is the utterance `end_ms`, not the gap midpoint; other definitions change F1 levels.
- The reason vi is cut inside sentences (speaker, tone, threshold) remains untested; vi dev set is one speaker class (fleurs-male).
- Differences between 0.40 and 0.70 at the 0.001-0.01 F1 level are not tested for significance. No min_speech sweep. No listening.
- Wall time (2591 s) and CPU load are not VAD-output relevant; no latency number is claimed.

## Checkpoint
- Tests: `scripts/punct_survey/tests/test_vad_sweep.py` 6 passed x3 (`s023_pytest_20261121T120330_{1,2,3}.log`), including bite tests on the mid-sentence counter and fragment rate.
- Written: `scripts/punct_survey/vad_sweep.py`, `scripts/punct_survey/tests/test_vad_sweep.py`, `results/survey/s023_*`. Nothing under `engine/` edited, nothing committed, no pip install, no git worktree, no log overwritten, `v5test-*` not opened.
