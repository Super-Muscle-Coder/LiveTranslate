# Plan phiên 027 — engine, TRÊN MÁY (E-017: đặt `app_version` = 2.0.0)

Soạn: Orchestrator, 07/11/2026 · ~15-30 phút · Làn E-017 (`.plans/lanes/wave31.toml`). Điều kiện mở: `git status --short` trống; snapshot.

## Vấn đề
`engine/configs/engine.toml` còn `app_version = "0.1.0"` (nhãn "1.0.0" của bản đã giao chỉ nằm ở tên dự án/ghi chú). Bộ cài 2.0.0 đọc giá trị này vào `BUILD_INFO.json`, `THIRD_PARTY_NOTICES.txt` và nhật ký (`session_start` có `app_version`), nên phải là **2.0.0**.

## Việc
1. Đổi `app_version` thành `"2.0.0"` ở `engine/configs/engine.toml` (chỉ giá trị này; không đổi `engine_version` hay khóa khác).
2. Tìm mọi test/tệp đang cứng `0.1.0` (grep `0.1.0` trong `engine/`, `packaging/` chỉ để liệt kê; **chỉ sửa trong `engine/tests/**`**), đổi sang 2.0.0 hoặc đọc từ cấu hình thay vì cứng. Nếu `packaging/` hay `ui/` cứng `0.1.0` thì **liệt kê trong báo cáo, không sửa** (làn khác).
3. Chạy pytest toàn bộ **một lần** với gói thật (như E-015), tuần tự, máy yên; 0 đỏ. Lưu nhật ký thô `results/engine/e017_pytest.txt`.
4. Báo cáo `results/engine/e017_report.md` ngắn: diff, danh sách tệp liệt kê, dòng tổng pytest.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`; không `git add/commit/push`; không đổi gì khác trong `engine/`.
