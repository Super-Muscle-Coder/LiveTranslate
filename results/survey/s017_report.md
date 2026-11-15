# S-017 — báo cáo đo ứng viên ASR tiếng Anh và ngưỡng chốt câu (giọng Việt)

Soạn: coding agent khảo sát, 15/11/2026. Phiên S-017 (v4, nhóm A), làn `wave43`. **Chỉ là số đo, không xếp hạng, không kết luận** (việc của Orchestrator). Kết quả chỉ đúng cho **một giọng người Việt, một micro, bộ phát triển** (189 lượt tiếng Anh, 1833 s: `v3dev-t1..t4` và phần `selection` của `ds-clean`, `ds-terms`, `ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron`). `ds-terms` được thêm vào vì có `terms`. Sáu bộ `ds-*` khó dùng lại cùng 24 câu của `ds-clean`, nên WER gộp có câu lặp. Không nạp `v3test-*` hay `split = test` (`test_clips_loaded = 0` trong mọi tệp thô).

## Phương pháp (một cho mọi cấu hình)
- Âm thanh đọc ra 16 kHz mono trong bộ nhớ. VAD: Silero của sherpa-onnx, tệp `E:\LiveTranslate_models\silero_vad\silero_vad.onnx`, `threshold 0,5`, `min_speech 250 ms`, `max_speech 30 s`, khối 30 ms, mỗi lượt một VAD mới và `flush` ở cuối. **Khác engine:** không có cắt cưỡng bức 9 s (R9).
- Mỗi đoạn VAD giải mã riêng, `num_threads = 1`, greedy (hotwords: `modified_beam_search`). Chữ các đoạn của một lượt ghép theo thứ tự thời gian rồi so với `reference_text`.
- Chuẩn hóa/WER/CER: hàm của S-002 (`scripts/survey/s002_common.py`, đã đối chiếu bench: 807 văn bản, 0 khác). WER/CER là tổng lỗi chia tổng từ/ký tự toàn bộ.
- Mỗi cấu hình chạy trong tiến trình con riêng, 3 lần lặp, **bỏ lần đầu** khi tính thời gian (`decode_ms` của đoạn = trung bình lần 2-3); chữ giống hệt giữa các lần lặp (`text_stable = True` mọi cấu hình). VAD cắt một lần rồi dùng lại cho 3 lần lặp (VAD xác định).
- Độ trễ chốt câu ước = ngưỡng im lặng + `decode_ms` của đoạn. RTF = tổng `decode_ms` / tổng thời lượng đoạn. RAM: working set của tiến trình con riêng (sau khi nạp mô hình; đỉnh cuối lần chạy, gồm cả âm thanh dữ liệu).
- Máy: i5-12450HX, 8 nhân vật lý / 12 luồng, 31,7 GB RAM, Windows 11, CPU, cắm điện; sherpa-onnx 1.13.8, Python 3.11.9; `torch_imported = False` mọi cấu hình. Không giả lập giới hạn nhân. Máy không hoàn toàn yên: lúc ghi môi trường CPU nền 25 %; runner đợi máy yên (ngưỡng 15 %) trước mỗi cấu hình và ghi `baseline_cpu_pct`, `noisy_baseline` ở `s017_summary.csv` (chỉ `E0@800ms` có `noisy_baseline = True`).

## Nguồn tải, SHA-256 (từng tệp: `s017_models.jsonl`)
Nguồn: https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/<tên>.tar.bz2. Kích thước khớp danh sách phát hành. E0 có sẵn từ S-001.

