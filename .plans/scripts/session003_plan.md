# Plan phiên 003 — scripts (khảo sát phần 1b-2: quét luồng dịch)

Mã trong roadmap: S-001b-2 (phần 2/3 của S-001b) · Soạn: Orchestrator, 21/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: `.plans/scripts/session002_plan.md` bản 1.1.

**Đọc `session002_plan.md` toàn bộ.** Các mục "Chia phiên", "Bối cảnh và phạm vi", "Thông tin đã chốt" (kể cả bảng bộ nhân và "Quy tắc quyết định thay cho câu hỏi"), "Ràng buộc", "Điểm dễ sai", "Dừng và báo khi" áp dụng nguyên văn cho phiên này, trừ chỗ ghi khác bên dưới. Phiên này **chỉ làm Việc 4** (mô tả ở `session002_plan.md`, mục "Việc 4"). Không làm Việc 1-3, 5, 6.

## Phạm vi ghi

- **Tệp mới:** `scripts/survey/s001b_os_threads.py`, `scripts/survey/s001b_mt_threads.py`; `results/survey/s001b_os_threads.json`; `results/survey/s001b_mt_threads.jsonl`; `results/survey/s001b_best_variant.json`.
- **Được bổ sung** (không xóa nội dung của phiên 002): `scripts/survey/s001b_main.py` (thêm phase `mt`, cập nhật checkpoint), `scripts/survey/README_s001b.md`, `results/survey/_s001b_run.log` (ghi thêm).
- **Không sửa:** mọi tệp S-001; `s001b_common.py`, `s001b_spin_check.py`, `s001b_asr_threads.py` và các tệp kết quả của phiên 002 (dòng của phiên 002 đã đo bằng bản đó). Phát hiện lỗi trong chúng: **dừng và báo**, không sửa lặng lẽ.
- Mọi thư mục/tệp khác: không ghi (giống `session002_plan.md`).

## Điều kiện bắt đầu

