# E-012 — báo cáo cuối phiên (02/11/2026)

**Kết luận:** Việc 0-3 xong. Engine giữ mọi câu chốt và bản dịch của phiên gần nhất trong RAM và mở `GET /subtitles/transcript`; hồ sơ `below_minimum` do hiệu chuẩn được đo lại đúng một lần trong lời gọi `assess`, giữ mức cao hơn. Các số dưới đây là số tôi tự chạy (Windows, Python 3.11, venv engine); Orchestrator chạy lại.

## pytest

| Mốc | Kết quả |
|---|---|
| Đầu (trước khi sửa, hợp đồng 1.3.0 đã vào `.contracts/`) | 2154 passed, 37 skipped, **2 failed có chủ đích** (`test_endpoint_keys_are_router_methods_and_addresses_match`, `test_every_network_endpoint_is_done_or_deferred_exactly_once`: thiếu `get_transcript` / `GET /subtitles/transcript`) |
| Cuối, lần 1 / 2 / 3 (toàn bộ `engine/tests`) | **2197 passed, 38 skipped** ×3 (140 s, 148 s, 127 s), 0 failed |

+43 passed so với mốc đầu (+2 test hợp đồng hết đỏ); +1 skipped là e2e mới (cần `LT_PACKS_DIR`/`LT_MODELS_DIR`). Kiểm cấm PyTorch: `find_spec('torch')` = None trong venv engine.

Hai test cũ đổi **theo hợp đồng 1.3.0** (không nới ngưỡng): `test_publish_subtitles_contract.py` (thêm `get_transcript` vào tập phương thức công khai, tiêu đề 1.1.0 → 1.3.0), `test_contract_coverage.py` (22 → 23 tuyến, 24 → 25 điểm mạng).

## Việc làm

- `publish_subtitles`: kho `_transcript` riêng với `_history`, cập nhật trong `_publish` (cùng khóa với `_seq`); chỉ `source_final` và `translation` của một `session_id`; bản tin hay notice của phiên khác xóa kho; dừng phiên không xóa. Giới hạn `transcript_max_messages = 20000` (configs.toml), vượt thì bỏ bản cũ nhất và `truncated = true`. `get_transcript()` chụp `messages` và `last_seq` trong một lần giữ khóa. Route `GET /subtitles/transcript` (một dòng ở `routes.py`, input none).
- `assess_machine`: `assess()` gặp hồ sơ hợp lệ `below_minimum` + `calibration` + chưa đánh dấu với `pack_fingerprint` này thì hiệu chuẩn lại (cùng `_build_by_calibration`), giữ mức cao hơn (bằng nhau → hồ sơ mới), đánh dấu, áp dụng, trả. Dấu = tệp `machine_profile.json.remeasured` cạnh hồ sơ (Config `remeasure_marker_suffix`), ghi nguyên tử, tệp thiếu/hỏng = chưa đo lại. `machine_profile` và tệp hồ sơ không đổi hình dạng.
- **Lựa chọn khi đo lại lỗi (PortFailure 404/409/422):** giữ và áp dụng hồ sơ cũ, `assess` vẫn 200, **không đánh dấu** nên lần sau thử lại. Không thêm tên sự kiện: `tier_chosen` ghi mức cuối (cả khi giữ hồ sơ cũ sau lần đo lại thành công).
- Không đụng: `_history`, `_resume_messages`, `subscribe`, hàng đợi, mã đóng WS, `process_qos`.
- **Query lạ:** `GET /subtitles/transcript?x=1` bị lớp HTTP trả 400 (`BadRequest("unexpected query string")`) như mọi GET `input none` hiện có — không bỏ qua. Plan viết "bỏ qua theo cách các route GET khác"; tôi theo cách thực tế của mã (từ chối), không đổi `app.py`. Báo để Orchestrator biết.
- Quy ước 6: kho chỉ trong RAM; route và Service không ghi sự kiện mới, không `text` mới. Test khóa: số sự kiện nhật ký không đổi sau `get_transcript`; quét nhật ký sau 29 câu với `log_text` tắt không thấy chuỗi bí mật; `export_diagnostics` không được sửa.

## Bảng phép cắn (mỗi phép áp vào mã, chạy test của làn, rồi khôi phục)

