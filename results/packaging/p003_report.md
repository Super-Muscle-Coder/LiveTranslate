# P-003 — Bộ cài 2.0.0 (trên máy) — báo cáo

Ngày 07/11/2026 · agent đóng gói · hợp đồng 2.0.0 · Không `git add/commit/push`.

**Kết luận:** dựng `--release` 2.0.0 từ cây sạch thành công; smoke app PASSED; smoke installer PASSED ở lần chạy 2 (81 OK / 0 FAIL) nhưng **lần chạy 1 FAILED (66 OK / 13 FAIL) do gỡ `/KEEPDATA` trả mã 1, chưa rõ nguyên nhân, không tái hiện**; unittest x3 xanh; việc đối chiếu `THIRD_PARTY_NOTICES` với 1.0.0 **chưa làm được**.

## Việc 1 — smoke chịu thư mục thử bẩn (`packaging/smoke_installer.py`)
| | Cũ | Mới |
|---|---|---|
| Thư mục thử còn dư | tự xóa im lặng (`rm_under`) | `refuse_dirty_dirs`: nếu thư mục tồn tại và không rỗng thì **dừng**, in đường dẫn + 10 tên đầu + hướng dẫn; không xóa. Cờ mới `--clean-work` (cả hai chế độ) mới xóa, chỉ qua `rm_under` (dưới `--work` có tệp đánh dấu `.lt_smoke_root`) |
| Trình gỡ | cứng `unins000.exe` | `find_uninstaller`: mẫu `unins*.exe`; báo rõ khi không có hoặc có nhiều; `REQUIRED_FILES` không còn nêu tên cứng |
| Dọn sau khi chạy | để lại `c2/`, `tmp/`, bản sao app | khi tất cả OK thì dọn các thư mục này để lần sau không dừng oan |

Thư mục kiểm tra: app + installer (`app_dir.parent`, `data_root.parent`, `c2`, `tmp`), app (`target.parent`, `app_data`). Test mới `packaging/tests/test_smoke_installer.py`: 7 ca (rỗng/thiếu qua; không rỗng dừng, có đường dẫn + danh sách, không xóa; `--clean-work` chỉ xóa dưới work; từ chối thư mục ngoài work; một trình gỡ bất kỳ chỉ số; không có; thư mục thiếu; nhiều). Nhánh dừng đã xảy ra thật: lần chạy installer đầu bị chặn vì `run_smoke\tmp` còn từ 02/11 (có `vi_smoke.wav`), chạy lại với `--clean-work`.

**Lệch quy trình cần nêu:** `--release` đòi cây sạch, mà tôi không được commit Việc 1. Tôi cất hai tệp Việc 1 vào scratchpad (SHA-256 `f1b03e06…` và `ba66a61a…`), trả `smoke_installer.py` về nội dung HEAD, xóa tệp test mới, xác nhận `git status --short` trống, dựng bản release, rồi đặt lại đúng hai tệp (SHA khớp). Bản dựng vì thế ứng với HEAD `d9b00e9` và không chứa Việc 1 (smoke không nằm trong bộ cài). Bản dựng không dùng `--from-head`/`--reuse-ui-dist`.

## Bộ cài
- Đường dẫn: `E:\LiveTranslate_build\p002\LiveTranslate-Setup-d9b00e9-20261107.exe`
- SHA-256: `b3eb7d66e748b1aafadc590f8b0e8feb7de6f51beae25b87123862aa33ccaa07` (tính lại bằng `sha256sum` khớp BUILD_INFO)
- Kích thước: 1 069 637 313 B (1069,6 MB; dưới ngưỡng 1,3 GB). Dựng 214,8 s.
- `index.jsonl` chỉ thêm (8 dòng); ba bản 02/11 còn nguyên.

`BUILD_INFO.json`: `app_version=2.0.0`, `git_head=d9b00e9ab62a…`, `dirty_tree=false`, `release=true`, `source_mode=worktree`, `source_files=103`, `forbidden_found=0`, `onnxruntime_dll_count=1`, Python 3.11.9, PyInstaller 6.22.3, Inno Setup 7 (`iscc_help_first_line` = "Inno Setup 7 Command-Line Compiler"), WebView2 bootstrapper `00c6e5a7…` (chữ ký Microsoft hợp lệ), `ui_dist`: "reused existing ui/dist (newer than sources)" (script tự chọn: dist 09:22 07/11 mới hơn nguồn; chứa chuỗi "English"; không tìm thấy khóa `texts_en` bằng grep trên tệp rút gọn, **chưa xác minh bằng mắt**), 4 gói: asr-en-parakeet (`4eb1210e…`, cùng SHA như 1.0.0), asr-vi-zipformer, mt-envit5, vad-silero. DLL VC++: ban đầu lẫn 2 thư mục/2 phiên bản (14.38 và 14.52), script tự thống nhất về System32 v14.52.37025.0 (cơ chế C1 của P-002b).

