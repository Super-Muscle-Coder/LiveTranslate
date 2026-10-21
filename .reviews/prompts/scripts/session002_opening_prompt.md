# Prompt mở đầu — phiên 002, scripts (khảo sát phần 1b-1: công cụ đo, tắt chờ bận, quét luồng nhận dạng)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate`. Ngắn, trỏ tới tệp. Audit S-001 đã xong nên mở được ngay. Đây là **phần 1/3** của S-001b; không chạy hai phiên đo cùng lúc.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Đây là **phiên 002 của khối `scripts`** (mã S-001b-1, phần 1/3 của S-001b): khảo sát quy tắc chia luồng CPU. Bạn không thuộc layer nào của WCA và không viết code sản phẩm. Phiên S-001 trước đó đo thấy tăng số luồng làm chậm đi khi vượt số nhân; phiên này tìm hiểu vì sao và nên chia luồng thế nào. Plan đã có đủ thông tin để bắt tay làm ngay. Phiên 003 (dịch) và 004 (đồng thời + báo cáo) làm tiếp sau, ở các phiên riêng.

## 2. Mục tiêu phiên

**Chỉ làm Việc 1, 2, 3 của plan:** (1) công cụ đo thêm thời gian CPU (`cpu_over_wall`); (2) kiểm xem có cách tắt chờ bận không (sherpa-onnx/ONNX Runtime, runtime OpenMP của CTranslate2); (3) đo tốc độ nhận dạng theo số luồng trên 5 bộ nhân giả lập (`P2`, `P2HT`, `P4`, `P4HT`, `E4`), Zipformer-vi trước rồi Parakeet. **Không làm Việc 4-6, không viết mã cho chúng, không chọn mô hình, không đo chất lượng.** Chi tiết ở `.plans/scripts/session002_plan.md` (mục "Chia phiên").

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

**Thông báo cho người vận hành** (người vận hành chỉ để máy yên được khoảng 1-1,5 giờ): trước mỗi đợt đo dài hơn 10 phút, gửi một dòng "ĐO BẮT ĐẦU HH:MM, N cấu hình, dự kiến M phút, xin để máy yên"; khi xong gửi "ĐO XONG HH:MM, có thể dùng máy". Người vận hành có thể dừng bất cứ lúc nào; sau đó chạy tiếp được nhờ cơ chế bỏ qua cấu hình đã ghi.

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

Ghi khối checkpoint (khuôn giao thức 07) ở đầu `scripts/survey/s001b_main.py` với `workflow: survey`, `clause: none`, `component: main`, `last_updated_by: coding-agent@<ngày từ đồng hồ>#001`. Thời điểm lấy từ đồng hồ máy bằng lệnh. Chi tiết ở mục "Ghi chú bàn giao" của plan. Chạy nền, ghi tiến độ vào `results/survey/_s001b_run.log`. Thời gian: viết mã 30-60 phút, đo 70-100 phút (Parakeet đo cuối; được phép dở nếu người vận hành báo hết giờ, khi đó ghi cấu hình chưa đo vào NOTES).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan (cho Việc 1-3): kết luận một dòng, phát hiện chính, bảng đối chiếu tiêu chí với kết quả lệnh dán nguyên văn, câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại một tập con phép đo (ít nhất 3 lần) trước khi chấp nhận.
