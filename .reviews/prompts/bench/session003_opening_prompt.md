# Prompt mở đầu — phiên 003, bench (B-003: `score_run` + `summarize_runs`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Đợt 3: chạy **song song** với phiên engine 006 (E-006). Chỉ mở sau khi B-002 đã được audit và commit.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **bench** của Live Translate (kiến trúc WCA; hợp đồng 1.1.0 đã duyệt). Bench đã có `build_pack`, `validate_dataset`, `run_replay`. Phiên **B-003** thêm `score_run` (chấm một lần chạy: WER/CER, chrF++, COMET, thuật ngữ, độ trễ từ mốc nhật ký, nhấp nháy, phụ đề tự sinh, tài nguyên) và `summarize_runs` (gom cấu hình, bootstrap ghép cặp, báo cáo, đề xuất theo quy tắc 7.1 bước 3-5). Chặng này chưa có giao diện: độ trễ tính từ mốc trong engine và báo cáo phải ghi rõ nguồn mốc.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0, **0b** (các sửa nhỏ từ audit B-002, làm trước) và Việc 1-6 của `.plans/bench/session003_plan.md`. **Chỉ ghi trong** `bench/**`, cộng tải mô hình COMET `Unbabel/wmt22-comet-da` (và `xlm-roberta-large` nó kéo theo) từ Hugging Face về `E:\LiveTranslate_models\comet\`. Mọi nơi khác chỉ đọc.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/bench/session003_plan.md` (toàn bộ, bảng S1-S6, M1-M6, Y1-Y5) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `06`, `07`) → hợp đồng 1.1.0 (kiểu plan liệt kê) → `.docs/LiveTranslate_03_QuyTrinh.md` Phần 5, 7, 9 → NOTES checkpoint của `engine/workflows/recognize_speech`, `translate_text` và `.plans/engine/session006_plan.md` P4 → mã bench hiện có.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. WER = tổng lỗi / tổng từ của cả bộ; tiếng Việt mỗi tiếng một đơn vị; chuẩn hóa NFC, viết thường, thống nhất vị trí dấu thanh, số đọc thành chữ, bỏ dấu câu — như nhau cho mọi cấu hình.
2. p95 theo thứ hạng gần nhất (như khảo sát), không nội suy.
3. Bootstrap ghép cặp trên các đoạn chung, giữ số đoạn theo người nói, `seed` cố định.
4. chrF++/COMET của `score_run` là trên bản dịch của chuỗi xử lý; dịch trên chữ đúng là việc của S-002.
5. Báo cáo luôn có dòng cảnh báo: số người nói, giả lập nhân, nguồn mốc độ trễ ("engine"), "mô phỏng" cho bộ thử khó.
6. Thư mục lần chạy trong test là dụng cụ test (`synthetic_run_*`), chỉ trong thư mục tạm, không bao giờ trình bày như số đo (điều cấm 4).
7. COMET chỉ chạy CPU; xung đột thư viện thì dùng venv riêng `bench\comet\.venv`, không đổi ghim của B-001.
8. Việc 0b: `cpu_percent` chia cho số nhân **được giả lập** (`cpu_core_limit`) khi có giới hạn, không chia cho số CPU logic của máy; đây là sửa đặc tả có chủ đích, được phép đổi test cũ khóa đặc tả cũ (chỉ test đó).

## 6. Điều không làm

Không sửa `engine/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không đọc thư mục workflow của làn E-006. Không tải gì ngoài mô hình COMET plan nêu và thư viện plan nêu. Không `git add/commit/push/stash/checkout/reset/clean`; không đẩy lên nhánh khác hay mở phiên đám mây.

## 7. Ghi chú bàn giao

Khối checkpoint ở đầu `services.py` của hai workflow, cập nhật khối `bench/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#003`. Thời gian dự kiến 5-6 giờ (tải COMET khoảng 2-3 GB); không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, kèm lệnh và đầu ra thật (test ×3, `bench summarize` trên dữ liệu test ghi rõ là dữ liệu test, điểm COMET 3 câu), bảng phép cắn, danh sách tệp (cả mô hình đã tải và commit), "Cần từ Orchestrator", điều chưa kiểm. Báo cáo là lời khai; Orchestrator tự chạy lại.
