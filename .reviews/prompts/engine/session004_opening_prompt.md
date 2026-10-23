# Prompt mở đầu — phiên 004, engine (E-004: `recognize_speech`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Phiên chạy **song song** với phiên bench 001 (B-001: tạo gói); hai phiên ghi hai layer khác nhau.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của dự án Live Translate (phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; kiến trúc WCA). Hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0 đã duyệt (1.1.0 là thay đổi mở rộng ngày 23/10: bố cục tệp mô hình trong gói, kiểu `recognition_failure`, điểm `translate_live.on_recognition_failure`). Đã xong: `prepare_runtime`, `manage_packs`, `capture_audio`, `inspect_audio_input` (437 test). Phiên **E-004** dựng workflow `recognize_speech`: VAD Silero, nhận dạng sherpa-onnx theo đoạn, chữ tạm, chốt câu, cắt cưỡng bức, dấu câu theo gói.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-5 của `.plans/engine/session004_plan.md`. **Chỉ ghi trong:** `engine/workflows/recognize_speech/**`, `engine/tests/recognize_speech/**`, `engine/tests/contract/test_recognize_speech*.py`, `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/shared_values.toml`. Mọi nơi khác chỉ đọc; `E:\LiveTranslate_models\` chỉ đọc (mô hình và `test_wavs` cho test có mô hình thật).

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/engine/session004_plan.md` (toàn bộ, **đặc biệt mục "Sự thật đã kiểm"** và bảng R1-R15) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) → hợp đồng 1.1.0 (các kiểu và điểm plan liệt kê ở Việc 0) → mã mẫu chỉ đọc: `engine/workflows/capture_audio/`, `engine/workflows/manage_packs/entities.py`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Khuôn Router, ba đầu nhận, bộ đệm theo mẫu tuyệt đối, lập lịch chữ tạm, cắt cưỡng bức, quy tắc dấu câu, mã câu, cách báo lỗi, sự kiện nhật ký: đều ở plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. **`model_type=""` tường minh** khi gọi `OfflineRecognizer.from_transducer`: mặc định của thư viện là `'transducer'`, làm Parakeet **hủy cả tiến trình** (lỗi C++, không bắt được). Có test khóa đối số.
2. `accept_audio` chỉ đưa vào hàng đợi; giải mã ở luồng nền của workflow, không ở luồng của bên gọi.
3. Mẫu đưa vào mô hình lấy từ bộ đệm riêng theo `stream_ms`; `seq` nhảy thì chèn số 0. VAD chỉ cho ranh giới.
4. `end_stream_ms` là đầu khoảng lặng; cắt cưỡng bức do workflow làm (`max_speech_duration` của VAD không cắt cứng).
5. Không ghi cứng ngôn ngữ, tên mô hình, tên tệp nhà phát hành; tên tệp lấy từ `pack_file_layouts`.
6. `text` trong nhật ký là `null` khi `log_text=false`; không ghi âm thanh ra đĩa.
7. Cập nhật `shared_values.toml` đúng nguyên văn hợp đồng 1.1.0 (Việc 1), chạy `tests/contract/test_contract_config.py`.

## 6. Điều không làm

Không sửa `engine/main.py` (chưa ráp ở phiên này), các workflow khác, `engine/configs/engine.toml`, `engine/tests/conftest.py`, khung `engine/tests/contract/` có sẵn, `engine/pytest.ini`, `engine/engine.py`, `engine/engine.pyproj`, `bench/`, `scripts/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không đọc `bench/` (làn song song). pytest chỉ trên thư mục test của làn (và `test_contract_config.py`); không chạy cả `engine\tests`. Không `git add/commit/push/stash/checkout/reset/clean`; không đẩy mã lên nhánh khác hay mở phiên đám mây. Không tải gì từ mạng ngoài `pip install sherpa-onnx==1.13.8` theo quy ước 16; không `torch`, không GPU.

## 7. Ghi chú bàn giao

Khối checkpoint (giao thức 07) ở đầu `engine/workflows/recognize_speech/services.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#004`. Thời gian dự kiến 4-5 giờ; không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng; kết quả theo việc kèm lệnh và đầu ra dán nguyên văn (test không mô hình chạy 3 lần; test có mô hình kèm chữ của các câu); danh sách tệp tạo/sửa/xóa; bảng phép cắn; quyết định ngoài R1-R15; "Cần từ làn khác", "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại test (có và không có mô hình) và phép cắn trước khi chấp nhận.
