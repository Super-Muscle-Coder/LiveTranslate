# U-005 — kết quả kiểm (ui, 31/10/2026)

Lời khai của coding agent; Orchestrator tự chạy lại.

## Lệnh kiểm

`cd ui && npm run check` (tsc, eslint `--max-warnings 0`, check_deps, stylelint, vitest) chạy ba lần liên tiếp: mỗi lần exit 0, 57 tệp test, 1027 test qua (944 cũ + 83 mới). `npm ci` không chạy lại.

## Test mới (83)

| Tệp | Số test |
|---|---|
| `logic/workflows/native_dialogs_ui/tests/native_dialogs.test.ts` | 23 |
| `logic/workflows/native_dialogs_ui/tests/contract_conformance.test.ts` | 7 |
| `logic/workflows/scaffold_ui/tests/native_channel.test.ts` | 10 |
| `logic/workflows/manage_packs_ui/tests/import_dialog.test.ts` | 11 |
| `logic/workflows/export_diagnostics_ui/tests/save_dialog.test.ts` | 7 |
| `screens/pages/packs/tests/native.test.tsx` | 6 |
| `screens/pages/diagnostics/tests/native.test.tsx` | 4 |
| `screens/shared/tests/guide_block.test.tsx` | 7 |
| `tests/main_u005.test.tsx` (qua Main, `pywebview` giả) | 8 |

## Phép cắn (sửa tạm từng chỗ, chạy cả bộ, khôi phục)

12/12 bị bắt: hủy hộp thoại coi như lỗi; dùng hộp thoại khi không có cầu nối; đọc cầu nối một lần (không nghe sự kiện); thêm trường thừa vào `POST /packs/import`; hiện `message` thô của cầu nối; hủy hộp thoại lưu coi như đã lưu; chẩn đoán dùng hộp thoại khi không có cầu nối; khối hướng dẫn micro luôn là liên kết; cầu nối ném lỗi coi như thành công; đối tượng lỗi cầu nối trả về coi như thành công; sai đường dẫn gửi đi; sai `target` của `open_system_settings`.

## Chưa kiểm

Hộp thoại thật trong cửa sổ pywebview (chủ dự án kiểm: common_cases 14, 16, 17); tên tham số bên Python của cầu nối (đọc `engine/` ngoài phạm vi làn này, giao diện truyền một đối số vị trí).
