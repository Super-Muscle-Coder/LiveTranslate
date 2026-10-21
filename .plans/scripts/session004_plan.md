# Plan phiên 004 — scripts (khảo sát phần 1b-3: đo đồng thời và báo cáo)

Mã trong roadmap: S-001b-3 (phần 3/3 của S-001b) · Soạn: Orchestrator, 21/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: `.plans/scripts/session002_plan.md` bản 1.1 và biên bản audit S-001 bản 2, mục 9.

**Đọc `session002_plan.md` toàn bộ.** Các mục "Chia phiên", "Bối cảnh và phạm vi", "Thông tin đã chốt", "Quy tắc quyết định thay cho câu hỏi", "Ràng buộc", "Điểm dễ sai", "Dừng và báo khi" áp dụng nguyên văn, trừ chỗ ghi khác bên dưới. Phiên này **làm Việc 5 và Việc 6** (mô tả ở `session002_plan.md`). Không làm Việc 1-4.

## Phạm vi ghi

- **Tệp mới:** `scripts/survey/s001b_concurrent_threads.py`, `scripts/survey/s001b_make_report.py`; `results/survey/s001b_concurrent_threads.jsonl`, `results/survey/s001b_report.md`, `results/survey/s001b_report_tables.md`.
- **Được bổ sung:** `scripts/survey/s001b_main.py` (thêm phase `conc`, `report`, cập nhật checkpoint), `scripts/survey/README_s001b.md`, `results/survey/_s001b_run.log` (ghi thêm).
- **Không sửa:** mọi tệp S-001; mọi tệp `s001b_*` của phiên 002 và 003 (mã và dữ liệu). Phát hiện lỗi trong chúng: dừng và báo.
- Mọi thư mục/tệp khác: không ghi.

## Điều kiện bắt đầu

