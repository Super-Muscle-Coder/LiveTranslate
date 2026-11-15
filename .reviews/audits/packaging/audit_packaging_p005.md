# Audit P-005 (15/11/2026, Orchestrator v3)

**Kết luận: Đạt.** Bộ cài 3.0.0 `E:\LiveTranslate_build\p002\LiveTranslate-Setup-5ab7fc9-20261115.exe`, 1 069 658 255 B, SHA-256 `af54cd517ca3d913f7d84e1018106bd4278ecef4ffa2eef0bd258f40783890c2` (tự tính lại trên máy: khớp). Chờ chủ dự án kiểm bằng mắt.

## Tự kiểm lại
- SHA-256 bộ cài: khớp lời khai.
- Phạm vi: phần sửa mã của làn chỉ là `app_version` 2.0.0 → 3.0.0 (đã commit `CAC` ở bước dừng); còn lại là tệp mới `results/packaging/p005_*`. Agent báo `check_scope` ok=true.
- **`ui/dist` dùng lại (lệch kỳ vọng của plan):** dist dựng 10/11 10:35 (+07). Từ U-010 (09/11) đến nay, các commit chạm `ui/` (`61ce7ef`, `9794080`) chỉ sửa ba tệp test (`*.test.ts`, `contract_support.ts`), không vào bản dựng. Vậy dist khớp mã sản phẩm hiện tại; không cần dựng lại. Ghi cho P-006: plan nên yêu cầu kiểm "commit ui gần nhất chạm mã không phải test" thay vì chỉ so mtime.
- **Thuật ngữ do bộ của gói, không do mô hình:** agent chưa có đối chứng "trước" (2.0.0 không có `translate-text`). Orchestrator đối chiếu với lần đo v2 ngày 11/11 (`out\v2-vi-1`, không có bộ thuật ngữ): `t1-01-4` "payment gate", `t1-03-1` "load check", `t1-17-3` "source code freeze"; bản cài 3.0.0 cho "payment gateway", "load test", "code freeze". Vậy thuật ngữ đến từ bộ mặc định của gói 1.1.0.
- Ba dòng FAIL trong `p005_overinstall.txt` là giả định sai của script kiểm (tên thư mục gói không có hậu tố phiên bản; 2.0.0 không có `translate-text`); phiên bản đọc từ `manifest.json` đúng 1.1.0.

## Chưa kiểm
Cửa sổ cài/gỡ bằng mắt (chủ dự án); AVG; máy tối thiểu; ký số; cài đè từ 1.0.0.
