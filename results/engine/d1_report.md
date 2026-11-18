# D-1 — hiệu chuẩn `assess_machine` xếp máy chuẩn vào `below_minimum` (17/11/2026)

Máy: i5-12450HX (8 nhân / 12 luồng), Windows 11 bản dựng 26300, Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, nguồn điện AC, không giới hạn nhân (không giả lập).
**Điều kiện đo: máy KHÔNG hoàn toàn yên.** Làn D-2 chạy song song; CPU hệ thống trung bình 14-26 % (mẫu 2 s, `system_cpu_mean` trong `d1_probe_*.json`). Plan đòi máy yên; số dưới đây là số đo thật ở điều kiện đó, không phải số máy yên.

## Kết luận một dòng
**Không có lỗi cách tính trong `assess_machine`, và `asr_rtf > 1` không tái hiện** (mọi lần đo 0,16-0,55). Máy bị xếp `below_minimum` ở hai test e2e vì `finalize_ms` của câu đầu đoạn en **ghép từ test_wavs** (không phải đoạn của sản phẩm) dao động 1000-1560 ms quanh ngưỡng 1500; lần gọi assess thứ hai khi đó là lần **đo lại theo hợp đồng 1.3.0** (thêm ~99 s), không phải dùng lại hồ sơ. Không sửa mã `assess_machine`, không đổi ngưỡng.

## Tái hiện (việc 1)
| Lần | Cách chạy | Bộ đoạn | asr_rtf (vi / en) | finalize_ms (vi / en) | translate_ms | Mức | Thời gian |
|---|---|---|---|---|---|---|---|
| 1a | `test_e2e_calibration` test 1 | ghép 14,7 s + 15,0 s | 0,161 / 0,488 | 515 / 1232 | 125 / 187 | (chưa xếp) | 99,5 s |
| 1b | cùng lần chạy, test 2 (assess) | ghép | gộp 0,508 | 1561 | 172 | **below_minimum** | 286 s cả hai test (đo lại) |
| 1c | lần đo lại ngay sau đó | ghép | gộp 0,499 | 1092 | 172 | minimum | |
| 2 | `test_e2e_web` (POST /machine/assess thật) | ghép | gộp 0,479 | 1514 | 156 | **below_minimum** | 98,8 s |
| 3 | sau khi sửa test: `test_e2e_calibration` | ghép | gộp 0,476 | 1498 | 156 | minimum | 193,9 s, 2 passed |

Tệp: `d1_repro_run1.log`, `d1_e2e_web_run1.log`, `d1_e2e_cal_run2.log`.

## Tách thời gian một lần hiệu chuẩn (việc 2)
Script `d1_probe.py` bọc `_measure_clip` và `_clip_final` từ NGOÀI (không sửa mã engine). Thời gian tường (s) / giây CPU của tiến trình trong lượt (`time.process_time`) / `asr_rtf` do engine báo:

| Bộ đoạn | Đoạn | Lượt | Tường | CPU tiến trình | asr_rtf | finalize_ms | translate_ms |
|---|---|---|---|---|---|---|---|
| sản phẩm (13,02 s) lần a | vi | ấm | 16,2 | — | 0,193 | 597 | 78 |
| | en | ấm | 17,5 | — | 0,551 | 945 | 94 |
| | vi | 2, 3 | 13,1 | — | 0,179-0,181 | 550 | 63-78 |
| | en | 2, 3 | 13,3 | — | 0,526-0,528 | 945, 868 | 94, 78 |
| sản phẩm lần b | en | 1, 2, 3 | 17,6 / 13,3 / 13,3 | — | 0,542 / 0,529 / 0,514 | 1273 / 1039 / 836 | 94 / 78 / 79 |
| ghép lần a | vi | 1-3 | 17,7 / 14,7 / 14,7 | 5,75 / 2,47 / 2,50 | 0,168 | 515-530 | 109 |
| | en | 1-3 | 19,6 / 15,7 / 15,8 | 10,97 / 7,08 / 7,41 | 0,468 / 0,471 / 0,493 | 998 / **1560** / **1561** | 156 / 156 / 203 |
| ghép lần b | en | 1-3 | 19,7 / 15,8 / 15,7 | — | 0,494 / 0,442 / 0,478 | 998 / 998 / **1545** | 156 |

