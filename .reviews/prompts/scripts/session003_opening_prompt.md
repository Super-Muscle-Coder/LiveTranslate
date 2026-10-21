# Prompt mở đầu — phiên 003, scripts (khảo sát phần 1b-2: quét luồng dịch)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal). Chỉ mở sau khi Orchestrator báo phần trước đạt audit nhẹ. Không chạy cùng lúc phiên đo nào khác.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Đây là **phiên 003 của khối `scripts`** (mã S-001b-2, phần 2/3 của S-001b): khảo sát quy tắc chia luồng CPU. Bạn không thuộc layer nào của WCA và không viết code sản phẩm. Phiên 002 đã viết công cụ đo thời gian CPU, kiểm tùy chọn tắt chờ bận và đo tốc độ nhận dạng theo số luồng; phiên này đo tốc độ dịch theo số luồng. Plan đã có đủ thông tin để bắt tay làm ngay.

## 2. Mục tiêu phiên

**Làm Việc 4a (đếm luồng hệ điều hành của sherpa, 3 phút) rồi Việc 4 của plan:** quét số luồng dịch envit5 (vi-en) trên ba bộ nhân (`P2HT`, `P4`, `E4`), biến thể mặc định trước rồi các biến thể tắt chờ bận CTranslate2 mà phiên 002 đã xác định áp dụng được; ghi `results/survey/s001b_best_variant.json`. **Không làm Việc 1-3, 5, 6**, không chọn mô hình, không đo chất lượng. Chi tiết ở `.plans/scripts/session003_plan.md` (và `session002_plan.md` cho phần dùng chung).

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi chạy lệnh nào:

1. `CLAUDE.md`
2. `.plans/scripts/session003_plan.md`
3. `.plans/scripts/session002_plan.md` (toàn bộ)
4. Khối checkpoint ở đầu `scripts/survey/s001b_main.py` (NOTES của phiên 002)
5. `results/survey/s001b_spin_api_check.json`
6. `scripts/survey/s001b_common.py`, `bench_mt.py`, `survey_common.py`, `cpu_topology.py`
7. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ khuôn checkpoint)

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Máy, điều kiện đo, đường dẫn mô hình, số phiên (`001`), năm bộ nhân và bảng "quy tắc quyết định thay cho câu hỏi" đều ở `session002_plan.md`. Chỉ chạy lệnh ghi giá trị thực; chỗ nào lệch thì ghi vào báo cáo và làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi". Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do vào NOTES của checkpoint, làm tiếp.

Máy đang cắm sạc, Power mode Best performance, Edge và Visual Studio đã đóng, OneDrive tạm dừng; Avast/AVG vẫn chạy và **không được tắt**.

**Thông báo cho người vận hành** (chỉ để máy yên được khoảng 1-1,5 giờ): trước mỗi đợt đo dài hơn 10 phút gửi một dòng "ĐO BẮT ĐẦU HH:MM, N cấu hình, dự kiến M phút, xin để máy yên"; xong gửi "ĐO XONG HH:MM, có thể dùng máy". Người vận hành có thể dừng bất cứ lúc nào; chạy tiếp được nhờ cơ chế bỏ qua cấu hình đã ghi.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của `session002_plan.md`. Chính yếu:

1. **Không sửa bất kỳ tệp S-001 nào** và không sửa tệp `s001b_*` của phiên trước (phát hiện lỗi trong chúng: dừng và báo). Chỉ tạo tệp mới hoặc bổ sung theo mục "Phạm vi ghi" của plan.
2. Biến môi trường (`OMP_WAIT_POLICY`, `KMP_BLOCKTIME`) đặt qua `env` của tiến trình con **trước** khi `import ctranslate2`.
3. Chạy với số luồng lớn hơn bộ nhân là **cố ý**.
4. Không bao giờ `import torch` trong tiến trình đo; luôn ghi `affinity_set`, `affinity_cpus`; không tắt diệt virus.
5. `best_variant` chọn theo số liệu (p95 thấp nhất ở 2 luồng), không theo cảm tính.

## 6. Điều không làm

- Không ghi ngoài phạm vi ghi của plan; không sửa `.gitignore`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không cài gì vào Python toàn cục; `pip` chỉ trong `scripts/survey/.venv`. Không tải mô hình mới. Không đổi cài đặt máy (nguồn, diệt virus, tường lửa); không dùng `setx`.
- Không tạo âm thanh giả, không bịa hay ước lượng số đo.
- Không dùng GPU. Không gửi âm thanh hay chữ lên dịch vụ nào.
- Không kết luận chọn mô hình, không sửa ngưỡng Bảng 7.2. Quy tắc chia luồng chỉ là **đề xuất** kèm bằng chứng.
- Không `git add`, `git commit`, `git push`.

## 7. Ghi chú bàn giao

Cập nhật khối checkpoint ở đầu `scripts/survey/s001b_main.py` (thêm phase `mt`; `last_updated_by: coding-agent@<ngày từ đồng hồ>#001`; thời điểm lấy từ đồng hồ máy bằng lệnh; NOTES ghi cấu hình đã đo/chưa đo, lệnh chạy tiếp, giờ từng đợt đo). Chạy nền, ghi tiến độ vào `results/survey/_s001b_run.log`. Thời gian: chuẩn bị 10 phút, đo 45-60 phút.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của `session003_plan.md`: kết luận một dòng, phát hiện chính, bảng đối chiếu tiêu chí với kết quả lệnh dán nguyên văn, câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ kiểm toàn vẹn dữ liệu và chạy lại một tập con phép đo trước khi chấp nhận.
