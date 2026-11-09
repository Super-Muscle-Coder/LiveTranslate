# Báo cáo P-004 — bộ cài/bộ gỡ tiếng Anh, bản 2.0.0 giao ITM

Ngày 09/11/2026. Agent đóng gói, chạy trên máy (Windows 11, `E:\LiveTranslate`). Không `git add/commit/push`.

## Kết luận một dòng

Bộ cài tiếng Anh `LiveTranslate-Setup-1373a82-20261109.exe` dựng được từ cây sạch; smoke app PASSED, smoke installer lần 1 **FAILED (15 dòng, chưa giải thích được)** còn lần 2, 3, 4 và lần chạy trên bản sao đều PASSED; cài đè từ 1.0.0 PASSED; unittest x3 xanh. Nguyên nhân lần FAIL 1 chưa biết.

## Bộ cài

| Mục | Giá trị |
|---|---|
| Đường dẫn | `E:\LiveTranslate_build\p002\LiveTranslate-Setup-1373a82-20261109.exe` |
| Kích thước | 1.069.641.810 byte (1069,6 MB; dưới ngưỡng cảnh báo 1,3 GB) |
| SHA-256 | `22891de1d9996d5e9a6ab20231039c6c3ad0ad3d4da078bfd37ff2a5eb5b7c06` |
| Dựng | `build_installer.py --release --out E:\LiveTranslate_build\p002 --packs-dir E:\LiveTranslate_models\packs`, 216,5 giây, exit 0 (`p004_build_log.txt`) |

Bản sao dùng cho thí nghiệm đối chứng: `E:\LiveTranslate_build\p002\LiveTranslate-Setup-1373a82-20261109-copy.exe` (SHA-256 trùng bản gốc, không vào `index.jsonl`, không xóa).

## BUILD_INFO (trường chính)

`git_head` 1373a82…, `dirty_tree` false, `source_mode` worktree, `release` true, `app_version` 2.0.0, 4 gói (asr-en-parakeet, asr-vi-zipformer, mt-envit5, vad-silero, mọi bản 1.0.0), `notices` 32 pip + 3 npm, 0 chưa tra được, `forbidden_found` 0, `onnxruntime_dll_count` 1, VC++ DLL thống nhất từ System32 v14.52.37025.0, Python 3.11.9, PyInstaller 6.22.3, Inno Setup 7.1.1, WebView2 bootstrapper chữ ký Microsoft hợp lệ.

**Nguồn `ui_dist`:** script **dùng lại** `ui/dist` có sẵn ("reused existing ui/dist (newer than sources)"), không dựng mới. Tôi tự kiểm: `ui/dist` (21:08 ngày 08/11) mới hơn tệp `ui/src` mới nhất (21:04:45, `AppShell.module.css`); chứa `requestedSection`, `lane_switched`, `outerToggle` (JS và CSS), `data-scrolls:"inside"` (đặc trưng của DropdownChecklist, U-008). Chuỗi `DropdownChecklist` **không** có trong dist vì tên bị rút gọn khi minify. Tôi không dựng lại ui để so sánh từng byte, nên "dist khớp nguồn" dựa trên mốc giờ và các dấu hiệu trên, không phải so sánh trực tiếp.

## Việc 1-4 (đã commit `1373a82`)

| Việc | Cũ → mới | Kiểm |
|---|---|---|
| 1. `.iss` `[Messages]` | ~25 chuỗi tiếng Việt → 1 ghi đè tiếng Anh (`WelcomeLabel2`); còn lại dùng `Default.isl` | test quét |
| 1. `[CustomMessages]` | 10 chuỗi tiếng Việt → tiếng Anh (giữ `%1..%4`, `%n`) | test quét |
| 2. Lối tắt | `Live Translate - Giấy phép` → `Live Translate - Licenses`; thêm `[InstallDelete]` xóa đúng `{autoprograms}\Live Translate - Giấy phép.lnk` (`Type: files`, không ký tự đại diện) | test + cài đè thật |
| 3. THIRD_PARTY_NOTICES | 25 dòng trong `installer_logic.py` (nhãn, tiêu đề mục, đoạn mở đầu, ghi chú thành phần, `NOT_FOUND`) sang tiếng Anh | test |
| 4. Chốt chặn | `IssEnglishRules` (4 test), `NoticesEnglishTests` (2 test); phép cắn: dán `RunApp=Mở Live Translate` thì đỏ (`p004_bite_test.txt`) | 125 → 131 test |

