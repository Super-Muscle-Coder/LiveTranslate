# Prompt mở đầu — phiên 005, engine (E-005: `translate_text` + `manage_glossary`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Đợt 2: chạy **song song** với phiên bench 002 (B-002); hai phiên ghi hai layer khác nhau. Chỉ mở sau khi B-001 và E-004 đã được audit và commit.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; kiến trúc WCA; hợp đồng 1.1.0 đã duyệt). Đã xong: `prepare_runtime`, `manage_packs`, `capture_audio`, `inspect_audio_input`, `recognize_speech`; bench đã tạo gói `mt-envit5` (CTranslate2 int8). Phiên **E-005** dựng `manage_glossary` (bộ thuật ngữ người dùng theo chiều dịch) và `translate_text` (dịch một hoặc hai chặng, che thuật ngữ bằng ký hiệu giữ chỗ, greedy).

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/engine/session005_plan.md`. **Chỉ ghi trong:** `engine/workflows/translate_text/**`, `engine/workflows/manage_glossary/**`, `engine/tests/translate_text/**`, `engine/tests/manage_glossary/**`, `engine/tests/contract/test_translate_text*.py`, `engine/tests/contract/test_manage_glossary*.py`, `engine/requirements.txt`, `engine/requirements-dev.txt`, và riêng tệp `engine/tests/capture_audio/test_capture_audio_mic.py` (Việc 6b: sửa một test chập chờn, không sửa mã `capture_audio`). `E:\LiveTranslate_models\` chỉ đọc.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/engine/session005_plan.md` (toàn bộ, bảng G1-G3, T1-T8) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `06`, `07`) → hợp đồng 1.1.0 (các kiểu plan liệt kê ở Việc 0, đặc biệt `ct2_options` và luật gói) → mã mẫu chỉ đọc `engine/workflows/recognize_speech/`, `scripts/survey/bench_mt.py`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. Tiền tố (`ct2_options.source_prefix_template`) thay theo ngôn ngữ của **chặng**, không của phiên; cuối chuỗi token phải có `"</s>"`.
2. Thuật ngữ khớp trọn từ, không phân biệt hoa/thường, dài trước; ký hiệu phải còn **đúng một lần**, hỏng thì ghi `placeholder_broken` và dịch lại câu gốc không che.
3. Đường trung gian chỉ dùng bộ thuật ngữ người dùng của **chiều tổng**.
4. Không ghi cứng `"vi"`, `"en"`, `en: `/`vi: `, tên mô hình.
5. Ghi tệp thuật ngữ nguyên tử; tệp hỏng không bị ghi đè cho tới lần lưu kế tiếp.
6. Việc 4 (chọn mẫu ký hiệu) dùng câu do bạn viết, **không** dùng câu của bộ dữ liệu thử D-1.
7. `text` trong nhật ký là `null` khi `log_text=false`.

## 6. Điều không làm

Không sửa `engine/main.py` (Main ráp ở E-006), workflow khác, `engine/configs/`, khung test chung, `engine/engine.py`, `engine/engine.pyproj`, `bench/`, `scripts/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không đọc `bench/` (làn song song). pytest chỉ trên thư mục test của làn. Không `git add/commit/push/stash/checkout/reset/clean`; không đẩy lên nhánh khác hay mở phiên đám mây. Chỉ `pip install ctranslate2==4.8.3 sentencepiece==0.2.2` theo quy ước 16; không `torch`, không GPU, không tải gì khác.

## 7. Ghi chú bàn giao

Khối checkpoint ở đầu `services.py` của hai workflow; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#005`. Thời gian dự kiến 4-5 giờ; không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, kèm lệnh và đầu ra thật (test ×3, test có mô hình kèm bản dịch), bảng Việc 4, bảng phép cắn, danh sách tệp, "Cần từ làn khác", "Cần từ Orchestrator", điều chưa kiểm. Báo cáo là lời khai; Orchestrator tự chạy lại.
