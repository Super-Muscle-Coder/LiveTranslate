# Plan phiên 024 — engine, TRÊN MÁY (E-015: dọn nợ sau G0)

Soạn: Orchestrator, 06/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 (làm rõ 05/11 và 06/11, cùng số phiên bản) · Làn E-015 (`.plans/lanes/wave27.toml`) · Ước 2-4 giờ. **Chạy trên máy** vì các test cần gói thật (`LT_PACKS_DIR`, `LT_MODELS_DIR`) và nhánh Windows. **Điều kiện mở:** `git status --short` trống (chủ dự án đã commit G0 và hợp đồng), máy yên khi chạy pytest toàn bộ.
Nguồn: audit `audit_engine_session021g.md` mục 3; audit 019 (N-2); báo cáo `results/engine/e014a_g0_report.md` mục pytest.

## Việc (theo thứ tự; dừng và báo khi gặp mục "Dừng và báo")

1. **Ba test e2e `engine/tests/e2e/test_e2e_replay_web.py`** (hai tham số `[en]`/`[vi]` của `test_a_ui_drives_a_full_session_and_everything_is_cleaned_up`, và `test_removing_the_packs_of_the_running_web_session_is_409_each`): đang gửi `session_request` kiểu 1.3.0 (`direction`). Đổi sang hình dạng 2.0.0 (`lanes`: một làn, `source_lang`, `target_langs`) theo hợp đồng. Chỉ đổi dữ liệu vào và khẳng định hình dạng; không đổi ý nghĩa khẳng định, không nới.
2. **Hai test `engine/tests/recognize_speech/test_real_models.py`** (`test_zipformer_three_sentences`, `test_parakeet_one_sentence_keeps_model_punctuation`): đọc `detail` của `final_emitted` dạng cũ. Đọc theo `decode_ms=<x.y>;lane=<n>` (có thể dùng đúng biểu thức chính quy của hợp đồng).
3. **Hai test dịch thật** (`engine/tests/translate_text/test_translate_text_real_models.py::test_translates_five_sentences_deterministically[...]`): `print` tiếng Việt ra console làm `UnicodeEncodeError` khi console là cp1258 (Windows tiếng Việt, đúng máy mục tiêu). Sửa test để không phụ thuộc mã hóa console (không in chữ có dấu thẳng ra stdout; ghi qua `ascii()`/`repr` hoặc `capsys.disabled()` với mã hóa an toàn). Không đặt `PYTHONUTF8` trong test để che.
4. **Test chập chờn `engine/tests/web/test_web_server_real.py::test_browser_open_failure_is_only_a_warning`** (đỏ 1/3 lần ở G0): tìm nguyên nhân gốc (đua luồng/thời gian/cổng), tái hiện bằng vòng lặp, sửa cho xác định (cổng đồng bộ, không `sleep` đoán). Báo nguyên nhân. Nếu là lỗi mã sản phẩm của `web` thì sửa mã và nói rõ.
5. **Ngôn ngữ giao diện mặc định trên Windows** (Main, đã làm ở E-014b bằng `GetUserDefaultLocaleName`, là locale định dạng vùng): đổi sang ngôn ngữ giao diện của Windows (`GetUserDefaultUILanguage` hoặc tương đương), giữ đường tiêm phụ thuộc để test không cần Windows. Giá trị đã lưu trong cài đặt luôn thắng. Test: tiêm các giá trị `vi-VN`, `en-US`, `vi`, `fr-FR`, rỗng, lỗi → `vi`/`en` đúng theo luật hiện có.
6. **N-2** (audit 019): hiệu chuẩn lại hỏng kiểu ngoài 404/409/422 (ví dụ kết quả đọc lỗi) làm `assess` trả 500; phải giữ hồ sơ cũ như các lỗi khác. Test khóa.
7. **Không làm ở phiên này** (để G1/E-016): chia luồng hai ASR chồng nhau; bộ nhớ commit đỉnh vs working set; test "chồng nhau" mới. Ghi vào báo cáo là còn lại.

## Kiểm
- Chạy `pytest` toàn bộ **×3 trên Windows với gói thật** (không đặt `PYTHONUTF8`), tuần tự, máy yên. Mục tiêu: 0 đỏ ba lần (số skip nêu rõ). Test chập chờn chạy riêng thêm 100 lần.
- Phép cắn mỗi việc 1-6: làm hỏng mã/dữ liệu liên quan, ít nhất một test đỏ, khôi phục.
- `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave27.toml check` → `ok: true`. **Không cần `snapshot`** nếu cây sạch lúc bắt đầu (snapshot chỉ dùng khi cây bắt đầu bẩn hoặc trên cloud thiếu baseline).

## Giao
`results/engine/e015_report.md`: một dòng kết luận; bảng việc 1-6 (cũ → mới); pytest ×3 (dòng tổng + danh sách đỏ nếu có); nguyên nhân test chập chờn; phép cắn; `check_scope`; phần "chưa kiểm". Khối checkpoint ở mỗi tệp mã sửa. Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không nới ngưỡng hay khẳng định; không `taskkill /IM`; không tiến trình nền ngoài repo; không thêm thư viện.

## Dừng và báo khi
Một test đỏ cho thấy lỗi mã sản phẩm ngoài `web`/Main/`assess`; cần đổi hợp đồng; test chập chờn không tái hiện được sau 300 lần.
