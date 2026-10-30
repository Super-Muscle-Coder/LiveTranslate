# Plan P-000 — dựng thử PyInstaller (spike, không phải sản phẩm)

Mã trong roadmap: P-000 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức; **chỉ mở sau audit E-006** · Căn cứ: tài liệu 02 mục 4.12, 5.2; roadmap Chặng 1 (P-000), Cổng chặng 1 ("kết quả P-000 đã ghi"); điều cấm 6 (không `--onefile`, không UPX).

## Mục đích

Biết **sớm** thư viện native nào khó đóng gói (sherpa-onnx kèm ONNX Runtime, CTranslate2, PortAudio của sounddevice, soxr, và từ E-007a: `pydantic_core` của FastAPI) trước khi chặng 4 dồn việc. Kết quả là **một báo cáo**, không giữ mã dựng.

## Phạm vi ghi

- **Ngoài kho:** `E:\LiveTranslate_build\p000\` (venv dựng, `build\`, `dist\`, tệp `.spec` tạm). Không gì trong số này vào git.
- **Trong kho:** chỉ `results/packaging/p000_report.md` và `results/packaging/p000_facts.json` (tệp mới).
- **Chỉ đọc:** toàn bộ kho (đặc biệt `engine/`).

## Ràng buộc

- Venv dựng **mới** tạo từ `engine\requirements.txt` đã ghim + `pyinstaller` bản 6.22 trở lên (ghim, ghi vào báo cáo), theo quy ước 16. Không cài thêm gì vào `engine\.venv`.
- Chế độ **onedir**; không `--onefile`, không UPX (điều cấm 6). Không ký số.
- Không sửa mã engine để "cho dựng được": nếu cần (ví dụ `importlib` động làm PyInstaller không thấy mô-đun), ghi thành phát hiện kèm cách sửa đề xuất; chỉ dùng tùy chọn của PyInstaller (`--hidden-import`, `--collect-binaries`, `--add-data`) trong lần dựng thử.
- Dữ liệu chạy thử: bốn gói của B-001 và `test_wavs` của nhà phát hành (như E-006 Việc 5). Không âm thanh nào vào kho.

## Việc

1. **Dựng:** `pyinstaller --onedir --name engine engine\main.py` (thêm `--add-data` cho `engine\configs` và `configs.toml` của các workflow — Main đọc theo đường dẫn tương đối với `main.py`; ghi cách giải quyết đường dẫn khi chạy từ `dist\`). Ghi mọi cảnh báo của PyInstaller về mô-đun/DLL thiếu.
2. **Chạy thử từ `dist\engine\`** trên máy dựng, trong thư mục dữ liệu tạm: (a) `engine.exe --mode cli` không lệnh con → mã thoát 2; (b) `import-pack` bốn gói → 0; (c) `replay` như E-006 Việc 5 lần 1 (vi→en) → `final_segment_count=3`, `translated_segment_count=3`; (d) `replay` en→vi với Parakeet. Lỗi thì sửa bằng tùy chọn PyInstaller, dựng lại, ghi từng vòng.
   **Bổ sung 24/10 (sau audit E-007a):** (e) `engine.exe --mode web --no-browser --data-root <tạm>`: đọc dòng `listening:` ở stderr, `GET /` (trang chẩn đoán) → 200, `GET /settings` có `X-LT-Token` → 200 và không token → 401, dừng bằng Ctrl+C/`taskkill` không `/f` thì thoát 0; ghi `pydantic_core` và `h11` có vào `dist` không. Nếu E-007b đã commit thì thêm `wsproto` và một kết nối `WS /ws/subtitles` thật.
3. **Kiểm cấm PyTorch trong bản dựng:** liệt kê `dist\engine\_internal` (hoặc cấu trúc tương ứng), khẳng định không có `torch`, `faster_whisper`, `whisper`; liệt kê DLL native (tên, kích thước), phát hiện **hai bản ONNX Runtime** nếu có (tài liệu 02 mục 4.12).
4. **Thư viện Visual C++:** liệt kê DLL `msvcp*.dll`, `vcruntime*.dll`, `concrt*.dll` mà bản dựng cần (bằng `dumpbin /dependents` nếu có Visual Studio, hoặc `pefile` trong venv dựng); có nằm trong `dist` không.
5. **Kích thước:** tổng `dist\engine` (MB), kích thước nén zip ước tính; thời gian khởi động `engine.exe --mode cli import-pack` (trung vị 5 lần).
6. **Defender:** quét thư mục `dist\engine` bằng `"%ProgramFiles%\Windows Defender\MpCmdRun.exe" -Scan -ScanType 3 -File <đường dẫn>` (không cần quyền admin với quét tùy chọn; nếu cần thì ghi "chưa kiểm"). Ghi kết quả nguyên văn. AVG trên máy phát triển: ghi có cảnh báo hay không.
7. **Chạy trên máy khác hoặc Windows Sandbox (nếu có):** chép `dist\engine` sang, chạy (a)-(c). Không có thì ghi "chưa kiểm".

## Báo cáo `results/packaging/p000_report.md`

Bảng: bước, lệnh, kết quả, vấn đề, cách xử lý; danh sách tùy chọn PyInstaller cuối cùng cần; DLL native và nguồn; kích thước; thời gian khởi động; Defender; **danh sách việc cho chặng 4** (P-001) và mọi đề xuất sửa mã engine (để Orchestrator đưa vào plan phiên engine sau). `p000_facts.json`: phiên bản PyInstaller, Python, thư viện; kích thước; số DLL; kết quả từng bước.

## Tiêu chí hoàn tất

Bước 2(a)-(c) chạy được từ `dist` **hoặc** báo cáo nêu chính xác chỗ hỏng và đã thử những gì; bước 3 không có PyTorch; báo cáo và tệp sự kiện có mặt; `git status --short` chỉ hiện `results/packaging/`. Thời gian dự kiến 2-3 giờ.

## Bổ sung 30/10/2026 (Orchestrator, trước khi mở ở đợt 9)

Từ 23/10, engine đã thêm chế độ web (FastAPI, uvicorn, h11, wsproto, pydantic-core), đọc phần cứng Windows (E-008), chẩn đoán (E-009) và lệnh `replay-web` (E-009b). Phiên chạy ở **đợt 9**, song song với E-009c, phiên đang **sửa `engine/`**.

**Mã nguồn để dựng: bản đã commit, không phải cây làm việc.**
- Lấy bằng `git archive --format=zip -o E:\LiveTranslate_build\p000\src.zip HEAD engine`, rồi giải nén vào `E:\LiveTranslate_build\p000\src\`. Ghi mã commit (`git rev-parse HEAD`) vào báo cáo.
- `git archive` chỉ đọc kho, được phép. **Không** `checkout`/`stash`/`worktree`.
- Tệp **không có trong git**, chép thêm vào bản dựng (chỉ đọc, ghi vào báo cáo):
  - `engine\calibration\cal_vi.wav`, `cal_en.wav`: đoạn mẫu thật của chủ dự án, sẽ đi kèm bộ cài;
  - `ui\dist\` nếu có. Chưa có thì không build: trang chẩn đoán cố định của engine là đủ cho bước 2(e).

**Thêm vào Việc:**
- 2(f) `engine.exe --mode web --no-browser`: một kết nối `WS /ws/subtitles` thật (bắt tay, nhận được khung). `POST /machine/assess` (đọc phần cứng Windows thật, hiệu chuẩn bằng hai đoạn mẫu đi kèm) → 200. Ghi API phần cứng nào hỏng trong bản dựng (ctypes, gọi tiến trình ngoài).
- 2(g) `engine.exe --mode cli replay-web --input <đơn> --ready-file <tệp>` với `ui_wait_ms` 5000 và không giao diện nào → mã thoát 8, đúng một dòng `ERR_NOT_READY` ở stdout, tệp sẵn sàng đã bị xóa.
- 3: liệt kê thêm `_internal` có `fastapi`, `uvicorn`, `h11`, `wsproto`, `pydantic_core` không; vẫn không được có `torch`.
- 5: cách Main tìm `configs\`, các `configs.toml` của workflow, `calibration\` và `ui_dist_dir` khi chạy từ `dist\` (đường dẫn tương đối với `main.py` hay `sys._MEIPASS`). Đây là dữ liệu đầu vào chính cho P-001.

**Làn và phạm vi ghi:**
- Cấu hình làn `.plans/lanes/wave9.toml`, làn P-000: trong kho **chỉ** `results/packaging/p000_*` (tệp mới); ngoài kho `E:\LiveTranslate_build\p000\`.
- Thay tiêu chí "`git status --short` chỉ hiện `results/packaging/`" bằng `check_scope.py --lanes-file .plans\lanes\wave9.toml check`.
- **Chỉ mở sau khi phiên E-009c in `CỔNG YÊN LẶNG: XONG`.** Thời gian khởi động (Việc 5) đo khi máy bận (S-002 chạy cùng): ghi rõ "máy bận, tham khảo".
