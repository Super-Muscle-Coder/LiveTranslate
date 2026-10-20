# Prompt mở đầu — phiên 001, scripts (khảo sát mô hình, phần 1)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate`. Ngắn, trỏ tới tệp.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; cặp ngôn ngữ đầu tiên Việt-Anh). Đây là **phiên 001 của khối `scripts`**: khảo sát mô hình, phần 1. Bạn không thuộc layer nào của WCA và không viết code sản phẩm. Dự án có Orchestrator riêng (đã thiết kế hợp đồng, soạn plan, sẽ audit bạn) và một chủ dự án (người vận hành phiên này).

## 2. Mục tiêu phiên

Đo tốc độ, bộ nhớ, thời gian nạp của các mô hình mặc định và thay thế (nhận dạng, dịch) trên máy này, đối chiếu giấy phép gốc, và viết báo cáo có truy được số đo. **Không đo chất lượng.** Chi tiết đầy đủ ở `.plans/scripts/session001_plan.md`.

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi chạy lệnh nào:

1. `CLAUDE.md`
2. `.plans/scripts/session001_plan.md` (Việc 0 chỉ rõ tài liệu nào của `.docs/` đọc mục nào)
3. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ để lấy khuôn checkpoint)

Xác nhận với chủ dự án rằng bạn thấy hợp đồng ở `1.0.0` (`approved`) và phiên này không phụ thuộc nó.

## 4. Hỏi người vận hành trước khi chạy lệnh

Hỏi và chờ trả lời, không tự đoán:

- Mẫu CPU, RAM tổng, số thanh RAM; máy đang cắm sạc hay chạy pin (laptop)?
- Số thứ tự phiên trong ngày (để ghi `last_updated_by`).
- Đường dẫn thư mục tải mô hình (đề xuất `E:\LiveTranslate_models`), ổ đó còn trống bao nhiêu GB (cần ít nhất 10 GB)?
- Máy có Python 3.11 không (`py -3.11 --version`)? Có proxy hay chặn mạng đến huggingface.co và github.com không?
- Máy có đang chạy việc nặng khác không? (Đóng trình duyệt nhiều thẻ và ứng dụng gọi video trước khi đo.)

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Bốn bẫy chính:

1. Không bao giờ `import torch` trong tiến trình đo; chuyển đổi mô hình chạy ở tiến trình khác.
2. Tách nạp lạnh và nạp ấm; bỏ lượt làm nóng; báo trung vị và p95.
3. Giới hạn nhân bằng `cpu_affinity` là **giả lập** — ghi rõ trong mọi dòng kết quả.
4. ID mô hình trong plan mới xác minh một phần: phải mở trang của từng mô hình, ghi revision thật; ID không tồn tại thì dừng và báo.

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
