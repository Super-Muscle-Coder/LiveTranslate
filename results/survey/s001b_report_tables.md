# Bảng sinh tự động S-001b (s001b_make_report.py)

- Số dòng: ASR 37, MT 33, đồng thời 30.
- Cấu hình lỗi (status khác ok): không.
- Dòng noisy_baseline: 0 (không).
- Dòng low_sample (đồng thời): 9.
- torch_imported true: 0.
- Lệch bộ nhân so với plan: không.

## Bảng A — Nhận dạng: RTF theo số luồng (10 lượt đo, đoạn 10 s)

Ký hiệu ⚠ = RTF trung vị > 1.15× trung vị tốt nhất của cùng (mô hình, bộ nhân). ★ = trung vị tốt nhất của chuỗi.

| Mô hình | Bộ nhân | CPU logic | Nhân vật lý | num_threads | RTF trung vị | RTF max | cpu_over_wall | noisy | Nguồn |
|---|---|---|---|---|---|---|---|---|---|
| zipformer_vi | P2 | 2 | 2 | 1 | 0.0209 ★ | 0.0214 | 0.993 | False | s001b_asr_threads.jsonl:1 |
| zipformer_vi | P2 | 2 | 2 | 2 | 0.0335 ⚠ | 0.0622 | 1.895 | False | s001b_asr_threads.jsonl:2 |
| zipformer_vi | P2 | 2 | 2 | 3 | 0.0702 ⚠ | 0.0824 | 1.936 | False | s001b_asr_threads.jsonl:3 |
| zipformer_vi | P2 | 2 | 2 | 4 | 0.0895 ⚠ | 0.1383 | 1.967 | False | s001b_asr_threads.jsonl:4 |
| zipformer_vi | P2HT | 4 | 2 | 1 | 0.0209 ⚠ | 0.0217 | 0.997 | False | s001b_asr_threads.jsonl:5 |
| zipformer_vi | P2HT | 4 | 2 | 2 | 0.0165 ★ | 0.0198 | 3.867 | False | s001b_asr_threads.jsonl:6 |
| zipformer_vi | P2HT | 4 | 2 | 3 | 0.0357 ⚠ | 0.0515 | 3.993 | False | s001b_asr_threads.jsonl:7 |
| zipformer_vi | P2HT | 4 | 2 | 4 | 0.0620 ⚠ | 0.0701 | 3.941 | False | s001b_asr_threads.jsonl:8 |
| zipformer_vi | P2HT | 4 | 2 | 6 | 0.0799 ⚠ | 0.1240 | 3.976 | False | s001b_asr_threads.jsonl:9 |
| zipformer_vi | P4 | 4 | 4 | 1 | 0.0208 ⚠ | 0.0214 | 0.993 | False | s001b_asr_threads.jsonl:10 |
| zipformer_vi | P4 | 4 | 4 | 2 | 0.0149 ★ | 0.0162 | 3.909 | False | s001b_asr_threads.jsonl:11 |
| zipformer_vi | P4 | 4 | 4 | 3 | 0.0238 ⚠ | 0.0316 | 3.962 | False | s001b_asr_threads.jsonl:12 |
| zipformer_vi | P4 | 4 | 4 | 4 | 0.0608 ⚠ | 0.0749 | 3.587 | False | s001b_asr_threads.jsonl:13 |
| zipformer_vi | P4 | 4 | 4 | 5 | 0.0783 ⚠ | 0.0830 | 3.872 | False | s001b_asr_threads.jsonl:14 |
| zipformer_vi | P4 | 4 | 4 | 6 | 0.0812 ⚠ | 0.0978 | 3.825 | False | s001b_asr_threads.jsonl:15 |
| zipformer_vi | P4HT | 8 | 4 | 1 | 0.0235 ⚠ | 0.0243 | 0.98 | False | s001b_asr_threads.jsonl:16 |
| zipformer_vi | P4HT | 8 | 4 | 2 | 0.0179 ★ | 0.0197 | 3.986 | False | s001b_asr_threads.jsonl:17 |
| zipformer_vi | P4HT | 8 | 4 | 4 | 0.0274 ⚠ | 0.0389 | 7.618 | False | s001b_asr_threads.jsonl:18 |
| zipformer_vi | P4HT | 8 | 4 | 6 | 0.0459 ⚠ | 0.0588 | 7.946 | False | s001b_asr_threads.jsonl:19 |
| zipformer_vi | P4HT | 8 | 4 | 8 | 0.0500 ⚠ | 0.0651 | 7.747 | False | s001b_asr_threads.jsonl:20 |
| zipformer_vi | P4HT | 8 | 4 | 10 | 0.0879 ⚠ | 0.0975 | 7.811 | False | s001b_asr_threads.jsonl:21 |
| zipformer_vi | E4 | 4 | 4 | 1 | 0.0574 ⚠ | 0.0597 | 0.975 | False | s001b_asr_threads.jsonl:22 |
| zipformer_vi | E4 | 4 | 4 | 2 | 0.0357 ★ | 0.0367 | 3.874 | False | s001b_asr_threads.jsonl:23 |
| zipformer_vi | E4 | 4 | 4 | 3 | 0.0875 ⚠ | 0.0895 | 3.953 | False | s001b_asr_threads.jsonl:24 |
| zipformer_vi | E4 | 4 | 4 | 4 | 0.1264 ⚠ | 0.1276 | 3.944 | False | s001b_asr_threads.jsonl:25 |
| zipformer_vi | E4 | 4 | 4 | 5 | 0.1652 ⚠ | 0.1699 | 3.943 | False | s001b_asr_threads.jsonl:26 |
| zipformer_vi | E4 | 4 | 4 | 6 | 0.1925 ⚠ | 0.2060 | 3.885 | False | s001b_asr_threads.jsonl:27 |
| parakeet_tdt_0.6b_v2 | P4 | 4 | 4 | 1 | 0.1422 ⚠ | 0.1430 | 0.972 | False | s001b_asr_threads.jsonl:28 |
| parakeet_tdt_0.6b_v2 | P4 | 4 | 4 | 2 | 0.0775 ★ | 0.0789 | 3.079 | False | s001b_asr_threads.jsonl:29 |
| parakeet_tdt_0.6b_v2 | P4 | 4 | 4 | 3 | 0.1027 ⚠ | 0.1101 | 3.679 | False | s001b_asr_threads.jsonl:30 |
| parakeet_tdt_0.6b_v2 | P4 | 4 | 4 | 4 | 0.1540 ⚠ | 0.1609 | 3.878 | False | s001b_asr_threads.jsonl:31 |
| parakeet_tdt_0.6b_v2 | P4 | 4 | 4 | 6 | 0.2298 ⚠ | 0.2348 | 3.953 | False | s001b_asr_threads.jsonl:32 |
| parakeet_tdt_0.6b_v2 | E4 | 4 | 4 | 1 | 0.4321 ⚠ | 0.4447 | 0.984 | False | s001b_asr_threads.jsonl:33 |
| parakeet_tdt_0.6b_v2 | E4 | 4 | 4 | 2 | 0.2264 | 0.2324 | 2.35 | False | s001b_asr_threads.jsonl:34 |
| parakeet_tdt_0.6b_v2 | E4 | 4 | 4 | 3 | 0.2234 ★ | 0.2264 | 3.279 | False | s001b_asr_threads.jsonl:35 |
| parakeet_tdt_0.6b_v2 | E4 | 4 | 4 | 4 | 0.2299 | 0.2541 | 3.909 | False | s001b_asr_threads.jsonl:36 |
| parakeet_tdt_0.6b_v2 | E4 | 4 | 4 | 6 | 0.4535 ⚠ | 0.4863 | 3.975 | False | s001b_asr_threads.jsonl:37 |

