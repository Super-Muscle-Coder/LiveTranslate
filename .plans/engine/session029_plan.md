# Plan phiên 029 — engine, TRÊN MÁY (E-019: hai test bổ sung cho `engine translate-text`)

Mã: E-019 · Soạn: Orchestrator, 10/11/2026 · Hợp đồng 2.1.0 · Làn E-019 (`.plans/lanes/wave37.toml`) · Ước 30-60 phút.
**Điều kiện mở:** cây sạch; snapshot wave37. Đọc: `CLAUDE.md` (4, 5, 6), `.reviews/audits/audit_wave36.md` mục 6 (F1), `engine/tests/translate_live/test_text_translation.py`, `engine/workflows/translate_live/adapters.py` (`ResultFile.problem_with`).

## Phạm vi ghi
**Chỉ** `engine/tests/**` và `results/engine/e019_*`. **Không sửa mã sản phẩm** (`engine/workflows`, `main.py`, `configs`). Làn song song B-008 (bench): không đọc, không sửa.

## Việc
1. **F1:** thêm ca `output_path` **tương đối có thư mục có thật** (đổi thư mục làm việc sang thư mục tạm bằng `monkeypatch.chdir`, tạo `sub/`, `output_path = "sub/out.json"`) → 400 `ERR_VALIDATION`, không tệp nào được tạo. Giữ ca tên trần cũ.
2. **Glossary tắt:** test đơn vị (mô hình giả) rằng khi `user_settings.glossary_enabled` của thư mục dữ liệu là false thì `translate-text` không che thuật ngữ (bản dịch của câu có thuật ngữ không đi qua ký hiệu giữ chỗ), và khi true thì có; dùng cơ chế đọc cài đặt có sẵn, không thêm cờ.
3. **Phép cắn bắt buộc:** thay `if not os.path.isabs(path):` bằng `if False:` trong `adapters.py` → ca mới ở mục 1 **phải đỏ**; khôi phục (sao lưu/khôi phục tệp, không `git checkout`); ghi `results/engine/e019_mutations.txt`.
4. **Kiểm:** `test_text_translation.py` + `tests/main/test_main_translate_text.py` ×3 (`e019_new_1..3.txt`); không cần chạy toàn bộ (không đổi mã sản phẩm). `check_scope` wave37.
5. **Báo cáo** `results/engine/e019_report.md` ngắn.

## Không làm / Dừng và báo
Không sửa mã sản phẩm; nếu thấy hành vi sai thật (không chỉ thiếu test) thì dừng và báo. Không `git add/commit/push`.