- Phiên 002 xong và Orchestrator đã báo "audit nhẹ phần 1 đạt" (chủ dự án chuyển lời).
- Có: `s001b_common.py`; `results/survey/s001b_spin_api_check.json` (có `ct2_env_variants_applicable`); khối checkpoint của phiên 002 ở đầu `s001b_main.py`.
- Máy đúng điều kiện đo (cắm sạc, Best performance, Edge và Visual Studio đã đóng, OneDrive tạm dừng). Không có phiên đo nào khác đang chạy.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md`.
2. `.plans/scripts/session002_plan.md` (toàn bộ).
3. Khối checkpoint ở đầu `scripts/survey/s001b_main.py`: đọc EXPERIENCES, UNSOLVED_PROBLEMS, NOTES của phiên 002.
4. `results/survey/s001b_spin_api_check.json`.
5. `scripts/survey/s001b_common.py`, `bench_mt.py`, `survey_common.py`, `cpu_topology.py`.
6. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ khuôn checkpoint).
7. Chạy `scripts/survey/verify_models.py` (S-001); báo lệch hash nếu có (xem "Dừng và báo khi").

## Việc 4a — Đếm luồng hệ điều hành của sherpa-onnx (ngắn, máy dùng được)

Giả thuyết cần kiểm (audit nhẹ phần 1, mục 4.1): mỗi session ONNX Runtime trong sherpa-onnx có nhóm luồng riêng, nên `num_threads = t` thực ra tạo khoảng `1 + 3(t-1)` luồng chờ bận. Viết `scripts/survey/s001b_os_threads.py`, kết quả `results/survey/s001b_os_threads.json`: với `zipformer_vi` và `parakeet_tdt_0.6b_v2`, `num_threads` = 1, 2, 3, 4, mỗi cấu hình một tiến trình con: dựng bộ nhận dạng, chạy một lần giải mã, ghi `psutil.Process().num_threads()` **trước dựng, sau dựng, sau giải mã**, và `cpu_over_wall` của một lần giải mã. Không cần chạy 10 lượt, không cần bộ nhân giả lập. Khoảng 3 phút, không cần máy yên. Chỉ ghi số liệu, không kết luận nguyên nhân.

## Việc 4 — Quét số luồng, dịch

Làm theo mô tả Việc 4 của `session002_plan.md`, với **thứ tự cố định**:

1. 15 cấu hình `default`: bộ nhân `P2HT`, `P4`, `E4`, mỗi bộ `num_threads` 1, 2, 3, 4, 6 (lần lượt theo bộ nhân, trong mỗi bộ tăng dần số luồng).
2. Các biến thể tắt chờ bận theo `ct2_env_variants_applicable` của Việc 2: `num_threads` 2, 4, 6 trên mỗi bộ, mỗi biến thể một giá trị `env_variant`. Nếu danh sách này rỗng: ghi một dòng `variant_applicable: false` kèm lý do rồi sang bước 3.
3. Ghi `results/survey/s001b_best_variant.json`: với mỗi bộ nhân (`P2HT`, `P4`, `E4`), `best_variant` là biến thể (kể cả `default`) có `p95` thời gian dịch thấp nhất ở `num_threads = 2`; kèm số liệu so sánh và dòng JSONL nguồn. Nếu không biến thể nào áp dụng được thì `best_variant = "default"`. Đây là đầu vào của phiên 004; **không** chọn theo cảm tính.

Biến môi trường đặt qua tham số `env` của tiến trình con **trước** khi `import ctranslate2`. Tải nền > 10%: theo bảng quy tắc quyết định của `session002_plan.md`. Mỗi dòng có đủ trường nêu ở Việc 4 và `cpu_over_wall`, `baseline_cpu_pct`, `noisy_baseline`, `torch_imported: false`, cùng hai trường mới: `os_threads_after_build` (`psutil.Process().num_threads()` sau khi dựng bộ dịch) và `baseline_wait_seconds` (thời gian chờ nền yên trước khi đo).

Trước khi đo gửi "ĐO BẮT ĐẦU HH:MM, N cấu hình, dự kiến M phút, xin để máy yên"; xong gửi "ĐO XONG HH:MM, có thể dùng máy".

## Việc 4b (tùy chọn) — Đo nốt Parakeet

**Chỉ làm khi chủ dự án nhắn "đo nốt Parakeet" trong phiên.** Đo các cấu hình Parakeet còn thiếu mà NOTES của phiên 002 liệt kê, bằng `s001b_asr_threads.py` (không sửa), cùng quy tắc. Không làm thì không sao.

## Tiêu chí hoàn tất

Orchestrator kiểm toàn vẹn dữ liệu (audit nhẹ) trước khi cho mở phiên 004.

- [ ] `s001b_mt_threads.jsonl`: đủ 15 cấu hình `default` và các biến thể áp dụng được (hoặc một dòng `variant_applicable: false`); mọi dòng có `torch_imported: false`, `affinity_set`, `affinity_cpus`, `core_limit_simulated`, `env_variant`, `variant_applicable`, `cpu_over_wall`, `baseline_cpu_pct`, `noisy_baseline`, `text_source`.
- [ ] `s001b_os_threads.json` có 8 cấu hình (2 mô hình × 1-4 luồng) với số luồng HĐH trước/sau dựng/sau giải mã.
- [ ] `s001b_best_variant.json` có đủ ba bộ nhân, mỗi bộ kèm dòng JSONL nguồn.
- [ ] `git status --short -- scripts results` chỉ thấy tệp mới `s001b_*` hoặc tệp `s001b_*` được bổ sung; `git diff --stat -- scripts/survey` trên các tệp S-001 cũ trống; các tệp phiên 002 (`s001b_common.py`, `s001b_spin_check.py`, `s001b_asr_threads.py`) không đổi.
- [ ] Khối checkpoint ở đầu `s001b_main.py` cập nhật: `last_updated_by`, `last_updated_at` từ đồng hồ; NOTES ghi cấu hình đã đo/chưa đo, lệnh chạy tiếp, giờ từng đợt đo.
- [ ] Không có bước nào dùng GPU hay thay đổi cài đặt máy.

## Thời gian

Chuẩn bị khoảng 15 phút (máy dùng được; gồm Việc 4a); đo khoảng 45-60 phút (15 cấu hình `default` ≈ 25 phút; biến thể 9-18 cấu hình ≈ 15-30 phút). Chạy nền, ghi tiến độ từng cấu hình vào `results/survey/_s001b_run.log`. Dừng bất cứ lúc nào được; chạy tiếp bằng đúng lệnh cũ.

## Báo cáo

Ngắn, không kể lại các bước:

1. **Kết luận một dòng:** Việc 4 làm được hay chưa; số cấu hình đã đo / chưa đo.
2. **Phát hiện đáng chú ý nhất** (tối đa 5 dòng): thời gian dịch xấu đi từ số luồng nào ở mỗi bộ nhân; biến thể tắt chờ bận có tác dụng không; `best_variant` mỗi bộ.
3. **Bảng đối chiếu tiêu chí hoàn tất:** từng ô kèm lệnh đã chạy và kết quả thật dán nguyên văn.
4. **Câu hỏi và điều chưa chắc.**
5. **Đường dẫn các tệp đã tạo hoặc bổ sung.**
6. **Điều đã thử nhưng không thành công.**
