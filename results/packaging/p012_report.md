# Báo cáo P-012 — dựng lại bộ cài phát hành 5.0.0 sau dọn dẹp, biểu tượng logo (wave 95, cục bộ, một làn)

Không `git add/commit/push`, không worktree, không ghi đè log, không xóa bản dựng cũ, không tắt diệt virus, không kill tiến trình theo tên (chỉ dừng đúng PID do mình mở: hai tiến trình Setup bản thử cửa sổ trình cài, và cửa sổ app tự đóng). Chỉ ghi `packaging/tests/` (2 tệp), `results/packaging/p012_*`, `E:\LiveTranslate_build\p012\`.

## Kết luận

- Bộ cài dựng từ cây sạch của HEAD `593c16c`: **2 205 911 908 B (2,21 GB ≤ 2,5 GB)**, kiểm sạch đạt, notices `unresolved` rỗng và **giống hệt** bản P-010.
- **Biểu tượng: logo hiện ở mọi chỗ kiểm được; không chỗ nào hiện biểu tượng mặc định.** Chưa kiểm bằng mắt người (xem "Chưa kiểm").
- Cài ×5: **5/5 PASSED, 82 OK / 0 FAIL**. Kiểm khói app trên bản cài: đạt mức engine. Cài đè (a) 4.0.1 và (b) 5.0.0 `d4c3ac1`: đạt. Gỡ cài: đạt.
- `packaging/tests`: **164 OK ×3** sau lần sửa cuối.

## 0. Sửa chuỗi `\L`

Thêm `\\` (giá trị chuỗi không đổi) ở `test_icon.py:48` và `test_iss_data_root.py:332`; thêm một chỗ thứ ba cùng loại ở docstring `test_iss_data_root.py:284` (nếu không thì `py_compile -W error::SyntaxWarning` vẫn đỏ ở tệp này). Hai tệp sạch cảnh báo (`p012_unittest_*`). **Còn cảnh báo ở tệp khác:** `packaging/assemble_packs.py` (docstring dòng 3, `packaging\assemble_packs.py`); không sửa theo plan.
Test ×3 trước và sau khi dựng: 164 OK mỗi lần (`p012_unittest_{1,2,3}.txt` và `p012_unittest_final_{1,2,3}.txt`).

**Cách dựng với cây sạch:** `--release` từ chối cây bẩn ở `packaging/`, mà tôi không được commit. Tôi lưu bản vá (`p012_test_fix.patch`), hoàn lại hai tệp test bằng tay, dựng từ cây sạch (`dirty_tree false`), rồi áp lại bản vá và chạy lại test ×3. Bộ cài không chứa tệp test nên không bị ảnh hưởng. Hiện hai tệp test đang sửa, **chưa commit**. (`test_icon.py` bị đổi kết thúc dòng sang LF khi hoàn lại; nội dung trùng HEAD.)

## 1. Dựng `--release` (`p012_build_log.txt`)

- Lệnh: `build_installer.py --release --out E:\LiveTranslate_build\p012 --packs-dir E:\LiveTranslate_models\packs_release_v5`; 147,7 s; `npm ci` + `npm run build` mới (node v24.14.1, npm 11.11.0).
- Bộ cài: `E:\LiveTranslate_build\p012\LiveTranslate-Setup-593c16c-20261127.exe`, mtime 14:03:39, **2 205 911 908 B**, **SHA-256 `5a9cf228434ec990ca43adf21f16ea976921643fe386967fa2a9994a5cb34baa`**.
- `BUILD_INFO` (`p012_BUILD_INFO.json`): `git_head 593c16c952acd68dec00f0442463ea4dace2612b`, `dirty_tree false`, `ui_release_rebuild true`, `ui_dist_tree_sha256 1b25edc1bb0ccdc28f4c2cb59793c89c8e1050912845993979d6e6b54910963d` (4 tệp, 535 608 B: nay có `favicon.ico`), `ui_dist_index_sha256 fb668075…1292`, `ui_source_commit db9cd0a3…`, PyInstaller 6.22.3, 37 thư viện ghim.
- Kiểm sạch: 0 forbidden (không torch/whisper/nvidia/cuda/huggingface_hub), `onnxruntime.dll` ×2, `tokenizers` có, DLL VC++ ×4 từ System32 v14.52.37025.0 (Valid), PYZ quét xong.
- Notices: 37 pip, 3 npm, 11 gói; `unresolved: 0`. `diff` giữa `p010\stage\app\THIRD_PARTY_NOTICES.txt` và `p012\stage\app\THIRD_PARTY_NOTICES.txt`: **không khác**.
- Phiên bản: `app_version 5.0.0` trong BUILD_INFO, notices, Inno (`DisplayVersion 5.0.0` trong registry). Giao diện không hiển thị số phiên bản (quyết định 27/11), không kiểm.

## 2. Biểu tượng (so với `.plans/v5/brand/livetranslate.ico`; `p012_icon_static.txt`)

Cách đo: `PrivateExtractIcons` ở 16/32/48/256 px và băm PNG của bitmap, so với ico gốc; chứng cứ phụ `WM_GETICON`, `SHGetFileInfo`. Đối chứng: exe của P-010 (`d4c3ac1`) **không** khớp ở cả 4 cỡ.

| Chỗ | Kết quả | Cách kiểm |
|---|---|---|
| Tệp `LiveTranslate-Setup-*.exe` trong Explorer | **Đạt** | Khớp logo ở 16/32/48/256; `SHGetFileInfo` khớp |
| Cửa sổ trình cài | **Đạt** | Chạy bộ cài tương tác, đọc `WM_GETICON` cửa sổ "Setup - Live Translate": băm = logo (exe trong gói) |
| `LiveTranslate.exe` (bản dựng và bản cài) | **Đạt** | Khớp ở 4 cỡ |
| `engine.exe` (bản dựng và bản cài) | **Đạt** | Khớp ở 4 cỡ |
| `unins000.exe` | **Đạt** | Băm = logo |
| Lối tắt Start Menu | **Đạt** | `IconLocation` rỗng (dùng icon của exe đích); icon shell giống logo 98,2 % ở 60 % phía trên (phần còn lại là mũi tên lối tắt); đối chứng exe cũ chỉ 8,1 % |
| Lối tắt Desktop | **Đạt** | Như trên (98,2 %) |
| Thanh tác vụ + góc trái cửa sổ app (pywebview) | **Đạt** | Chạy `LiveTranslate.exe` đã cài, `WM_GETICON` loại 0, 1, 2 của cửa sổ "Live Translate": băm = logo |
| Settings → Apps (`UninstallDisplayIcon`) | **Đạt** | `DisplayIcon` = `{app}\LiveTranslate.exe` (khóa registry), exe đó mang logo |
| Tab trình duyệt ở chế độ web | **Đạt (ở mức tệp và HTTP)** | `index.html` có `<link rel="icon" href="./favicon.ico">`; `GET /favicon.ico` từ engine đã cài trả 200, `image/x-icon`, 36 149 B, **giống từng byte** ico gốc (`p012_web_check.txt`) |
| Sau cài đè (b) từ `d4c3ac1` | **Đạt** | Ba exe mang logo, lối tắt Start Menu và Desktop 98,2 %, `DisplayIcon` đúng |

Không chụp màn hình; thư mục `screens\` để trống.

## 3. Kiểm khói app trên bản đã cài (engine.exe đã cài, chế độ web, trên **bản sao** dữ liệu; `LOCALAPPDATA` trỏ thư mục mồi)

Cài vào `E:\LiveTranslate_build\p012\app_smoke\{app,data}` (11 gói), `packaging/p010_app_smoke.py`. JSON gốc script ghi là `p010_app_*` (tên cứng trong script); tôi sao thành `p012_app_*`, giữ cả hai.

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| assess_machine trên bản cài | 200, tier `recommended`, 86,7 s | `p012_app_prepare_*.json` |
| Một chiều vi→en (46 s) | `source_ended`, 8 final / 8 dịch, `chunks_dropped 0`; `pack_loaded`: mt-envit5, asr-vi, **punct-horizon-small**; `sentence_committed` 8; `punct_applied` 92; câu có dấu chấm, viết hoa | `p012_app_oneway_*.json` |
| Hội thoại 3 làn vi→en, en→vi, de→en | `source_ended`, 18 final / 18 dịch, `chunks_dropped 0`, `lane_switched` ×2; gói nạp: envit5, asr-vi, punct, mt-opus-de-en, asr-en, asr-de | `p012_app_lanes3_*.json` |
| Làn de | Đoạn de cuối nhận đúng: "Kann eine einzelne Phantasie eine Million Realitäten völlig verwandeln?" → "Can a single imagination completely transform a million realities?". Một đoạn de đầu rơi vào làn en vì chuyển làn muộn so với lúc clip bắt đầu (giống ghi chú của P-010, không phải lỗi sản phẩm) | nhật ký phiên |
| **RAM đỉnh 3 làn** | working set **2304,0 MB**, commit **4893,5 MB** (P-010: 2304,4 / 4894,7) | `p012_app_lanes3_*.json` |
| Gói ASR hỏng (bản sao `data_b_asr`) | `POST /session/start` → **422 `ERR_PACK_INVALID`** ("pack cannot be used for recognition") | `p012_app_brokenasr_*.json` |
| Gói `punct` hỏng (bản sao `data_c_punct`) | phiên **mở được**, chạy hết (10/10), có `pack_load_failed` (`InvalidProtobuf`), không có `sentence_committed`/`punct_applied` | `p012_app_brokenpunct_*.json` |
| `ui_theme` phía engine | mặc định `system`; `PUT` đổi `dark`, `light`, `system` đều được lưu và đọc lại | `p012_web_check.txt` |
| Cửa sổ desktop (pywebview/WebView2) | `LiveTranslate.exe` đã cài mở cửa sổ "Live Translate" trong vài giây; `CloseMainWindow` đóng được. Các phép kiểm sâu hơn (GET / 200, /settings 401, WM_CLOSE thoát 0, không tiến trình mồ côi) do `smoke_installer` làm ×5 | `p012_smoke_installer_*.txt` |

## 4. Cài ×5 (`smoke_installer.py installer`, mỗi lần `--work` mới)

| Lần | Bắt đầu → kết thúc | Kết quả |
|---|---|---|
| 1 (ngay sau dựng) | 14:05:46 → 14:08:28 | PASSED, 82 OK / 0 FAIL |
| 2 | → 14:11:07 | PASSED, 82/0 |
| 3 | → 14:15:42 | PASSED, 82/0 |
| 4 | → 14:19:53 | PASSED, 82/0 |
| 5 | → 14:23:50 | PASSED, 82/0 |

Không lần nào hỏng nên không có nhật ký Inno của lần hỏng (N4 không tái hiện: lần đầu sau dựng sạch). Tệp: `p012_smoke_installer_{1..5}.txt` (UTF-16), `p012_smoke_{start,end}_N.txt`; JSON ở `E:\LiveTranslate_build\p012\smoke_runN\`. Bộ smoke gồm cài đè cùng phiên, gỡ cài `/KEEPDATA`, gỡ cài xóa dữ liệu, ca C2, và kiểm thư mục dữ liệu thật không bị đụng.

## 5. Cài đè (`p010_upgrade_check.py`, mỗi ca từ trạng thái sạch)

**(a) từ 4.0.1** (`9f9f53e-20261119-2`): cài 4.0.1 (7 gói), `PUT /settings` đổi `subtitle_theme=dark`, `subtitle_font_scale=1.5`, `show_source_line=false`, phiên vi→en 10/10; cài 5.0.0 đè (exit 0). Engine 5.0.0 trên dữ liệu cũ: cả 12 khóa cũ giữ đúng giá trị; khóa thêm duy nhất `ui_theme: "system"`; gói cũ còn, gói de và `punct` có mặt; assess 88,9 s; phiên vi→en 8/8 có `punct`; phiên de 1/1. `subtitle_theme` cũ không làm hỏng gì. (`p012_upgrade_a_{before,after}.json`)

**(b) từ 5.0.0 `d4c3ac1`**: cài `d4c3ac1` (11 gói), đổi cài đặt như trên, phiên vi→en 8/8; cài bản mới đè cùng số phiên bản 5.0.0 (exit 0). Kết quả: cài được; **biểu tượng mới hiện** (ba exe + lối tắt Start Menu và Desktop + `DisplayIcon`); cài đặt cũ giữ nguyên (cả 13 khóa kể cả `ui_theme`); gói nguyên (11), assess 0,4 s (dấu vân tay gói không đổi nên dùng lại hồ sơ); phiên vi→en 8/8 với 3 gói, phiên de 1/1. `BUILD_INFO` cài là `593c16c`. (`p012_upgrade_b_{before,after}.json`, bước ở `p012_upgrade_steps.txt`)

## 6. Gỡ cài

- Ca (a) sau cài đè: `unins000.exe /VERYSILENT` mặc định → exit 0, thư mục app biến mất (dữ liệu do bộ cài tạo nên bị xóa theo thiết kế).
- Ca (b) và bản thử `app_smoke`: gỡ `/KEEPDATA` (ca b) → exit 0, thư mục app biến mất, mục registry hết, lối tắt Start Menu và Desktop hết; **dữ liệu giữ nguyên: 93 tệp, 2 180 767 917 B trước và sau**. Gỡ mặc định `app_smoke`: exit 0, cả app và dữ liệu thử biến mất.
- Không còn tiến trình từ `p012\`. Máy hiện không có bản Live Translate nào đăng ký.
- Dữ liệu giữ lại của ca (b) nằm ở `E:\LiveTranslate_build\p012\upgrade_b\data` (dữ liệu thử vứt đi).

## mtime (27/11/2026)

Bộ cài 14:03:39 · `test_icon.py`, `test_iss_data_root.py` 14:03:48 (áp lại bản vá sau dựng) · `p012_unittest_final_3.txt` 14:04:46 (mới hơn lần sửa cuối) · smoke ×5 14:05:46–14:23:50 · app smoke 14:26–14:32 · cài đè 14:52–15:03.

## Việc thực hiện ngoài kế hoạch cần biết

- **Thư mục dữ liệu thật:** khi mở `LiveTranslate.exe` bản thử lần đầu, một thư mục mới `webview2` xuất hiện trong `%LOCALAPPDATA%\LiveTranslate` thật (hồ sơ WebView2 do cửa sổ pywebview tạo). Các tệp `logs`, `packs`, `settings.json`, `machine_profile.json`, `.lt_data_root` có sẵn không bị đổi (smoke ×5 cũng kiểm "not touched"). Tôi không xóa thư mục `webview2`; chủ dự án quyết.
- Plan nói "mở được bản đã cài" trên dữ liệu bản sao; cửa sổ GUI mở dùng dữ liệu của chính bản thử (`app_smoke\data`), không phải dữ liệu của chủ dự án.

## Chưa kiểm

- Mọi phép kiểm bằng mắt người trên giao diện: chuyển Sáng / Tối / Theo Windows trên màn hình (chỉ kiểm phía engine), nút "Mở trang Gói ngôn ngữ" khi gặp `ERR_PACK_INVALID`, tự kiểm gói khi mở app, **số phím tắt trên nút đã chọn (U-023)**, hình dạng cửa sổ desktop khi có phiên, favicon trong tab trình duyệt thật. Biểu tượng chỉ kiểm bằng băm pixel/`WM_GETICON`/HTTP, không bằng mắt.
- `engine/tests/e2e/test_e2e_desktop.py` (`LT_DESKTOP_E2E=1`) và 2 test `LT_HARDWARE_TESTS=1` (không chạy theo "máy yên": không chạy test layer khác); không có phiên micro thật.
- Ngưỡng Bảng 7.2 trên máy tối thiểu (N15, ITM). Chưa ký số (giới hạn đã biết).
- `assemble_packs.py` còn cảnh báo `\L` (ngoài phạm vi).

## Khối checkpoint

```
session: P-012 (wave 95), packaging, local
head: 593c16c952acd68dec00f0442463ea4dace2612b (cây sạch khi dựng; nay thêm: sửa 2 tệp packaging/tests, chưa commit; tệp mới results/packaging/p012_*, p010_app_*_20261127_*.json)
installer: E:\LiveTranslate_build\p012\LiveTranslate-Setup-593c16c-20261127.exe  2205911908 B  sha256 5a9cf228434ec990ca43adf21f16ea976921643fe386967fa2a9994a5cb34baa
icons: setup exe, LiveTranslate.exe, engine.exe, unins000.exe, wizard window, app window/taskbar, shortcuts, DisplayIcon, favicon (HTTP) = logo; không chỗ nào mặc định
smoke_installer x5: 5/5 PASSED (82 OK / 0 FAIL)
app smoke (engine, installed): oneway PASS, lanes3+de PASS (RAM ws 2304 MB / commit 4894 MB), ERR_PACK_INVALID PASS, punct-broken PASS
upgrade (a) 4.0.1 -> 5.0.0: PASS; (b) d4c3ac1 -> 5.0.0: PASS (icon mới, cài đặt và gói nguyên); uninstall (/KEEPDATA giữ 93 tệp): PASS
packaging/tests: 164 OK x3
not verified: GUI by eye (themes, packs button, auto pack check, U-023 key hint, favicon in tab), e2e desktop/hardware tests, N15
note: assemble_packs.py còn cảnh báo \L; thư mục %LOCALAPPDATA%\LiveTranslate\webview2 mới xuất hiện (chủ dự án quyết)
```