- Mỗi lượt chạy **đúng thời gian thực** (tường ≈ độ dài âm thanh); lượt đầu thêm 2-4 s (nạp mô hình, khởi động dịch). Toàn bộ ~87 s (đoạn sản phẩm) hoặc ~98 s (đoạn ghép) = 3 lượt × 2 đoạn: **không có chờ bất thường**; "~2 phút" của E-023 là lần đo lại cộng lần đầu (2 × ~99 s) hoặc máy bận.
- Thời gian CPU en ≈ 7-11 s trên 15 s âm thanh dù `asr_threads=1`: gồm giải mã lại phần đệm cho chữ tạm (Parakeet là mô hình offline, mỗi chữ tạm giải mã lại cả đoạn đang nói), VAD, và các luồng dịch/ORT của cùng tiến trình. Vì thế en 0,5 mà vi (zipformer streaming) chỉ 0,17.
- Không tách riêng được "nạp mô hình / VAD / giải mã câu chốt / giải mã chữ tạm" từng khâu: engine không phát số đo từng khâu và tách thêm phải sửa `translate_live` (ngoài phạm vi). **Chưa kiểm** cho các khâu riêng.

## `asr_rtf` được tính từ gì (việc 2)
`translate_live/services.py:804`: `max(0, cpu_seconds) / (audio_ms/1000)`, với `cpu_seconds = process_cpu() sau - trước` quanh một lượt thu (dòng 733, 747): **giây CPU của cả tiến trình** (mọi luồng, gồm VAD, nhận dạng cả chữ tạm, dịch, và trong test cả pytest) chia giây âm thanh; hợp lượt theo `_merge_passes` (CPU mọi lượt / âm thanh mọi lượt). Mô tả ở khối checkpoint của `translate_live` ghi đúng điều này ("cận trên của CPU nhận dạng"). `assess_machine` chỉ nhận số đã tính (`aggregate_measurements` = max các đoạn) và so với `rtf_*_max = 1,0`. Không phải thời gian giải mã câu chốt; cũng không gồm nạp mô hình hay chờ WAV (CPU chứ không phải tường). **Khác `score_run` của bench**: tôi không mở `bench/` (làn D-2), nên so sánh định nghĩa trực tiếp là **chưa kiểm**; số 0,13-0,15 của B-011/B-013 là RTF giải mã, nhỏ hơn con số này vì không gồm chữ tạm và dịch.
Cấu hình đo: `calibration_tier = minimum` → `asr_threads=1, mt_threads=2, partials_enabled=true` (xác nhận trong `result.tuning` của mọi lần chạy). Tệp thật `engine/calibration/cal_{en,vi}.wav`: 44,1 kHz, 13,0 s (khác phần ghi "16 kHz 10 s" ở configs của `translate_live`, không ảnh hưởng đo). Đoạn của e2e: 14,7 s và 15,0 s ghép từ `test_wavs`. Gói en: Parakeet TDT v2 (`asr-en-parakeet-1.0.0`). QoS tiến trình (`process_qos.py`) **không đọc** ở phiên này: chưa kiểm.

