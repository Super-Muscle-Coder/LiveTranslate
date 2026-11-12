# M1-audio results — v3 engine (envit5 + E-020, no glossary), dev set (12/11/2026)

Runs: `order_v3ea_t{1..4}_{vi,en}.json`, 4 repeats each, r0 dropped (3 kept), owner's machine (i5-12450HX, full cores, `cpu_core_limit = null`), tuning asr 1 / mt 2 / partials on — matched against `session_start.detail` on t3-vi before the rest. No errors in any log. Engine-side latency (no UI). One speaker (owner reads both roles). Reports: `m1_audio_findings/` (bench `summarize`, medians of 3 repeats).

"en" = English speech → ASR Parakeet → en→vi. "vi" = Vietnamese speech → Zipformer-vi → vi→en.

| set | dir | ASR WER | COMET (ASR→MT) | to-translation p50 / p95 ms | translate p95 ms | peak RSS MB |
|---|---|---|---|---|---|---|
| t1 | en | 26.1 % | 0.578 | 1016 / 1828 | 141 | 1669 |
| t1 | vi | 3.7 % | 0.780 | 625 / 1125 | 188 | 678 |
| t2 | en | 24.3 % | 0.616 | 984 / 1547 | 141 | 1669 |
| t2 | vi | 6.2 % | 0.742 | 672 / 922 | 250 | 688 |
| t3 | en | 27.6 % | 0.621 | 969 / 2141 | 172 | 1669 |
| t3 | vi | 5.0 % | 0.670 | 673 / 1656 | 250 | 683 |
| t4 | en | 17.9 % | 0.698 | 1172 / 2469 | 203 | 1669 |
| t4 | vi | 4.6 % | 0.799 | 625 / 828 | 187 | 649 |

Same sentences on correct text (v3c, `text-score`): COMET en→vi 0.8785, vi→en 0.8472.

## Reading
1. **Error allocation:** the dominant loss is **English ASR** on this speaker (WER 18–28 %, above Table 7.2 minimum 12 %); en→vi COMET drops from 0.879 on text to ~0.58–0.70. Vietnamese ASR is good (WER 4–6 %); vi→en drops less (0.847 → ~0.67–0.80). A better MT core cannot recover words the ASR missed: the next quality lever is ASR (English), consistent with the v3 core decision. Caveat: one speaker, Vietnamese native reading English — the English WER is partly an accent effect and may not generalise.
2. **Latency:** translation itself is small (p95 ≤ 250 ms). The en path is dominated by Parakeet decode (p95 0.67–1.09 s) + VAD wait (~0.5 s): to-translation p95 1.5–2.5 s; finalize p95 exceeds Table 7.2 minimum (1500 ms) on t1/t3/t4-en. The vi path stays ≤ 1.66 s.
3. **Resources:** peak RSS ≤ 1.7 GB (A7 ≤ 12 GB: pass). CPU p95 ≤ 9.2 % of the machine.
4. Glossary was not enabled in these runs (`engine_data_audio` has none); terms-correct figures here are not comparable with the text runs.

## Use
Baseline for Lock B (audio thresholds) and for S5 on the test set. Recorded as v4 direction: English ASR robustness to Vietnamese-accented speech.
