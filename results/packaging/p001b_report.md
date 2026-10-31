# P-001b — báo cáo (coding-agent, 31/10/2026)

**Kết luận:** F3, F4, F5, N3 đã làm chắc trong script dựng; `unittest` 55 test xanh ×3, 27/27 phép cắn bị bắt, hai lần dựng thật từ `--clean` qua, kiểm khói qua. Zip của phiên này `dirty_tree: true`, không phải bản giao.

## Tệp
Tạo: `packaging/build_guard.py`, `packaging/tests/test_build_guard.py`, `packaging/tests/test_build_portable.py`, `packaging/tests/fixtures/collect_sample.toc`, `results/packaging/p001b_report.md`, `results/packaging/p001b_mutations.json`.
Sửa: `packaging/build_portable.py`, `packaging/smoke_portable.py` (mọi xóa đi qua `safe_remove`; mặc định `--out` = `p001b`). Không xóa tệp nào. `engine.spec` không đổi.

## Đã làm (đối chiếu plan)
- **Việc 1 (F3):** `check_out_dir` từ chối gốc ổ đĩa, thư mục người dùng và cha của nó, kho, cha/bên trong kho, thư mục chứa `.git`, thư mục không rỗng thiếu `.lt_build_root` hợp lệ, tệp. `safe_remove` là hàm xóa duy nhất (cả `smoke_portable.py`): so khớp thực đã giải quyết `..`/symlink/junction, chỉ xóa dưới `venv, work, dist, src, run, portaudio_backup`. `--dry-run-clean` mới.
- **Việc 2 (F4):** `<zip>.BUILD_INFO.json`, `<zip>.manifest.json`, `<zip>.diff.json` cạnh zip; `index.jsonl` chỉ thêm dòng; tên zip có giờ-phút-giây và `-dirty`, không bao giờ ghi đè zip cũ; `compare_with_previous` đọc dòng cuối `index.jsonl`.
- **Việc 3 (F5):** PyInstaller chạy với PATH = `System32;SystemRoot;<venv>\Scripts`; đọc `COLLECT-00.toc`; DLL VC++ nguồn ngoài `System32`/thư mục Python dựng, hoặc không tra được nguồn, hoặc byte khác nguồn → dừng, không tạo zip. `py/git/node/npm` lấy đường dẫn tuyệt đối trước.
- **Việc 4 (N3):** `step_ui` tự `npm ci` (khi `node_modules/.package-lock.json` không khớp `package-lock.json`) rồi `npm run build` khi `ui/dist` thiếu/cũ; dừng nếu build đổi tệp git theo dõi trong `ui/`; thiếu node/npm → dừng kèm cách khắc phục. BUILD_INFO ghi node/npm, SHA-256 `index.html`, số tệp/byte và SHA-256 cả cây `ui/dist`. Trong hai lần dựng thật `ui/dist` mới hơn nguồn nên **nhánh `npm ci`/`npm run build` chưa chạy thật** (chỉ có test cho phần so khớp lock).
- **Thêm ngoài plan (có lý do):** cờ `--from-head` (engine và `requirements.txt` lấy từ commit HEAD bằng `git archive`). Lần dựng đầu từ cây làm việc hỏng vì `engine/main.py` (E-010 đang sửa, chưa commit) import `cross_cutting.safe_io` còn chưa được git theo dõi. Script cũ chỉ cảnh báo tệp chưa theo dõi mà vẫn dựng ra bản hỏng. Cả hai zip dưới đây dựng bằng `--from-head`.

## Lệnh và đầu ra thật
```
py -3.11 -m unittest discover packaging\tests        # ×3: Ran 55 tests ... OK (mỗi lần)
py -3.11 packaging\build_portable.py --out E:\LiveTranslate_build\p001b --from-head --clean   # ×2, exit 0
py -3.11 packaging\smoke_portable.py --out E:\LiveTranslate_build\p001b                          # smoke PASSED, exit 0
```
Nhật ký ở `E:\LiveTranslate_build\p001b_build1.log`, `_build2.log`, `_smoke.log` (ngoài kho).

## Bảng nguồn DLL VC++ (cả hai zip giống nhau)
| DLL | Nguồn | Phiên bản | Nhà phát hành / chữ ký |
|---|---|---|---|
| MSVCP140.dll | `C:\WINDOWS\System32\MSVCP140.dll` | 14.52.37025.0 | Microsoft Corporation, Valid |
| VCRUNTIME140.dll | `...\Python311\VCRUNTIME140.dll` | 14.38.33126.1 | Microsoft Corporation, Valid |
| VCRUNTIME140_1.dll | `...\Python311\VCRUNTIME140_1.dll` | 14.38.33126.1 | Microsoft Corporation, Valid |

Không DLL nào từ Visual Studio. SHA-256 từng DLL nằm trong `vc_dll_sources` của `<zip>.BUILD_INFO.json`. Lưu ý: lúc kiểm cuối, PATH phiên PowerShell này không còn mục Visual Studio nào, nên bằng chứng F5 là cấu trúc (PATH tối thiểu + quy tắc nguồn + test dùng đường dẫn VS Insiders bị từ chối), không phải một lần dựng thật dưới PATH có Insiders.

## Zip
| Lần | Tệp | Byte | SHA-256 |
|---|---|---|---|
| 1 | `LiveTranslate-portable-15c5db0-dirty-20261031-191539.zip` | 58 245 081 | `8a5205020be08824f5c46943139171851ce291ab16ce808388e6aac93b31f78e` |
| 2 | `LiveTranslate-portable-15c5db0-dirty-20261031-191830.zip` | 58 244 266 | `81c0856445291e95243e66fa368199dac56b1554fa8c21ea355075cc7ac337f3` |

`index.jsonl` có 2 dòng; lần hai không xóa zip lần một; `.diff.json`: 0 xóa, 0 thêm, 0 đổi cỡ. Kiểm khói (đường dẫn thường và đường dẫn có dấu cách + tiếng Việt) chạy trên cây `dist` của lần hai.

## Phép cắn
`p001b_mutations.json`: 27/27 bị bắt (mỗi điều kiện từ chối của Việc 1.1, kiểm marker, junction vào trong `--out`, quy tắc nguồn DLL, tên zip, PATH tối thiểu, `--dry-run-clean`, index ghi đè, khớp lock). Vòng đầu 25/27: hai mutant sống (kiểm liên kết, ghi lại marker) → thêm test junction-trong-`--out` và test giữ marker cũ, vòng sau 27/27.

## Cần Orchestrator biết
1. `--from-head` là thêm ngoài plan; dùng khi cây làm việc đang sửa dở. Zip giao nên dựng từ cây sạch (với hoặc không cờ này).
2. Dòng cuối `check_scope` cho làn P-001b: 7 tệp đổi, đều trong `packaging/**` hoặc `results/packaging/p001b_*`.
3. `smoke_portable.py` giờ từ chối chạy (mã 2) nếu `--out` không có `.lt_build_root`, nên thư mục dựng cũ `p001a` không dùng được với nó.
4. `packaging/__pycache__` không bị theo dõi (không phải tệp của phiên).

## Chưa kiểm
Máy sạch, Windows 10, Defender/SmartScreen thật; dựng từ cây git sạch; nhánh `npm ci` + `npm run build` của `step_ui` chạy thật (chỉ test phần so khớp lock); dựng thật dưới PATH có Visual Studio Insiders.