## Bảng giả thuyết (việc 3)
| Giả thuyết | Bằng chứng | Đúng/sai |
|---|---|---|
| `asr_rtf` > 1 trên máy chuẩn yên | 0,16-0,55 ở 6 lần đo, CPU nền 14-26 % | **Sai** (không tái hiện) |
| `asr_rtf` đo sai đại lượng (lẫn nạp mô hình, chờ WAV) | tính từ CPU tiến trình, không gồm tường/chờ; lượt ấm và lượt thường cùng rtf | Sai; đo đúng định nghĩa đã ghi (CPU cả tiến trình) |
| `below_minimum` do `finalize_ms` của đoạn en ghép | 998 / 1560 / 1561 (a), 998 / 998 / 1545 (b), 1514 và 1561 ở e2e; câu đầu 78 ký tự gây ra | **Đúng** cho hai test e2e |
| Đoạn của sản phẩm cũng rơi xuống `below_minimum` | en 836-1273 ms (6 lượt, 2 lần), tối đa 1273 < 1500 | **Sai**: tối đa ở `minimum`/`recommended`; E-009c (32 lần) cũng không có `below_minimum` ở điều kiện `default` |
| Nhiễu CPU đẩy rtf > 1 và finalize > 2 s | E-009c `high_priority`: rtf 1,09-1,34, finalize 2-4 s, 2/8 lần `below_minimum`; E-023 chạy song song B-014 | **Đúng** (khớp số "1,0-1,2" của E-023), nhưng là máy bận, không phải lỗi tính |
| Lần assess thứ hai không dùng lại hồ sơ là lỗi mã | luật đo lại E-012: `below_minimum` + `calibration` + chưa đánh dấu → đo lại một lần, giữ mức cao hơn | Sai; đúng hợp đồng 1.3.0. Giả định sai nằm ở test |
| Nhận dạng "không dừng kịp" sau assess (E-023) | không tái hiện riêng; trong `test_e2e_web` lần assess thứ hai hết hạn 15 s rồi lỗi 409 dây chuyền ("assessment already running", "pack in use") | Hệ quả của lần đo lại ~99 s vượt `timeout=15` của test, không phải lỗi dừng luồng riêng |

## Thay đổi mã
- **Không sửa** `assess_machine` (không có lỗi cách tính; ngưỡng, hợp đồng, `rtf_*_max`, `finalize_*` giữ nguyên).
- **Sửa test có giải thích** `engine/tests/e2e/test_e2e_calibration.py::test_assess_machine_end_to_end_…`: giả định "lần hai luôn dùng lại hồ sơ" sai khi lần đầu là `below_minimum`. Nay: nếu mức đầu khác `below_minimum` thì kiểm đúng như cũ (hồ sơ bằng nhau, < 5 s); nếu `below_minimum` thì lần hai là lần đo lại hợp đồng (mức không thấp hơn), lần ba mới dùng lại hồ sơ. Thêm hằng `TIER_ORDER`. Test này không thể nghiêm ngặt hơn mà không đổi bộ đoạn.
- **Phép cắn: chưa làm.** Không có mã sản phẩm thay đổi, và đường phân nhánh của test phụ thuộc số đo thật (không tất định); khôi phục test cũ chỉ đỏ khi lần đo đầu rơi `below_minimum` (xảy ra ở 3 trong 5 lần chạy ghép của tôi). Test đơn vị đã có cho luật đo lại: `engine/tests/assess_machine/test_remeasure.py`.

## Kiểm (việc 5)
- `engine\tests\assess_machine` + `engine\tests\contract` ×3: **204 passed** mỗi lần (2,5-2,8 s).
- `test_e2e_calibration.py` sau sửa: **2 passed** (193,9 s, mức `minimum`, đo lại 0 lần ở lần chạy này).
- `test_e2e_web.py` một lần (chưa sửa, ngoài phạm vi): **2 failed, 1 passed, 3 errors** (137 s): cùng nguyên nhân (`below_minimum` rồi đo lại, `timeout=15` ở dòng 196/230). Chưa chạy lại sau lần sửa test vì không sửa được tệp đó.

