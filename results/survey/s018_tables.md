## ASR
| Model | Set | n | WER % | CER % | decode median ms | decode p95 ms | RTF | non-Cyrillic outputs | punctuated outputs | digits in output (ref) | RAM after load MB | peak RAM MB | size MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 gigaam_v2_rnnt | fleurs | 300 | 7.69 | 5.29 | 1616 | 2822 | 0.146 | 0 | 0 | 0 (72) | 319 | 1170 | 230 |
| R1 gigaam_v2_rnnt | golos | unavailable | | | | | | | | | | | |
| R2 parakeet_tdt_0.6b_v3_int8 | fleurs | 300 | 8.30 | 2.65 | 1422 | 2481 | 0.129 | 0 | 300 | 61 (72) | 739 | 1601 | 640 |
| R2 parakeet_tdt_0.6b_v3_int8 | golos | unavailable | | | | | | | | | | | |
| R3 vosk_zipformer_ru | fleurs | 300 | 10.00 | 5.79 | 228 | 429 | 0.021 | 0 | 20 | 0 (72) | 186 | 660 | 70 |
| R3 vosk_zipformer_ru | golos | unavailable | | | | | | | | | | | |

## Translation and punctuation
| Job | Direction | n | chrF++ | time median ms | time p95 ms | output language OK / n |
|---|---|---|---|---|---|---|
| en_ru | en->ru | 1012 | 56.24 | 181 | 313 | 1012 / 1012 (ru) |
| en_ru_notag | en->ru (no >>rus<< tag) | 1012 | 56.37 | 180 | 307 | 1012 / 1012 (ru) |
| ru_en | ru->en | 1012 | 60.41 | 173 | 298 | 1011 / 1012 (en) |
| vi_ru_direct | vi->ru direct | 1012 | 34.58 | 77 | 140 | 1011 / 1012 (ru) |
| ru_vi_direct | ru->vi direct | 1012 | 40.37 | 89 | 155 | 1012 / 1012 (vi) |
| vi_en_envit5 | vi->en envit5 (leg 1) | 1012 | 60.25 | 176 | 389 | 1003 / 1012 (en) |
| vi_ru_pivot | vi->en->ru pivot | 1012 | 46.28 | 362 | 656 | 1012 / 1012 (ru) |
| en_vi_envit5 | en->vi envit5 | 1012 | 59.67 | 204 | 340 | 1012 / 1012 (vi) |
| ru_vi_pivot | ru->en->vi pivot | 1012 | 51.26 | 384 | 650 | 1012 / 1012 (vi) |
| ru_en_nopunct | ru->en (source without punctuation, lower case) | 1012 | 55.82 | 162 | 275 | 1011 / 1012 (en) |

Punctuation (G6): ru->en chrF++ with punctuated source 60.41, without punctuation (lower case) 55.82, drop 4.60 points.
Missing `>>rus<<` tag: 0 of 1012 outputs are not Russian (with tag: 0).

## RAM
| Step | working set MB | peak MB |
|---|---|---|
| baseline (audio and text loaded) | 58 | 58 |
| silero vad | 82 | 84 |
| zipformer vi loaded | 207 | 211 |
| zipformer vi after 20 utterances | 393 | 393 |
| parakeet v2 en loaded | 1045 | 1072 |
| parakeet v2 en after 20 utterances | 1227 | 1228 |
| asr ru R1 loaded | 1478 | 1481 |
| asr ru R1 after 20 utterances | 1786 | 1788 |
| envit5 loaded | 2591 | 2740 |
| envit5 after 20 sentences | 2606 | 2740 |
| tc-big en-ru loaded | 2606 | 2740 |
| tc-big en-ru after 20 sentences | 2606 | 2740 |
| tc-big ru-en loaded | 2606 | 2740 |
| tc-big ru-en after 20 sentences | 2607 | 2740 |

Peak working set 2740 MB (limit 6144 MB); ASR ru = R1; direct vi<->ru models included: False.
