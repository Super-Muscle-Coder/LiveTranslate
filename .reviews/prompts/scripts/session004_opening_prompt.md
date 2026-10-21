# Prompt mở đầu — phiên 004, scripts (khảo sát phần 1b-3: đo đồng thời và báo cáo)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal). Chỉ mở sau khi Orchestrator báo phần trước đạt audit nhẹ. Không chạy cùng lúc phiên đo nào khác.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Đây là **phiên 004 của khối `scripts`** (mã S-001b-3, phần 3/3 của S-001b): khảo sát quy tắc chia luồng CPU. Bạn không thuộc layer nào của WCA và không viết code sản phẩm. Phiên 002 và 003 đã đo tốc độ nhận dạng và dịch theo số luồng; phiên này đo chạy đồng thời nhận dạng + dịch rồi viết báo cáo tổng hợp cả ba phần. Plan đã có đủ thông tin để bắt tay làm ngay.

## 2. Mục tiêu phiên

**Làm Việc 5 (đo đồng thời Zipformer-vi + envit5, 3 bộ nhân × 8 cặp luồng, mặc định; `best_variant` = `default` nên không đo biến thể) và Việc 6 (báo cáo tổng hợp, bảng "đề xuất quy tắc chia luồng").** **Không làm Việc 1-4**, không chọn mô hình, không đo chất lượng. Chi tiết ở `.plans/scripts/session004_plan.md` (và `session002_plan.md` cho phần dùng chung).

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi chạy lệnh nào:

1. `CLAUDE.md`
2. `.plans/scripts/session004_plan.md`
3. `.plans/scripts/session002_plan.md` (toàn bộ)
4. Khối checkpoint ở đầu `scripts/survey/s001b_main.py` (NOTES của phiên 002, 003)
5. `results/survey/s001b_best_variant.json`, `s001b_spin_api_check.json`
6. `scripts/survey/bench_concurrent.py`, `survey_common.py`, `s001b_common.py`
7. `.reviews/audits/scripts/audit_scripts_session001.md` — **chỉ mục 9.2 (c) và 9.3**
8. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ khuôn checkpoint)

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
5. Cấu hình hoàn thành ít hơn 10 câu dịch: ghi `low_sample: true`, `p95: null`; không trích trung vị/p95 của dòng đó trong báo cáo.
6. Chờ tối đa 90 s cho câu dịch cuối ở vùng quá tải trước khi ghi dòng.

## 6. Điều không làm

- Không ghi ngoài phạm vi ghi của plan; không sửa `.gitignore`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không cài gì vào Python toàn cục; `pip` chỉ trong `scripts/survey/.venv`. Không tải mô hình mới. Không đổi cài đặt máy (nguồn, diệt virus, tường lửa); không dùng `setx`.
- Không tạo âm thanh giả, không bịa hay ước lượng số đo.
- Không dùng GPU. Không gửi âm thanh hay chữ lên dịch vụ nào.
- Không kết luận chọn mô hình, không sửa ngưỡng Bảng 7.2. Quy tắc chia luồng chỉ là **đề xuất** kèm bằng chứng.
- Không `git add`, `git commit`, `git push`.

## 7. Ghi chú bàn giao

Cập nhật khối checkpoint lần cuối ở đầu `scripts/survey/s001b_main.py` (thêm phase `conc`, `report`; `last_updated_by: coding-agent@<ngày từ đồng hồ>#001`; thời điểm từ đồng hồ máy bằng lệnh; EXPERIENCES chỉ gồm điều đã đúc kết từ vấn đề đã giải; UNSOLVED_PROBLEMS chỉ thêm lượt thử; EVIDENCE mỗi khẳng định một mục kèm lệnh kiểm). Chạy nền, ghi tiến độ vào `results/survey/_s001b_run.log`. Thời gian: chuẩn bị 15 phút, đo 45-60 phút, báo cáo 20 phút (máy dùng được khi viết báo cáo).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo cuối phiên (cho cả S-001b)" của `session004_plan.md`. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại một tập con phép đo (ít nhất 3 lần) trước khi chấp nhận.
