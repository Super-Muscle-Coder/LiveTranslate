# Prompt mở đầu — phiên 003, engine (E-003: capture_audio + inspect_audio_input + thư viện chạy)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải phiên đám mây**). Phiên này chạy **song song** với phiên 002 (E-002: `manage_packs`, `prepare_runtime`, Main): hai phiên ghi hai nhóm đường dẫn khác nhau.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Dự án theo kiến trúc WCA; hợp đồng `data_schema` 1.0.0 và `api_contract` 1.0.0 đã duyệt và khóa. Phiên E-001 (khung engine) đã xong và được audit Đạt. Phiên này (mã **E-003**) dựng phía âm thanh vào: workflow `capture_audio` (micro hoặc tệp WAV → 16 kHz mono int16 → khối 30 ms), workflow `inspect_audio_input` (liệt kê thiết bị, thu thử phát hiện micro tắt), và thêm ba thư viện chạy (`sounddevice`, `soxr`, `numpy`) vào `requirements.txt` và `engine\.venv`.

## 2. Mục tiêu phiên

Làm Việc 0-6 của `.plans/engine/session003_plan.md`. **Chỉ ghi trong:**

- `engine/workflows/capture_audio/**`, `engine/workflows/inspect_audio_input/**`
- `engine/tests/capture_audio/**`, `engine/tests/inspect_audio_input/**`
- `engine/tests/contract/test_capture_audio*.py`, `engine/tests/contract/test_inspect_audio_input*.py`
- `engine/requirements.txt`, `engine/requirements-dev.txt`, và `pip install` vào `engine\.venv`

Mọi nơi khác là chỉ đọc.

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi viết dòng code nào:

1. `CLAUDE.md` (mục 2, 4b, 5, 6)
2. `.plans/engine/session003_plan.md` (toàn bộ, kể cả bảng quyết định C1-C18)
3. `.plans/lanes.md` mục 2 (luật L1-L9) và `.plans/ownership.md` mục 2-3
4. `.claude/skills/wca-implementation/SKILL.md`, `wca_theory_compressed.md`, `04-implement.md`, `05-edge-cases.md`, `06-self-check.md`, `07-checkpoint-protocol.md`
5. `.contracts/api_contract.yaml` (workflow `capture_audio`, `inspect_audio_input`, điểm `accept_audio`, `on_capture_notice`, `error_codes`, `mandatory_rules`) và `.contracts/data_schema.yaml` (các kiểu âm thanh, `shared_values.audio_pcm_format`, `log_event_names.capture`)
6. `.docs/LiveTranslate_02_KyThuat.md` mục 4.1
7. Mã E-001 (chỉ để học khuôn, không import): `engine/main.py`, `engine/workflows/prepare_runtime/services.py` (giao diện `emit`), `engine/tests/`

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Khuôn Routers, đầu nhận khối/thông báo, quy tắc thu và mở lại, nhịp tệp, phân loại thăm dò, ngưỡng tạm, tên cấu hình đều đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với skill WCA và hợp đồng, ghi lý do vào NOTES của checkpoint, làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi" của plan.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Chính yếu:

