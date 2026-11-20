## ASR
| Model | n | WER % | CER % | decode median ms | decode p95 ms | RTF | wrong-language outputs (undetermined) | punctuated outputs | digits in output (ref) | RAM after load MB | peak RAM MB | size MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 parakeet_tdt_0.6b_v3_int8 | 300 | 6.28 | 2.20 | 1472 | 3247 | 0.132 | 1 (1) | 300 | 53 (61) | 741 | 1779 | 640 |
| D2 nemo_stt_de_fastconformer_hybrid_large_pc_transducer_int8 | 300 | 6.76 | 4.06 | 620 | 2597 | 0.078 | 0 (1) | 297 | 0 (61) | 228 | 1064 | 130 |

## Translation and punctuation
| Job | Direction | n | chrF++ | time median ms | time p95 ms | output language OK / n (wrong, undetermined) |
|---|---|---|---|---|---|---|
| en_de | en->de | 1012 | 60.22 | 79 | 135 | 990 / 1012 (de; 13, 9) |
| de_en | de->en | 1012 | 64.58 | 74 | 126 | 1001 / 1012 (en; 11, 0) |
| vi_de_direct | vi->de direct | 1012 | 39.22 | 74 | 131 | 995 / 1012 (de; 15, 2) |
| de_vi_direct | de->vi direct | 1012 | 42.90 | 84 | 144 | 1012 / 1012 (vi; 0, 0) |
| vi_en_envit5 | vi->en envit5 (leg 1) | 1012 | 60.25 | 407 | 733 | 1003 / 1012 (en; 9, 0) |
| vi_de_pivot | vi->en->de pivot | 1012 | 48.79 | 587 | 1030 | 992 / 1012 (de; 11, 9) |
| en_vi_envit5 | en->vi envit5 | 1012 | 59.67 | 483 | 841 | 1012 / 1012 (vi; 0, 0) |
| de_vi_pivot | de->en->vi pivot | 1012 | 52.55 | 563 | 1011 | 1012 / 1012 (vi; 0, 0) |
| de_en_nopunct | de->en (source without punctuation, lower case) | 1012 | 54.51 | 164 | 298 | 999 / 1012 (en; 10, 3) |

Punctuation (G6): de->en chrF++ with punctuated source 64.58, without punctuation (lower case) 54.51, drop 10.07 points.

## RAM
### vi_en_de (ASR de = D1; MT: envit5, en_de, de_en, vi_de, de_vi)

| Step | working set MB | peak MB |
|---|---|---|
| baseline (audio and text loaded) | 61 | 62 |
| silero vad | 87 | 89 |
| zipformer vi loaded | 211 | 215 |
| zipformer vi after 20 utterances (clips are German speech: memory only, not accuracy) | 463 | 467 |
| parakeet v2 en loaded | 1116 | 1143 |
| parakeet v2 en after 20 utterances (clips are German speech: memory only, not accuracy) | 1429 | 1432 |
| asr de D1 loaded | 2095 | 2112 |
| asr de D1 after 20 utterances (clips are German speech: memory only, not accuracy) | 2620 | 2624 |
| envit5 loaded | 2918 | 3086 |
| envit5 after 40 sentences (both directions) | 2933 | 3086 |
| opus en_de loaded | 3015 | 3086 |
| opus en_de after 20 sentences | 3018 | 3086 |
| opus de_en loaded | 3110 | 3134 |
| opus de_en after 20 sentences | 3113 | 3134 |
| opus vi_de loaded | 3203 | 3228 |
| opus vi_de after 20 sentences | 3206 | 3228 |
| opus de_vi loaded | 3298 | 3322 |
| opus de_vi after 20 sentences | 3301 | 3322 |

Peak working set 3322 MB (limit 6144 MB).

### de_ru_en (ASR de = D1; MT: en_de, de_en, en_ru, ru_en)

| Step | working set MB | peak MB |
|---|---|---|
| baseline (audio and text loaded) | 61 | 62 |
| silero vad | 87 | 91 |
| asr de D1 loaded | 760 | 779 |
| asr de D1 after 20 utterances (clips are German speech: memory only, not accuracy) | 1285 | 1288 |
| gigaam v2 ru loaded | 1534 | 1536 |
| gigaam v2 ru after 20 utterances (clips are German speech: memory only, not accuracy) | 1930 | 1932 |
| parakeet v2 en loaded | 2583 | 2609 |
| parakeet v2 en after 20 utterances (clips are German speech: memory only, not accuracy) | 2897 | 2900 |
| opus en_de loaded | 2992 | 3017 |
| opus en_de after 20 sentences | 2995 | 3017 |
| opus de_en loaded | 3086 | 3111 |
| opus de_en after 20 sentences | 3089 | 3111 |
| opus en_ru loaded | 3341 | 3493 |
| opus en_ru after 20 sentences | 3348 | 3493 |
| opus ru_en loaded | 3596 | 3751 |
| opus ru_en after 20 sentences | 3602 | 3751 |

Peak working set 3751 MB (limit 6144 MB).

## Size
| Part | files | raw MB | zip MB |
|---|---|---|---|
| asr_D1 | 4 | 639.5 | 639.5 |
| asr_D2 | 4 | 130.2 | 130.2 |
| mt_en_de | 5 | 75.0 | 73.5 |
| mt_de_en | 5 | 75.0 | 73.5 |
| mt_vi_de | 5 | 75.1 | 73.5 |
| mt_de_vi | 5 | 75.1 | 73.5 |

ASR + mt en_de + mt de_en, zip MB: D1 786.5, D2 277.2
