# Audit E-002b — sửa F1-F2 của manage_packs, khóa phép cắn sống sót

Ngày: 23/10/2026. Người audit: Orchestrator.

## 1. Kết luận: **Đạt**
F1 và F2 của audit E-002 đã đóng. Điều kiện của E-002 hết hiệu lực: `manage_packs` đủ dùng cho E-007 và B-001.

## 2. Phạm vi
Tệp sửa: `README_dev.md`, `manage_packs/{configs.toml,entities.py,services.py}`, `tests/manage_packs/{mp_support.py,test_manage_packs_import.py}`. Tạo: `test_manage_packs_resilience.py` (28 test), `tests/capture_audio/test_capture_audio_device_loss.py` (1 test). `routers.py`, `adapters.py` và mã `capture_audio/services.py` **giống hệt** bản đã audit (so `cmp`). Không tệp lạ.

## 3. Bằng chứng tự chạy
- Cả bộ `tests` × 3: **437 passed, 2 skipped** cả ba lần (khớp báo cáo; 408 + 29 test mới).
- Tái hiện lại bằng kịch bản của audit E-002: gỡ gói khi `remove_tree` lỗi → khởi động lại → danh sách **rỗng** (trước: gói sống lại). Zip tạo bằng `zip -r` (có mục `dir/`) nhập được.
- `engine import-pack` thật (tiến trình con) với zip có mục thư mục lẫn thư mục rỗng: exit 0, một dòng JSON, stderr rỗng; trên đĩa không có thư mục rỗng, chỉ có tệp.
- Test cũ bị đổi: chỉ `test_directory_entry` (từ "từ chối" sang "bỏ qua, không tạo trên đĩa"), có ghi báo cáo; chấp nhận vì hành vi cũ chính là F2.

## 4. Phép cắn (12 phép của Orchestrator trên cây mới)
Bị bắt 10: F1 hoàn nguyên (`.old` cho gỡ); `_discard` không nuốt `OSError`; F2 hoàn nguyên; mục thư mục có dữ liệu; đường dẫn mục thư mục không kiểm; mục thư mục tính vào tập tệp; bỏ kiểm symlink; bỏ casefold ở mục zip; bỏ casefold ở `ManifestValidator`; bỏ xả hàng đợi khi mất thiết bị (`capture_audio`, bản sao).
Sống sót 2, đều **tương đương**: (a) `_clean_staging` bỏ nhánh `.removed` → mục rơi xuống nhánh `_discard` chung, cùng kết quả; (b) bỏ kiểm `len(parts) < 2` cho tệp ngoài gốc → các lớp sau (đúng một gốc, thiếu manifest) vẫn từ chối. Phòng thủ nhiều lớp, không phải lỗ hổng.
Hash hoàn nguyên của agent khớp: `manage_packs/services.py` và `capture_audio/services.py` (đã so mã `capture_audio` với bản audit, giống hệt).

## 5. Đối chiếu hợp đồng
Không thêm mã lỗi, trường, nhãn. Lỗi nhập gói vẫn `ERR_PACK_INVALID`; `remove_pack` vẫn 200/400/404, đổi tên lỗi → 500. `.removed` chỉ nằm trong `.staging`, không lộ qua `list_installed`.

## 6. Quan sát (không chặn)
- Zip tạo bằng PowerShell 5.1 `Compress-Archive` dùng `\` trong tên mục và bị từ chối theo D6. `build_pack` của B-001 phải tạo zip bằng Python `zipfile` (dấu `/`); ghi vào plan B-001 và hướng dẫn gói thủ công.
- Chưa kiểm: antivirus thật giữ handle khi đổi tên/xóa; mất micro thật (test dùng bản giả).

## 7. Việc chuyển phiên sau
Cơ chế "gói đang dùng" cho 409 (E-006); chọn gói theo mức máy (E-006); thử rút micro thật khi có máy.
