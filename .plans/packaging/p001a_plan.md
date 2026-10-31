# Plan phiên P-001a — đóng gói (bản chạy thử `.exe`, chế độ web, không cài đặt)

Mã trong roadmap: P-001a · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:**
- Quyết định chủ dự án 31/10 (roadmap "Thay đổi 1.6"): máy thử là máy công ty, không cài được Python/thư viện, chỉ rảnh ngoài giờ hành chính; chủ dự án là admin, cấp quyền chạy `.exe` được.
- P-000 (`results/packaging/p000_report.md`, `p000_facts.json`; audit `audit_packaging_p000.md`: Đạt, P1-P5). Tài liệu 02 mục 4.12, 5.2; tài liệu 03 Bảng 8.1.
- `CLAUDE.md`: quy ước 6, 9, 13, 14, 16; điều cấm 2, 3, 6, 7, 9, 12. Hợp đồng **1.2.0, không đổi**.

## Bối cảnh và phạm vi

P-000 chứng minh engine dựng được bằng PyInstaller onedir và chạy đúng, nhưng là spike (không giữ mã). Phiên này biến nó thành **script dựng lặp lại được**, kèm bản chạy di động (zip giải nén là chạy, xóa thư mục là sạch máy) để chủ dự án mang sang máy công ty đo mức máy tối thiểu thật.

**Là bản chạy thử, không phải bản phát hành.** Không Inno Setup, không chế độ `desktop`, không ký số, không WebView2 độc lập: những thứ đó thuộc E-010, P-001, P-002. P-001 sau này thêm chế độ `desktop` lên trên script này.

