# Prompt mở đầu — phiên 002b, engine (E-002b: sửa F1-F2, khóa phép cắn sống sót)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Phiên chạy **một mình**, không song song.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của dự án Live Translate (phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; kiến trúc WCA; hợp đồng 1.0.0 đã khóa). E-001, E-002 (`manage_packs`) và E-003 (`capture_audio`, `inspect_audio_input`) đã xong và được audit. Phiên **E-002b** sửa hai lỗi audit E-002 tìm ra (F1 gói đã gỡ sống lại sau khi khởi động lại; F2 zip có mục thư mục bị từ chối) và thêm test khóa các phép cắn sống sót.

## 2. Mục tiêu

Làm Việc 0-5 của `.plans/engine/session002b_plan.md`. **Chỉ ghi trong:** `engine/workflows/manage_packs/**`, `engine/tests/manage_packs/**`, `engine/tests/contract/test_manage_packs*.py`, `engine/tests/capture_audio/**` (chỉ thêm test), `engine/README_dev.md`. Mọi nơi khác chỉ đọc.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 5, 6) → `.plans/engine/session002b_plan.md` (toàn bộ) → `.plans/engine/session002_plan.md` (D1-D6, D13) → `.reviews/audits/engine/audit_engine_session002.md` mục 4-5 và `audit_engine_session003.md` mục 4 (**được phép đọc trong phiên này**, ngoại lệ của luật audit) → skill WCA (`SKILL.md`, `04`, `06`, `07`) → mã `manage_packs/services.py` và `tests/manage_packs/mp_support.py`.

## 4. Không hỏi — mọi thứ đã chốt

Hậu tố `.removed`, luật dọn khi khởi tạo, cách xử lý mục thư mục, danh sách test: đều trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do vào NOTES, làm tiếp. Dừng và báo chỉ ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. **Test đỏ trước, sửa sau**: dựng lại F1 và F2 bằng test đỏ rồi mới sửa; dán đầu ra đỏ.
2. F2 không được mở lại zip-slip: mục thư mục vẫn qua `check_relative_path`; `__MACOSX/` vẫn bị từ chối.
3. F1 không được phá khôi phục `.old` của nhập thay thế (test (d) Việc 1).
4. Mô phỏng lỗi `remove_tree` đúng chỗ gọi thật, nếu không test xanh giả.
5. Việc 4 chỉ thêm test; mã `capture_audio` là chỉ đọc. Phép cắn làm trên bản sao ngoài kho hoặc hoàn nguyên và dán hash.
6. Không sửa test cũ cho qua; test nào buộc phải đổi thì nêu trong báo cáo.
7. Không thêm mã lỗi, trường, nhãn.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`, `engine/main.py`, `engine/requirements*.txt`, `engine/engine.pyproj`, `engine/configs/*.toml`. Không `git add/commit/push/stash/checkout/reset/clean`. Không `pip install`. Không tải gì từ mạng; không GPU, `torch`, Whisper.

## 7. Ghi chú bàn giao

Cập nhật khối checkpoint hiện có ở đầu `manage_packs/services.py`: `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#002`; ghi F1, F2 và quyết định vào NOTES. Thời gian dự kiến 1,5-2 giờ.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, kèm lệnh và đầu ra thật (cả bộ test ×3), bảng phép cắn, danh sách tệp, điều chưa kiểm. Báo cáo là lời khai; Orchestrator tự chạy lại.