| # | Tệp | Byte | SHA-256 (tarball) | Giấy phép ghi lại |
|---|---|---|---|---|
| E1 | sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming | 501 350 460 | 99f63605b3a85a54c250c0869670a687b7d6598a47bf2421515e1f839a76e150 | NVIDIA Open Model License (theo `explainability.md`, `safety.md` đi kèm); không có tệp LICENSE |
| E2 | sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8 | 487 211 443 | 1495e91b59d7fc53ddca91f3431758ec99f8fa253fdb0e1e851be0f72b14b0f9 | CC-BY-4.0 theo `README.md` đi kèm (trọng số NVIDIA; bản xuất ONNX Apache-2.0). Trang NVIDIA chưa tra nên chưa so được hai nguồn |
| E3 | sherpa-onnx-moonshine-base-en-quantized-2026-02-27 | 111 266 225 | 43232c1d13013d37317163baec3135bd771a186a4356f28c889bab453bb0e891 | MIT cho mô hình tiếng Anh (tệp `LICENSE`; mô hình ngôn ngữ khác theo Moonshine Community License, phi thương mại) |
| E0 | parakeet-tdt-0.6b-v2-int8 (đã có) | — | xem `s001_models.jsonl` | CC-BY-4.0 theo thẻ HF trong `parakeet_hf_card` |

E3 nạp bằng `OfflineRecognizer.from_moonshine_v2` (hai tệp `.ort`), khác Moonshine v1 base của S-001/S-002. Mọi mô hình nạp được, không lỗi.