## Bảng B — Dịch envit5 vi-en: thời gian một câu (s) theo num_threads và env_variant

| Bộ nhân | env_variant | num_threads | trung vị | p95 | max | cpu_over_wall | noisy | Nguồn |
|---|---|---|---|---|---|---|---|---|
| P2HT | default | 1 | 0.1632 | 0.2275 | 0.4414 | 0.966 | False | s001b_mt_threads.jsonl:1 |
| P2HT | default | 2 | 0.0971 | 0.1301 | 0.2034 | 1.959 | False | s001b_mt_threads.jsonl:2 |
| P2HT | default | 3 | 0.1069 | 0.1494 | 0.3533 | 2.821 | False | s001b_mt_threads.jsonl:3 |
| P2HT | default | 4 | 0.0864 | 0.1065 | 0.1842 | 3.925 | False | s001b_mt_threads.jsonl:4 |
| P2HT | default | 6 | 0.1278 | 0.2037 | 0.4244 | 3.672 | False | s001b_mt_threads.jsonl:5 |
| P4 | default | 1 | 0.1485 | 0.1840 | 0.3987 | 0.977 | False | s001b_mt_threads.jsonl:6 |
| P4 | default | 2 | 0.0894 | 0.1070 | 0.1833 | 1.967 | False | s001b_mt_threads.jsonl:7 |
| P4 | default | 3 | 0.0814 | 0.1268 | 0.3031 | 2.855 | False | s001b_mt_threads.jsonl:8 |
| P4 | default | 4 | 0.0718 | 0.1192 | 0.2185 | 3.864 | False | s001b_mt_threads.jsonl:9 |
| P4 | default | 6 | 0.1228 | 0.2153 | 0.3976 | 3.683 | False | s001b_mt_threads.jsonl:10 |
| E4 | default | 1 | 0.2495 | 0.3090 | 0.5203 | 0.982 | False | s001b_mt_threads.jsonl:11 |
| E4 | default | 2 | 0.1618 | 0.1993 | 0.3336 | 1.919 | False | s001b_mt_threads.jsonl:12 |
| E4 | default | 3 | 0.1426 | 0.1749 | 0.2856 | 2.826 | False | s001b_mt_threads.jsonl:13 |
| E4 | default | 4 | 0.1380 | 0.1703 | 0.2824 | 3.658 | False | s001b_mt_threads.jsonl:14 |
| E4 | default | 6 | 0.1733 | 0.2103 | 0.3780 | 3.516 | False | s001b_mt_threads.jsonl:15 |
| P2HT | OMP_WAIT_POLICY=PASSIVE | 2 | 0.1316 | 0.1791 | 0.3625 | 1.436 | False | s001b_mt_threads.jsonl:16 |
| P2HT | OMP_WAIT_POLICY=PASSIVE | 4 | 0.1444 | 0.1757 | 0.3817 | 2.144 | False | s001b_mt_threads.jsonl:17 |
| P2HT | OMP_WAIT_POLICY=PASSIVE | 6 | 0.1651 | 0.2121 | 0.4063 | 2.23 | False | s001b_mt_threads.jsonl:18 |
| P4 | OMP_WAIT_POLICY=PASSIVE | 2 | 0.1353 | 0.1844 | 0.3067 | 1.437 | False | s001b_mt_threads.jsonl:19 |
| P4 | OMP_WAIT_POLICY=PASSIVE | 4 | 0.1220 | 0.1492 | 0.2502 | 2.386 | False | s001b_mt_threads.jsonl:20 |
| P4 | OMP_WAIT_POLICY=PASSIVE | 6 | 0.1551 | 0.1870 | 0.3010 | 2.119 | False | s001b_mt_threads.jsonl:21 |
| E4 | OMP_WAIT_POLICY=PASSIVE | 2 | 0.2894 | 0.3890 | 0.6419 | 1.186 | False | s001b_mt_threads.jsonl:22 |
| E4 | OMP_WAIT_POLICY=PASSIVE | 4 | 0.2664 | 0.3383 | 0.5535 | 1.807 | False | s001b_mt_threads.jsonl:23 |
| E4 | OMP_WAIT_POLICY=PASSIVE | 6 | 0.2817 | 0.3805 | 0.5700 | 2.123 | False | s001b_mt_threads.jsonl:24 |
| P2HT | KMP_BLOCKTIME=0 | 2 | 0.1328 | 0.1767 | 0.3335 | 1.464 | False | s001b_mt_threads.jsonl:25 |
| P2HT | KMP_BLOCKTIME=0 | 4 | 0.1487 | 0.2049 | 0.3782 | 2.074 | False | s001b_mt_threads.jsonl:26 |
| P2HT | KMP_BLOCKTIME=0 | 6 | 0.1622 | 0.1934 | 0.3134 | 2.239 | False | s001b_mt_threads.jsonl:27 |
| P4 | KMP_BLOCKTIME=0 | 2 | 0.1334 | 0.1615 | 0.3400 | 1.466 | False | s001b_mt_threads.jsonl:28 |
| P4 | KMP_BLOCKTIME=0 | 4 | 0.1217 | 0.1454 | 0.2354 | 2.402 | False | s001b_mt_threads.jsonl:29 |
| P4 | KMP_BLOCKTIME=0 | 6 | 0.1490 | 0.1765 | 0.2905 | 2.222 | False | s001b_mt_threads.jsonl:30 |
| E4 | KMP_BLOCKTIME=0 | 2 | 0.2743 | 0.3571 | 0.5634 | 1.173 | False | s001b_mt_threads.jsonl:31 |
| E4 | KMP_BLOCKTIME=0 | 4 | 0.2709 | 0.3474 | 0.5869 | 1.804 | False | s001b_mt_threads.jsonl:32 |
| E4 | KMP_BLOCKTIME=0 | 6 | 0.2811 | 0.3479 | 0.5494 | 2.14 | False | s001b_mt_threads.jsonl:33 |

