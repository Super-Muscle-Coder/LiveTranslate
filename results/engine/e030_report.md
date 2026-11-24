# E-030: bật ghép câu mặc định; G10 ba làn; D-7

Phiên 040, wave 82, 24/11/2026. Hợp đồng 2.7.0 (không sửa). Máy: Windows 11, i5-12450HX, Python 3.11, CPU, chạy sau khi chủ dự án báo máy yên (tải CPU hệ thống 7,6–8,1 % theo tệp JSON). Không dùng bộ test v5test-*. Không git add/commit/push.

## 1. Mặc định

- Nơi đặt: `engine/configs/engine.toml`, `environment_config.sentence_assembly = true` (đúng nơi E-026/E-027 đặt). `LT_SENTENCE_ASSEMBLY=0` vẫn tắt (test mới).
- Chú thích cập nhật: `engine.toml`, `main.py` (docstring `resolve_sentence_assembly` và khối checkpoint), `README_dev.md`.
- Giá trị mặc định của tham số `sentence_assembly` trong `TranslateLiveConfig.from_values` vẫn `false` (chỉ là mặc định của hàm dựng trong test; Main luôn truyền giá trị đọc từ toml). Test đổi tên để nói rõ điều này.
- Test sửa thành tường minh / đổi kỳ vọng:
  - `tests/main/test_main_sentence_assembly.py`: `test_engine_toml_default_is_on_and_env_var_is_named` (đổi kỳ vọng, đúng yêu cầu "mặc định là bật"); thêm `test_real_env_var_zero_turns_the_default_off`; tham số `(None, True)` của `test_web_routers_hand_the_flag_to_translate_live`.
  - `tests/translate_live/test_translate_live_sentence_assembly.py`: `test_flag_off_sends_null_even_when_the_route_has_a_punct_pack` và `test_flag_off_sends_null_for_every_lane` dùng `Harness(sentence_assembly=False)`.
  - Test golden cờ tắt của `recognize_speech` đã dùng `punct_pack = null` tường minh; không phải sửa. Không workflow nào khác bị đỏ khi đổi mặc định.
- Thiếu gói punct: route trả `punct_pack = null` -> engine chạy không dấu câu (test có sẵn `test_flag_on_without_a_punct_pack_sends_null`). **Lưu ý:** gói punct CÓ MẶT nhưng nạp lỗi thì `recognize_speech` ném lỗi (500 + `pack_load_failed`) và phiên không mở; engine không sập nhưng cũng không tự chạy tiếp không dấu câu. Plan nói "chạy không có dấu câu"; hành vi E-026 thực tế khác một chút. Chưa đổi (ngoài phạm vi, đụng hợp đồng 500). Cần Orchestrator quyết.

## 2. G10 (ba làn vi/en/ru, `engine --mode web`, `POST /session/start` nguồn tệp)

Đường: tiến trình engine thật, HTTP; không đổi hợp đồng. **Khác plan:** một phiên tệp chỉ có MỘT nguồn âm thanh, nên cả ba làn nhận cùng một luồng 712 s ghép từ clip dev (vi 200 s, en 200 s, ru 200 s, clip nguyên) thay vì mỗi làn 10 phút bộ riêng. Đích: vi→en, en→vi, ru→en. Lấy mẫu mỗi giây tổng cả cây tiến trình. Công cụ: `engine/tests/spikes/e030_measure.py`. Số thô: `e030_ram_flag{0,1}_*.json`.

| | Tắt | Bật | Chênh |
|---|---|---|---|
| Working set đỉnh | 2237,8 MB | 2458,3 MB | **+220,5** |
| Working set trung bình | 1753,4 | 2136,3 | +382,9 |
| Commit đỉnh | 4918,5 | 5104,5 | +186,0 |
| Commit trung bình | 4434,1 | 4810,4 | +376,3 |

G10 (≤ 500 MB): đạt ở mọi chỉ số. Số phiên mô hình dấu câu: **một**, dùng chung cho ba làn (`pack_loaded` punct đúng 1 lần; bộ nhớ đệm khóa theo gói + số luồng) nên không có RAM để tiết kiệm. Khi bật: `punct_applied` 837 lần, p50 31 ms, p95 63 ms, 62 `sentence_committed`; cả hai lượt 694 s không lỗi.

## 3. D-7 (5 phút vi, một làn vi→en, cờ bật)

(a) console của engine ở trước (SW_SHOW); (b) console thu nhỏ (SW_SHOWMINNOACTIVE). Số thô: `e030_qos_{fg,bg}_*.json`.

| | (a) trước | (b) thu nhỏ |
|---|---|---|
| `punct_applied` lần | 549 | 550 |
| p50 / p95 / max | 16 / 32 / 47 ms | 16 / 32 / 47 ms |
| PriorityClass | 0x20 (NORMAL) | 0x20 |
| ProcessPowerThrottling của tiến trình python | Control=1, State=0 (tắt giảm tốc) | như (a) |

p95 (b)/(a) = 1,0, dưới ngưỡng 1,5×. **Không sửa mã.** D-7 không tái hiện trên máy chuẩn; lý do khả dĩ: `process_qos` (E-009e, `[process_qos] enabled = true`) đã tắt giảm tốc cho engine từ trước. Chưa đo "trước khi có process_qos" nên không khẳng định là nguyên nhân. Test hàm tắt giảm tốc có sẵn (`tests/process_qos`, kernel32 giả).

## 4. Test và phép cắn

- `recognize_speech` + `translate_live` + `contract` + `main`, `LT_PACKS_DIR=packs_v5`: **809 passed** x3 (981–984 s).
- Toàn bộ engine, `LT_PACKS_DIR=packs`: **2753 passed, 8 skipped, 0 failed** (30 phút 25 s). Log `e030_pytest_20261124_170305_*.log`.
- Phép cắn (đều đỏ, đã khôi phục, `git status` xác nhận): M1 mặc định về false -> `test_engine_toml_default_is_on_and_env_var_is_named`; M2 cờ tắt vẫn gửi punct_pack -> `test_flag_off_sends_null_even_when_the_route_has_a_punct_pack`; M3 lỗi API làm engine dừng (bắt sai loại ngoại lệ) -> `test_unexpected_exception_never_escapes`.

## 5. Chưa kiểm

- G10 với mỗi làn nhận âm thanh riêng của bộ dev ngôn ngữ mình (hiện cả ba làn nhận một luồng chung).
- D-7 chỉ thử console thu nhỏ/ở trước; chưa thử trình duyệt/pywebview thật, chưa thử `process_qos` tắt (không biết mức chậm khi không có nó).
- Trong 8 test skip: không kiểm riêng từng cái trong phiên này.
- Gói punct hỏng (có mặt, nạp lỗi) làm phiên không mở: chưa quyết.