## Bảng tóm tắt, ngưỡng im lặng 450 ms (bằng engine)
| Cấu hình | WER % | CER % | Thuật ngữ đúng | Đoạn/lượt (TB) | Đoạn < 1,0 s % | decode_ms trung vị / p95 | Chốt câu ước trung vị / p95 (ms) | RTF | RAM sau nạp / đỉnh (MB) | Nạp (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| E0@450ms | 23.6 | 15.2 | 30/88 | 2.28 | 8.8 | 435 / 871 | 885 / 1321 | 0.1346 | 720 / 1171 | 1.823 |
| E1@450ms | 21.5 | 13.4 | 41/88 | 2.28 | 8.8 | 460 / 925 | 910 / 1375 | 0.1441 | 726 / 1342 | 2.102 |
| E2@450ms | 30.8 | 19.4 | 24/88 | 2.28 | 8.8 | 461 / 895 | 911 / 1345 | 0.1415 | 730 / 1351 | 1.917 |
| E3@450ms | 40.3 | 26.7 | 23/88 | 2.28 | 8.8 | 126 / 256 | 576 / 706 | 0.0392 | 219 / 489 | 0.717 |

WER theo bộ (%):

| Cấu hình | v3dev-t1 | v3dev-t2 | v3dev-t3 | v3dev-t4 | ds-clean | ds-terms | ds-quiet | ds-loud | ds-fast | ds-slow | ds-disfluent | ds-mispron |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E0@450ms | 27.1 | 24.0 | 27.6 | 18.5 | 17.3 | 28.6 | 21.1 | 17.3 | 29.5 | 16.0 | 40.4 | 48.1 |
| E1@450ms | 24.6 | 23.8 | 27.6 | 17.9 | 14.7 | 23.4 | 20.5 | 18.6 | 21.8 | 10.3 | 35.3 | 43.6 |
| E2@450ms | 32.3 | 27.2 | 28.2 | 28.1 | 29.2 | 38.3 | 28.8 | 26.9 | 27.6 | 21.1 | 48.1 | 52.6 |
| E3@450ms | 39.5 | 43.3 | 34.7 | 45.8 | 34.5 | 42.3 | 38.5 | 30.1 | 40.4 | 21.8 | 57.0 | 59.6 |

`terms`: dạng tiếng Anh của thuật ngữ có trong chữ nhận dạng (đủ từ, đã chuẩn hóa); 88 thuật ngữ trong các lượt tiếng Anh, mọi `term` đều là dạng tiếng Anh nên áp dụng được.

## Ma trận ngưỡng im lặng (E0 và E1; E1 có WER thấp nhất trong E1-E3 ở 450 ms)
| Cấu hình | WER % | CER % | Thuật ngữ đúng | Đoạn/lượt (TB) | Đoạn < 1,0 s % | decode_ms trung vị / p95 | Chốt câu ước trung vị / p95 (ms) | RTF | RAM sau nạp / đỉnh (MB) | Nạp (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| E0@250ms | 30.4 | 18.9 | 24/88 | 3.43 | 20.1 | 271 / 628 | 521 / 878 | 0.1488 | 720 / 1051 | 1.946 |
| E0@350ms | 27.3 | 17.0 | 27/88 | 2.9 | 17.2 | 327 / 732 | 677 / 1082 | 0.1461 | 720 / 1064 | 1.842 |
| E0@450ms | 23.6 | 15.2 | 30/88 | 2.28 | 8.8 | 435 / 871 | 885 / 1321 | 0.1346 | 720 / 1171 | 1.823 |
| E0@600ms | 20.4 | 13.3 | 32/88 | 1.61 | 4.3 | 679 / 1673 | 1279 / 2273 | 0.1505 | 720 / 1365 | 1.778 |
| E0@800ms | 19.4 | 12.9 | 40/88 | 1.2 | 0.4 | 760 / 2265 | 1560 / 3065 | 0.1388 | 720 / 1379 | 2.115 |
| E1@250ms | 27.9 | 17.7 | 34/88 | 3.43 | 20.1 | 273 / 630 | 523 / 880 | 0.1509 | 724 / 1136 | 2.205 |
| E1@350ms | 25.4 | 15.9 | 33/88 | 2.9 | 17.2 | 331 / 737 | 681 / 1087 | 0.1484 | 724 / 1153 | 2.21 |
| E1@450ms | 21.5 | 13.4 | 41/88 | 2.28 | 8.8 | 460 / 925 | 910 / 1375 | 0.1441 | 726 / 1342 | 2.102 |
| E1@600ms | 19.4 | 12.4 | 42/88 | 1.61 | 4.3 | 643 / 1612 | 1243 / 2212 | 0.1435 | 725 / 1464 | 1.995 |
| E1@800ms | 17.7 | 11.3 | 48/88 | 1.2 | 0.4 | 722 / 2140 | 1522 / 2940 | 0.1311 | 725 / 1774 | 1.85 |

Đoạn/lượt và tỉ lệ đoạn < 1,0 s là của VAD nên **giống hệt giữa E0 và E1** ở cùng ngưỡng. Số đoạn trung bình mỗi lượt: 250 ms: 3.43, 350 ms: 2.9, 450 ms: 2.28, 600 ms: 1.61, 800 ms: 1.2.

## Hotwords (`modified_beam_search`, 450 ms, `hotwords_score 1,5`, `max_active_paths 4`)
Danh sách: 49 thuật ngữ tiếng Anh của bộ phát triển (viết hoa, `s017_hotwords.txt`). **E0 và E1 nạp được và chạy, không lỗi.** Chỉ truyền `hotwords_file` với mặc định của `from_transducer` (`modeling_unit = 'cjkchar'`, không `bpe_vocab`); chưa thử cấu hình khác nên không biết hotwords có được mã hóa đúng đơn vị hay không. WER và thuật ngữ đúng có đổi nên có tác động.

| Cấu hình | WER % | CER % | Thuật ngữ đúng | Đoạn/lượt (TB) | Đoạn < 1,0 s % | decode_ms trung vị / p95 | Chốt câu ước trung vị / p95 (ms) | RTF | RAM sau nạp / đỉnh (MB) | Nạp (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| E0@450ms | 23.6 | 15.2 | 30/88 | 2.28 | 8.8 | 435 / 871 | 885 / 1321 | 0.1346 | 720 / 1171 | 1.823 |
| E0@450ms+hotwords | 23.0 | 14.9 | 32/88 | 2.28 | 8.8 | 450 / 928 | 900 / 1378 | 0.1406 | 720 / 1171 | 2.022 |
| E1@450ms | 21.5 | 13.4 | 41/88 | 2.28 | 8.8 | 460 / 925 | 910 / 1375 | 0.1441 | 726 / 1342 | 2.102 |
| E1@450ms+hotwords | 21.2 | 13.8 | 39/88 | 2.28 | 8.8 | 501 / 989 | 951 / 1439 | 0.1553 | 725 / 1344 | 1.972 |

Đoạn ra chữ rỗng hoặc một từ lạ: E0 thường 1/431, E0 hotwords 1/431; E1 thường 4/431, E1 hotwords 12/431. Mọi đoạn đánh dấu đều là chữ **rỗng** (không có chữ lạ một từ).

## Nhận nhầm ngôn ngữ của E2 (Parakeet v3)
Kiểm bằng bảng chữ cái (không có bộ nhận ngôn ngữ trong venv): **0 / 431 đoạn** có chữ không Latin hoặc chữ Latin có dấu (`s017_e2_language.json`). Hạn chế: chữ nhận thành ngôn ngữ Latin không dấu vẫn lọt qua kiểm này; WER của E2 cao hơn E0 và E1 ở 450 ms, chưa tách thành lỗi ngôn ngữ hay lỗi nhận dạng.

## Test và phép cắn
- `pytest scripts/asr_survey/tests`: 25 test, chạy 3 lần: 25 / 25 / 25 passed (và 3 lần nữa sau phép cắn: 25 passed).
- Phép cắn (sửa `asr_core.py`, đỏ, khôi phục từ bản sao, `cmp` giống hệt): (1) cho phép nạp `v3test-t5` → `test_v3test_sets_are_refused...[v3test-t5]` đỏ; (2) đảo thứ tự ghép đoạn → `test_segment_texts_are_joined_in_time_order` đỏ; (3) tính cả lần lặp đầu → `test_first_repeat_is_dropped_from_timing` đỏ. Mỗi lần 1 failed, 24 passed.
- `check_scope.py --lanes-file .plans\lanes\wave43.toml check`: `ok: true`, 26 tệp thuộc S-017, không tệp ngoài làn. Lần đầu báo vi phạm vì mẫu `results/survey/s017_*` không khớp thư mục con `s017_raw/`; đã đổi sang tệp phẳng `s017_raw_<nhãn>.json` (không đổi phạm vi cho phép). Trọng số nằm ngoài git (`E:\LiveTranslate_models`).
- `git status` hiện nhiều tệp ở trạng thái `A` (intent-to-add) do `check_scope.py` đặt, không phải `git add` của agent.

## Chưa kiểm
- Máy chưa thật yên (xem trên): Orchestrator chạy lại một cấu hình. Đỉnh RAM là của một tiến trình một làn, không phải 3 làn.
- Không có cắt cưỡng bức 9 s của engine; chưa đo độ trễ đầu-cuối qua engine (chỉ ngưỡng + decode).
- Một giọng, một micro; chênh lệch E0/E1 chưa có khoảng tin cậy (không chạy bootstrap, ngoài plan).
- Hotwords chưa thử `modeling_unit`/`bpe_vocab`, chưa thử E2/E3 (ngoài plan).
- Giấy phép trên trang NVIDIA chưa tra. E4 (Nemotron streaming) không đo (plan chỉ ghi nhận).

## Khối checkpoint (giao thức 07)
```
# ===WCA-CHECKPOINT-START===
# workflow: asr_survey (scripts, ngoài layer)
# clause: n/a
# component: scripts
# last_updated_by: coding-agent-survey@2026-11-15#S-017
# last_updated_at: 2026-11-15T15:45:40+07:00
#
# EXPERIENCES: [mẫu check_scope `results/survey/s017_*` không khớp thư mục con: dùng tệp phẳng; sherpa-onnx 1.13.8 nạp hotwords cho NeMo transducer không báo lỗi; E3 nạp bằng from_moonshine_v2 (.ort)]
#
# UNSOLVED_PROBLEMS: [hotwords chưa rõ đơn vị mã hóa; chưa có khoảng tin cậy; máy chưa yên hoàn toàn]
#
# EVIDENCE: [results/survey/s017_summary.csv, s017_raw_*.json, s017_models.jsonl, s017_env.txt; pytest 25 passed x3; check_scope ok]
#
# NOTES: [Orchestrator chạy lại một cấu hình trước khi khóa ngưỡng A]
# ===WCA-CHECKPOINT-END===
```