| # | Phép cắn | Kết quả | Test đỏ |
|---|---|---|---|
| a | kho giữ cả chữ tạm | bị bắt | `test_long_session_keeps_every_final_and_translation_in_order_without_partials_or_notices` |
| b | không xóa kho khi đổi phiên | bị bắt | `test_new_session_clears_the_store_and_a_notice_of_a_new_session_does_too` |
| c | xóa kho khi dừng | bị bắt | `test_stopping_a_session_keeps_the_store` |
| d | `last_seq` chụp ngoài khóa | bị bắt | `test_snapshot_is_consistent_with_seq_under_concurrent_publishing` (bất biến `last_seq == seq cuối`, switchinterval 1e-6, 3000 lần chụp) |
| e | bỏ kiểm token ở route | bị bắt | `test_web_guard.py::test_missing_token_is_401[GET /subtitles/transcript]` |
| f | ghi `text` của kho vào nhật ký | bị bắt | `test_store_adds_no_event_and_no_new_text_to_the_event_log` |
| g | luôn đo lại (không xét dấu) | bị bắt | `test_below_remeasured_still_below_marks_and_never_measures_again` |
| h | giữ hồ sơ thấp hơn | bị bắt | `test_below_then_remeasure_recommended_keeps_the_new_profile` |
| i | đo lại lỗi mà vẫn đánh dấu | bị bắt | `test_remeasure_failure_keeps_the_old_profile_and_does_not_mark` |

9/9 bị bắt. Ghi chú trung thực: phép (d) là phép đua; test dùng bất biến xác định nhưng vẫn dựa vào lịch luồng, tôi chạy một lần phép cắn và nó đỏ, chưa lặp nhiều lần để đo tỷ lệ bắt.

## RAM đo thật cho 10000 bản tin

`tracemalloc` (tests/publish_subtitles/test_transcript.py::test_ram_for_10000_messages_is_measured_and_bounded): 5000 câu chốt + 5000 bản dịch, mỗi chuỗi ~100-130 ký tự, `history_max = 1` (để không đếm trùng với `_history`): tăng **8 182 576 byte ≈ 7,8 MB**. Mức tối đa 20000 bản tin ≈ 16 MB (ngoại suy tuyến tính, chưa đo). Khi `_history` còn giữ cùng đối tượng, bản tin dùng chung nên không nhân đôi.

## e2e có gói thật

`LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`; `tests/e2e/test_e2e_transcript.py`: 1 passed (190 s). Phiên tệp vi→en qua máy chủ web trong tiến trình với chuỗi thật; âm thanh = ba tệp test_wavs thật của Zipformer-vi lặp 25 lần (xen khoảng lặng của `splice`), **343,3 s**, `realtime_factor` 4,0, không âm thanh mô phỏng. Kết quả: `finals=75 translations=75 final_emitted_in_log=75 summary_finals=75 summary_translated=75 messages=150 last_seq=552 truncated=false`. Số câu chốt trong transcript = số `final_emitted` trong nhật ký = `final_segment_count`.
Máy: i5-12450HX, 12 luồng logic, không giới hạn nhân; đây không phải máy mức tối thiểu.

## Chưa kiểm

- Bản đóng gói (`engine.exe`), máy yếu thật, mức `below_minimum` thật trên máy bận (test dùng cổng giả; e2e thật chỉ chạy `recommended`, không chạy nhánh đo lại).
- Phép (d) chưa lặp nhiều lần; RAM 20000 bản tin là ngoại suy.
- Chưa chạy lại e2e khác (calibration/web/desktop) ngoài mức 2197 passed mặc định; chúng bị bỏ qua khi thiếu biến môi trường.
- `check_scope`: `{"ok": true, "per_lane": {"E-012": 16, "U-006e": 71}, "outside_lanes": [], "forbidden": [], "ambiguous": [], "orchestrator_zone": []}`.

## Một sự cố nhỏ trong phiên

Lúc chạy mốc đầu tôi lỡ ghi một tệp tạm `results/engine/_tmp_base_tail.txt` (không khớp `e012_*`); đã xóa ngay, cây git sạch trước khi sửa mã, `check_scope` ok.