Lưu ý việc 3: tôi dịch cả tiêu đề mục, đoạn mở đầu và ghi chú thành phần (ngoài các nhãn plan liệt kê), vì ITM đọc tệp này; không đổi dữ liệu hay cấu trúc. Chú thích mã giữ tiếng Việt.

## Kiểm cảnh báo ISCC

`p004_iscc_warnings.txt`: biên dịch lại `stage\LiveTranslate.iss` (giống hệt `packaging/installer/LiveTranslate.iss`, so bằng `cmp`) **không dùng `/Q`**, `/O` thư mục mới `iscc_check_091439`, `/Fcheck-warnings-only`. Kết quả: "Successful compile (76,5 giây)", **không có dòng warning/error/hint nào**; bản biên dịch 1.069.641.810 byte (cùng cỡ bộ cài gốc). SHA-256 bộ cài gốc kiểm lại sau đó: vẫn `22891de1…`. Thư mục `iscc_check_091439` (~1 GB) còn trên đĩa, chưa xóa.

## Smoke app

`smoke app PASSED` (10 OK), `p004_smoke_app.txt`.

## Smoke installer (nói thẳng)

| Lần | Bộ cài | Kết quả | Nhật ký |
|---|---|---|---|
| 1 | gốc | **FAILED: 62 OK, 15 FAIL** | `p004_smoke_installer_1.txt` |
| 2 | gốc | PASSED, 81 OK, 0 FAIL | `p004_smoke_installer_2.txt` |
| 3 | gốc | PASSED, 81 OK, 0 FAIL | `p004_smoke_installer_3.txt` |
| 4 | gốc | PASSED, 81 OK, 0 FAIL | `p004_smoke_installer_4.txt` |
| bản sao | `…-copy.exe`, lần đầu chạy | PASSED, 81 OK, 0 FAIL | `p004_smoke_installer_copy.txt` |

**Lần 1 FAIL chưa giải thích được.**
- Dòng FAIL đầu: "uninstaller present (exactly one)": thư mục cài có `unins000.exe` và `unins001.exe`. Các FAIL sau (gỡ `/KEEPDATA`, gỡ xóa dữ liệu, C2) đi theo từ đó (không tìm được một bộ gỡ duy nhất, mục Windows và lối tắt còn lại).
- Dấu vết: `unins000.exe` mốc 08:21:40 và `unins000.dat` dài 0 byte (08:21:41) có **trước** `setup1.log` (mở 08:22:06); log đó ghi "Creating new uninstall log: unins001.dat". Nghĩa là có một tiến trình Setup (hoặc thao tác) đã tạo `unins000` ~26 giây trước lần cài mà smoke ghi nhận. Tôi không biết tiến trình đó là gì, từ đâu ra, và vì sao nó dừng.
- Điều tôi **không biết / không chứng minh được:** (a) smoke chỉ khởi động Setup một lần theo mã (`smoke_installer.py` không có logic thử lại) và theo trí nhớ của phiên này tôi chỉ chạy smoke installer một lần trước lần chạy lại, nhưng tôi không có nhật ký giờ lệnh nên không loại trừ được tiến trình nào khác (kể cả của tôi) chạy chồng lúc 08:21-08:29; (b) không biết liệu phần mềm diệt virus có can dự; (c) không tái hiện được lỗi.
- Thí nghiệm đối chứng: giả thuyết "diệt virus quét lần chạy đầu của .exe mới" **không được ủng hộ** (bản sao chạy lần đầu vẫn PASSED), nhưng cũng không bị loại trừ.
- Đính chính một lời của tôi trước đó: `%TEMP%\is-02OCS07BY7.tmp` mốc 19/08/2026, không liên quan lần chạy này.
- Chứng cứ lần 1 bảo toàn ở `results/packaging/p004_evidence_run1/` (setup1-3.log, c2_a/b/c.log, `smoke_installer_results.json`, danh sách thư mục, mốc `%TEMP%\is-*`). Thư mục thử gốc đã bị các lần `--clean-work` sau ghi đè.
- Rủi ro cho người dùng: nếu lỗi này là lỗi bộ cài (hai bộ gỡ khi cài lại), nó có thể gặp ở máy thật; bốn lần sạch cho thấy nó không xảy ra thường xuyên, không cho thấy nó không bao giờ xảy ra.

## Cài đè từ 1.0.0

`p004_upgrade_from_100.txt` (có giờ từng bước; kịch bản `p004_upgrade_check_script.py`, dùng hạ tầng `smoke_installer.py` mà không sửa nó). Bộ cài 1.0.0 `LiveTranslate-Setup-9e9f46e-20261102.exe`, thư mục thử `run_smoke\upgrade_app`, `/DataRoot` thử `run_smoke\upgrade_data`, silent.

