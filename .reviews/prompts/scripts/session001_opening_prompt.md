# Prompt mở đầu — phiên 001, scripts (khảo sát mô hình, phần 1)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate`. Ngắn, trỏ tới tệp.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; cặp ngôn ngữ đầu tiên Việt-Anh). Plan đã có đủ thông tin để bắt tay làm ngay. Đây là **phiên 001 của khối `scripts`**: khảo sát mô hình, phần 1. Bạn không thuộc layer nào của WCA và không viết code sản phẩm. Dự án có Orchestrator riêng (đã thiết kế hợp đồng, soạn plan, sẽ audit bạn) và một chủ dự án (người vận hành phiên này).

## 2. Mục tiêu phiên

Đo tốc độ, bộ nhớ, thời gian nạp của các mô hình mặc định và thay thế (nhận dạng, dịch) trên máy này, đối chiếu giấy phép gốc, và viết báo cáo có truy được số đo. **Không đo chất lượng.** Chi tiết đầy đủ ở `.plans/scripts/session001_plan.md`.

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi chạy lệnh nào:

1. `CLAUDE.md`
2. `.plans/scripts/session001_plan.md` (Việc 0 chỉ rõ tài liệu nào của `.docs/` đọc mục nào)
3. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ để lấy khuôn checkpoint)

Ghi vào NOTES của checkpoint rằng hợp đồng đang ở `1.0.0` (`approved`) và phiên này không phụ thuộc nó (không cần chờ xác nhận).

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Người vận hành đã cung cấp toàn bộ thông tin máy và Orchestrator đã xác minh ID mô hình. Mục "Thông tin đã chốt" của plan có: máy đo (Lenovo 83GS, i5-12450HX lai 4P+4E, RAM 2×16 GB DDR5, laptop cắm sạc), Python 3.11.9 (luôn gọi `py -3.11`, vì mặc định là 3.13), mạng không proxy, thư mục mô hình `E:\LiveTranslate_models` (714 GB trống), số phiên `001`, ba bộ nhân giả lập `E4`/`P4`/`full`, quy tắc tải nền, nghỉ giữa các lần chạy, và bảng "quy tắc quyết định thay cho câu hỏi".

**Đừng hỏi lại những điều đó.** Chỉ chạy lệnh ghi giá trị thực vào `s001_env.jsonl`; chỗ nào lệch thì ghi vào báo cáo và làm tiếp. Chỉ dừng và báo ở các trường hợp ghi trong mục "Dừng và báo khi" của plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do vào NOTES của checkpoint, làm tiếp.

Chủ dự án đã cắm sạc, đặt Power mode = Best performance, đóng Edge và Visual Studio, tạm dừng OneDrive. Phần mềm diệt virus Avast/AVG vẫn chạy và **không được tắt**.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Sáu bẫy chính:

1. Không bao giờ `import torch` trong tiến trình đo; chuyển đổi mô hình chạy ở tiến trình khác.
2. Tách nạp lạnh và nạp ấm; bỏ lượt làm nóng; báo trung vị và p95.
3. Giới hạn nhân bằng `cpu_affinity` là **giả lập** — ghi rõ trong mọi dòng kết quả.
4. ID mô hình trong plan đã được Orchestrator xác minh ngày 20/10 (kèm commit và SHA-256). Vẫn phải mở lại, đối chiếu và ghi giá trị thực; 404 thì dừng và báo; hash lệch thì ghi cả hai và đo tiếp.
5. CPU lai P/E: không bao giờ viết "4 nhân" trần. Luôn ghi `affinity_set` (`E4`, `P4`, `full`) và chỉ số nhân logic.
6. Phần mềm diệt virus đang chạy làm nạp lạnh chậm hơn: ghi `av_present`, không tắt nó.

## 6. Điều không làm

- Không ghi ngoài `scripts/survey/`, `results/survey/` và thư mục mô hình. Không sửa `.gitignore`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không cài gì vào Python toàn cục; mọi `pip` chạy trong `scripts/survey/.venv`.
- Không tạo âm thanh giả, không bịa hay ước lượng số đo, không chép số từ README mô hình.
- Không dùng GPU. Không gửi âm thanh hay chữ lên dịch vụ nào.
- Không kết luận chọn mô hình, không kết luận pháp lý về giấy phép.
- Không `git add`, `git commit`, `git push`.
- Gặp tình huống ở mục "Dừng và báo khi" của plan: dừng, báo, chờ.

## 7. Ghi chú bàn giao

Ghi khối checkpoint (khuôn giao thức 07) ở đầu `scripts/survey/survey_main.py` với `workflow: survey`, `clause: none`, `component: main`. Lấy thời điểm từ đồng hồ máy bằng lệnh. Chi tiết ở mục "Ghi chú bàn giao" của plan.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, phát hiện chính, bảng đối chiếu tiêu chí với kết quả lệnh dán nguyên văn, câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại từng phép đo (ít nhất 3 lần) trước khi chấp nhận.
