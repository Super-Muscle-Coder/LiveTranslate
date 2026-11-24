# Plan phiên 022: bench, TRÊN MÁY (B-020: chạy bộ test A2 đúng một lần, cờ tắt và cờ bật)

Mã: B-020 (v5, A2, bộ test) · Soạn: Orchestrator, 24/11/2026 · Hợp đồng **2.7.0** · Làn B-020 (`.plans/lanes/wave80.toml`).

**Bộ test chỉ được dùng một lần.** Mọi lượt chạy phải sạch ngay lần đầu.
- Không chạy thử trên bộ test.
- Không chạy lại một lượt vì kết quả xấu.
- Chỉ được chạy lại khi engine lỗi, crash hoặc rơi khối âm thanh, và phải ghi rõ lý do.

**Cần máy yên khoảng 4,5 giờ** (6 lượt × khoảng 45 phút), nên chạy qua đêm. Chủ dự án đóng mọi ứng dụng khác trước khi mở phiên.

## Đọc trước

- `.plans/v5/lock_a2_v5.md`, mục bộ test: G1 ≥ 0,58; G2 ≥ 0,45; G4, G5 như bộ dev; G7 không giảm;
- `.plans/bench/session021_plan.md` (B-019b) và `results/bench/b019b_report.md`: cách chạy cờ bật;
- `results/bench/b015v3_report.md` và `b015_orders/v3_order_*.json`: cách chạy cờ tắt.

## Việc

1. **Order.** Tạo 6 order cho 3 bộ `v5test-{vi,en,ru}-longform-v3`, mỗi bộ một order cờ tắt và một order cờ bật.
   - **Sửa 24/11:** không có bộ test en-l2vi. Không cổng nào của bộ test cần en-l2vi: G1, G4, G5 gộp vi+en+ru; G2 chỉ vi; G7 không áp dụng cho en-l2vi. Ghi en-l2vi vào mục chưa kiểm, không tạo bộ mới.
   - Lấy y hệt order của bộ dev (`v3_order_*`, `b019b_*`), chỉ đổi đường dẫn bộ dữ liệu và tiền tố `b020`.
   - Order cờ tắt dùng `packs_release_v4`, không có gói `punct`. Order cờ bật thêm gói `punct` và đặt `LT_SENTENCE_ASSEMBLY=1`.
   - Không đổi tham số nào.
2. **Kiểm order trước khi chạy:**
   - so từng order với order dev tương ứng; chỉ được khác đường dẫn dữ liệu và tiền tố;
   - ghi `diff` vào `results/bench/b020_order_diff.txt`;
   - kiểm `manifest`/`answer_key` của bộ test tồn tại, **không mở để đọc nội dung**.
3. **Chạy 6 lượt**, xen kẽ tắt và bật cho từng bộ.
   - Trước mỗi lượt đo tải nền 5 mẫu × 1 s. `Get-Counter` lỗi thì thử lại một lần. Trên 15 % thì đợi 5 phút rồi đo lại; vẫn cao thì chạy và ghi rõ.
   - Ghi RAM đỉnh, `PriorityClass`, đường dẫn nhật ký vào `results/bench/b020_log_index.json`. Đường dẫn ghi là đường dẫn tệp thật, không phải ghi chú.
4. **Chấm** bằng `bench longform-score`, cùng tham số B-015v3.
   - Báo cáo chỉ được có **số tổng hợp**: F1, độ trễ, tỉ lệ.
   - **Không in, không trích chữ nào** của bộ test, kể cả chữ nhận dạng hay bản dịch.
5. **Test bench:** contract + build_pack ×3 và toàn bộ ×3, không đặt `LT_PACKS_DIR`. Mốc: 247 và 906 + 11 skipped.

## Giao

`results/bench/b020_report.md`, gồm:
- order diff;
- bảng 6 lượt;
- tải nền;
- RAM;
- chỉ mục nhật ký;
- mục **chưa kiểm**.

Không kết luận đạt/trượt cổng. Kèm khối checkpoint.

## Không làm

- Chỉ ghi `results/bench/b020_*`, và `bench/**` chỉ khi thật cần.
- Không sửa `engine/` hay hợp đồng.
- Không chỉnh tham số.
- Không chạy bộ test quá một lần cho mỗi order.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log, kể cả log của chính phiên.
- Không hẹn giờ báo tiến độ, trừ khi chủ dự án yêu cầu.

## Dừng và báo khi

- Order lệch order dev ở chỗ khác đường dẫn dữ liệu.
- Một lượt lỗi hoặc crash. Lưu log; chạy lại lượt đó **một lần**, ghi rõ.
- Lượt en cờ bật không có lần chốt nào theo V2.