Phiên **không đo thời gian** nên không cần máy yên. **Không chạy `POST /machine/assess`** trong kiểm khói (nặng, ~80 s; chủ dự án sẽ đo trên máy thử).

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave12.toml` (một làn). Một làn nên không có tệp dùng chung để chia.
- **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`); `packaging/**` (thư mục **mới**, ngoài ba layer; Orchestrator đã thêm vào bố cục `CLAUDE.md` mục 4); tệp **mới** `results/packaging/p001a_*`.
- **Chỉ đọc:** `ui/**` (agent chạy `npm run build` để lấy `ui/dist`, đầu ra bị `.gitignore`; **không sửa mã nguồn ui**), `bench/`, `scripts/`, `.contracts/`.
- **Ngoài kho:** mọi đầu ra dựng nằm ở `E:\LiveTranslate_build\p001a\` (venv dựng, thư mục tạm, `dist`, zip). Không ghi gì vào kho ngoài các đường dẫn trên.
- Mười luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng. Plan này **cho phép** `pip` vào venv dựng riêng (L3: làn là chủ `requirements`); không cài vào Python toàn cục, không vào `engine/.venv` (điều cấm 7).

## Ràng buộc

- Cấm: `--onefile`, UPX, PyTorch/CUDA/Whisper trong bản dựng (điều cấm 6, quy ước 9). Bản dựng **không** chứa gói mô hình, âm thanh dữ liệu thử, phiếu đồng ý, nhật ký (điều cấm 4, quy ước 6).
- Không đổi hợp đồng, ngưỡng, hành vi nghiệp vụ. Không thêm thư viện chạy ngoài việc ghim `PyYAML` (Việc 2). Công cụ dựng (PyInstaller...) chỉ ở `packaging/requirements-build.txt`, không vào `engine/requirements.txt`.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.
- Mọi lệnh Windows ghi sẵn thành script trong `packaging/`; báo cáo dán đầu ra thật.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này. 2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2k.
3. `results/packaging/p000_report.md` (toàn bộ, nhất là "Tùy chọn PyInstaller cuối cùng", "Cách Main tìm đường dẫn", "Việc cho P-001") và `p000_facts.json`.
4. Skill WCA `SKILL.md`, `04`, `06`, `07`. 5. `engine/main.py` (khối checkpoint, `ENGINE_DIR`, `REPO_ROOT`), `engine/configs/engine.toml`, `engine/README_dev.md` mục "Cho P-001 / E-010".
6. Tài liệu 02 mục 4.12 và 5.2; tài liệu 03 Bảng 8.1.

## Việc 1 — Engine nhận biết bản đóng băng (P1, P2)

`engine/main.py`: nếu `getattr(sys, "frozen", False)` thì `ENGINE_DIR = Path(sys._MEIPASS)` (thư mục `_internal`) và `REPO_ROOT = Path(sys.executable).resolve().parent` (cạnh `engine.exe`), **không** dựa vào `__file__` giả lập của PyInstaller. Ngược lại giữ nguyên như hiện tại. Giao diện ở `<thư mục chứa engine.exe>\ui\dist` (đúng `ui_dist_dir = "ui/dist"` từ `REPO_ROOT`; không đổi cấu hình).

Test (mỗi test khóa một ý): (1) frozen: hai đường dẫn đúng như trên với `sys.frozen`/`sys._MEIPASS`/`sys.executable` giả; (2) không frozen: như cũ; (3) frozen mà thiếu `_MEIPASS`: lỗi rõ ràng, không đoán. Phép cắn (mỗi phép một test đỏ): bỏ nhánh frozen; hoán `ENGINE_DIR`/`REPO_ROOT`; dùng `__file__` trong nhánh frozen.

## Việc 2 — Ghim `PyYAML` (P3)

`engine/requirements.txt`: thêm `PyYAML==6.0.3` vào nhóm thư viện kéo theo (giá trị từ `p000_facts.json`; đối chiếu bằng `pip freeze` của venv dựng, nếu khác thì dùng số thật và ghi). Chạy lại bộ test engine để chắc không đổi hành vi.

## Việc 3 — Script dựng `packaging/build_portable.py`

Chạy bằng Python hệ thống 3.11 (`py -3.11 packaging\build_portable.py [--out DIR]`), chỉ thư viện chuẩn. Các bước, mỗi bước in một dòng rõ ràng và dừng ngay khi lỗi:

1. **Nguồn:** sao chép các tệp mã nguồn của `engine/` bằng `git ls-files` (bỏ `tests/`, `.venv/`, `__pycache__`, `engine.py`, `engine.pyproj`). Ghi `git rev-parse HEAD` và cờ "cây bẩn" (có thay đổi chưa commit) vào `BUILD_INFO.json`.
2. **Venv dựng sạch** tại `<out>\venv` (tạo mới nếu không có): `py -3.11 -m pip --python <venv>\Scripts\python.exe install -r engine\requirements.txt -r packaging\requirements-build.txt` (quy ước 16; không `--trusted-host`).
3. **Giao diện:** chạy `npm run build` trong `ui/` (hoặc dùng `ui/dist` sẵn nếu mới hơn mã nguồn; ghi cách đã làm). Lỗi hoặc `ui/dist/index.html` không có → dừng.
4. **PyInstaller 6.22.3** onedir từ tệp `packaging/engine.spec` (viết thay cho dòng lệnh dài của P-000). Spec tự liệt kê `--add-data`: `configs/`, `calibration/` và `configs.toml` của **mọi** workflow có tệp đó (quét thư mục, không ghi tay 13 dòng). Không `--hidden-import`, `--collect-all`, UPX, `--onefile`. Ghim PyInstaller 6.22.3, hooks-contrib 2026.9, pefile 2024.8.26 trong `packaging/requirements-build.txt`.
5. **Sau dựng:** chép `ui/dist` → `dist\engine\ui\dist`; tạo `dist\engine\data\` rỗng; ghi `BUILD_INFO.json` (git, cờ bẩn, phiên bản PyInstaller/Python/thư viện chạy, SHA-256 của `engine.exe`, kích thước, ngày). Xóa 6 tệp PortAudio không dùng (P5) **chỉ khi** kiểm khói `GET /audio/devices` vẫn 200 sau xóa; không thì giữ và ghi.
6. **Kiểm sạch (quy ước 9):** quét tên tệp trong `dist` và trong PYZ: không `torch`, `faster_whisper`, `whisper`, `nvidia`, `cuda`, `onnxruntime-gpu`; đúng **một** `onnxruntime.dll`; có 3 DLL VC++ (`MSVCP140`, `VCRUNTIME140`, `VCRUNTIME140_1`). Vi phạm → dừng, không tạo zip.
7. **Zip:** `<out>\LiveTranslate-portable-<7 ký tự git>-<ngày>.zip` (deflate); ghi SHA-256 của zip vào `BUILD_INFO.json` ngoài zip và vào báo cáo.

## Việc 4 — Kiểm khói `packaging/smoke_portable.py`

Chạy trên thư mục `dist\engine` đã giải nén **ở hai nơi**: (a) `<out>\run\plain`; (b) `<out>\run\Thư mục thử nghiệm có dấu` (dấu cách, tiếng Việt có dấu; P4). Mỗi nơi, theo thứ tự (chép từ P-000 bước 2, bỏ phép đo máy):

1. `engine.exe --mode cli` không lệnh con → mã thoát 2, một dòng `ERR_VALIDATION`.
2. `import-pack` bốn gói (`LT_PACKS_DIR`/`LT_MODELS_DIR` như e2e) vào `--data-root` tạm; `replay` vi→en và en→vi trên đoạn thử cũ của P-000; mã 0, `final_segment_count`, `translated_segment_count` khớp, `chunks_dropped=0`.
3. `--mode web --no-browser`: đọc `listening:`; `GET /` không token → 200 và là **`index.html` của giao diện** (có `id="root"`), không phải trang chẩn đoán; `GET /settings` có/không token → 200/401; `GET /machine/hardware` → 200; `GET /audio/devices` → 200; WebSocket sai token → 403; thoát êm bằng `CTRL_BREAK_EVENT`, mã 0.
4. **stderr của engine không có dòng nào bắt đầu bằng `process_qos:`** (quy ước E-009e: biện pháp áp được từ `engine.exe`); nếu có, chép nguyên dòng vào báo cáo (đó là mã lỗi Win32 cần biết).
5. `dist\engine\_internal\calibration\cal_vi.wav` và `cal_en.wav` có mặt (phép đo máy cần).
6. Không có tệp nào trong `dist` chứa dữ liệu người dùng; thư mục `data` ban đầu rỗng.

Lặp dựng hai lần liền, so danh sách tệp và kích thước (không so SHA-256 tệp `.pyc`/`.pyz`); ghi khác biệt. Không chạy `POST /machine/assess`.

## Việc 5 — Bộ chạy thử cho máy công ty (trong zip)

Tệp đặt ở `packaging/portable_kit/`, script dựng chép vào gốc `dist\engine\`:

- `run_web.cmd`: `engine.exe --mode web --data-root "%~dp0data"` (cửa sổ cmd mở, đóng cmd là tắt engine; trình duyệt tự mở). Không ghi gì ngoài thư mục `data` cạnh `.exe`.
- `import_packs.cmd <thư_mục_chứa_zip_gói>`: nhập từng gói bằng `engine.exe import-pack` vào `data`; in kết quả từng gói.
- `README_TESTMACHINE.md` (tiếng Việt): giải nén vào thư mục bất kỳ; nhập gói (hoặc qua giao diện); chạy `run_web.cmd`; nơi nhật ký nằm (`data\logs`) và cách xuất chẩn đoán; cách xóa sạch (xóa thư mục); khi Defender/SmartScreen cảnh báo thì xử lý thế nào (thêm loại trừ, "Run anyway"). Không hứa điều không kiểm được.

## Việc 6 — Chạy thật và báo cáo

Dựng thật bằng script (hai lần), chạy kiểm khói, dán đầu ra. Viết `results/packaging/p001a_report.md` và `p001a_facts.json` (tệp mới): lệnh, phiên bản, kích thước zip/`dist`, SHA-256, bảng kiểm khói hai nơi, khác biệt giữa hai lần dựng, phần chưa kiểm.

## Điểm dễ sai

1. `ENGINE_DIR` hiện đúng chỉ vì PyInstaller 6 giả lập `__file__` (P1); nhánh frozen phải dùng `sys._MEIPASS`/`sys.executable`. Mỗi workflow vẫn đọc `Path(__file__).with_name("configs.toml")`: kiểm khói phải chứng minh chạy hết workflow (P-000 đã đúng); nếu đổi PyInstaller là phải chạy lại.
2. `ui/dist` đặt **cạnh** `engine.exe`, không trong `_internal` (P2). `GET /` kèm token trả 404 là **đúng thiết kế** (audit P-000 mục 2); kiểm bằng `GET /` **không** token.
3. `engine.exe` là ứng dụng console: đóng cửa sổ cmd là tắt engine. Với bản chạy thử đó là chủ ý; chế độ `desktop` (E-010) giải quyết sau.
4. Dựng từ `git ls-files` thì tệp mới chưa `git add` bị bỏ sót: script phải **cảnh báo** khi có tệp chưa theo dõi trong `engine/` (không tự `git add`).
5. Đường dẫn có dấu cách và không ASCII (hai nơi chạy ở Việc 4). `calibration` phải nằm trong bản dựng (đọc lúc đo máy).
6. Không dùng `taskkill`/giết theo tên `engine.exe` (có thể đang có engine của chủ dự án chạy); chỉ kết thúc tiến trình do chính script đã mở (giữ PID).

## Dừng và báo khi

- Cần đổi hợp đồng, ngưỡng, mã nguồn `ui/`, hoặc ghi ngoài vùng cho phép.
- `npm run build` sửa tệp được theo dõi bởi git.
- PyInstaller kéo PyTorch/CUDA vào bản dựng mà không gỡ được bằng cấu hình sạch.
- Engine từ `.exe` chạy sai ở đường dẫn không ASCII và nguyên nhân nằm trong thư viện bên thứ ba (báo, không vá vòng).
- Test cũ đỏ vì thay đổi này (không sửa test cho qua).

## Tiêu chí hoàn tất

1. Việc 1-2: bộ test engine xanh 3 lần liên tiếp trên Windows, dán số; phép cắn Việc 1 đều làm test đỏ.
2. `py -3.11 packaging\build_portable.py` dựng xong từ trạng thái sạch (hai lần), zip có `BUILD_INFO.json`; kiểm sạch (bước 6) qua.
3. Kiểm khói qua cả hai nơi; không dòng `process_qos:` trên stderr (hoặc dòng đó được chép nguyên vào báo cáo).
4. `check_scope ... wave12.toml check`: ghi chỉ trong `engine/**`, `packaging/**`, `results/packaging/p001a_*`.
5. Báo cáo và facts; mục "chưa kiểm" ghi thẳng: Defender thật, SmartScreen, máy sạch, Windows 10, `POST /machine/assess` từ `.exe`, micro thật.

## Ghi chú bàn giao

Khối checkpoint ở đầu `main.py`, `build_portable.py`, `smoke_portable.py` (tệp mới cũng có khối checkpoint theo skill `07`); `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#P001a`. README `engine/README_dev.md` mục "Cho P-001 / E-010": cập nhật điều đã làm, còn lại gì cho E-010 (`desktop`, `--noconsole`).

## Báo cáo

Kết luận một dòng; danh sách tệp tạo/sửa/xóa; lệnh và đầu ra thật; kích thước và SHA-256 zip; bảng kiểm khói; "Cần Orchestrator biết" (kể cả ngạc nhiên về PyInstaller, Defender/AVG, đường dẫn); điều chưa kiểm.
