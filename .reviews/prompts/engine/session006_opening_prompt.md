# Prompt mở đầu — phiên 006, engine (E-006: `translate_live` + `publish_subtitles` + `engine replay` + ráp Main)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Đợt 3: chạy **song song** với phiên bench 003 (B-003). Chỉ mở sau khi E-005 và B-002 đã được audit và commit, và Orchestrator đã rà lại plan này.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; kiến trúc WCA; hợp đồng 1.1.0 đã duyệt). Mọi workflow của chuỗi xử lý đã có nhưng chưa nối: `capture_audio`, `recognize_speech`, `translate_text`, `manage_glossary`, `manage_packs`. Phiên **E-006** dựng `translate_live` (điều phối phiên) và `publish_subtitles` ở mức trong tiến trình, thêm lệnh `engine replay`, ráp toàn bộ chuỗi ở Main, và chạy đầu-cuối thật trên `test_wavs` của nhà phát hành.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/engine/session006_plan.md`. **Chỉ ghi trong:** `engine/workflows/translate_live/**`, `engine/workflows/publish_subtitles/**`, `engine/tests/translate_live/**`, `engine/tests/publish_subtitles/**`, `engine/tests/contract/test_translate_live*.py`, `engine/tests/contract/test_publish_subtitles*.py`, `engine/tests/main/**`, `engine/tests/e2e/**`, `engine/main.py`, `engine/README_dev.md`. Các workflow khác chỉ đọc và chỉ gọi qua Router. `E:\LiveTranslate_models\` chỉ đọc.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/engine/session006_plan.md` (toàn bộ, bảng L1-L11, P1-P4) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) → hợp đồng 1.1.0 (toàn bộ `translate_live`, `publish_subtitles` và các kiểu plan liệt kê) → `.docs/LiveTranslate_04_PhanRaWorkflow.md` mục 2.3 → **khối checkpoint và mục "Cần từ làn khác" của mọi workflow engine đã có** → `.plans/bench/session002_plan.md` R4, R8.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. Dịch trên luồng riêng của phiên với hàng đợi không giới hạn; câu chốt không bao giờ mất; bản dịch đúng thứ tự `segment_id`.
2. Dừng theo đúng thứ tự: thu âm → nhận dạng (xả câu cuối) → xả hàng đợi dịch → kết thúc dịch → `session_end`. Dừng trên luồng điều phối riêng, không trong đầu nhận đang được gọi (tránh treo).
3. Chế độ chỉ phụ đề (`mt_hops` rỗng): không gọi `begin_translation`, không có bản dịch.
4. `session_start.detail` bắt đầu bằng `engine_version=<x>` (bench đọc); `message_sent` cho mọi bản tin được đánh số (bench tính độ trễ).
5. `seq` toàn cục không trùng, không nhảy dưới nhiều luồng; người nhận chậm chỉ mất chữ tạm cũ.
6. Main chỉ nối dây; không logic nghiệp vụ; `import-pack` không nạp thư viện âm thanh/mô hình.
7. Phép thử đầu-cuối chỉ dùng `test_wavs` của nhà phát hành; WAV ghép nằm trong thư mục tạm và bị xóa.

## 6. Điều không làm

Không sửa workflow khác của engine, `engine/configs/`, `engine/requirements*.txt` (cần thư viện mới thì dừng và báo), khung test chung, `engine/engine.py`, `engine/engine.pyproj`, `bench/`, `scripts/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không làm HTTP/WebSocket (E-007) hay `run_calibration` (E-008). Không đọc `bench/` (làn song song). Không `git add/commit/push/stash/checkout/reset/clean`; không đẩy lên nhánh khác hay mở phiên đám mây. Không tải gì từ mạng; không `torch`, không GPU.

## 7. Ghi chú bàn giao

Khối checkpoint ở đầu `services.py` của hai workflow, cập nhật khối của `engine/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#006`. Thời gian dự kiến 5-6 giờ; phép thử đầu-cuối nên chạy khi máy không bận việc nặng khác (số chỉ để tham khảo).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, kèm lệnh và đầu ra thật (test của làn ×3, cả bộ một lần, bốn phép đầu-cuối kèm `session_summary`), số tham khảo, bảng phép cắn, danh sách tệp, "Cần từ Orchestrator", điều chưa kiểm. Báo cáo là lời khai; Orchestrator tự chạy lại.
