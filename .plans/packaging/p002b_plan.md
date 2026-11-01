# Plan phiên P-002b — sửa hai điều kiện của audit P-002 (DLL VC++ nhất quán, gỡ cài không xóa nhầm)

Mã: P-002b · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** `audit_packaging_p002.md` (C1, C2, F1, F2). Hợp đồng 1.2.0 không đổi. Chạy trên **làn P-002 của `wave16.toml`** (cùng phạm vi ghi: `packaging/**`, `results/packaging/p002_*`), nối tiếp mã P-002 chưa commit. Song song với phần còn lại của E-009g (`engine/**`), không đụng nhau.

## Việc 1 — C1: một bộ DLL VC++ nhất quán

Trong `build_guard.py` (dùng chung cho zip và bộ cài): sau khi đọc nguồn từng DLL VC++ từ `COLLECT-00.toc`, yêu cầu **mọi** DLL VC++ trong bản dựng (a) đến từ **cùng một thư mục** được phép và (b) có **cùng `file_version`**. Nếu PyInstaller lấy lẫn: script tự thay bằng bộ đầy đủ cùng phiên bản từ một thư mục được phép (ưu tiên thư mục có phiên bản **mới nhất** và có đủ mọi DLL cần), chép đè vào `_internal` trước khi đóng gói, ghi nguồn + phiên bản + SHA-256 mới vào BUILD_INFO. Không thư mục nào có đủ bộ cùng phiên bản → dừng, không tạo bộ cài/zip, thông báo rõ. Test: lẫn thư mục → bị thay hoặc dừng; lẫn phiên bản → dừng; bộ đồng nhất → qua. Phép cắn cho cả hai quy tắc.

## Việc 2 — C2: gỡ cài không bao giờ xóa dữ liệu có từ trước

1. `/DataRoot`: thư mục đã tồn tại và **không rỗng** chỉ được nhận nếu **đã có tệp đánh dấu của bộ cài**. Bỏ điều kiện "có `packs\` hoặc `settings.json`". Thư mục mặc định `%LOCALAPPDATA%\LiveTranslate` vẫn được nhận dù đã có dữ liệu (máy từng chạy engine).
2. Tệp đánh dấu ghi thêm `created_by_installer=1` khi bộ cài **tự tạo** thư mục (mới hoặc rỗng), `=0` khi thư mục đã có dữ liệu từ trước. Cài đè không đổi giá trị đã ghi.
3. Gỡ cài đặt: chỉ xóa dữ liệu khi tệp đánh dấu có `created_by_installer=1`. Có `=0` → **không xóa khi gỡ im lặng**; gỡ có giao diện thì hỏi với mặc định **Không xóa**. Không có tệp đánh dấu → không xóa (như cũ).
4. Cài thử tự động (`smoke_installer.py`) thêm ba ca: `/DataRoot` trỏ vào thư mục không rỗng có `packs\` mà không có đánh dấu → bị từ chối, không ghi gì; thư mục đã có dữ liệu (tạo trước, có một tệp lạ) và đánh dấu `=0` → gỡ im lặng giữ nguyên từng byte; thư mục do bộ cài tạo → gỡ im lặng xóa sạch. Không bao giờ dùng `data_root` mặc định thật của máy này.

## Việc 3 — F1, F2 (nhỏ)

`clr_loader`: đọc tệp giấy phép trong `dist-info` (`LICENSE*`, `licenses/`) nếu có, ghi nguyên văn tên giấy phép; không có thì giữ "không tra được". Phiên bản ISCC lấy từ dòng đầu của `ISCC.exe /?` thay vì `0.0.0.0`.

## Kiểm và báo cáo

`unittest` xanh 3 lần; phép cắn cho Việc 1, Việc 2; dựng lại bộ cài thử (`-dirty`, được dùng `--from-head`/`--reuse-ui-dist`) và chạy lại toàn bộ cài thử tự động (cũ + ba ca mới), dán số. `check_scope --lanes-file .plans\lanes\wave16.toml check`. Báo cáo bổ sung vào `results/packaging/p002_report.md` (mục "P-002b"). Dừng và báo: cần sửa `engine/` hoặc `ui/`; không có bộ DLL VC++ đồng nhất trên máy; Inno 7 không hỗ trợ cách ghi/đọc tệp đánh dấu cần dùng.
