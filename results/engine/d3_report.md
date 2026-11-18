# D-3 — ngưỡng chọn mức theo ngôn ngữ đoạn hiệu chuẩn; làm bền e2e (phiên 033, 18/11/2026)

**Kết luận:** trên máy chuẩn yên, 6/6 lần chạy e2e đều ra `recommended` và qua; test hết dễ vỡ vì dùng đoạn hiệu chuẩn của sản phẩm. Chưa kiểm trên máy yếu (ITM).

## Bảng ngưỡng chốt câu (ms)

| Ngôn ngữ đoạn | recommended trước → sau | minimum trước → sau |
|---|---|---|
| en | 1000 → **1500** | 1500 → **2500** |
| vi và mọi ngôn ngữ khác | 1000 (giữ) | 1500 (giữ) |

`translate_*` (300/500 ms) và `rtf_*` (1,0) giữ ngưỡng chung cho mọi đoạn. Nguồn: Bảng 7.2 dòng "Tiếng Anh giọng Việt", quyết định chủ dự án 18/11.

## Thay đổi (chỉ trong phạm vi ghi)

- `assess_machine/configs.toml`: bảng `[finalize_overrides.en]`; `calibrated_note_suffix = ".calibrated"`.
- `entities.py`: `FinalizeThresholds`, nạp và kiểm bảng ghi đè (thiếu bảng, sai kiểu, khóa thừa/thiếu, số không dương, recommended > minimum → `ValueError`); `finalize_limits`; `choose_tier(..., language=None)`; `choose_tier_for_clips` (mỗi đoạn theo ngưỡng của nó, máy lấy mức THẤP NHẤT, trả thêm ngưỡng minimum của đoạn quyết định); `advice_for(..., finalize_minimum_max_ms)` cho `use_light_mode`.
- `services.py`: `_build_by_calibration` dùng `choose_tier_for_clips`; ghi chú hiệu chuẩn (xem dưới); checkpoint cập nhật. Không có nhánh `if language == "en"`: mã chỉ tra bảng.
- `routers.py`: nối ghi chú hiệu chuẩn.
- `machine_support.make_calibration_dir`: sao chép `engine/calibration/cal_*.wav` của sản phẩm thay vì ghép từ `test_wavs`.
- `test_e2e_web.py`: chịu lần đo lại của hợp đồng 1.3.0 (timeout dài cho lần hai, sau đó lần ba dùng lại hồ sơ) thay vì `timeout=15` cứng.

**Lỗi phát hiện khi chạy e2e và đã sửa:** bỏ mức tay (`PUT /machine/tier {tier: null}`) tính lại từ số đo gộp bằng ngưỡng chung nên máy en-quyết-định (en 2352 ms, `minimum`) quay về `below_minimum`; `test_e2e_calibration` đỏ. Số đo gộp không mang ngôn ngữ đoạn và hình dạng `machine_profile` không đổi, nên hồ sơ do hiệu chuẩn được ghi vào tệp cạnh hồ sơ (`profile_file + .calibrated`) lúc chuyển sang mức tay; bỏ mức tay dùng lại nếu cùng `pack_fingerprint`, `measurements`, `calibrated_wall_ms`; không khớp hoặc thiếu thì tính lại theo ngưỡng chung (cách cũ). Tệp này là dữ liệu nội bộ, không thuộc hợp đồng.

## Test mới và phép cắn

`engine/tests/assess_machine/test_d3_finalize_overrides.py`: 33 test. Các ca của plan: en 1200 + vi 600 → `recommended`; en 1800 → `minimum`; en 2600 → `below_minimum`; vi 1200 → `minimum` dù en tốt; ngôn ngữ ngoài bảng dùng ngưỡng chung; bảng thiếu/sai kiểu → `ValueError`; thêm biên 1500/2500, lời khuyên chế độ nhẹ theo ngưỡng của đoạn quyết định, số đo ghi như cũ, bỏ mức tay (có/không có ghi chú, ghi chú của lần hiệu chuẩn khác).

- Phép cắn 1: bỏ tra bảng ghi đè → **8 failed**.
- Phép cắn 2: lấy mức cao nhất thay vì thấp nhất → **9 failed**.
- `engine\tests\assess_machine` + `engine\tests\contract` ×3: **237 passed** mỗi lần.

## e2e trên máy yên (Edge đã đóng, U-016 xong; `LT_PACKS_DIR`, `LT_MODELS_DIR` đặt)

Máy: i5-12450HX, 8 nhân vật lý / 12 luồng, Windows 11, không giới hạn nhân (không phải số giả lập), CPU nền 25-39 % trước mỗi lần.

| Lần | Tệp | Kết quả | Mức | asr_rtf | finalize_ms | translate_ms |
|---|---|---|---|---|---|---|
| 1 | test_e2e_calibration | 2 passed | recommended | 0,53 | 836 (en 1103, vi 610) | 93 |
| 1 | test_e2e_web | 6 passed | recommended | 0,55 | 1103 | 94 |
| 2 | test_e2e_calibration | 2 passed | recommended | 0,53 | 854 (en 820, vi 565) | 79 |
| 2 | test_e2e_web | 6 passed | recommended | 0,55 | 820 | 94 |
| 3 | test_e2e_calibration | 2 passed | recommended | 0,57 | 946 (en 900, vi 550) | 94 |
| 3 | test_e2e_web | 6 passed | recommended | 0,66 | 1149 | 141 |

Mọi lần: không qua đường đo lại. Trong 6 lần, `finalize_ms` của en là 820-1149 ms, nằm dưới 1500 ms mới (nhưng 3 lần trên 1000 ms cũ; với ngưỡng cũ chúng sẽ là `minimum`).

Lần chạy trước trên máy không yên (Edge đang mở, tải cao): en chốt câu tới 3180 ms, RTF > 1, ra `below_minimum`; các lần đó không dùng làm số đo (xem log trong cuộc trò chuyện), chỉ cho thấy phép đo nhạy với tải nền.

## Chưa kiểm

- Máy yếu / máy tối thiểu thật (ITM): ngưỡng 1500/2500 ms chưa đối chiếu ngoài máy chuẩn.
- `test_e2e_subtitles_ws.py` cũng dùng `make_calibration_dir` (nay là đoạn sản phẩm); chưa chạy lại.
- Toàn bộ `engine\tests` chưa chạy lại; chỉ `assess_machine` + `contract` ×3 và hai tệp e2e ×3.
- Ngưỡng `translate_*` và `rtf_*` không đổi và chưa được xét lại.
