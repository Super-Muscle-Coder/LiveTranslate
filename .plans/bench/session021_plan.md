# Plan phiên 021: bench, TRÊN MÁY (B-019b: đo lại cổng A2 sau E-029, bộ dev, cờ bật)

Mã: B-019b (v5, A2) · Soạn: Orchestrator, 23/11/2026 · Hợp đồng **2.7.0** · Làn B-019b (`.plans/lanes/wave78.toml`).

Chạy y hệt B-019, chỉ khác mã engine đã có E-029. **Cần máy yên khoảng 3 giờ.** Trước khi mở, chủ dự án đóng mọi ứng dụng khác: ở B-019, tải nền 15–28 % ở cả 4 lượt.

## Đọc trước

- `.plans/bench/session020_plan.md` (B-019) và `results/bench/b019_report.md`;
- `.reviews/audits/bench/audit_bench_b019.md`;
- `results/engine/e029_report.md`.

## Việc

1. **Đúng cách chạy của B-019.**
   - Order lấy từ `results/bench/b019_orders/`; nếu order có tên lượt hay thư mục ra thì đổi tiền tố thành `b019b`.
   - Đặt `LT_SENTENCE_ASSEMBLY=1`; gói `punct` nằm trong `pack_archives`.
   - Chạy 4 bộ dev, mỗi bộ 1 lượt.
   - Không chạy lại lượt cờ tắt, không kiểm nhanh cờ tắt: golden của E-029 đã xanh.
2. **Trước mỗi lượt, đo tải nền** 5 mẫu × 1 s.
   - `Get-Counter` lỗi thì **thử lại một lần**. Đây là việc B-019 bỏ sót.
   - Tải nền trung bình trên 15 % thì đợi 5 phút rồi đo lại. Vẫn cao thì chạy và ghi rõ.
3. **Kiểm V2 đang chạy:** đếm số lần `sentence_committed` có `reason=pause` xảy ra trong vòng 200 ms sau một `forced_cut` mà không có `speech_end` xen giữa. Lượt en phải lớn hơn 0.
4. **Ghi như B-019:** RAM đỉnh (working set, commit), `PriorityClass`, lý do chốt, `punct_applied` p50/p95, đường dẫn nhật ký vào `results/bench/b019b_log_index.json`.
5. **Chấm** bằng `bench longform-score`, cùng tham số. Bảng đặt ba cột cạnh nhau: B-015v3 (tắt), B-019 (bật, trước E-029), B-019b (bật, sau E-029).
6. **Test bench:** contract + build_pack ×3, toàn bộ ×3. Mốc: 247 và 906 + 11 skipped. Chạy **không** đặt `LT_PACKS_DIR` hay `LT_MODELS_DIR`.

## Giao

`results/bench/b019b_report.md`. Không kết luận đạt/trượt cổng. Kèm khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` (chỉ khi thật cần) và `results/bench/b019b_*`.
- Không sửa `engine/` hay hợp đồng.
- Không chỉnh tham số.
- Không chạy `v5test-*`.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, **không ghi đè log, kể cả log của chính phiên này**.

## Dừng và báo khi

- Lượt en không có lần chốt nào theo V2.
- Engine lỗi hoặc crash. Lưu log, không tự sửa.
