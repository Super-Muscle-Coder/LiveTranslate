# Audit phiên ui 005 (U-005: giao diện dùng `native_dialogs`)

Ngày: 31/10/2026 · Người audit: Orchestrator · Hợp đồng 1.2.0 (không đổi)

**Kết luận: Đạt.**

## Tự chạy lại (sandbox Linux, Node 22, `npm ci` từ `package-lock.json` của kho)

| Phép | Kết quả |
|---|---|
| `npm run check` (tsc, eslint 0 cảnh báo, check_deps, stylelint, vitest) | exit 0; **57 tệp, 1027 test qua** (khớp báo cáo agent) |
| Phép cắn của tôi (3, trên `createNativeChannel`) | 3/3 bị bắt: đối tượng lỗi có `code` coi như thành công (1 test đỏ); cầu nối ném coi như hủy (2 đỏ); luôn báo không có cầu nối (7 đỏ). Agent báo thêm 12/12 của họ |

## Đối chiếu

- Một mã nguồn hai đường, chọn theo hiện diện `window.pywebview.api`, hỏi lại mỗi lần và nghe `pywebviewready` (không đọc một lần rồi nhớ).
- Hủy (`{path: null}`) im lặng; lỗi trả về có `code` hay cầu nối ném đều ra câu thân thiện của workflow, không hiện `message` thô.
- Nhập gói: `POST /packs/import {archive_path}`; chẩn đoán: `POST /diagnostics/export {target_path}`; quyền micro: nút gọi `open_system_settings('microphone_privacy')`. Đúng hợp đồng.
- Câu hỏi của agent về tên tham số Python: pywebview truyền đối số **vị trí** từ JS sang phương thức Python, nên `pick_save_path(name)` / `open_system_settings(target)` khớp `def pick_save_path(self, suggested_name)` của E-010. Đã khớp.
- `ERR_VALIDATION` từ cầu nối (cả kiểm nguồn của Việc A, E-009g) được giao diện coi là lỗi ngoài hợp đồng nhưng vẫn hiện câu thân thiện: đúng cách xử lý cho tới gói hợp đồng 1.2.1 (F2 audit E-010).
- Sửa test cũ: chỉ thêm thành phần "không có cầu nối" mặc định vào fixture, không nới assertion.

## Ghi chú

- Ở đường cầu nối, "Tải về máy" gọi export lần hai tới nơi người dùng chọn; bản tạo ở bước một vẫn trong thư mục của engine. Chấp nhận (hệ quả luồng hai bước), có thể gọn lại ở U-006.
- Chưa kiểm: hộp thoại thật trong cửa sổ (chủ dự án kiểm theo `common_cases.md` 14, 16, 17 trên bộ cài).