1. **Callback PortAudio chỉ `put_nowait` byte vào hàng đợi.** Không khóa, không nhật ký, không gọi đầu nhận. Mọi thứ khác ở thread nền.
2. **Không ghi âm ra đĩa, không đưa mẫu âm thanh vào nhật ký** (quy ước 6); có test.
3. Giá trị `16000`, `480`, `30 ms` không ghi cứng trong mã hay `configs.toml` của workflow: lấy từ cấu hình truyền vào (test dựng từ `engine/configs/shared_values.toml`).
4. Canh nhịp tệp tính từ `t0` (không cộng dồn lần ngủ); khối cuối của tệp đệm số 0; `Event.wait` để dừng được ngay.
5. soxr: giữ trạng thái giữa các lần gọi, `last=True` ở khối cuối; tần số vào = 16 kHz thì **bỏ qua** bộ đổi (byte giống hệt).
6. **Không bịa**: không thêm trường/nhãn/mã lỗi/`notice_code`. `start_capture` và `stop_capture` không có nhãn 400 (đầu vào sai hình dạng ném `ValueError`); `list_devices` chỉ có nhãn 200; `probe_device` tách "không có thiết bị" (424) khỏi "có nhưng mở lỗi" (200 `open_failed`). Đây là quyết định đã chốt trong plan.
7. Hai workflow không import nhau, không import `prepare_runtime`. `import sounddevice` làm **lười** trong adapter.
8. `inspect_audio_input` không nhận `event_log`. `too_quiet_rms_dbfs` là giá trị tạm đặt tên trong configs, test dùng tên cấu hình.
9. Test không cần phần cứng; test phần cứng (Việc 5) bỏ qua mặc định bằng `skipif` biến môi trường, **không** sửa `pytest.ini`. Mọi thread nền phải được dừng sau mỗi test.

## 6. Điều không làm

- Không ghi ngoài danh sách ở mục 2. Không sửa `engine/main.py` (Main thuộc phiên song song; cần ráp gì thì ghi NOTES "Cần từ làn khác"), `engine/configs/*.toml`, `engine/tests/conftest.py`, `engine/tests/contract/contract_types.py` hay `test_contract_*.py` có sẵn, `engine/pytest.ini`, `engine/README_dev.md`, `engine/engine.py`, `engine/engine.pyproj`, `LiveTranslate.slnx`.
- **Không đọc, không sửa** `engine/workflows/manage_packs/`, `engine/workflows/prepare_runtime/`, `engine/tests/manage_packs/`, `engine/tests/prepare_runtime/`, `engine/tests/main/` (phiên song song đang ghi).
- **pytest chỉ trên thư mục test của làn mình** (tiêu chí 1 của plan). **Không** chạy cả `engine\tests`.
- `pip` chỉ vào `engine\.venv`, chỉ ba thư viện của plan, bằng đúng lệnh ở quy ước 16 (`py -3.11 -m pip --python engine\.venv\Scripts\python.exe install ...`). Không `--trusted-host`, không tắt kiểm chứng chỉ, không cài vào Python toàn cục, không `torch`.
- Không dọn dẹp hay định dạng cả kho: không xóa `__pycache__` toàn cục, không `black .`, không `git stash/checkout/reset/clean`.
- Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`.
- Không `git add`, `git commit`, `git push`. **Không tự đẩy mã lên nhánh khác hay mở phiên đám mây**: mọi thay đổi phải nằm trong cây làm việc cục bộ để người vận hành chạy `check_scope.py`.
- Không ghi âm thanh ra đĩa trong test hay trong lúc kiểm phần cứng (đếm khối trong bộ nhớ là đủ).

## 7. Ghi chú bàn giao

Hai khối checkpoint (giao thức 07) ở đầu `services.py` của `capture_audio` và `inspect_audio_input`, giá trị ở mục "Ghi chú bàn giao" của plan; `last_updated_by: coding-agent@<ngày từ đồng hồ>#003`; thời điểm lấy từ đồng hồ máy bằng lệnh. Thời gian dự kiến 3-4 giờ; không cần máy yên. Việc 5 (kiểm micro thật) cần người vận hành **không nói** trong lúc `probe`, và có thể hơi ồn: không phải lỗi.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, kết quả theo việc kèm lệnh và đầu ra dán nguyên văn (test chạy 3 lần; `pip freeze`), **danh sách tệp đã tạo/sửa/xóa**, bảng phép cắn, phiên bản đã ghim, quyết định ngoài C1-C18, mục "Cần từ làn khác" và "Cần từ Orchestrator", điều chưa kiểm (đặc biệt phần cứng). Báo cáo là lời khai: Orchestrator sẽ tự chạy lại toàn bộ test và các phép cắn trước khi chấp nhận.
