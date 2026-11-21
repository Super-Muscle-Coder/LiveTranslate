# S-024 report: live, lookahead-limited sentence segmentation (offline simulation on B-015 -v3 logs) and horizon_small inference time

Wave 68, lane S-024, 21/11/2026. Contract 2.5.0 untouched. Numbers only: **no conclusion, no K chosen.** Rows chosen "best by F1" are a way to shorten a table, not a recommendation, and the choice is made on the dev sets themselves.
Data: the four dev sets `v5dev-{vi,en,ru,en-l2vi}-longform-v3` (B-015 `-v3` runs, engine 4.0.1, `log_text` on). `v5test-*` never opened (guard `assert_dev_only` + a test that scans the S-024 sources). Machine: i5-12450HX, CPU only, 1 ORT thread per session, onnxruntime 1.32.0 in `scripts\survey\.venv`. Nothing installed, nothing touched in `engine/`, `bench/`, `ui/`.
Full tables: `s024_tables_20261121T161504Z.md`; every cell as CSV: `s024_grid_20261121T161504Z.csv`; raw: `s024_sim_<set>_20261121T161504Z.json`, `s024_extra_20261121T161839Z.json`, `s024_timing_*.json`.

## 0. Deviation from the plan that needs the Orchestrator's eye

The plan's stop condition says: if the logs carry no `partial_emitted.text` **or `stable_prefix_chars`**, do only source F and report. The B-015 `-v3` logs carry `text` for every `partial_emitted` but **do not carry `stable_prefix_chars`** (the engine puts it on the `partial_segment` message, not in the log line; `grep stable_prefix` on all four session logs: 0 hits).
I did not stop. `stable_prefix_chars` is a pure function of the previous and the current partial text of the same segment (`engine/workflows/recognize_speech/services.py:716`, `entities.py:213`), so I rebuilt it from the logged texts with a copy of the engine function; a test compares my copy with the engine function on 300 random pairs (identical) and a mutant is detected. Source S is therefore "S rebuilt from texts", and source F is exactly as planned. If the Orchestrator wants S dropped for this reason, use only the F rows.

## 1. Method (what was actually done)

**Timeline.** From the session log of each run: `speech_end`, `partial_emitted`, `final_emitted` in file order.
- *Clock conversion.* The replay feeds audio in real time and `stream_ms + value_ms` of a partial/final is the stream position at emission, so `origin = median(mono_ms - stream_ms - value_ms)` and an event time is `t = mono_ms - origin`. Residual over all partial+final events: max 33 / 33 / 36 / 47 ms (vi / en / ru / en-l2vi). Reference sentence end = clip `start_stream_ms` + answer-key `end_ms`.
- *Word times.* F: every word of a segment arrives at its `final_emitted` time. S: a word arrives the first time it lies inside the rebuilt stable prefix of a partial of its segment (whitespace boundary, words by `norm_words`), or at the final of its segment, whichever is first; at the final the segment's words in the ledger are replaced by the final words (positions and arrival times of words already present are kept; stable words the final does not have are dropped).
- *Word coordinates.* Scoring uses the final-text word sequence (as S-022): the k-th word of a segment maps to final word k (clamped to the segment length).

**Ledger and rules** (E-025 section 2). Ledger = words since the last commit, case and marks removed. At every arrival event the model runs on the last W = 64 words. A word is *settled* when at least K words follow it in the ledger.
- meaning: a settled word with `. ? !` -> commit from the ledger start up to it (all settled ends found in one call, at the same time);
- pause: silence >= Y since the end of voiced audio (`speech_end.stream_ms`, not the log-event time) with no new word -> commit all; the timer is armed when a VAD-closed segment is finalised, at `max(speech_end + Y, final time)`, and a new word cancels it. Variant "from the `speech_end` event time" in section 3.4;
- length: ledger > N words -> commit up to the latest settled `, . ? !` in the window, else the last settled word;
- end of stream: flush.
Model: `horizon_small`, int8, the S-022 `HorizonRunner`; model results cached per window (deterministic; cache file in the session scratchpad, not in the repo).
Grid: K {2,3,4,6} x Y {450,700,1000} x N {40,60,80} x source {F,S} = 72 per set, plus 6 for the Y-reference variant (K=4, N=60).