## Bảng D — Đồng thời Zipformer-vi + envit5 (60 s mỗi cấu hình)

`suy biến` = dưới 10 câu dịch xong (low_sample): không trích trung vị/p95. Dòng `run_tag` ≠ run1 là lượt lặp.

| Bộ nhân | CPU logic | (ASR,MT) | Tổng luồng | run | Câu dịch xong | Dịch trung vị (s) | Dịch p95 (s) | Dịch max (s) | Giải mã ASR | RTF ASR trung vị | cpu_over_wall | noisy | Nguồn |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P2HT | 4 | (1,1) | 2 | run1 | 325 | 0.178 | 0.253 | 0.458 | 585 | 0.0245 | 1.968 | False | s001b_concurrent_threads.jsonl:1 |
| P4 | 4 | (1,1) | 2 | run1 | 327 | 0.176 | 0.257 | 0.523 | 605 | 0.0231 | 1.928 | False | s001b_concurrent_threads.jsonl:2 |
| E4 | 4 | (1,1) | 2 | run1 | 205 | 0.283 | 0.376 | 0.706 | 244 | 0.0590 | 1.947 | False | s001b_concurrent_threads.jsonl:3 |
| P2HT | 4 | (1,2) | 3 | run1 | 372 | 0.151 | 0.275 | 0.417 | 435 | 0.0327 | 2.784 | False | s001b_concurrent_threads.jsonl:4 |
| P4 | 4 | (1,2) | 3 | run1 | 513 | 0.111 | 0.170 | 0.359 | 593 | 0.0236 | 2.878 | False | s001b_concurrent_threads.jsonl:5 |
| E4 | 4 | (1,2) | 3 | run1 | 300 | 0.191 | 0.276 | 0.580 | 232 | 0.0618 | 2.866 | False | s001b_concurrent_threads.jsonl:6 |
| P2HT | 4 | (1,3) | 4 | run1 | 436 | 0.127 | 0.237 | 0.711 | 399 | 0.0354 | 3.728 | False | s001b_concurrent_threads.jsonl:7 |
| P4 | 4 | (1,3) | 4 | run1 | 568 | 0.099 | 0.158 | 0.414 | 583 | 0.0246 | 3.796 | False | s001b_concurrent_threads.jsonl:8 |
| E4 | 4 | (1,3) | 4 | run1 | 349 | 0.163 | 0.239 | 0.424 | 220 | 0.0653 | 3.792 | False | s001b_concurrent_threads.jsonl:9 |
| P2HT | 4 | (2,1) | 3 | run1 | 225 | 0.256 | 0.391 | 0.654 | 490 | 0.0280 | 3.934 | False | s001b_concurrent_threads.jsonl:10 |
| P4 | 4 | (2,1) | 3 | run1 | 191 | 0.314 | 0.450 | 0.808 | 752 | 0.0172 | 3.894 | False | s001b_concurrent_threads.jsonl:11 |
| E4 | 4 | (2,1) | 3 | run1 | 170 | 0.345 | 0.458 | 0.840 | 263 | 0.0552 | 3.907 | False | s001b_concurrent_threads.jsonl:12 |
| P2HT | 4 | (3,1) | 4 | run1 | 164 | 0.352 | 0.535 | 0.870 | 290 | 0.0485 | 3.97 | False | s001b_concurrent_threads.jsonl:13 |
| P4 | 4 | (3,1) | 4 | run1 | 165 | 0.354 | 0.503 | 0.867 | 430 | 0.0321 | 3.819 | False | s001b_concurrent_threads.jsonl:14 |
| E4 | 4 | (3,1) | 4 | run1 | 120 | 0.493 | 0.685 | 1.302 | 158 | 0.0936 | 3.975 | False | s001b_concurrent_threads.jsonl:15 |
| P2HT | 4 | (2,2) | 4 | run1 | 58 | 1.037 | 2.214 | 2.426 | 510 | 0.0268 | 3.939 | False | s001b_concurrent_threads.jsonl:16 |
| P4 | 4 | (2,2) | 4 | run1 | 7 | suy biến | suy biến | 17.497 | 563 | 0.0268 | 3.805 | False | s001b_concurrent_threads.jsonl:17 |
| E4 | 4 | (2,2) | 4 | run1 | 3 | suy biến | suy biến | 32.994 | 420 | 0.0341 | 3.975 | False | s001b_concurrent_threads.jsonl:18 |
| P2HT | 4 | (3,2) | 5 | run1 | 6 | suy biến | suy biến | 16.227 | 277 | 0.0495 | 3.894 | False | s001b_concurrent_threads.jsonl:19 |
| P4 | 4 | (3,2) | 5 | run1 | 21 | 1.762 | 12.460 | 12.783 | 250 | 0.0593 | 3.816 | False | s001b_concurrent_threads.jsonl:20 |
| E4 | 4 | (3,2) | 5 | run1 | 1 | suy biến | suy biến | 60.721 | 187 | 0.0798 | 3.926 | False | s001b_concurrent_threads.jsonl:21 |
| P2HT | 4 | (4,2) | 6 | run1 | 1 | suy biến | suy biến | 60.830 | 214 | 0.0642 | 3.88 | False | s001b_concurrent_threads.jsonl:22 |
| P4 | 4 | (4,2) | 6 | run1 | 1 | suy biến | suy biến | 61.024 | 298 | 0.0469 | 3.86 | False | s001b_concurrent_threads.jsonl:23 |
| E4 | 4 | (4,2) | 6 | run1 | 1 | suy biến | suy biến | 61.171 | 131 | 0.1100 | 3.916 | False | s001b_concurrent_threads.jsonl:24 |
| P2HT | 4 | (3,2) | 5 | rep2 | 10 | 4.991 | 21.345 | 21.345 | 280 | 0.0489 | 3.893 | False | s001b_concurrent_threads.jsonl:25 |
| P4 | 4 | (3,2) | 5 | rep2 | 14 | 3.724 | 14.470 | 14.470 | 254 | 0.0551 | 3.747 | False | s001b_concurrent_threads.jsonl:26 |
| E4 | 4 | (3,2) | 5 | rep2 | 1 | suy biến | suy biến | 61.093 | 199 | 0.0734 | 3.952 | False | s001b_concurrent_threads.jsonl:27 |
| P2HT | 4 | (3,2) | 5 | rep3 | 10 | 4.478 | 14.417 | 14.417 | 248 | 0.0542 | 3.884 | False | s001b_concurrent_threads.jsonl:28 |
| P4 | 4 | (3,2) | 5 | rep3 | 15 | 3.221 | 10.655 | 10.655 | 270 | 0.0543 | 3.809 | False | s001b_concurrent_threads.jsonl:29 |
| E4 | 4 | (3,2) | 5 | rep3 | 1 | suy biến | suy biến | 61.301 | 188 | 0.0775 | 3.868 | False | s001b_concurrent_threads.jsonl:30 |