## Cần từ làn khác / Orchestrator
1. `engine/tests/e2e/machine_support.py` (`make_calibration_dir`) và `engine/tests/e2e/test_e2e_web.py`: ngoài phạm vi D-1. Đề xuất: dùng bộ đoạn của sản phẩm `engine/calibration/` hoặc cắt đoạn en ghép để câu đầu dài không đứng sát ngưỡng; và `test_e2e_web` phải chịu được lần đo lại (như đã sửa ở test hiệu chuẩn) hoặc `timeout` đủ dài.
2. **Rủi ro thật cho người dùng** (không phải lỗi của D-1, ghi để Orchestrator quyết định): `finalize_ms` của en ở đoạn sản phẩm đã sát ngưỡng 1000 (836-1273), và ở đoạn xấu nhất vẫn dưới 1500; máy chuẩn không bị xếp `below_minimum` bởi đoạn sản phẩm trong 8 lượt đo của phiên này, nhưng máy bận có thể (E-009c). Luật đo lại một lần của 1.3.0 đã là lưới an toàn; hồ sơ ghi `below_minimum` vẫn tắt chữ tạm ngay trong lúc đó.

## Chưa kiểm
- Máy yên thật (CPU nền < 5 %): chưa có, D-2 chạy suốt phiên.
- Máy tối thiểu thật (4-6 nhân).
- So sánh trực tiếp với `score_run` của bench; tách từng khâu (nạp mô hình, VAD, câu chốt, chữ tạm, dịch); QoS tiến trình.
- `test_e2e_web.py` sau khi sửa (ngoài phạm vi).

---

# Bổ sung 18/11/2026 — đo lại khi máy ổn định hơn

Điều kiện: không còn tiến trình nặng của D-2 (các tiến trình dùng ~2 CPU-giây / 10 s). CPU hệ thống trung bình **17,5 %** (lần `engine_c`), **8,2 %** (`engine_d`), **7,2 %** (`spliced_c`); chưa < 5 % nên vẫn chưa gọi là "yên hẳn". Tệp: `d1_probe_{engine_c,engine_d,spliced_c}.json`, `d1_e2e_cal_run3.log`, `d1_e2e_web_run2.log`.

| Lần | Bộ đoạn | asr_rtf en (3 lượt) | finalize_ms en (3 lượt) | Trung vị -> mức |
|---|---|---|---|---|
| engine_c | sản phẩm | 0,526 / 0,540 / 0,541 | 837 / 1103 / 1088 | 1088 -> minimum |
| engine_d | sản phẩm | 0,541 / 0,552 / 0,526 | 1103 / 1087 / 820 | 1087 -> minimum |
| spliced_c | ghép | 0,450 / 0,478 / 0,508 | 1014 / 1342 / 1373 | 1342 -> minimum |

- `asr_rtf` vi 0,16-0,25, en 0,45-0,55: **không có lần nào > 1** (tổng cộng 9 lần thăm dò, mọi điều kiện).
- `test_e2e_calibration` (đã sửa): **2 passed**, 193,5 s; hồ sơ `minimum` {rtf 0,495, finalize 1310, translate 156}.
- `test_e2e_web` (không sửa): **6 passed**, 161 s; `POST /machine/assess` 98,7 s, `minimum` {rtf 0,485, finalize 1279, translate 156}. Lần trước (máy bận) cùng test này lỗi; lần này không lỗi vì lần đầu không rơi `below_minimum`.
- Kết luận giữ nguyên và mạnh hơn: khi máy ít nhiễu, máy chuẩn ra `minimum` ở cả đoạn sản phẩm lẫn đoạn ghép; `below_minimum` chỉ khi `finalize_ms` en vượt 1500 (đoạn ghép, 1560 ở máy bận). Điểm đáng chú ý: **không lần nào ra `recommended`** vì `finalize_ms` en 820-1373 trung vị trên 1000; máy chuẩn ở mức `minimum` ổn định, kéo theo advice `use_light_mode`.
- Chưa kiểm: máy < 5 % CPU nền, máy tối thiểu thật. `test_e2e_web` dựa vào việc lần đầu không `below_minimum` (vẫn dễ vỡ khi máy bận; đề xuất ở mục "Cần từ làn khác" còn nguyên).
