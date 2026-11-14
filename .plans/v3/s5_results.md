# S5 results: v3 verdict on the test set (14/11/2026)

Orchestrator v3. Test set t5 (conversation) + t6 (lecture), 153 sentences (en 80 / vi 73), one speaker (spk01), recorded 14/11. Lock A and Lock B as in `thresholds.md` (Lock B sha at lock `ed7ab6bb…49783`). Everything below re-read by the Orchestrator from the run folders.

## Procedure
- v2 baseline: git worktree at `9a569b8` (pre E-020); reproduced the 11/11 dev-set v2 run 170/170 identical (3 of 3 runs) before touching the test set.
- Text: `text-eval` v2, v3 (glossary `engine_data_v3`), NLLB-600M beam 4; `text-score` (COMET wmt22-comet-da). NLLB needed the 1.3B HF folder as `--tokenizer-dir` (600M HF folder was deleted; the 4 tokenizer files are byte-identical to the S-012 records).
- Blind sheet 3: all 153 sentences x 3 systems + 46 hidden repeats = 505 rows. Owner graded first; Orchestrator graded `sheet_orch.csv` afterwards without opening the owner file.
- Audio: 4 repeats per test set (r0 dropped), D-1a 40 % 2 repeats (r0 dropped, report only). One t5-vi run was interrupted (window closed) and re-run from scratch; the partial and duplicate r0 folders are in `out_s5_failed`.

## Key fact
v3 and v2 give **identical output on 149 of 153 test sentences** (en→vi 80/80, vi→en 69/73; COMET per sentence differs on 4). E-020 rules target English output and the glossary terms rarely occur in the test set, so v3's fixes barely fire here. Any owner score difference between v2 and v3 is therefore almost entirely grading noise on identical text.

## Lock A (text)
Gate grades = owner sheet. Direction label = source language.

| | v2 | v3 | v3 − v2 | rule | |
|---|---|---|---|---|---|
| A2 Nghĩa en→vi | 4.76 | 4.79 | +0.03 | ≥ −0.10 | pass |
| A2 Nghĩa vi→en | 4.07 | 4.05 | −0.02 | ≥ −0.10 | pass |
| A3 Tự nhiên en→vi | 4.64 | 4.66 | +0.02 | ≥ −0.10 | pass |
| A3 Tự nhiên vi→en | 4.37 | 4.32 | −0.05 | ≥ −0.10 | pass |
| A4 pooled Nghĩa | | | +0.007; sign 7/8, p = 0.70 | ≥ +0.25 and p < 0.05 | **fail** |
| A5 COMET en→vi | 0.8878 | 0.8878 | 0.0000 | ≥ −0.005 | pass |
| A5 COMET vi→en | 0.8001 | 0.8010 | +0.0009 | ≥ −0.005 | pass |
| A6 translate_ms p95 (text) | 125 | 125 / 125 | | ≤ 1000 | pass |

Orchestrator second opinion (not gate): v3 − v2 Nghĩa 0.00 (0/0), Tự nhiên +0.03 (4 wins / 0 losses, p = 0.06). Two-grader agreement: Nghĩa 288/459 same, 42 differ by ≥ 2; Tự nhiên 277/459 same, 38 differ by ≥ 2. Owner hidden-repeat consistency 32/46 same on each criterion. The Orchestrator's 46/46 is not a consistency measure: it graded each distinct (source, translation) pair once and copied the score.

NLLB-600M b4 (reference only): owner Nghĩa en→vi 3.81, vi→en 3.05; COMET 0.847 / 0.727; translate p95 640 / 594 ms. Clearly below v2/v3, as on the dev set.

## Lock B (audio, test set, r1-r3)
| | t5 en | t5 vi | t6 en | t6 vi | rule | |
|---|---|---|---|---|---|---|
| B1 errors / lost chunks / broken TERM | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | all 0 | pass |
| B2 peak RAM (MB) | 1675 | 670 | 1678 | 651 | ≤ 12 GB | pass |
| B3 translate p95 (ms) | 125 | 203 | 110 | 172 | ≤ 1000 | pass |

B4 (D-1a 40 %, report only): 32 runs, 0 errors, 0 lost chunks, 0 broken placeholders; RAM 600-1678 MB; translate p95 ≤ 187 ms. Final-source p95 for English 1.4-1.5 s on the test set, 1.6-2.4 s on D-1a (`slow`, `mispron`, `disfluent`): ASR + VAD, not MT. English WER 18.3 % on t5 (one speaker, accent; D13, v4).

## Verdict
Lock B outcome rule applies: A4 fails, A2, A3, A5 and B1-B3 pass → **release 3.0.0, labelled "non-inferior with targeted fixes"**. On this test set v3 is indistinguishable from v2; its gains (English detokenisation, sentence-initial capital, retry on copy-through, multi-word glossary) are shown on the dev set and D-1a terms, not here.

## Known issues found during S5
- Term score en→vi is 0/0 on the test set (and the audio en "Thuật ngữ đúng" shows 0.0 %): `v3_script_tool.py build` matches Vietnamese term forms against English source text (45 warnings at build). Tool bug, report-only metric; fix before v4 term measurement.
- `make_s5_audio_orders.py` first wrote `pack_archives: []` (ERR_PACK_MISSING); fixed to the four 1.0.0 pack archives, as in M1-audio.
- Runbook: NLLB venv is `scripts\survey`, not `scripts\baseline`; tokenizer dir as above.
