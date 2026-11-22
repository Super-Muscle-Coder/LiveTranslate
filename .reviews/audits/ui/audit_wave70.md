# Audit wave 70 (U-018 ‖ B-018), 22/11/2026

## B-018: PASS, thiếu khối checkpoint (đã yêu cầu bổ sung)

**Gói dựng ra:** `punct-horizon-small-1.0.0`, 273 897 506 B, SHA-256 `b13657af…5caf`. Dựng hai lần ra cùng một mã băm.

**Kiểm ngoài engine:** logit từ `model.onnx` trong gói trùng từng bit với mô hình gốc.

**Test:**
- contract + build_pack: 247 ×3.
- Toàn bộ bench: 906 + 11 skipped ×3.
- Phép cắn trên ràng buộc `directions` bắt được lỗi.

**Hai việc làm ngoài plan, chấp nhận:**
- Đồng bộ `log_event_names` vào bản sao `shared_values`, vì hợp đồng 2.6.0 đã đổi giá trị này.
- Thêm khóa cấu hình `extra_files` (tùy chọn, cho tệp NOTICE). Khóa này chỉ nằm trong cấu hình của bench, không động đến hình dạng hợp đồng.

**Ghi chú:**
- `upstream_revision` không ghi mã commit cụ thể; thay vào đó ghi `main` kèm SHA-256 của tệp ONNX, giống cách gói vad đang làm. Chấp nhận.
- **Thiếu khối checkpoint của `build_pack`.** Theo giao thức 07 phải có; đã yêu cầu agent bổ sung.

## U-018: PASS, thiếu khối checkpoint (đã yêu cầu bổ sung)

- Thêm hai giá trị enum mới, có nhãn "Dấu câu" / "Punctuation". Gói có `directions` rỗng vẫn hiện đúng.
- Danh sách ngôn ngữ ở màn Mở phiên lấy từ engine (`GET /packs/languages`). Đã chuyển việc kiểm này sang E-026.
- Test: 1623 ×3; build và 3 lint đều sạch; phép cắn bắt được lỗi.
- Ba test ghim phiên bản hợp đồng đổi từ 2.3.0 sang 2.6.0.
- **Lệch:** agent cho rằng chỉ mở rộng enum thì không cần cập nhật checkpoint. Không đúng: giao thức 07 yêu cầu khối checkpoint phản ánh mọi thay đổi của workflow. Đã yêu cầu cập nhật khối của `manage_packs_ui` và `choose_session`.
- **Chưa kiểm:** chưa mở trang thật trong trình duyệt với một gói `punct` thật. Việc này để đến khi E-026 xong.
