# Audit E-002 (làn E-002) — manage_packs, import-pack, F1-F2 của prepare_runtime

Ngày: 23/10/2026. Người audit: Orchestrator. Khung: `audit_skeleton_v2.md`.

## 1. Kết luận: **Đạt có điều kiện**
Điều kiện (chuyển phiên sau, không chặn E-004): F1 và F2 dưới đây phải sửa trước khi giao diện quản lý gói (E-007) dùng `manage_packs`.

## 2. Phạm vi
Tệp của làn khớp danh sách trong báo cáo agent (tạo: workflow `manage_packs`, test, README_dev; sửa: `prepare_runtime/services.py`, `main.py`, `test_main_cli.py`). Không đọc/ghi thư mục của làn E-003. `engine/engine.pyproj` đổi nhưng **không phải do agent** (Visual Studio; chủ dự án xử lý).

## 3. Bằng chứng tự chạy
- Test của làn: 260 passed × 3 (khớp báo cáo). Cây gộp 408 passed + 2 skipped.
- `engine import-pack` chạy thật bằng tiến trình con: gói hợp lệ exit 0 (JSON một dòng, stderr rỗng); nhập lại → `replaced_version` đúng; tệp không có exit 3 `ERR_NOT_FOUND`; zip hỏng exit 5 `ERR_PACK_INVALID`; thiếu đối số / lệnh lạ exit 2. Nhật ký `pack_imported/pack_rejected` có, không chứa chữ nhận dạng.

## 4. Phép cắn (34 phép của Orchestrator, cả hai làn)
manage_packs: bị bắt phần lớn (hash, `..`, giải nén thẳng, ràng buộc ngôn ngữ, engine cũ…). Sống sót:
- bỏ so trùng casefold (manifest) — trùng lặp phòng thủ với kiểm tên entry + so tập tệp; khoảng trống test nhẹ.
- bỏ kiểm symlink — **khoảng trống test thật nhưng rủi ro thấp**: engine ghi byte, không tạo symlink.
- pivot khi source==pivot — gần như tương đương (đã `pivotable=False`).

## 5. Phát hiện (đã tái hiện bằng `repro_mp.py`)
- **F1 (trung bình): gói đã xóa sống lại sau khi khởi động lại.** `remove_pack` đổi tên sang `<id>.<uuid>.old` rồi `remove_tree`; nếu `remove_tree` lỗi (antivirus giữ handle — đúng môi trường máy dev), `_clean_staging` khi khởi động lại hiểu `.old` là bản cũ của lần thay thế và **khôi phục** gói. Cần hậu tố khác cho remove (vd `.removed`) hoặc xóa hẳn khi khởi động.
- **F2 (trung bình): zip có mục thư mục bị từ chối** (`archive has a directory entry`). Zip tạo bằng Explorer/`zip -r`/7-zip thường có mục thư mục → gói thật của B-001 có thể bị loại. **Lỗi của plan D6 (tôi), không phải của agent.** Sửa: bỏ qua mục thư mục (tên kết thúc `/`, kích thước 0), vẫn kiểm đường dẫn.

## 6. Đối chiếu hợp đồng
9 phương thức Router trùng khóa endpoint; mã lỗi 400/404/409/422/424/500 đúng chỗ hợp đồng có; không trường thừa; zip một thư mục gốc đúng `mandatory_rules`.

## 7. Cần từ Orchestrator
`bundled` luôn false: chấp nhận. 409 ở `remove_pack`: hoãn E-006. Chọn gói theo `min_tier`: tạm, E-006. Tệp plan còn mẫu `pack_id` cũ ở dòng 85: Orchestrator sửa.

## 8. Việc chuyển phiên sau
F1, F2; thêm test symlink và trùng casefold; test cho mất tiếng giữa import (rename bị antivirus giữ) trên Windows thật.