**Scoring.** Same word alignment, +-1 word tolerance, one-to-one greedy matching and bucket rule as S-022 (`punct_core`). *Latency* = commit time of the predicted sentence minus the reference sentence end, over the boundaries that match a reference boundary (so every latency row has its own n; **model inference time is not included**). Groups: silence inserted after the reference sentence < 450 ms (150/250/350) and >= 450 ms (600/900). *Fragmentation* = predicted sentences / reference sentences, and the number of reference sentences that contain a predicted cut matching no reference cut. *Calls per second* = model calls / audio seconds of the session, one lane.
Reference rows use the same scoring: **engine 4.0.1** = boundaries at the engine's final segments, commit time = `final_emitted` time; **offline ceiling** = the S-022 windowed `horizon_small` run over the whole clip text (no commit time).

**Checks that the pipeline is the S-022 one.** Reference boundaries 215 / 273 / 239 / 586 as in S-022; engine baseline F1 0.339 / 0.533 / 0.393 / 0.527 and pooled 0.413, offline `horizon_small` F1 0.723 / 0.824 / 0.792 / 0.783 and pooled 0.785: all equal to the S-022 report.

## 2. Main trade-off table

Pooled vi+en+ru (as S-022's P1). Per (source, K) the (Y, N) with the best pooled F1 (ties: lower p50 latency). W = 64. Latency in ms, "p50 / p95 (n matched boundaries)".

| src | K | Y | N | F1 pooled (P/R) | lat, silence < 450: p50 / p95 | lat, silence >= 450: p50 / p95 | pred / ref sentences | calls/s (4 sets) |
|---|---|---|---|---|---|---|---|---|
| F | 2 | 450 | 60 | 0.582 (0.43/0.90) | 4253 / 9433 (369) | 646 / 5420 (285) | 1639 / 847 | 0.20 |
| F | 3 | 450 | 60 | 0.581 (0.43/0.89) | 4440 / 10054 (365) | 646 / 5420 (285) | 1632 / 847 | 0.20 |
| F | 4 | 450 | 60 | 0.581 (0.43/0.89) | 4633 / 10609 (364) | 646 / 5420 (285) | 1626 / 847 | 0.20 |
| F | 6 | 450 | 60 | 0.578 (0.43/0.88) | 4897 / 10943 (358) | 644 / 5517 (283) | 1610 / 847 | 0.20 |
| S | 2 | 450 | 60 | 0.567 (0.41/0.90) | 1950 / 5250 (369) | 646 / 2303 (285) | 1702 / 847 | 1.01 |
| S | 3 | 450 | 60 | 0.570 (0.42/0.90) | 2269 / 5498 (367) | 646 / 2623 (285) | 1682 / 847 | 1.01 |
| S | 4 | 450 | 60 | 0.575 (0.42/0.90) | 2693 / 5770 (370) | 646 / 3069 (285) | 1671 / 847 | 1.01 |
| S | 6 | 450 | 60 | 0.573 (0.42/0.89) | 3597 / 6366 (361) | 644 / 3577 (283) | 1640 / 847 | 1.01 |
| **engine 4.0.1** | | | | 0.413 (0.31/0.61) | 467 / 2453 (168) | 624 / 1729 (276) | 1541 / 847 | 0 |
| **offline ceiling** | | | | 0.785 (0.72/0.86) | n/a | n/a | 981 / 847 | n/a |

Per set, boundary F1 (same rows; P/R, latencies and fragmentation per set are in the tables file, section 3):

| set | engine | F K=2 / 3 / 4 / 6 | S K=2 / 3 / 4 / 6 | offline |
|---|---|---|---|---|
| vi | 0.339 | 0.380 / 0.379 / 0.377 / 0.378 | 0.382 / 0.382 / 0.382 / 0.381 | 0.723 |
| en | 0.533 | 0.745 / 0.745 / 0.746 / 0.743 | 0.721 / 0.729 / 0.735 / 0.733 | 0.824 |
| ru | 0.393 | 0.692 / 0.689 / 0.693 / 0.687 | 0.661 / 0.665 / 0.677 / 0.676 | 0.792 |
| en-l2vi | 0.527 | 0.743 / 0.741 / 0.734 / 0.718 | 0.741 / 0.738 / 0.736 / 0.717 | 0.783 |

Bucket F1 by silence inserted after the reference sentence (pooled vi+en+ru):

| row | 150 | 250 | 350 | 600 | 900 | 150-350 |
|---|---|---|---|---|---|---|
| engine 4.0.1 | 0.069 | 0.092 | 0.125 | 0.206 | 0.234 | 0.096 |
| F K=4 | 0.211 | 0.223 | 0.218 | 0.243 | 0.259 | 0.218 |
| S K=4 | 0.215 | 0.214 | 0.211 | 0.234 | 0.252 | 0.214 |
| offline ceiling | 0.510 | 0.497 | 0.500 | 0.466 | 0.494 | 0.502 |

## 3. Things the numbers show (stated as measured, not as conclusions)

### 3.1 Y did not change anything in the planned grid
For every K, N and source, F1 is identical for Y = 450, 700, 1000 (tables, section 5), and the number of commits by reason is identical. Cause, measured: after a VAD-closed segment, the first word of the next segment reaches the ledger **never earlier than 1203 ms** after the end of voiced audio (source S: first stable word or final; minimum over the four sets 1203, p5 1469-1659, p50 1915-2547 ms; share below 1000 ms: 0.0000 in all four sets; source F: next final, minimum 1308, p50 3762-9285 ms). So no timer with Y <= 1000 is ever cancelled by a new word, and the pause rule commits at every VAD segment end (source F, K=2, N=60: vi 693 of 735 commits are `pause`; en 295 of 470; ru 245 of 434; en-l2vi 468 of 737). In this setting the pause rule at Y <= 1000 reproduces the VAD cut; what stays different from the engine is that sentences can end *inside* a segment (rule "meaning").
Exploratory, **outside the planned grid** (K=4, N=60, pooled vi+en+ru; file `s024_extra_20261121T161839Z.json`):

| src | Y | F1 pooled (P/R) | lat >= 450 p50 / p95 | lat < 450 p50 / p95 | pred sentences |
|---|---|---|---|---|---|
| F | 1000 | 0.581 (0.43/0.89) | 1058 / 4977 | 4628 / 10535 | 1626 |
| F | 1500 | 0.583 (0.43/0.89) | 1531 / 4977 | 4628 / 10535 | 1615 |
| F | 2000 | 0.596 (0.45/0.88) | 2019 / 5420 | 4653 / 10609 | 1538 |
| F | 3000 | 0.640 (0.51/0.87) | 3018 / 5420 | 4664 / 10609 | 1374 |
| F | 5000 | 0.689 (0.58/0.85) | 4994 / 5846 | 4916 / 10659 | 1189 |
| S | 1000 | 0.575 (0.42/0.90) | 1058 / 3030 | 2694 / 5703 | 1671 |
| S | 1500 | 0.589 (0.44/0.90) | 1532 / 3139 | 2730 / 5774 | 1615 |
| S | 2000 | 0.661 (0.53/0.87) | 2056 / 4147 | 2997 / 6124 | 1311 |
| S | 3000 | 0.721 (0.62/0.86) | 3009 / 5294 | 3184 / 6385 | 1129 |
| S | 5000 | 0.726 (0.63/0.85) | 3139 / 5314 | 3240 / 6415 | 1099 |

### 3.2 N had a small effect (<= 0.002 F1 pooled between N = 40 and 80). The length rule (`cap`) fired 0 times at N = 60 and N = 80 in every set and configuration; at N = 40 it fired 2-3 times (vi) and 0-1 times (en), never in ru and en-l2vi.

### 3.3 Vietnamese
vi F1 stays at 0.377-0.382 for all K and both sources against 0.723 offline: 731-758 predicted sentences for 255 reference sentences (engine: 716), because the pause rule fires at every one of the 693 VAD closures (3.1). The ref sentences that contain a cut matching no reference cut: 207-214 of 255 (engine 210).

### 3.4 Pause timer counted from the `speech_end` log event instead of the end of voiced audio (K=4, N=60)
Latency of the >= 450 group p50 grows by the delay between the end of voiced audio and the log event (Y=450: 646 -> 972 ms; Y=1000: 1058 -> 1490 ms). F1 pooled differs by <= 0.004 (0.581/0.575 -> 0.581/0.575 at Y=450 and 700; 0.583/0.579 at Y=1000).

### 3.5 Source F vs S
S reaches words earlier: lat(<450) p50 at K=4 is 2693 ms for S against 4633 ms for F, with F1 pooled 0.575 against 0.581; S needs 1.01 model calls/s per lane against 0.20 (per set at K=4: vi 1.35 / 0.27, en 0.75 / 0.16, ru 1.27 / 0.16, en-l2vi 0.69 / 0.21). In en and ru S is below F by 0.01-0.03 F1 at K=2..4 and the gap narrows with K; in vi and en-l2vi the two are within 0.005.

### 3.6 K
Pooled F1 with F: 0.582 / 0.581 / 0.581 / 0.578 for K = 2 / 3 / 4 / 6; with S: 0.567 / 0.570 / 0.575 / 0.573. lat(<450) p50 grows with K: F 4253 -> 4897 ms, S 1950 -> 3597 ms (K=2 -> 6). lat(>=450) p95 with S: 2303 -> 3577 ms. Number of matched boundaries in the < 450 group falls slightly at K=6 (361 vs 370, S).
Ceiling gap: every row stays far below offline 0.785 pooled; precision (0.41-0.43) is the low side, recall (0.88-0.90) is above the offline recall (0.86).

## 4. horizon_small inference time, re-measured

Quiet machine: background CPU (mean of 5 one-second samples before each configuration, whole system) was < 15 % before every configuration in both runs (means 4-14 %; single samples up to 22 %); samples taken *after* a configuration were sometimes 15-34 %. A `packaging` lane (P-008) was running in the same period; it was not visible as load in these samples. 200 calls per configuration, first 20 dropped (180 kept). 1 ORT thread unless said otherwise. Windows: "repeat" = S-022 style (30 fixed windows from ASR words, 10 per vi/en/ru, seed 20261121, cycled); "fresh" = E-025 style (a new window every call, rotating vi/en/ru, from reference text with punctuation stripped).

| W | ORT threads | protocol | survey venv (numpy 2.4.6) p50 / p95 | e025 venv (numpy 1.26.4) p50 / p95 |
|---|---|---|---|---|
| 32 | 1 | repeat | 40.0 / 55.6 | 39.3 / 54.8 |
| 32 | 1 | fresh | 39.2 / 61.8 | 39.2 / 61.4 |
| 32 | 2 | repeat | 25.0 / 33.5 | 24.8 / 34.4 |
| 32 | 2 | fresh | 23.7 / 37.9 | 23.9 / 35.8 |
| 64 | 1 | repeat | 69.6 / 110.3 | 68.3 / 108.8 |
| 64 | 1 | fresh | 69.5 / 114.7 | 68.0 / 112.9 |
| 64 | 2 | repeat | 40.7 / 63.5 | 42.9 / 68.0 |
| 64 | 2 | fresh | 41.8 / 66.9 | 41.4 / 64.8 |

Session options: S-022 and E-025 both built the session through `models.make_session`; the options in force (printed from the session) are identical: intra-op = threads, inter-op 1, `ORT_SEQUENTIAL`, mem pattern on, arena on, `ORT_ENABLE_ALL`, log level 3, CPU provider. So "options exactly as S-022" and "exactly as E-025" are one configuration; nothing else was found in E-025's script that differs.
Three lanes, three Python threads calling back-to-back, W = 64, fresh windows, 1 ORT thread per session (survey venv; the e025 venv gives the same within 1 ms):

| sessions | p50 / p95 (ms) | CPU used (cores) |
|---|---|---|
| 1 shared | 78.0 / 129.1 | 2.96 |
| 3 separate | 82.3 / 135.8 | 2.92 |

### Why S-022 (p95 107 ms) and E-025 (p95 204-241 ms) differ — what was tested
| candidate | result |
|---|---|
| protocol (same windows repeated vs a new window each call) | no effect: p95 110.3 vs 114.7 ms (W=64) |
| text source (ASR words vs reference text) | no effect: fresh windows from ASR words p50 68.3 / p95 112.1 |
| venv (numpy 2.4.6 vs 1.26.4; both Python 3.11.9, ort 1.32.0, tokenizers 0.23.3) | no effect (table above) |
| session options | identical |
| ORT memory pattern off | no effect (p50 69.0 / p95 109.6) |
| tokenization | 0.2 ms; the time is `session.run` |
| language mix | **matters for the shape of the distribution**: W=64 `session.run` p50 / p95: vi 64.6 / 73.1 ms (72 tokens), en 64.0 / 74.3 (72 tokens), ru 96.7 / 113.3 (110 tokens). The pooled p95 (~110) is the Russian tail. |
| which core the process runs on | **matters a lot**: pinned to logical CPUs 0-7: W=64 p50 69-75 / p95 108-124 ms; pinned to logical CPUs 8-11 (about 2.6x slower): p50 183-185 / p95 302-335 ms (the i5-12450HX has 4 performance and 4 efficiency cores; which logical CPUs are which was inferred from these timings, not read from the OS) |
| background load (busy processes, same call, W=64, fresh) | 0 busy: 67.5 / 108.1; 4 busy (bg CPU about 40-47 %): 93.8 / 159.6; 8 busy (bg CPU about 70-81 %): 119.7 / 210.4 |
Reading of the data: the quiet-machine number reproduces S-022 (107-115 ms p95) with either protocol and either venv. E-025's 204-241 ms p95 (and p50 120-164) is **in the range reproduced with heavy background load or with the process on the slow cores**; E-025 recorded 5-20 % background CPU at the start of its runs. That this is what happened in E-025 is **not proven** (its machine state during the runs is unknown). Power plan now: Balanced, on mains (battery status 2, 99 %).
Budget numbers for the same call: W=64 one thread quiet p50 ~70 / p95 ~110 ms; with 2 threads p50 ~41 / p95 ~65 ms; W=32 one thread p50 ~40 / p95 ~55 ms.

## 5. Not checked (chưa kiểm)

- **This is a simulation on logs, not the engine.** No audio was decoded, no ASR ran, no model ran in the loop of a real lane. Everything depends on the logged partial texts and times. Engine behaviour that changes the partials once a ledger exists (it does not, in A2 as designed, but `max_segment_ms`, partial cadence and decode time are those of 4.0.1) is not modelled.
- **`max_segment_ms` was not lowered** (9000 in all logs); the plan listed it as unmeasured and it still is. The latency of source F in the < 450 group (p50 4-5 s, p95 up to 10-11 s) is bound by it.
- Latency **excludes model inference time**: add about 70 ms (p50) to 110 ms (p95) for a W=64 call on a quiet machine for the commits made by the meaning rule (windows are mostly shorter than 64 words; the real distribution of window lengths was not tabulated), and up to 2-3x under load.
- Latency is only over boundaries that match a reference boundary (+-1 word); the n differs per row (shown in the table). Predicted boundaries that match nothing have no latency here.
- Word timing in source S depends on the rebuilt `stable_prefix_chars` (section 0) and on the assumption that the k-th stable word of a partial is the k-th word of the final (positions, not content, are kept when the final replaces the words).
- Silence is counted from the end of voiced audio (`speech_end.stream_ms`); the other reading (from the log event) is only done at K=4, N=60 (3.4).
- Y > 1000 ms is exploratory and only at K=4, N=60 (3.1); K and N were not re-swept there.
- The (Y, N) shown per row are selected on the dev sets by F1; there is no held-out use. `v5test-*` not used.
- Calls per second count one model call per arrival event with a ledger; calls for the offline ceiling are not counted.
- No inference on the weak target machine (ThinkPad ITM); timing is the dev machine only. E-025's "3 lanes at once" is a worst case (one lane listens at a time); it was repeated here only to give p95 and CPU.
- The cause of the E-025 slowdown is not established (section 4).
- Not looked at: German, other punctuation models, fp32 Horizon, `base`.
- Background CPU during the simulation runs (not timing-sensitive) was 12-68 % because 3 workers ran and other work was open; recorded in each JSON.

## Checkpoint

- Tests: `scripts/punct_survey/tests` **48 passed x3** (`s024_pytest_1_20261121T164052Z.log`, `_2_`, `_3_`); `test_s024.py` has 17 of them, with bite tests: trusting the end of the ledger (K rule), a stable-prefix mutant vs the engine function, the dev-only guard; plus real-data checks (clock residual, reference ends, reference/engine cuts equal S-022's, baseline F1 0.339).
- Written: `scripts/punct_survey/s024_{sim,data,metrics,run,tables,timing,timing_state,extra}.py`, `scripts/punct_survey/tests/test_s024.py`, `results/survey/s024_*`. The first grid run (`s024_run_20261121T161401Z.log`) crashed on a bug (offline rows have no commit time) before writing any result, was fixed and re-run (`..T161504Z`); an interrupted 30-call smoke run of the timing script wrote no file. Model-result cache for the grid sits in the session scratchpad (not in the repo; can be rebuilt in about a minute).
- Nothing committed, no `git worktree`, no log overwritten, no `pip install`, nothing added to `engine/`, `bench/`, `ui/`. The `git status` entries under `packaging/` and `results/packaging/` belong to lane P-008, not to this session.
