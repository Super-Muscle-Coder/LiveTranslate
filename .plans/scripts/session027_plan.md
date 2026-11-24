# Plan phiên 027: scripts, TRÊN MÁY (S-025b: chấm lại cổng A2 từ nhật ký B-019b; sửa 2 test bảo vệ đang đỏ)

Mã: S-025b (v5, A2) · Soạn: Orchestrator, 23/11/2026 · Hợp đồng **2.7.0** · Làn S-025b (`.plans/lanes/wave79.toml`).

Chạy sau khi B-019b xong và đã audit. Không cần máy yên.

## Đọc trước

- `.plans/scripts/session025_plan.md` và `results/survey/s025_report.md`;
- `.reviews/audits/scripts/audit_scripts_s025.md`, `audit_scripts_s026.md`;
- `results/survey/s026_report.md` (dự đoán của mô phỏng cho V2 + V4 (M = 4));
- `results/bench/b019b_report.md` và `b019b_log_index_stream.json` (bản chuẩn; V2 đếm theo `stream_ms`);
- `.reviews/audits/bench/audit_bench_b019b.md`.

## Việc

0. **Sửa 2 test bảo vệ đang đỏ.** Hai test là `test_punct_core.py::test_source_never_mentions_test_sets_outside_guards` và `test_s025.py::test_never_reads_v5test`. Nguyên nhân là chuỗi văn bản nhắc tới `v5test` trong `s025_tables.py`.
   - Đổi chuỗi đó, ví dụ thành "bộ test (chưa mở)".
   - Không sửa test, không nới test.
   - Báo cáo cũ của S-025 giữ nguyên.
1. **Chấm lại bằng đúng mã S-025:**
   - lượt bật là 4 lượt B-019b;
   - lượt tắt là B-015v3;
   - ngưỡng đã khóa.
2. **Cách gộp G4/G5:** áp gộp vi+en+ru như audit S-025 đã quyết. Ghi kèm số từng bộ.
3. **G8:** định nghĩa bench nguyên văn là số dùng để kết luận. Số bỏ qua hoa thường và dấu câu chỉ ghi để đối chiếu.
4. **Kiểm khớp dự đoán:** đặt số B-019b cạnh dự đoán V2 + V4 (M = 4) của `s026` và cạnh B-019. Giải thích những chênh lệch lớn hơn 0,01 F1 hoặc 100 ms.
5. **Đếm số lần chốt theo V2:** `reason=pause` trong vòng 200 ms **theo `stream_ms`** sau một `forced_cut`, theo đúng cách B-019b đếm.

### Test

Chạy `scripts/punct_survey/tests` ×3, phải **0 failed**.

Chạy test **sau** lần sửa mã cuối cùng: sau khi đã sinh bảng và báo cáo, không sửa thêm tệp `.py` nào. Nếu buộc phải sửa thì chạy lại cả ba lượt.

## Giao

`results/survey/s025b_report.md`, gồm:
- bảng cổng G1–G11;
- so sánh ba cột (B-015v3, B-019, B-019b);
- đối chiếu với `s026`;
- mục **chưa kiểm**.

Không đề xuất đổi tham số, không chạy bộ test. Cuối báo cáo có khối checkpoint.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` và `results/survey/s025b_*`.
- Không sửa `engine/`, `bench/`, hợp đồng.
- Không đọc hay in chữ của bộ test.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
