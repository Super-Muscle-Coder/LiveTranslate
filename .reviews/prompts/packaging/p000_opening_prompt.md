# Prompt mở đầu — P-000 (dựng thử PyInstaller, spike)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chỉ mở sau audit E-006. Chạy một mình hoặc song song với một phiên không đụng `engine/`.

## 1. Vai trò và mục đích

Bạn là agent đóng gói của Live Translate. Đây là **spike**: dựng thử engine bằng PyInstaller onedir để biết sớm thư viện native nào khó đóng gói (sherpa-onnx/ONNX Runtime, CTranslate2, PortAudio, soxr), có lọt PyTorch không, cần thư viện Visual C++ nào, Defender có cảnh báo không. Kết quả là báo cáo; mã dựng không được giữ.

## 2. Phạm vi ghi

Làm theo `.plans/packaging/p000_plan.md`. **Chỉ ghi:** `E:\LiveTranslate_build\p000\` (ngoài kho: venv dựng, `build\`, `dist\`, `.spec` tạm) và hai tệp mới `results/packaging/p000_report.md`, `results/packaging/p000_facts.json`. Mọi thứ khác chỉ đọc; **không sửa mã engine** (cần sửa thì ghi đề xuất vào báo cáo).

## 3. Đọc trước

`CLAUDE.md` (mục 2, 5, 6) → `.plans/packaging/p000_plan.md` → `.docs/LiveTranslate_02_KyThuat.md` mục 4.12, 5.2 → `engine/main.py`, `engine/README_dev.md`, NOTES của E-006 (cách chạy `replay`, phép thử đầu-cuối).

## 4. Điểm dễ sai

1. Onedir, không `--onefile`, không UPX (điều cấm 6).
2. Venv dựng mới từ `engine\requirements.txt`; không cài gì vào `engine\.venv`.
3. Main đọc `configs` theo đường dẫn tương đối với `main.py`: phải đưa dữ liệu vào bản dựng (`--add-data`) và ghi cách đã làm.
4. Kiểm có hai bản ONNX Runtime không; kiểm không có `torch`.
5. Dữ liệu chạy thử chỉ là bốn gói của B-001 và `test_wavs` của nhà phát hành; không âm thanh nào vào kho.

## 5. Điều không làm

Không sửa `engine/`, `bench/`, `scripts/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không ký số, không cài bộ cài. Không `git add/commit/push`; không đẩy lên nhánh khác hay mở phiên đám mây.

## 6. Báo cáo cuối phiên

Kết luận một dòng; bảng các bước (lệnh, kết quả, vấn đề, cách xử lý); tùy chọn PyInstaller cuối cùng; DLL native; kích thước; thời gian khởi động; Defender; danh sách việc cho P-001 và đề xuất sửa engine; điều chưa kiểm. Báo cáo là lời khai; Orchestrator sẽ tự dựng lại theo báo cáo.