- Phiên 003 xong và Orchestrator đã báo "audit nhẹ phần 2 đạt".
- Có: `results/survey/s001b_mt_threads.jsonl`, `results/survey/s001b_best_variant.json`, `s001b_common.py`, checkpoint của phiên 002, 003.
- Máy đúng điều kiện đo; không có phiên đo nào khác đang chạy.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md`.
2. `.plans/scripts/session002_plan.md` (toàn bộ).
3. Khối checkpoint ở đầu `scripts/survey/s001b_main.py` (EXPERIENCES, UNSOLVED_PROBLEMS, NOTES của phiên 002, 003).
4. `results/survey/s001b_best_variant.json`, `s001b_spin_api_check.json`.
5. `scripts/survey/bench_concurrent.py`, `survey_common.py`, `s001b_common.py`.
6. `.reviews/audits/scripts/audit_scripts_session001.md` **chỉ mục 9.2 (c) và 9.3** (lý do ô quá tải phải ghi `low_sample` và không trích trung vị).
7. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ khuôn checkpoint).
8. Chạy `scripts/survey/verify_models.py`.

## Việc 5 — Chạy đồng thời

Làm theo mô tả Việc 5 của `session002_plan.md`, với **thứ tự cố định**:

1. 24 cấu hình `default`: bộ nhân `P2HT`, `P4`, `E4` × 8 cặp (luồng ASR, luồng MT) = (1,1), (1,2), (1,3), (2,1), (3,1), (2,2), (3,2), (4,2). Ba cặp ASR 1 luồng là bổ sung sau audit nhẹ phần 1 và 2: nhận dạng 1 luồng không chờ bận (`cpu_over_wall` ≈ 1,0) còn dịch tốt nhất ở 3-4 luồng, nên đây là ứng viên chia luồng hợp lý nhất mà bảng cũ bỏ sót. Chạy các cặp ASR 1 luồng trước.
2. Cấu hình với `best_variant` của `s001b_best_variant.json`: phiên 003 cho `best_variant = "default"` ở cả ba bộ nhân, nên **bước này không có cấu hình nào**; chỉ ghi một dòng trong NOTES. Nếu tệp khác đi thì bỏ qua bộ nhân có `best_variant = "default"` như cũ.
3. **Tùy chọn, làm cuối nếu còn thời gian:** lặp lại ô (3,2) thêm 2 lần ở mỗi bộ nhân (6 lượt) để đo độ bất ổn của vùng quá tải.

Bổ sung so với `session002_plan.md` (rút ra từ audit S-001 bản 2):

- Ở vùng quá tải một lượt đo có thể kéo dài hơn 60 s vì câu dịch cuối chưa xong; chờ tối đa 90 s cho câu cuối rồi ghi.
- Cấu hình hoàn thành **ít hơn 10 câu dịch** trong lượt đo: ghi `low_sample: true`, ghi `p95` là `null`, lưu thời gian từng câu; không tính p95 từ ít hơn 10 mẫu.
- Ghi `total_threads`, `logical_cpus_available`, `cpu_over_wall`, số câu dịch xong, số lần giải mã ASR.

Tải nền > 10%: theo bảng quy tắc quyết định. Trước khi đo gửi "ĐO BẮT ĐẦU HH:MM, N cấu hình, dự kiến M phút, xin để máy yên"; xong gửi "ĐO XONG HH:MM, có thể dùng máy".

## Việc 6 — Báo cáo

Làm theo mô tả Việc 6 của `session002_plan.md`, tổng hợp cả ba phần (dữ liệu ASR của phiên 002, dịch của phiên 003, đồng thời của phiên này). Thêm hai yêu cầu:

- Không trích trung vị hay p95 của dòng `low_sample: true`; ghi "suy biến" kèm số câu dịch xong.
- Mục "Chưa kết luận được" nêu rõ độ lặp lại: các dòng ở vùng quá tải chỉ là một lượt (trừ khi làm bước 3).

## Tiêu chí hoàn tất

Orchestrator chạy lại một tập con (khoảng 30-40 phút máy, ít nhất 3 lần mỗi ô, chênh lệch trung vị ≤ 15% hoặc giải thích được) ở audit cuối.

- [ ] `s001b_concurrent_threads.jsonl`: đủ 24 cấu hình `default` (và cấu hình `best_variant` nếu có); mọi dòng có `torch_imported: false`, `affinity_set`, `affinity_cpus`, `core_limit_simulated`, `total_threads`, `logical_cpus_available`, `cpu_over_wall`, `baseline_cpu_pct`, `noisy_baseline`, `low_sample`, `audio_source`, `text_source`.
- [ ] `s001b_report.md` và `s001b_report_tables.md`: mọi con số truy được tới `tệp:dòng`; có mục "Đề xuất quy tắc chia luồng" kèm bằng chứng; có kết quả kiểm tùy chọn tắt chờ bận.
- [ ] `git status --short -- scripts results` chỉ thấy tệp mới `s001b_*` hoặc tệp `s001b_*` được bổ sung; không tệp S-001 hay tệp phiên 002, 003 nào bị sửa.
- [ ] Khối checkpoint cập nhật lần cuối (EXPERIENCES, UNSOLVED_PROBLEMS, EVIDENCE, NOTES có `written_at`).
- [ ] Không có bước nào dùng GPU hay thay đổi cài đặt máy.

## Thời gian

Chuẩn bị khoảng 15 phút; đo khoảng 45-60 phút (24 cấu hình `default` ≈ 45 phút; tùy chọn 6 lượt ≈ 13 phút); báo cáo khoảng 20 phút (máy dùng được). Chạy nền, ghi tiến độ vào `results/survey/_s001b_run.log`. Dừng bất cứ lúc nào được.

## Báo cáo cuối phiên (cho cả S-001b)

Ngắn, không kể lại các bước:

1. **Kết luận một dòng:** S-001b có đủ dữ liệu cho quy tắc chia luồng hay chưa; ô nào thiếu.
2. **Phát hiện đáng chú ý nhất** (tối đa 5 dòng): số luồng bắt đầu xấu đi ở đâu theo bộ nhân; biến thể tắt chờ bận có tác dụng không; sherpa-onnx có phơi tùy chọn không; ô quá tải bất ổn thế nào.
3. **Bảng đối chiếu tiêu chí hoàn tất của phiên 004** (và nhắc lại của phiên 002, 003), kèm lệnh đã chạy và kết quả thật dán nguyên văn.
4. **Câu hỏi và điều chưa chắc.**
5. **Đường dẫn các tệp đã tạo.**
6. **Điều đã thử nhưng không thành công.**
