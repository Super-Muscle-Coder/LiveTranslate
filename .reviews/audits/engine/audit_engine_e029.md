# Audit E-029 (V2 + V4 trong ghép câu), 23/11/2026

**Kết luận: PASS.**

## Đã kiểm
- **Thứ tự thời gian:**
  - mã `recognize_speech` sửa lần cuối lúc 1795418737 (mtime);
  - log test lượt 1 ghi lúc 1795421319, lượt chạy toàn bộ xong lúc 1795428150.

  Mã không bị sửa sau khi đã chạy test (bài học audit S-025).
- **Log chạy toàn bộ:** dòng cuối là `2752 passed, 8 skipped` trong 2031 s, khớp lời khai.
- **Cấu hình:** `assembly_forced_cut_confirm = true` và `assembly_min_meaning_words = 4` trong `configs.toml`. K, θ, `Y_max`, N, W giữ nguyên.
- **Đối chiếu mô phỏng `s026`:** 14/14 và 8/8 ranh giới, lệch 0 ms. Clip en có 1 lần chốt theo V2.
- **Phép cắn:** 5 phép, đều bị test bắt.
- **Cờ tắt:** golden vẫn xanh.

## Ghi chú
1. **Chốt theo V2 ghi `reason=pause`.** Đúng hợp đồng, vì không có giá trị mới. Hệ quả: nhật ký không tách được V2 với lặng bằng `reason`. S-025b nhận ra V2 khi lần chốt trùng thời điểm với một `forced_cut`.
2. **Helper `make` của test E-027 cũ đặt V2 tắt và M = 0.** Cách này hợp lý để giữ ý nghĩa test cũ. Nhưng giá trị mặc định thật trong `configs.toml` chỉ được kiểm gián tiếp, qua phép đối chiếu mô phỏng. B-019b sẽ cho bằng chứng trên engine thật: phải có lần chốt trùng `forced_cut`.
3. **8 skip:** cùng nguyên nhân như E-028, là thư mục gói `packs` thiếu `packs_v5`.
4. **Đồng hồ:** engine kiểm V2 tại thời điểm `t`, còn mô phỏng kiểm tại `max(forced_event_t, t)`. Hai clip đối chiếu không lệch; B-019b sẽ cho thấy trên toàn bộ dữ liệu.
