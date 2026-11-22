# Audit E-028 (`ui_theme` trong `manage_settings`, ghim hợp đồng 2.7.0), 22/11/2026

**Kết luận: PASS.**

**Đối chiếu code:**
- `ui_theme` là khóa thứ 13, đứng sau `subtitle_theme`, kiểm bằng chung tập `THEMES`.
- Giá trị mặc định đặt ở `configs.toml` (`default_ui_theme = "system"`).
- Hằng `SETTINGS_KEYS_ADDED_IN_V2_7` lo bổ sung mặc định cho tệp cũ.
- `export_diagnostics` có `ui_theme`.
- Ghim phiên bản: `test_contract_config.py` và dòng đầu `shared_values.toml` đều 2.7.0.

**Đối chiếu test:** `test_manage_settings_v2_7.py` phủ đủ các trường hợp plan nêu:
- tệp có `ui_theme` hợp lệ;
- tệp thiếu `ui_theme`, kèm kiểm tệp không bị ghi đè;
- tệp 1.x thiếu cả bốn khóa;
- không suy `ui_theme` từ `subtitle_theme`;
- PUT thiếu `ui_theme`, và giá trị lạ;
- hai khóa độc lập nhau;
- GET sau PUT trả đúng giá trị.

3 phép cắn đều bị test bắt.

**Số test (lời khai của agent, khớp cấu trúc):**
- 4 thư mục: 445 passed ×3.
- Toàn bộ engine: 2737 passed, 8 skipped, 0 failed.

**Ghi chú:**
1. **Mã lỗi 400 thay vì 422: plan sai, agent đúng.** Hợp đồng khai PUT `/settings` trả 400 `ERR_VALIDATION`. Plan ghi 422 là lỗi của Orchestrator; agent giữ đúng hợp đồng.
2. **8 skip so với 6 của E-026:** lượt chạy toàn bộ dùng `LT_PACKS_DIR=...\packs`, nên các test của E-027 cần `packs_v5` tự bỏ qua. Lượt chạy lại e2e ngày 22/11 cũng thấy đúng hiện tượng này. Chấp nhận được.
3. Lượt ×3 thứ ba chạy chồng với lượt chạy toàn bộ. Không ảnh hưởng kết quả đạt/trượt; chỉ không dùng được làm số đo thời gian.
4. Các dòng "2.6.0" còn lại trong `engine.toml`, `main.py`, `README_dev.md` là chú thích lịch sử của E-027. Giữ nguyên là đúng.

**Còn mở:**
- Ghim phiên bản của bench sang 2.7.0: thuộc B-019.
- Ghim phiên bản của ui sang 2.7.0, và bỏ `subtitle_theme` khỏi giao diện: thuộc U-019 pha B.
