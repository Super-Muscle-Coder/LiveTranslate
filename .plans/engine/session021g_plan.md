# Plan phiên 021g — engine, TRÊN MÁY (E-014a-G0: Cổng G0 và phép đo)

Mã: E-014a-G0 · Soạn: Orchestrator, 04/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 · Chạy **sau** khi chủ dự án merge nhánh `cloud/e014a-code` vào `master` (trên máy, cần `LT_PACKS_DIR`, `LT_MODELS_DIR`, gói thật). Ước 2-3 giờ, máy yên, cửa sổ ở phía trước.

Gồm các việc 021 đã tách khỏi bản cloud: **Việc 1 (G0)** và **Việc 6.3-6.4** của `session021_plan.md` (đọc nguyên văn; không viết lại ở đây).

1. **G0 mục 1-3** như 021 Việc 1. Hỏng mục 1 → DỪNG, giữ `translate_model_lock = "per_model"`, nộp báo cáo, Orchestrator quyết.
2. **G0 đạt** → đặt giá trị khóa dịch mặc định theo bằng chứng (chỉ đổi Config `translate_model_lock`, kèm test và ghi lý do); không đổi gì khác trong mã sản phẩm.
3. **Đo** (021 Việc 6.3): 50 lần đổi cổng qua hai lần chạy, gói thật: RAM đầu/cuối, không thêm bản sao mô hình; p95 chuyển cổng (kỳ vọng ≈ 31 ms). Ghi phiên bản thư viện, CPU, RAM; số giả lập ghi rõ.
4. **e2e** (021 Việc 6.4): phiên tệp một làn ≥ 5 phút; số câu chốt = số sự kiện `final_emitted`.
5. pytest toàn bộ ×3 trên Windows: so với báo cáo cloud; ghi các test cloud khai "hỏng do nền tảng Linux" nay có xanh trên Windows không.

Phạm vi ghi: `engine/**` (chỉ Config khóa dịch và test của nó) và `results/engine/e014a_*`. Báo cáo `results/engine/e014a_g0_report.md`. Phép cắn mới: (l) G0 "đạt" nhưng chạy tuần tự (so bản dịch không đủ ≥ 2 000 câu mỗi luồng).
