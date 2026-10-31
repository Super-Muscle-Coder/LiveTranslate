# Báo cáo P-001a — bản chạy thử `.exe` (chế độ web)

Ngày chạy: 31/10/2026 · Máy dev (i5-12450HX, 32 GB, Windows 11 build 26300, Python 3.11.9). Phiên **không đo thời gian**. Số liệu thô: `p001a_facts.json`. Đầu ra dựng ở `E:\LiveTranslate_build\p001a\` (ngoài kho). Mã dựng từ `git ls-files` của HEAD `4952981` **cộng thay đổi chưa commit của chính phiên này** (`dirty_tree = true`: `engine/main.py`, `requirements.txt`).

## Kết luận một dòng

Dựng lặp lại được bằng `packaging\build_portable.py` (hai lần từ venv sạch, chỉ khác README), zip 59,1 MB qua kiểm sạch, kiểm khói qua ở cả hai nơi; **một phát hiện cần Orchestrator quyết**: gói dịch không nạp được khi `--data-root` nằm dưới đường dẫn có dấu tiếng Việt (sentencepiece, tái hiện cả khi chạy từ mã nguồn).

## Tệp tạo/sửa

- Sửa: `engine/main.py` (hàm `resolve_base_dirs`, nhánh frozen; checkpoint), `engine/requirements.txt` (`PyYAML==6.0.3`), `engine/README_dev.md` (mục "Bản chạy thử `.exe` (P-001a)").
- Tạo: `engine/tests/main/test_main_frozen.py` (7 test); `packaging/build_portable.py`, `packaging/smoke_portable.py`, `packaging/engine.spec`, `packaging/requirements-build.txt`, `packaging/portable_kit/{run_web.cmd, import_packs.cmd, README_TESTMACHINE.md}`; `results/packaging/p001a_report.md`, `p001a_facts.json`.
- Không xóa tệp nào. `npm run build` không chạy (dùng `ui/dist` có sẵn, mới hơn mã nguồn); không tệp git nào của `ui/` đổi.

## Việc 1-2 — test và phép cắn

Bộ test engine (`engine\.venv\Scripts\python -m pytest engine\tests -q`), 3 lần liên tiếp: **2063 passed, 32 skipped** mỗi lần (111-113 s). Cơ sở 2056 + 7 test mới.

Phép cắn nhánh frozen (mỗi phép làm test đỏ): bỏ nhánh frozen → 3 failed; hoán `ENGINE_DIR`/`REPO_ROOT` → 2 failed; dùng `__file__` trong nhánh frozen → 1 failed. Đã khôi phục `main.py` sau mỗi phép.

## Dựng (hai lần, `--clean`, venv dựng mới mỗi lần)

```
py -3.11 packaging\build_portable.py --clean
[1/7] source: 93 files (+2 calibration wavs từ cây làm việc); dirty_tree=True
[2/7] venv + pip install (pip hệ thống -> venv)
[3/7] ui: dùng ui/dist có sẵn
[4/7] PyInstaller 6.22.3 onedir, packaging/engine.spec
[5/7] sau dựng: ui\dist cạnh engine.exe, data rỗng, bộ chạy thử; xóa 6 tệp PortAudio (GET /audio/devices vẫn 200)
[6/7] kiểm sạch: 0 tên cấm, onnxruntime.dll x1, 3 DLL VC++, quét PYZ-00.toc
[7/7] zip
DONE: ...\LiveTranslate-portable-4952981-20261031.zip  59.1 MB  sha256=a048d0a3b02af87cbee6abbd94f4bf1024a6bd04616a27899d3a243ff426e14a
```

| Mục | Giá trị |
|---|---|
| Zip (lần 2, bản cuối) | `LiveTranslate-portable-4952981-20261031.zip`, 59 146 269 byte, SHA-256 `a048d0a3b02af87cbee6abbd94f4bf1024a6bd04616a27899d3a243ff426e14a` |
| `dist\engine` | 134 tệp, 165 761 428 byte (≈ 158 MiB) |
| `engine.exe` | 7 403 367 byte, SHA-256 `0850197f82c54ad55bbd32dbf9fb4f8bf244c4142eefeeca6f7467c874a51e31` |
| Phiên bản | PyInstaller 6.22.3, hooks-contrib 2026.9, pefile 2024.8.26, PyYAML 6.0.3 (khớp `pip freeze` của venv dựng) |
| Lần 1 | zip 08580e34…c4c22 (trước khi thêm cảnh báo đường dẫn vào README) |
| Khác biệt lần 1 ↔ lần 2 | 0 tệp thêm, 0 tệp mất, 1 tệp đổi cỡ: `README_TESTMACHINE.md` (3604 → 4025 byte, do tôi sửa README giữa hai lần). Cỡ `engine.exe` giống nhau; SHA-256 `engine.exe` lần 1 **mất** vì `--clean` của lần 2 xóa `BUILD_INFO.json` cũ, nên chưa so được SHA tệp (zip khác vì README và dấu thời gian) |
| Cảnh báo | Không có cảnh báo tệp chưa theo dõi trong `engine/` |

Ghi chú: `BUILD_INFO.json` có trong zip (không kèm SHA-256 zip) và ngoài zip tại `E:\LiveTranslate_build\p001a\BUILD_INFO.json` (có SHA-256 zip).

## Kiểm khói (`py -3.11 packaging\smoke_portable.py`)

Chạy trên bản chép của `dist\engine` ở `...\run\plain\engine` và `...\run\Thư mục thử nghiệm có dấu\engine`. Mỗi nơi 18 phép kiểm, **18/18 đạt** ở cả hai nơi (lần chạy trên lần dựng 2; lần dựng 1 cũng qua):

| Phép kiểm | plain | có dấu |
|---|---|---|
| `data\` ban đầu rỗng; `calibration\cal_vi.wav`, `cal_en.wav` có; `ui\dist\index.html` cạnh `engine.exe` | đạt | đạt |
| `--mode cli` không lệnh con: thoát 2, một dòng `ERR_VALIDATION` | đạt | đạt |
| `import-pack` bốn gói: mã 0 | đạt | đạt |
| `replay` vi→en: mã 0, `source_ended`, 3 chốt, 3 dịch, `chunks_dropped=0` | đạt | đạt |
| `replay` en→vi: 2 chốt, 2 dịch, `chunks_dropped=0` | đạt | đạt |
| `GET /` không token: 200 và là `index.html` giao diện (`id="root"`) | đạt | đạt |
| `GET /settings` có token 200 / không token 401; `GET /machine/hardware` 200; `GET /audio/devices` 200 | đạt | đạt |
| WebSocket sai token: 403 | đạt | đạt |
| Thoát bằng `CTRL_BREAK_EVENT`: êm, mã 0 | đạt | đạt |
| stderr không có dòng `process_qos:` | đạt | đạt |
| `dist` không chứa dữ liệu người dùng (`.log/.jsonl/.wav` ngoài hai wav hiệu chuẩn, `settings.json`...) | đạt (kiểm chung) | |

Không chạy `POST /machine/assess`. Không có dòng `process_qos:` nào trên stderr (biện pháp áp lên chính tiến trình từ `.exe` không báo lỗi Win32).

**Ghi chú về "hai nơi":** ở nơi có dấu, `engine.exe` chạy từ đường dẫn có dấu cách + tiếng Việt, nhưng dữ liệu (gói, mô hình) đặt ở đường dẫn ASCII (`run\work\ascii_data_1`), vì phát hiện dưới đây.

## Phát hiện: `--data-root` có ký tự không ASCII làm gói dịch hỏng

- **Triệu chứng:** `engine replay` (mọi hướng dịch) với `--data-root` dưới `...\Thư mục thử nghiệm có dấu\smoke_data` → mã thoát 5, `{"code":"ERR_PACK_INVALID","message":"pack cannot be used for translation","details":"cannot load model: RuntimeError"}`. `import-pack` vẫn thành công (nên gói không bị báo hỏng lúc nhập).
- **Bốn tổ hợp:** `.exe` ASCII + dữ liệu ASCII: đạt; `.exe` có dấu + dữ liệu ASCII: **đạt**; `.exe` ASCII + dữ liệu có dấu: lỗi; `.exe` có dấu + dữ liệu có dấu: lỗi. **Chạy từ mã nguồn (`engine\.venv`) với dữ liệu có dấu cũng lỗi** → không do bản đóng gói.
- **Nguyên nhân:** `sentencepiece 0.2.2` `SentencePieceProcessor(model_file=<đường dẫn không ASCII>)` báo `NOT_FOUND ... No such file` trên Windows; `ctranslate2.Translator` nạp cùng thư mục có dấu bình thường. Là lỗi thư viện bên thứ ba; theo plan **không vá vòng**.
- **Tác động thật:** `data_root` mặc định là `%LOCALAPPDATA%\LiveTranslate`, nên người dùng có tên tài khoản Windows có dấu (ví dụ "Nguyễn") sẽ không dịch được. Bản chạy thử: nếu giải nén vào đường dẫn có dấu thì `data\` dưới đó cũng có dấu. `README_TESTMACHINE.md` đã dặn giải nén vào đường dẫn ASCII.
- **Gợi ý cho Orchestrator (không làm):** adapter dịch nạp `model_proto=<bytes đọc bằng Python>` thay cho đường dẫn; hoặc ghi nhận là yêu cầu cho E-010/P-001. Đây là thay đổi hành vi engine nên chưa làm.

## Cần Orchestrator biết

1. Phát hiện trên (đường dẫn ASCII là điều kiện thực tế cho tới khi sửa adapter dịch).
2. `check_scope.py` báo `outside_lanes: []`, `forbidden: []`; vùng Orchestrator có đổi 4 tệp (`.plans/contract_1_2_backlog.md`, `.plans/o3/decision.md`, `.plans/owner/gate2_checklist.md`, `.plans/roadmap.md`) — **không phải tôi sửa** (có thể do Orchestrator ghi song song).
3. PyInstaller 6.22.3 vẫn không cần `--hidden-import`; không ngạc nhiên nào so với P-000. Không thấy chặn nào khi chạy `engine.exe` nhiều chục lần (chưa xem lịch sử AVG; Defender tắt trên máy này).
4. `dist` nặng 165,8 MB (P-000: 159,4 MB): chênh do `ui\dist` + bộ chạy thử, trừ 6 tệp PortAudio.
5. `dirty_tree = true` trong `BUILD_INFO.json`: bản dựng gồm `engine/main.py` và `requirements.txt` chưa commit. Dựng lại sau khi chủ dự án commit `CAC:` nếu muốn bản gắn đúng mã.

## Chưa kiểm

Defender quét thật (Defender tắt trên máy dev, AVG chính); SmartScreen; máy sạch / Windows Sandbox / Windows 10; `POST /machine/assess` từ `.exe`; micro thật; mở trình duyệt tự động (đã dùng `--no-browser`); cổng bận; giao diện trong trình duyệt thật từ `.exe` (chỉ kiểm `GET /` trả `index.html`); SHA-256 `engine.exe` của lần dựng 1 (mất do `--clean`); tính lặp lại SHA của tệp `.pyz` (không so, theo plan).
