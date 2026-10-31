# Audit P-001a — bản chạy thử `.exe` (chế độ web)

Orchestrator · 31/10/2026 · Plan: `.plans/packaging/p001a_plan.md` · Đợt 12 (một làn)

**Kết luận: Đạt.** Mọi tiêu chí hoàn tất của plan đều đạt. Phát hiện F1 là lỗi sản phẩm có từ trước (không do phiên này gây ra), đã được tìm ra nhờ phiên này; cần một phiên engine riêng trước Cổng chặng 4. **Điều kiện trước khi mang zip sang máy công ty:** commit, rồi dựng lại từ cây sạch (F2) trong shell có `PATH` tối giản (F5), và Orchestrator xác nhận nguồn DLL.

## 1. Cách audit

- **Phạm vi ghi:** phiên mở mà **không chụp snapshot** (chủ dự án quên). Kiểm bằng tay `git status --short --untracked-files=all`, đối chiếu từng đường dẫn với `wave12.toml`. Kết quả: mọi tệp đổi hoặc mới đều thuộc `engine/**`, `packaging/**`, `results/packaging/p001a_*`, hoặc là tệp Orchestrator soạn trong phiên này (`.plans/*`, `.reviews/prompts/packaging/*`, `CLAUDE.md`). Không có tệp bị cấm, không có tệp ngoài làn. Agent tự báo `check_scope ok: true` (lời khai; không có snapshot nên không có giá trị độc lập).
- **Mã:** đọc diff `engine/main.py`, `requirements.txt`, `test_main_frozen.py`, `build_portable.py` (phần `main`, `--clean`, nguồn, kiểm sạch), `engine.spec`, `portable_kit/*.cmd`.
- **Tự chạy:** `tests/main/test_main_frozen.py` trên Linux (cây audit + `main.py` mới): **7 passed**. Sáu phép cắn của tôi (mục 3).
- **Zip, kiểm độc lập** (đọc trực tiếp `E:\LiveTranslate_build\p001a\`): xem mục 2.
- **Lời khai, không tự chạy lại được** (không có Windows): bộ test engine 2063 passed ×3, hai lần dựng, 18/18 kiểm khói ở hai nơi, nguyên nhân `sentencepiece`.

## 2. Zip — tôi tự kiểm

| Điểm | Kết quả |
|---|---|
| SHA-256 | `a048d0a3…6e14a`, 59 146 269 byte: **khớp** lời khai |
| Tên cấm (`torch`, `whisper`, `nvidia`, `cuda`, `onnxruntime-gpu`) | 0 |
| `onnxruntime.dll` | đúng 1 (`_internal/sherpa_onnx/lib/`) |
| DLL VC++ | `MSVCP140`, `VCRUNTIME140`, `VCRUNTIME140_1`: đủ |
| Tệp dữ liệu/mô hình | chỉ `cal_vi.wav`, `cal_en.wav` (hiệu chuẩn, theo thiết kế); không `.onnx`, `.bin`, `.jsonl`, `.log`, `settings.json`; `data/` rỗng |
| Bố cục | `engine.exe`, `run_web.cmd`, `import_packs.cmd`, `README_TESTMACHINE.md`, `BUILD_INFO.json` ở gốc; `ui/dist/index.html` cạnh `engine.exe` (P2) |
| PortAudio | chỉ `libportaudio64bit.dll` (+ README): đã loại 6 tệp thừa (P5) |
| `BUILD_INFO.json` | `git_head 4952981`, **`dirty_tree: true`**, PyInstaller 6.22.3, Python 3.11.9 |

## 3. Phép cắn (của tôi, trên `resolve_base_dirs`)

| # | Đột biến | Kết quả |
|---|---|---|
| M1 | nhánh frozen dùng `__file__` | bắt (1 đỏ) |
| M2 | hoán `ENGINE_DIR`/`REPO_ROOT` | bắt (2 đỏ) |
| M3 | thiếu `_MEIPASS` thì đoán thay vì báo lỗi | bắt (2 đỏ) |
| M4 | bỏ nhánh frozen | bắt (3 đỏ) |
| M5 | `REPO_ROOT` = cha của `_internal` | **sống**: tương đương trong bố cục onedir (cha của `_internal` là thư mục của `engine.exe`). Không phải lỗi; ghi N1 |
| M6 | cấp module luôn coi là frozen | bắt (7 đỏ) |

## 4. Phát hiện

- **F1 (cao, lỗi sản phẩm có từ trước) — dịch hỏng khi thư mục dữ liệu có ký tự không ASCII.** `translate_text/adapters.py` dòng 93-94 gọi `SentencePieceProcessor(model_file=<đường dẫn>)`; trên Windows `sentencepiece 0.2.2` không mở được đường dẫn không ASCII (agent tái hiện cả từ mã nguồn; 4 tổ hợp `.exe`/dữ liệu). `data_root` mặc định là `%LOCALAPPDATA%\LiveTranslate` nên **người dùng có tên tài khoản có dấu không dịch được**: hỏng phép kiểm Bảng 6.1 số 2. Hướng sửa (của engine, không đổi hợp đồng): đọc tệp bằng Python rồi `SentencePieceProcessor(model_proto=<bytes>)`; test chạy cả chuỗi (VAD, nhận dạng, dịch) với `data_root` có dấu trên Windows. Agent đúng khi không vá trong phiên (ngoài phạm vi plan). Cần một phiên engine nhỏ **trước Cổng chặng 4**; không chặn máy công ty nếu giải nén vào đường dẫn ASCII (`run_web.cmd` dùng `data` cạnh `.exe`, không dùng `%LOCALAPPDATA%`).
- **F2 (vừa, quy trình) — bản dựng từ cây bẩn.** `dirty_tree: true` (gồm `main.py`, `requirements.txt` chưa commit). Zip hiện tại không truy vết được về một commit. **Trước khi mang đi:** commit `CAC:`/`OAC:`, rồi `py -3.11 packaging\build_portable.py` lại, xác nhận `dirty_tree: false`.
- **F3 (vừa) — `--clean` xóa mọi thứ trong `--out`.** Chỉ chặn `--out` nằm trong kho; nếu gõ nhầm `--out E:\` hay thư mục người dùng thì xóa sạch. Sửa ở phiên đóng gói sau: chỉ xóa khi `--out` rỗng hoặc có tệp đánh dấu do chính script tạo.
- **F4 (thấp) — mất lịch sử bản dựng.** `--clean` xóa `BUILD_INFO.json` của lần trước nên không so được SHA-256 `engine.exe` giữa hai lần. Sửa: giữ `BUILD_INFO` theo tên zip.
- **F5 (cao, phát hiện sau audit, 31/10 10:00) — DLL lấy theo `PATH` của shell dựng.** Chủ dự án dựng lại từ cây sạch (`261bb26`, `dirty_tree=False`) trong cmd của mình: bản dựng thêm `_internal/dbghelp.dll` và 19 DLL UCRT (`ucrtbase.dll`, `api-ms-win-*`) đổi cỡ. `work/engine/*.toc` cho thấy nguồn là `...\Microsoft Visual Studio\18\Insiders\Common7\IDE\` (thư mục IDE có trong `PATH`). Hệ quả: bản dựng phụ thuộc shell, gói DLL riêng của một bản Visual Studio xem trước (phiên bản lạ, giấy phép phân phối lại không rõ). Kiểm sạch (bước 6) không bắt vì chỉ dò tên. Tạm thời: dựng trong cmd có `PATH` tối giản (`System32`, `Windows`, Git). Sửa ở phiên đóng gói sau: script tự đặt `PATH` tối giản cho PyInstaller; kiểm sạch đọc nguồn DLL từ `COLLECT-00.toc` và **từ chối** nguồn ngoài venv dựng, thư mục Python, `C:\Windows\System32`.
- **N1** — M5 sống vì tương đương; chấp nhận.
- **N2 (cần chủ dự án lưu ý trước phát hành)** — `cal_vi.wav`, `cal_en.wav` là giọng chủ dự án và **sẽ nằm trong bộ cài phát hành**. Phiếu đồng ý D-1a cần có dòng cho phép phân phối hai đoạn này; nếu không, thu đoạn hiệu chuẩn riêng có đồng ý phân phối. Không chặn bản chạy thử.
- **N3** — `npm run build` không chạy (dùng `ui/dist` có sẵn, mới hơn mã nguồn theo thời gian sửa). Đúng plan; bản phát hành (P-001) phải dựng ui trong script.

## 5. Chưa kiểm

Defender thật (tắt trên máy dựng; AVG không chặn), SmartScreen, máy sạch, Windows 10, `POST /machine/assess` từ `.exe`, micro thật, mở trình duyệt tự động. Tất cả nằm trong phiếu `.plans/owner/gate2_checklist.md` hoặc P-001.

## 6. Việc kế tiếp

1. Chủ dự án commit, dựng lại từ cây sạch (F2), mang zip sang máy công ty theo `gate2_checklist.md`.
2. Phiên engine nhỏ sửa F1 (kèm test đường dẫn có dấu trên Windows).
3. F3, F4 vào plan P-001.

## 7. Cập nhật 31/10 10:05 — bản dựng cuối từ cây sạch

Sau commit `261bb26`, chủ dự án dựng lại hai lần. Lần 1 (cmd thường): lòi F5. Lần 2 (cmd có `PATH` = `System32;Windows;Git\cmd`): sạch. Tôi tự kiểm:

| Điểm | Kết quả |
|---|---|
| Zip | `LiveTranslate-portable-261bb26-20261031.zip`, 58,2 MB, SHA-256 `7b908a70…a5e7` (tôi tự tính: khớp với số script in) |
| `BUILD_INFO.json` trong zip | `git_head 261bb26…`, **`dirty_tree: false`**, không tệp chưa theo dõi (F2 đóng) |
| Nguồn DLL (`COLLECT-00.toc`) | chỉ từ Python 3.11 và venv dựng; không còn thư mục Visual Studio. Trong zip không có `dbghelp.dll`, `ucrtbase.dll`, `api-ms-win-*` (Windows 10/11 có sẵn UCRT); chênh với lần 1: 42 tệp bỏ, 1 tệp đổi (`BUILD_INFO`) |
| Tên cấm / `onnxruntime.dll` / VC++ / tệp dữ liệu | 0 / 1 / đủ 3 / 0 |
| Kiểm khói (chủ dự án chạy) | `smoke PASSED`, đủ phép kiểm ở cả hai nơi (đường dẫn thường và có dấu); stderr không có dòng `process_qos:`. Dòng `FINDING` ở nơi có dấu là F1 đã biết |

Lưu ý: kiểm khói chạy trên bản `dist` đã chép, không phải trên zip giải nén; hai bản cùng nguồn (zip tạo từ `dist` ngay sau kiểm sạch). Máy công ty là phép kiểm đầu tiên trên bản giải nén từ zip.

**Kết luận sau cập nhật: Đạt.** Zip trên là bản mang sang máy công ty. F5 vẫn mở cho P-001 (script tự đặt `PATH` tối giản, kiểm sạch đọc nguồn DLL).
