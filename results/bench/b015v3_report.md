# B-015 re-run on `-v3` sets (A0 baseline, dev only)

**Labels:** FLEURS = built from real audio, concatenated from different same-gender speakers. L2-ARCTIC = built from real audio, sentences of one speaker. Boundaries are artificial joins (pause chosen per bucket), not natural speech rhythm: this is a **before/after baseline for A1, A2**, not representative of natural speech.

**Status:** done. 4 runs (`v5dev-{vi,en,ru,en-l2vi}-longform-v3`), 1 run each, engine 4.0.1, pack set `packs_release_v4`, `log_text` on (`bench run` always), CPU only, i5-12450HX. No `v5test-*` touched. Scored with `bench longform-score` (tolerance +-500 ms, 15 s, 30 words, 1.5 s), same as the first B-015. Bench tests: **894 passed + 11 skipped** x3 (92.6 s, 101.6 s, 97.7 s; `b015v3_tests_1..3.txt`).

## Background CPU before each run (5 x 1 s samples, `b015v3_run_all.log`)
- vi: 30.6 34.6 25.9 24.6 25.3 (%)
- en: 1 25.7 24.8 23 0
- ru: **reading failed** (Get-Counter error 800007d6); unknown
- en-l2vi: 28.1 0 23 0 9.9

The machine was not idle (roughly 20-35 % background on several samples), so finalize-latency numbers are indicative only. Run durations: vi ~45 min, en ~45 min, ru ~43 min, en-l2vi ~44 min.

## Gain applied to the sources (`gains.json`, linear gain -> dB)
| set | min | max |
|---|---|---|
| vi | +0.8 dB | +33.8 dB |
| en | -5.7 dB | **+46.2 dB** (213 of 313 sources above +20 dB) |
| ru | -1.8 dB | +32.3 dB |
| en-l2vi | -10.2 dB | +2.5 dB |

**Read the en numbers with this in mind:** FLEURS en sources are very quiet, so loudness normalisation amplified up to +46 dB, and noise inside the sentences was amplified with it. en ASR/boundary results on `-v3` partly reflect that noise floor.

## Main observations
1. **ru improved most:** boundary F1 0.114 -> 0.357, gap 600/900 ms 0.12/0.16 -> 0.50/0.68. The earlier ru failure looks to have come from the data (trailing silence, level differences), not the engine.
2. **en improved:** F1 0.286 -> 0.435 (gap 900 ms 0.22 -> 0.66).
3. **vi got worse and over-segments heavily:** 716 finalized segments vs 215 reference sentences (old run: 406). Fragmented ratio 0.071 -> 0.292, F1 0.322 -> 0.245, `.` F1 0.69 -> 0.43, median segment 5.1 s -> 2.3 s. Not investigated; needs a look at VAD behaviour on the boosted vi audio (gains up to +33.8 dB). Not fixed here (no engine edits).
4. **en-l2vi F1 fell** 0.664 -> 0.501, mostly at short gaps (150-350 ms: 0.31/0.45/0.71 -> 0.10/0.08/0.23); gap 600/900 ms unchanged (0.84/0.82). L2-ARCTIC gains are mostly negative, so the sources are attenuated; the shorter gaps in `-v3` (trimmed edges) are probably where the engine now merges.
5. **No segment is longer than 9 s in any set** (forced cut about every 8-9 s); >15 s ratio is 0 everywhere. Over 30 words: vi 2.8 %, en 1.9 %, ru 0, en-l2vi 0.
6. Punctuation: `,` F1 only for en (0.72); `?` and `!` are 0 everywhere. en-l2vi has no punctuation in the reference (F1 0 comes from the answer key, as in the first B-015).
7. Reference sentence counts: vi 215, en 273, ru 239, en-l2vi 586 (from `answer_key.json` of the `-v3` sets).

## Old vs new