## THIRD_PARTY_NOTICES so với 1.0.0
Bản 2.0.0: 3938 dòng; "32 pip, 3 npm, 4 packs; unresolved: 0". **Chưa so với 1.0.0**: tệp notices của 1.0.0 không còn trên máy (thư mục stage bị dựng đè, `run_smoke` đã dọn) và `results/packaging` không lưu số thành phần của bản đó. Không kết luận được thành phần mới/mất. Chủ dự án có thể gỡ `LiveTranslate-Setup-9e9f46e-20261102.exe` ra thư mục tạm để so.

## Smoke
- **App** (`p003_smoke_app.json`): `smoke app PASSED`, 10 OK / 0 FAIL (cửa sổ hiện trong đường dẫn có dấu, cổng nghe, GET / 200, GET /settings 401, WebView2 data, WM_CLOSE thoát 0, không tiến trình mồ côi, `import-pack` exit 0).
- **Installer lần 1** (`p003_smoke_installer.json`): **FAILED, 66 OK / 13 FAIL.** Cài lần đầu và cài đè OK. `[uninstall /KEEPDATA] uninstaller exit code 0` FAIL (mã 1, stderr rỗng), kéo theo thư mục cài không bị gỡ, khóa gỡ/lối tắt còn, rồi `find_uninstaller` thấy hai trình gỡ (`unins000.exe` và `unins001.exe` do cài lại), `data_root` không bị xóa, C2(a) thấy khóa gỡ còn. Sau đó các ca C2(b)(c) đều OK. Tệp `unins000.dat` còn lại dài 0 byte sau lần cài đè (log `setup2.log` ghi "Will append to existing uninstall log"). Nguyên nhân chưa xác định (nghi: quét diệt virus tệp mới, hoặc tệp `.dat` bị khóa; chưa có bằng chứng nào).
- **Installer lần 2** (`p003_smoke_installer_run2.json`, cùng bộ cài, sau `--clean-work`): **`smoke installer PASSED`, 81 OK / 0 FAIL** (bản 1.0.0: 56 OK; nhiều hơn do ca C2 và 2 ca mới của Việc 1). Cài lần đầu ~76 s.
- Khuyến nghị: coi lỗi gỡ không ổn định là chưa giải quyết; chạy lại smoke installer vài lần và, nếu tái hiện, giữ `unins000.dat` + log trước khi dọn.
- Sau các lần chạy máy không còn khóa gỡ, lối tắt hay tiến trình của bản cài thử; `%LOCALAPPDATA%\LiveTranslate` thật không bị đụng (smoke tự kiểm).

## unittest packaging x3
`py -3.11 -m unittest discover packaging\tests`: 125 tests, OK, OK, OK (33,4 s / 32,0 s / 32,4 s). Trước Việc 1: 118.

## check_scope
`check_scope.py --lanes-file .plans\lanes\wave31.toml check`: `ok=true`, E-017: 0, P-003: 5 tệp (`packaging/smoke_installer.py`, `packaging/tests/test_smoke_installer.py`, 3 tệp `results/packaging/p003_smoke_*.json` khi chạy; thêm báo cáo này), không ngoài làn.

## Chưa kiểm
- Nguyên nhân lỗi gỡ `/KEEPDATA` ở lần 1 và tần suất của nó.
- So sánh notices với 1.0.0.
- `ui/dist` có đúng `texts_en` và bảng làn (chỉ thấy chuỗi "English"); không mở giao diện bằng tay.
- AVG/diệt virus: không bị chặn lần này, không cần đối chiếu SHA khôi phục.
- Kiểm tay D-2 (micro thật, đổi làn giữa lúc nói, máy ITM), máy tối thiểu thật, giấy phép gói. Không giao ITM, không phát hành, không ký số.
- Việc 1 chưa được commit nên bộ cài không phản ánh nó; HEAD của bộ cài là `d9b00e9`.