Kết quả: **PASSED** (09:12-09:14). Một mục gỡ trong Windows; một `unins000.exe` trong thư mục cài; lối tắt cũ `Live Translate - Giấy phép.lnk` bị xóa; `Live Translate - Licenses.lnk` có; lối tắt Start Menu và màn hình nền còn; tệp bắt buộc đủ; THIRD_PARTY_NOTICES là bản tiếng Anh; `LiveTranslate.exe` chạy được (cửa sổ, cổng, GET / 200, GET /settings 401, WM_CLOSE mã 0); gỡ im lặng sạch (không còn mục gỡ, lối tắt, thư mục cài, thư mục dữ liệu).

Hai sự cố của chính kịch bản, nói rõ để không giấu:
1. Kịch bản chạy lần đầu dừng ở bước kiểm của tôi vì tôi giả định phiên bản 1.0.0 sẽ hiện là "1.0.0". Thực tế bộ cài 1.0.0 ghi `DisplayVersion` 0.1.0 (BUILD_INFO của nó: `app_version` 0.1.0; E-017 mới sửa thành 2.0.0 ở bản sau). Đây là sai kỳ vọng của tôi, không phải lỗi bộ cài; trạng thái cài được giữ nguyên, kịch bản tiếp tục từ đó.
2. Ở lần tiếp tục thứ nhất, cài đè (exit 0, 35 giây) đã xong rồi kịch bản vỡ ở bước in tên kiểm tra có ký tự có dấu (mã hóa console khi chạy `python -I`). Lần tiếp tục thứ hai chạy các kiểm tra sau cài đè trên trạng thái đó. Cài 1.0.0, cài đè và gỡ vì thế nằm trong ba lần chạy nối tiếp ghi chung một nhật ký (có dòng đánh dấu "RESUME"), không phải một lần chạy liền mạch.

## Unittest x3

`py -3.11 -m unittest discover packaging/tests`: lần 1 131 test OK (64,8 giây), lần 2 OK (42,5 giây), lần 3 OK (40,3 giây); nhật ký `p004_unittest_{1,2,3}.txt`. (Trước đó có thêm các lần chạy đầu cũng xanh nhưng chạy chồng với nhau nên không tính.)

## check_scope

`check_scope.py check` trả exit 1 và liệt kê `results/packaging/p004_*` là "tệp cấm tuyệt đối đã đổi", với lane in ra là B-001 và E-004 (không phải P-004). Tôi hiểu là công cụ đang đọc cấu hình làn cũ, không phải `wave34.toml`, nên kết quả này **không dùng được làm bằng chứng**; tôi không kết luận gì từ nó. Kiểm tay: `git status --short` chỉ có tệp mới chưa theo dõi dưới `results/packaging/p004_*`; không có tệp nào khác ngoài `packaging/**` (đã commit ở `1373a82`) đổi.

## Chưa kiểm

- Đọc bằng mắt các cửa sổ cài và gỡ tiếng Anh (smoke chạy im lặng, không hiện giao diện); chữ trong cửa sổ chưa ai nhìn.
- Cửa sổ gỡ có giao diện (hộp hỏi xóa dữ liệu bằng tiếng Anh).
- AVG và các phần mềm diệt virus khác với bộ cài chưa ký.
- Nguyên nhân lần FAIL 1 của smoke installer (xem trên).
- Dist `ui` so từng byte với nguồn (chỉ kiểm mốc giờ và dấu hiệu).
- Cài trên máy sạch khác, máy ITM, máy tối thiểu.
- Chưa so notices với 1.0.0.

## Tệp

Đã commit (`1373a82`): `packaging/installer/LiveTranslate.iss`, `packaging/installer_logic.py`, `packaging/smoke_installer.py`, `packaging/tests/test_installer_logic.py`, `packaging/tests/test_iss_data_root.py`.

Mới (chưa theo dõi) trong `results/packaging/`: `p004_report.md`, `p004_build_log.txt`, `p004_smoke_app.txt`, `p004_smoke_installer_{1,2,3,4,copy}.txt`, `p004_unittest_{1,2,3}.txt`, `p004_bite_test.txt`, `p004_upgrade_from_100.txt`, `p004_upgrade_check_script.py`, `p004_iscc_warnings.txt`, `p004_evidence_run1/`.

Ngoài kho, trên đĩa build: bộ cài mới, bản sao `-copy.exe`, `iscc_check_091439\check-warnings-only.exe`, `index.jsonl` (thêm một dòng cho bản dựng).
