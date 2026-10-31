# Audit S-005 — công cụ tính độ trễ tới lúc giao diện vẽ từ nhật ký engine

Orchestrator · 31/10/2026 · Plan: `.plans/scripts/session008_plan.md` · Đợt 13 (làn S-005)

**Kết luận: Đạt.** Thuật toán chép đúng bench, test và phép cắn đều có hiệu lực, và số của công cụ trên nhật ký B-004 thật khớp với bảng bench đã audit từ trước. Hai điểm cần ghi vào phiếu máy thử (mục 3).

## 1. Cách audit

- **Phạm vi ghi (kiểm tay):** phần của làn gồm `scripts/log_tools/{README.md, configs.toml, latency_from_log.py, thresholds.toml, tests/test_latency_from_log.py}` và `results/log_tools/s005_crosscheck.md`; đều trong vùng cho phép của `wave13.toml`.
- **Mã:** đọc `percentile_pair`, `ui_render_points`, `RenderIndex`, `_moment`, `ui_latency`, `analyze`, `compare_to_thresholds`; đối chiếu từng hàm với `bench/workflows/score_run/services.py` (`_latency_ui`, `_moment`, `_first_partial_start`) và `entities.py`. Thuật toán trùng. `thresholds.toml` trùng Bảng 7.2 (tài liệu 02, bốn chỉ số độ trễ). `configs.toml` trùng `score_run/configs.toml` (95, 1, 20 ms, 0,02, mẫu `decode_ms`).
- **Tự chạy (Linux, Python 3.11 của sandbox):** `unittest discover` ×3 → mỗi lần `Ran 18 tests ... OK`.
- **Phép cắn của Orchestrator (8):** (M1) mốc engine thay mốc vẽ → đỏ 7; (M2) bỏ xác nhận dồn → đỏ 1; (M3) phân vị lấy sàn thay vì trần → đỏ 1; (M4) bản tin không xác nhận tính 0 ms → đỏ 1; (M5) bỏ kiểm dung sai đồng hồ → đỏ; (M6) bỏ lọc `client_id` → đỏ; (M8) đảo dấu độ lệch đồng hồ → đỏ 7. **(M7) bỏ lọc `session_id` trong `ui_render_points` → sống**: tương đương, vì `analyze` đã tách sự kiện theo phiên trước khi gọi; nhật ký tiến trình (`session_id` null) chỉ cho `clock_offset_estimated`. Không phải lỗi; bench có cùng bộ lọc.
- **Đối chiếu độc lập với bench:** chạy công cụ trên `engine_data\ui-vi-en-r0-20261027t035821\logs` (bố cục `data\logs`). Kết quả: chữ tạm đầu 384 / 727 ms, chốt câu 759 / 1169, bản dịch 1211 / 2823, dịch một câu 360 / 1656, giải mã khi chốt 266 / 641, n = 10, 30 bản tin cần đo, 0 không xác nhận. Trùng từng số với `report\findings_20261027T040622.md` mà Orchestrator đã audit ở đợt B-004. Đây là phép kiểm độc lập (bảng bench do lần chạy khác, trước phiên này). Hiệu 0,000 ms trong `s005_crosscheck.md` chỉ chứng minh chép đúng mã bench, như agent đã nói.

## 2. Đối chiếu plan

| Tiêu chí | Kết quả |
|---|---|
| Test xanh ×3, bốn phép cắn đỏ | Đạt (tự chạy lại) |
| Khớp bench ≤ 1 ms, cùng số mẫu, hai lượt UI | Đạt (agent: 34 hàng, hiệu 0; Orchestrator: lượt `ui-vi-en` khớp bảng findings) |
| Không in chữ nhận dạng/bản dịch | Có test khóa (`SECRET-TEXT-MARKER`); đạt |
| Không đổi bench/hợp đồng, không import mã bench | Đạt |
| Không tính bộ nhớ | Đạt (điều kiện chặn) |

## 3. Phát hiện

- **F1 (thấp, cần ghi vào phiếu) — `min_samples = 1` do agent tự đặt.** Plan không nêu số. Với n = 1, nhãn "đạt / không đạt" vô nghĩa. Công cụ có in ghi chú "n ≤ 20: p95 chính là giá trị lớn nhất", nên không đánh lừa ngầm. Việc phải làm: phiếu `gate2_checklist.md` nói rõ chỉ tin nhãn khi n ≥ 20 (phiên thử ≥ 20 câu); nên đặt `min_samples = 20` ở phiên scripts sau. Không chặn.
- **F2 (thấp, cần ghi vào phiếu) — nhật ký không ghi chiều dịch.** Công cụ in tên gói (`asr`, `mt`) và README hướng dẫn suy chiều từ đó. Phiếu máy thử phải bảo bạn ghi tay chiều dịch của từng phiên.
- **N1** — Khác bench có chủ đích: lỗi đồng hồ hoặc quá 2% bản tin không xác nhận chỉ loại riêng (phiên, giao diện) đó; `decode_ms` sai dạng thì bỏ mẫu và cảnh báo (bench dừng 422). Hợp lý cho công cụ đọc nhật ký mang về; chấp nhận.
- **N2** — Phiên đo máy không nhận ra chắc chắn; công cụ chỉ ghi "không có session_start", không đoán. Đúng nguyên tắc.
- **N3 (cho B-005)** — Bảng 7.2 hàng "chạy liên tục 3 giờ" đòi bộ nhớ không tăng quá 10% và độ trễ cuối không tăng quá 20%. Công cụ không có mẫu bộ nhớ; B-005 phải lấy từ `resource_samples` của bench, không từ công cụ này.

## 4. Chưa kiểm

Nhật ký từ máy công ty (chưa có); phiên có nhiều giao diện thật ngoài test tổng hợp; chạy bằng `py -3.11` trên Windows (Orchestrator chạy trên Python 3.11 của Linux).

## 5. Việc kế tiếp

Cập nhật `gate2_checklist.md` theo F1, F2. Đặt `min_samples = 20` ở lần chạm sau.
