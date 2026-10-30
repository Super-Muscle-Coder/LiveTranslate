# Báo cáo P-000 — dựng thử PyInstaller (spike)

Ngày chạy: 30/10/2026 · Mã đã dựng: `5dd630a1f8a9112a6a0459753600a05bda228116` (lấy bằng `git archive --format=zip HEAD engine`, giải nén vào `E:\LiveTranslate_build\p000\src\`; không dựng từ cây làm việc, nơi E-009c đang sửa `engine/`).
Tệp ngoài git chép thêm vào bản dựng: `engine\calibration\cal_vi.wav`, `cal_en.wav` (chép từ cây làm việc; chỉ đọc). `ui\dist\` chỉ chép vào `dist` ở một lần kiểm riêng (bước "ui_dist" dưới), không có trong lần dựng.
Máy: i5-12450HX (8 nhân vật lý, 12 luồng), 32 GB RAM, Windows 11 bản 26300, Python 3.11.9, **máy bận** (S-002 chạy cùng): mọi thời gian chỉ để tham khảo. Số đo toàn là tự chạy; chi tiết thô ở `p000_facts.json`.

## Kết luận một dòng

Engine dựng được bằng PyInstaller 6.22.3 onedir (159 MB, zip 57 MB, không PyTorch, một bản ONNX Runtime) và chạy đúng từ `dist\engine\` cho cả bước 2(a)-(g) ở lần dựng đầu, không vòng sửa nào; chỉ còn hai việc chưa kiểm được (Defender, máy khác).

## Bảng các bước

| Bước | Lệnh / việc | Kết quả | Vấn đề | Cách xử lý |
|---|---|---|---|---|
| Dựng | `python -m PyInstaller --noconfirm --onedir --name engine --paths src\engine --add-data configs;configs --add-data calibration;calibration` + 13 `--add-data workflows\<tên>\configs.toml;workflows\<tên>` + `src\engine\main.py` | Xong sau ~32 s, 1 cảnh báo: `Hidden import "tzdata" not found` | Không có thêm mô-đun nào thiếu thật. `warn-engine.txt` chỉ có mô-đun tùy chọn (trio, uvloop, itsdangerous, exceptiongroup, `_pytest`...) | Không cần sửa. Không phải đặt `--hidden-import` nào: `workflows.*` và `cross_cutting.*` được PyInstaller thấy qua import tĩnh |
| 2(a) | `engine.exe --mode cli` | mã thoát 2, `ERR_VALIDATION "missing subcommand"` | — | — |
| 2(b) | `import-pack` bốn gói (`vad-silero`, `asr-vi-zipformer`, `asr-en-parakeet`, `mt-envit5`) | cả bốn mã 0 (0,5-1,5 s mỗi gói) | — | — |
| 2(c) | `replay` vi→en, ba câu `test_wavs` ghép (như E-006) | mã 0, `source_ended`, `final_segment_count=3`, `translated_segment_count=3`, `chunks_dropped=0`, 14,7 s âm thanh xử lý trong 19,7 s (realtime_factor 1.0) | — | — |
| 2(d) | `replay` en→vi, Parakeet, `0.wav` | mã 0, 2 câu chốt, 2 bản dịch, `chunks_dropped=0` | — | — |
| 2(e) | `--mode web --no-browser`: đọc dòng `listening:`; `GET /`; `GET /settings` có/không token; Ctrl+Break | `listening:` sau 0,9 s; `GET /` không token 200 (trang chẩn đoán, 319 byte); `/settings` có token 200, không token 401; `CTRL_BREAK_EVENT` → thoát **0** sau 0,4 s | `GET /` có thêm `X-LT-Token` lại trả 404 (lần dựng chưa có `ui\dist`); chưa tìm nguyên nhân, không ảnh hưởng chức năng | Ghi lại cho P-001/E-010 xem; không sửa |
| 2(e) | Có trong `dist` | `pydantic_core` (`_pydantic_core.cp311-win_amd64.pyd`, 5,3 MB) là tệp ngoài; `fastapi`, `uvicorn`, `h11`, `wsproto`, `starlette`, `multipart`, `yaml` nằm trong kho mã nén của `engine.exe` (PYZ-00.toc có đủ, không có thư mục riêng) | — | — |
| 2(f) | WebSocket thật + `POST /machine/assess` | `WS /ws/subtitles` bắt tay 101; token sai → HTTP 403. Khung thật nhận ở mục `replay-web` dưới (23 khung). `GET /machine/hardware` 200 (đúng CPU, RAM, 2 thanh RAM, WebView2 156.0.4314.50, nguồn điện) → mọi API Windows chạy được trong bản dựng: `ctypes`, `winreg`, `powershell.exe` ngoài. `POST /machine/assess` `force_recalibration=true` 200 sau 36,5 s với hai đoạn mẫu đi kèm: `tier=minimum`, `asr_rtf=0,60`, `finalize_ms=1102`, `translate_ms=94` | Không API phần cứng nào hỏng. Mức `minimum` do máy bận, không có ý nghĩa | — |
| 2(f) | `GET /audio/devices` (kiểm PortAudio) | 200, liệt kê micro MME và WASAPI thật của máy | — | — |
| 2(f) | `replay-web` có "giao diện" giả (WebSocket + `POST /clock/probe` tự viết bằng socket) | probe 200, WS 101, **23 khung** (21 `subtitle`, 2 `notice`), `seq` liên tục, đóng **1001** khi tắt, mã thoát 0, `ended_reason=source_ended`, 3 câu/3 dịch, tệp sẵn sàng đã xóa, token không có trong stdout/stderr | — | — |
| 2(g) | `replay-web`, `ui_wait_ms=5000`, không giao diện | mã thoát **8**, đúng một dòng `ERR_NOT_READY`, tệp sẵn sàng không còn | — | — |
| 3 | Liệt kê `dist` | Không có `torch`, `faster_whisper`, `whisper`, `nvidia`, `cuda` (cả tệp lẫn PYZ). **Một** bản ONNX Runtime: `_internal\sherpa_onnx\lib\onnxruntime.dll` (17,8 MB). Không có `certifi`, không có `tzdata` | — | — |
| 4 | `pefile` quét 94 DLL/pyd | VC++ cần: `MSVCP140.dll`, `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll` — cả ba **nằm trong `dist`** (PyInstaller chép); `ucrtbase.dll` cũng có. Không có `concrt140`. Mọi phụ thuộc còn lại đều có trong `dist` hoặc là DLL hệ thống | — | — |
| 5 | Kích thước, khởi động | 134 tệp, 159,4 MB; zip (deflate mức 6) 57,1 MB; `import-pack` trung vị 0,31 s (5 lần: 0,30-0,35); chạy không lệnh con 0,26-0,28 s. Máy bận, chỉ tham khảo | — | — |
| 6 | Defender | **Chưa kiểm.** `MpCmdRun.exe -Scan -ScanType 3 -File ...` trả mã 2, `hr = 0x80004005`, log: `Product/Feature disabled`. Windows Defender đang tắt (AVG là phần mềm diệt virus chính, `AntivirusEnabled=False`). AVG: chạy `engine.exe` khoảng 25 lần, không có chặn nào xảy ra, nhưng chưa xem lịch sử AVG | — | P-001 cần quét lại trên máy bật Defender |
| 7 | Máy khác / Windows Sandbox | **Chưa kiểm** (chưa thử chép sang thư mục khác; dùng chung máy dựng) | — | — |

## Tùy chọn PyInstaller cuối cùng

```
python -m PyInstaller --noconfirm --onedir --name engine --paths src\engine ^
  --add-data "src\engine\configs;configs" ^
  --add-data "src\engine\calibration;calibration" ^
  --add-data "src\engine\workflows\<w>\configs.toml;workflows\<w>"   (lặp cho 13 workflow có configs.toml: assess_machine, capture_audio, export_diagnostics, inspect_audio_input, inspect_hardware, manage_glossary, manage_packs, manage_settings, prepare_runtime, publish_subtitles, recognize_speech, translate_live, translate_text)
  src\engine\main.py
```

Không dùng `--hidden-import`, `--collect-binaries`, `--collect-all`, UPX, `--onefile`. Hook có sẵn của PyInstaller (sherpa-onnx, ctranslate2, sounddevice, soxr, pydantic, numpy) đủ. Phiên bản: PyInstaller 6.22.3, pyinstaller-hooks-contrib 2026.9, pefile 2024.8.26 (cài thêm vào venv dựng; venv dựng gồm 35 gói, danh sách đầy đủ trong `p000_facts.json`).

## DLL native

| Thư viện | Tệp trong `dist\engine\_internal` | Cỡ |
|---|---|---|
| CTranslate2 | `ctranslate2\ctranslate2.dll`, `libiomp5md.dll` (OpenMP), `_ext.cp311-win_amd64.pyd` | 56,6 + 1,5 + 0,7 MB |
| sherpa-onnx + ONNX Runtime | `sherpa_onnx\lib\onnxruntime.dll`, `_sherpa_onnx.cp311-win_amd64.pyd` | 17,0 + 5,5 MB |
| NumPy | `numpy.libs\libopenblas64__...dll` | 36,4 MB |
| pydantic-core | `pydantic_core\_pydantic_core.cp311-win_amd64.pyd` | 5,3 MB |
| soxr | `soxr\soxr_ext.cp311-win_amd64.pyd` | 0,34 MB |
| sentencepiece | `sentencepiece\_sentencepiece.cp311-win_amd64.pyd` | 1,4 MB |
| PortAudio | `_sounddevice_data\portaudio-binaries\` | 7 tệp (xem dưới) |
| Python, OpenSSL, VC++ | `python311.dll` 5,5 MB, `libcrypto-3.dll`, `libssl-3.dll`, `MSVCP140`, `VCRUNTIME140(_1)`, `ucrtbase` | — |

Ba thư mục lớn nhất: `ctranslate2` 58,8 MB, `numpy.libs` 36,4 MB, `sherpa_onnx` 22,4 MB. Hook của `sounddevice` chép **cả bảy** tệp PortAudio (32-bit, 64-bit, ARM64, bản ASIO, và `libportaudio.dylib` của macOS), tổng 1,9 MB; chỉ `libportaudio64bit.dll` được dùng.

## Cách Main tìm đường dẫn khi chạy từ `dist\`

- `main.py` dùng `ENGINE_DIR = Path(__file__).resolve().parent`. Trong bản dựng PyInstaller 6 onedir, `__file__` của tập lệnh vào là `dist\engine\_internal\main.py`, nên **`ENGINE_DIR` = `dist\engine\_internal`** (không dùng `sys._MEIPASS` hay `sys.frozen`; hai giá trị này thực ra trùng thư mục nhau). Từ đó `ENGINE_DIR\configs\engine.toml` và `shared_values.toml` → `_internal\configs\` (phải có `--add-data`).
- Mỗi workflow đọc `Path(__file__).with_name("configs.toml")`: `__file__` của mô-đun trong PYZ cũng giả lập về `_internal\workflows\<tên>\adapters.py`, nên `configs.toml` phải có ở `_internal\workflows\<tên>\` (13 lệnh `--add-data`). Đã xác nhận đúng: chạy hết các workflow mà không lỗi.
- `calibration_clips_dir` = `ENGINE_DIR / paths["calibration_clips_dir"]` → `_internal\calibration\` (cỡ `cal_vi.wav` + `cal_en.wav` = 2,2 MB). Chạy `assess` thật đọc được ở đó.
- **`REPO_ROOT = ENGINE_DIR.parent` = `dist\engine\`**, và `ui_dist_dir = "ui/dist"` tính từ gốc đó → **`dist\engine\ui\dist\`**, cạnh `engine.exe` chứ không nằm trong `_internal`. Kiểm: chép `ui\dist` vào `dist\engine\ui\dist` thì `GET /` trả `index.html` (200, có `id="root"`); khi không có thì trả trang chẩn đoán cố định. Nghĩa là bộ cài phải đặt giao diện đã biên dịch ở `<thư mục cài>\ui\dist`, hoặc đổi `[web].ui_dist_dir`.
- Thư mục dữ liệu (`--data-root`): không phụ thuộc đường dẫn bản dựng.

## Việc cho P-001 (đề xuất)

1. Script dựng: `git archive` → venv sạch từ `requirements.txt` + PyInstaller (ghim 6.22.3) → lệnh ở trên sinh `--add-data` cho workflow bằng vòng lặp (không ghi tay 13 dòng). Cân nhắc `.spec` thay cho dòng lệnh.
2. Đặt `ui\dist` vào `dist\engine\ui\dist\` sau PyInstaller (bước chép trong script), hoặc để Orchestrator quyết đổi đường dẫn.
3. Loại bớt tệp PortAudio không dùng (`libportaudio.dylib`, 32-bit, ARM64, ASIO) bằng bước sau dựng hoặc `.spec` (chưa thử; chỉ xóa khi đã chạy `GET /audio/devices` lại).
4. Quét Defender (bật Defender trên máy thử) và thử trên máy sạch/Windows Sandbox, chạy lại 2(a)-(g) trên bản chép (bao gồm cài vào đường dẫn có dấu cách và ký tự không ASCII, vì Main dùng `Path`).
5. Ký số / chống cảnh báo SmartScreen (ngoài phạm vi spike).
6. Kiểm cửa sổ console: `engine.exe` là ứng dụng console, chế độ `desktop` (E-010) sẽ cần `--noconsole` hoặc exe thứ hai.
7. Đo lại thời gian khởi động và dung lượng khi máy yên.

## Đề xuất sửa mã engine (không sửa trong spike)

- `main.py`: nhận biết `sys.frozen` để định `REPO_ROOT`/đường dẫn giao diện tường minh thay vì dựa vào việc `__file__` của PyInstaller giả lập thư mục (hiện chạy đúng nhưng chỉ do hành vi của PyInstaller 6; đổi phiên bản lớn của PyInstaller có thể đổi). Cân nhắc thêm test đọc cấu hình dưới bản dựng.
- Quyết định nơi để `ui\dist` (xem trên) rồi ghi vào README_dev.
- `GET /` kèm token trả 404 khi chưa có `ui\dist`, còn không token trả 200 (trang chẩn đoán): cần xem có chủ ý không (chưa điều tra).
- `requirements.txt` có đủ gói nhưng venv sạch cũng kéo thêm `PyYAML 6.0.3` (do `ctranslate2`) mà không ghim: thêm vào nhóm kéo theo để lần dựng lặp lại được.
- Cảnh báo `Hidden import "tzdata" not found`: một gói (có thể `zoneinfo`) yêu cầu `tzdata`; trong bản dựng không có tzdata, cần biết có mã nào dùng múi giờ IANA không. Chưa tìm.

## Điều chưa kiểm

- Quét Defender (Defender đang tắt trên máy dựng) và lịch sử cảnh báo AVG.
- Chạy trên máy khác hoặc Windows Sandbox; chép `dist\engine` sang thư mục khác.
- Chạy `--mode web` kèm trình duyệt thật, cổng bận, `--mode desktop`.
- Thu âm từ micro thật (chỉ liệt kê thiết bị).
- Lần dựng chỉ làm **một** lần (không vòng lặp sửa); không kiểm tính lặp lại của sha256.
- Kết quả hiệu chuẩn (tier `minimum`) là của máy bận, không dùng làm số đo.
- Phiên E-009c: tôi không xác minh được dòng `CỔNG YÊN LẶNG: XONG`; không ảnh hưởng vì bản dựng lấy từ commit, không từ cây làm việc.