**v5dev-vi** (old = `v5dev-vi-longform` run r0, new = `v5dev-vi-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 406 | 716 |
| sec med/p90/p99/max | 5.1/8.6/9.0/9.0 | 2.3/5.8/8.7/9.0 |
| words med/p90/p99/max | 15/28/34/35 | 8/21/35/39 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.039 | 0.028 |
| fragmented | 0.071 | 0.292 |
| boundary F1 | 0.322 | 0.245 |
| boundary P/R | 0.24/0.49 | 0.16/0.51 |
| finalize p50/p95 ms | 547/1437 | 515/625 |
| F1 gap 150 | 0.25 | 0.10 |
| F1 gap 250 | 0.37 | 0.14 |
| F1 gap 350 | 0.40 | 0.22 |
| F1 gap 600 | 0.21 | 0.33 |
| F1 gap 900 | 0.37 | 0.40 |
| punct F1 . | 0.69 | 0.43 |
| punct F1 , | 0.00 | 0.00 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

**v5dev-en** (old = `v5dev-en-longform` run r0, new = `v5dev-en-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 330 | 424 |
| sec med/p90/p99/max | 5.8/8.6/9.0/9.0 | 5.8/8.6/9.0/9.0 |
| words med/p90/p99/max | 14/24/31/33 | 15/25/33/36 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.012 | 0.019 |
| fragmented | 0.073 | 0.045 |
| boundary F1 | 0.286 | 0.435 |
| boundary P/R | 0.25/0.34 | 0.37/0.52 |
| finalize p50/p95 ms | 1421/2516 | 1375/2547 |
| F1 gap 150 | 0.20 | 0.19 |
| F1 gap 250 | 0.35 | 0.20 |
| F1 gap 350 | 0.25 | 0.36 |
| F1 gap 600 | 0.45 | 0.70 |
| F1 gap 900 | 0.22 | 0.66 |
| punct F1 . | 0.86 | 0.84 |
| punct F1 , | 0.74 | 0.72 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

**v5dev-ru** (old = `v5dev-ru-longform` run r0, new = `v5dev-ru-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 348 | 401 |
| sec med/p90/p99/max | 5.4/8.6/9.0/9.0 | 6.6/8.7/9.0/9.0 |
| words med/p90/p99/max | 11/19/22/24 | 14/20/24/27 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.000 | 0.000 |
| fragmented | 0.057 | 0.045 |
| boundary F1 | 0.114 | 0.357 |
| boundary P/R | 0.09/0.15 | 0.30/0.45 |
| finalize p50/p95 ms | 547/1187 | 562/1406 |
| F1 gap 150 | 0.16 | 0.13 |
| F1 gap 250 | 0.08 | 0.19 |
| F1 gap 350 | 0.03 | 0.18 |
| F1 gap 600 | 0.12 | 0.50 |
| F1 gap 900 | 0.16 | 0.68 |
| punct F1 . | 0.81 | 0.50 |
| punct F1 , | 0.00 | 0.00 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

**v5dev-en-l2vi** (old = `v5dev-en-l2vi-longform` run r0, new = `v5dev-en-l2vi-longform-v3`)

| metric | old | new |
|---|---|---|
| segments | 594 | 544 |
| sec med/p90/p99/max | 3.0/7.5/8.8/9.0 | 3.3/8.1/8.9/9.0 |
| words med/p90/p99/max | 7/17/23/26 | 9/20/24/26 |
| >15 s | 0.000 | 0.000 |
| >30 words | 0.000 | 0.000 |
| fragmented | 0.101 | 0.096 |
| boundary F1 | 0.664 | 0.501 |
| boundary P/R | 0.66/0.66 | 0.54/0.47 |
| finalize p50/p95 ms | 968/2140 | 1063/2391 |
| F1 gap 150 | 0.31 | 0.10 |
| F1 gap 250 | 0.45 | 0.08 |
| F1 gap 350 | 0.71 | 0.23 |
| F1 gap 600 | 0.82 | 0.84 |
| F1 gap 900 | 0.86 | 0.82 |
| punct F1 . | 0.00 | 0.00 |
| punct F1 , | 0.00 | 0.00 |
| punct F1 ? | 0.00 | 0.00 |
| punct F1 ! | 0.00 | 0.00 |

## 5 longest finalized segments by words (dev -v3 sets, cut at 30 words)

- v5dev-vi-v3, 39 words: Phát âm trong tiếng ý tương đối dễ vì đa phần các từ đều viết sao đọc vậy mục tiêu chính của khoa học là tìm ra cách thức mà …
- v5dev-vi-v3, 38 words: Công viên có diện tích trên mười chín ngàn năm trăm ki lô mét vuông và được chia thành mười bốn khu sinh thái khác nhau mỗi khu là nơi …
- v5dev-vi-v3, 38 words: Công viên có diện tích trên mười chín ngàn năm trăm ki lô mét vuông và được chia thành mười bốn khu sinh thái khác nhau mỗi khu là nơi …
- v5dev-vi-v3, 36 words: Họ vẫn cần sự thích nghi như trước kia điều lệ cần có sự nhất trí từ tất cả các bang trước khi sửa đổi và các bang xem nhẹ …
- v5dev-vi-v3, 36 words: Bảo rằng bất cứ một hành động nào ở i rắc vào thời điểm này sẽ giúp chấm dứt chiến tranh phe phái sự gia tăng bạo lực hay sự …


## Not checked / limits
- Single run per set (as the plan says); run-to-run variation not re-measured (it was near zero in the first B-015).
- Background CPU was 20-35 % on several samples and unknown for ru; finalize latency not comparable to a quiet machine.
- Cause of the vi over-segmentation and of the en-l2vi drop at short gaps not investigated.
- Punctuation F1 uses difflib word alignment; aligned-word ratio still not measured.
- The old column is run r0 of the first B-015 on the original sets (different data), so the table mixes data change and nothing else; the engine and packs are identical.
- No audio was listened to. `v5test-*` not run (by plan).
- Machine-readable data: `b015v3_scores_<set>.json`, `b015v3_scores/`, `b015v3_runs_<set>.json`, `b015v3_stderr_*.txt`, `b015v3_tables.md`; scripts `b015v3_make_orders.py`, `b015v3_run_all.sh`, `b015v3_score_all.py`, `b015v3_make_tables.py`.
