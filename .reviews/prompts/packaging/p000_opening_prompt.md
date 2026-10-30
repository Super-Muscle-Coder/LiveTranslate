# Prompt mở đầu — P-000 (dựng thử PyInstaller, spike)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 9**, ba làn theo `.plans\lanes\wave9.toml`: E-009c (engine), S-002, P-000 (phiên này).
> - **Chỉ mở sau khi phiên E-009c in `CỔNG YÊN LẶNG: XONG`.** Snapshot đợt 9 đã chụp trước khi mở E-009c, **không** chụp lại.
> - Dự kiến 2-4 giờ.

## 1. Vai trò và mục đích

Bạn là agent đóng gói của Live Translate. Đây là **spike**: dựng thử engine bằng PyInstaller onedir để biết sớm:
- thư viện native nào khó đóng gói (sherpa-onnx/ONNX Runtime, CTranslate2, PortAudio, soxr, pydantic-core, wsproto);
- có lọt PyTorch không;
- cần thư viện Visual C++ nào;
- Defender có cảnh báo không;
- Main tìm cấu hình, đoạn mẫu và giao diện thế nào khi chạy từ `dist\`.

Kết quả là báo cáo; mã dựng không được giữ.

## 2. Phạm vi ghi

Làm theo `.plans/packaging/p000_plan.md`, **kể cả mục "Bổ sung 30/10" ở cuối** (mã nguồn lấy từ commit bằng `git archive`, các bước 2(f), 2(g)). **Chỉ ghi:**
- `E:\LiveTranslate_build\p000\` (ngoài kho: venv dựng, `src\`, `build\`, `dist\`, `.spec` tạm);
- hai tệp mới `results/packaging/p000_report.md`, `results/packaging/p000_facts.json`.

Mọi thứ khác chỉ đọc. **Không sửa mã engine**; cần sửa thì ghi đề xuất vào báo cáo. Phiên E-009c đang sửa `engine/` cùng lúc: luôn dựng từ bản `git archive`, không dựng từ cây làm việc.

## 3. Đọc trước

Theo thứ tự:
1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. `.plans/packaging/p000_plan.md` (toàn bộ).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2h.
4. `.docs/LiveTranslate_02_KyThuat.md` mục 4.12, 5.2.
5. `engine/main.py` và `engine/README_dev.md` (bản trong `src\` đã giải nén): các mục "Chế độ web", "`engine replay`", "`engine replay-web`", "Máy và hiệu chuẩn".

## 4. Điểm dễ sai

1. Onedir, không `--onefile`, không UPX (điều cấm 6).
2. Venv dựng **mới** từ `engine\requirements.txt` của bản `git archive`, theo quy ước 16. Không cài gì vào `engine\.venv`.
3. Main đọc cấu hình theo đường dẫn tương đối với `main.py`: phải đưa dữ liệu vào bản dựng (`--add-data`) và ghi cách đã làm.
4. Kiểm có hai bản ONNX Runtime không; kiểm không có `torch`.
5. Dữ liệu chạy thử: bốn gói ở `E:\LiveTranslate_models\packs\`, `test_wavs` của nhà phát hành, hai đoạn mẫu ở `engine\calibration\`. Không âm thanh nào vào kho.
6. Không giết tiến trình theo mẫu tên (L10): hai phiên kia cũng chạy Python. Chỉ dừng `engine.exe` do chính bạn khởi động, theo PID.

## 5. Điều không làm

- Không sửa `engine/`, `ui/`, `bench/`, `scripts/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không ký số, không cài bộ cài.
- Không `git add/commit/push/checkout/stash/worktree`.
- Không mở phiên đám mây.

## 6. Báo cáo cuối phiên

- Kết luận một dòng.
- Mã commit đã dựng.
- Bảng các bước (lệnh, kết quả, vấn đề, cách xử lý), tùy chọn PyInstaller cuối cùng.
- DLL native, kích thước, thời gian khởi động (máy bận), Defender.
- Cách tìm đường dẫn khi chạy từ `dist\`.
- Danh sách việc cho P-001 và đề xuất sửa engine.
- Điều chưa kiểm.

Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave9.toml check
```

Báo cáo là lời khai; Orchestrator sẽ tự dựng lại theo báo cáo.
