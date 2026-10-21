# Prompt mở đầu — phiên 002, scripts (khảo sát phần 1b: quy tắc chia luồng CPU)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate`. Ngắn, trỏ tới tệp. **Chỉ mở sau khi chủ dự án chạy xong bộ lệnh audit S-001** (không chạy hai bộ đo cùng lúc).

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Đây là **phiên 002 của khối `scripts`** (mã S-001b): khảo sát quy tắc chia luồng CPU. Bạn không thuộc layer nào của WCA và không viết code sản phẩm. Phiên S-001 trước đó đo thấy tăng số luồng làm chậm đi khi vượt số nhân; phiên này tìm hiểu vì sao và nên chia luồng thế nào. Plan đã có đủ thông tin để bắt tay làm ngay.

## 2. Mục tiêu phiên

Đo ảnh hưởng của số luồng lên tốc độ nhận dạng, dịch và chạy đồng thời trên 5 bộ nhân giả lập (`P2`, `P2HT`, `P4`, `P4HT`, `E4`), có thêm thời gian CPU thực tế (`cpu_over_wall`) và thử các cách tắt chờ bận; viết báo cáo truy được số đo kèm bảng "đề xuất quy tắc chia luồng". **Không chọn mô hình, không đo chất lượng.** Chi tiết ở `.plans/scripts/session002_plan.md`.

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi chạy lệnh nào:

1. `CLAUDE.md`
2. `.plans/scripts/session002_plan.md` (gồm mục "Thông tin đã chốt")
3. `.plans/scripts/session001_plan.md` (chỉ mục "Thông tin đã chốt" và "Điểm dễ sai")
4. `.reviews/audits/scripts/audit_scripts_session001.md` — **chỉ mục 5, điểm D1**
5. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ để lấy khuôn checkpoint)
6. Mã S-001 cần dùng lại: `scripts/survey/README_survey.md`, `survey_common.py`, `bench_asr.py`, `bench_mt.py`, `bench_concurrent.py`, `cpu_topology.py`

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Máy, điều kiện đo, đường dẫn mô hình, số phiên (`001`), năm bộ nhân và bảng "quy tắc quyết định thay cho câu hỏi" đều ở plan. Chỉ chạy lệnh ghi giá trị thực; chỗ nào lệch thì ghi vào báo cáo và làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi" của plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do vào NOTES của checkpoint, làm tiếp.

Máy đang cắm sạc, Power mode Best performance, Edge và Visual Studio đã đóng, OneDrive tạm dừng; Avast/AVG vẫn chạy và **không được tắt**.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Chính yếu:

1. **Không sửa bất kỳ tệp S-001 nào** (kể cả thêm một dòng). Chỉ tạo tệp mới `s001b_*`; dùng lại mã cũ bằng `import`.
2. Biến môi trường (`OMP_WAIT_POLICY`, `KMP_BLOCKTIME`) phải đặt qua `env` của tiến trình con **trước** khi `import ctranslate2`.
3. `cpu_over_wall` tính từ `psutil.cpu_times()` (user+system) và đồng hồ đơn điệu, chỉ trên các lượt đo.
4. Chạy với số luồng lớn hơn bộ nhân là **cố ý**.
5. Không bao giờ `import torch` trong tiến trình đo; luôn ghi `affinity_set`, `affinity_cpus` (không viết "4 nhân" trần); không tắt diệt virus.

## 6. Điều không làm

- Không ghi ngoài `scripts/survey/s001b_*`, `scripts/survey/README_s001b.md`, `scripts/survey/requirements-s001b-extra.txt` (nếu cần) và `results/survey/s001b_*`. Không sửa `.gitignore`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, và mọi tệp S-001.
- Không cài gì vào Python toàn cục; `pip` chỉ trong `scripts/survey/.venv`. Không tải mô hình mới. Không đổi cài đặt máy (nguồn, diệt virus, tường lửa); không dùng `setx`.
- Không tạo âm thanh giả, không bịa hay ước lượng số đo.
- Không dùng GPU. Không gửi âm thanh hay chữ lên dịch vụ nào.
- Không kết luận chọn mô hình, không sửa ngưỡng Bảng 7.2. Quy tắc chia luồng chỉ là **đề xuất** kèm bằng chứng.
- Không `git add`, `git commit`, `git push`.

## 7. Ghi chú bàn giao

Ghi khối checkpoint (khuôn giao thức 07) ở đầu `scripts/survey/s001b_main.py` với `workflow: survey`, `clause: none`, `component: main`, `last_updated_by: coding-agent@<ngày từ đồng hồ>#001`. Thời điểm lấy từ đồng hồ máy bằng lệnh. Chi tiết ở mục "Ghi chú bàn giao" của plan. Chạy nền, ghi tiến độ vào `results/survey/_s001b_run.log` (khoảng 3 giờ máy).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, phát hiện chính, bảng đối chiếu tiêu chí với kết quả lệnh dán nguyên văn, câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại một tập con phép đo (ít nhất 3 lần) trước khi chấp nhận.
