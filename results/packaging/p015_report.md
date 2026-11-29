# Báo cáo P-015 (wave 99)

> Phần đầu của tệp này viết lúc dừng lần 1 (kết luận "D19 không đạt" bị Orchestrator bác bỏ, xem mục "D19: decision"). Phần tiếp tục sau quyết định nằm ở cuối tệp.

Không sửa mã, không `git add/commit/push`, không xóa bản dựng cũ, không ghi đè log, không kill tiến trình theo tên. HEAD `a96f555`, cây sạch khi dựng.

## Đã làm

- **Dựng `--release`** (`p015_build_log_2.txt`, 208,5 s; lần đầu `p015_build_log.txt` bị từ chối vì tôi tạo sẵn `p015\screens`, giữ log, tạo lại thư mục rồi dựng lại):
  - `E:\LiveTranslate_build\p015\LiveTranslate-Setup-a96f555-20261129.exe`, **2 205 968 052 B** (2,21 GB), **SHA-256 `c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6`**.
  - `BUILD_INFO` (`p015_BUILD_INFO.json`): commit `a96f555c…`, `dirty_tree false`, 106 tệp nguồn.
  - Băm `ui/dist` (phương pháp của script dựng): tree `622359df5e52f8fed3e548509e2235a2ce5cc7bb83f5dca1e4dff8e50cccba2e`, 5 tệp, 549 562 B. **Khác** `e7b5eb23…` mong đợi (phương pháp băm của U-026 khác; ghi lại, không coi là lỗi).
  - Kiểm sạch: 0 forbidden, `onnxruntime.dll` ×2, `tokenizers`, DLL VC++ ×4 hợp lệ. Notices: `unresolved: 0`; `fc` với P-012: **không khác**.
- **Ảnh trình cài** (ngoài kho, `E:\LiveTranslate_build\p015\screens\`): `1_welcome.png`, `2_installing.png`, `3_finished.png`. Cả ba trang có logo, không có hộp/đĩa CD mặc định; câu chào nêu Vietnamese, English, Russian and German; không còn "Click Next to install." (còn "Click Next to continue, or Cancel to exit Setup." của Inno).
- **Cài ×5**: 5/5 PASSED (`p015_smoke_installer_{1..5}.txt`; lần 1 ngay sau dựng, 09:10–09:26).
- **Kiểm khói app bằng engine đã cài, `--prefix p015`** (`p015_app_*`): assess 86,9 s `recommended`; vi→en 8/8 có `punct`, `sentence_committed` 8; `ERR_PACK_INVALID` 422; punct hỏng thì phiên vẫn chạy (10/10, có `pack_load_failed`); 3 làn có de: 21/21 dịch, `chunks_dropped 0`, `lane_switched` ×2. **RAM đỉnh 3 làn: working set 2453,1 MB, commit 5045,9 MB** (P-012: 2304,0 / 4893,5, tăng khoảng +149 / +152 MB; chưa tìm nguyên nhân).
- Cửa sổ app desktop mở được trên bản cài; logo ở thanh điều hướng thấy được ở chế độ tối (`10_app_default.png`).

## D19 trên bản cài — kết luận lúc dừng lần 1 (đã bị thay bằng "D19: decision" bên dưới)

Clip của `lanes3`: vi cắt 60 s, en 45,8 s, de 6,374 s ×3; clip bắt đầu ở 0 / 61,0 / 107,8 / 115,17 / 122,55 s. Kịch bản sẵn có (`p010_app_smoke.py`) thăm dò mỗi 1 s và đặt lệnh ở 61,5 và 122,5 s, nên không thể đặt lệnh 300–500 ms sau clip. Tôi **không sửa kịch bản trong kho**; dùng trình điều khiển tạm ngoài kho (`scratchpad\d19_installed.py`, gọi `p010_app_smoke` chỉ đọc), gửi lệnh với độ chính xác khoảng 20 ms. Phép đo độ trễ thật lấy từ nhật ký: âm thanh đi trước `began` khoảng 0,3 s, nên cần `D19_DELAY=0.7`.

- Lần 1 (`D19_DELAY=0.4`, `p015_d19_installed_20261129_094014.json`): lệnh rơi khoảng 100 ms sau khi clip bắt đầu (không đúng cửa sổ 300–500 ms); giữ lại làm bằng chứng hiệu chỉnh.
- Lần 2 (`D19_DELAY=0.7`, `p015_d19_installed_20261129_094247.json`, log `p015_d19_installed_run2.log`): lệnh chuyển en lúc stream 61,42 s (**+419 ms** sau clip), chuyển de lúc 108,2 s (**+402 ms**), đều trong cửa sổ.
  - **Làn 2 (en): đạt.** Câu đầu "Eventually, wooden wheels were replaced by iron wheels." xuất hiện đủ ở làn 2 (khớp reference).
  - **Làn 3 (de): không đạt.** Làn 3 chốt "Glück hat, kann eine einzelne Phantasie eine Million Realitäten völlig verwandeln." (mất "Wenn man"); hai từ đầu rơi vào **làn cũ** (làn 2, en) và ra "Ben Mangluka" (đoạn 17). Cùng clip ở lần lặp thứ hai (vào hẳn làn 3) ra đủ "Wenn man Glück hat…".
- Chỉ chạy một lần mỗi mức trễ; chưa biết độ biến thiên. Báo cáo E-034 chỉ ra phần từ mất trung vị 0 ở Δ300–500 với clip khác nhau; kết quả ở đây là một mẫu, không phải thống kê.

Theo plan: lỗi sản phẩm hoặc cần sửa mã thì dừng và báo. Chưa rõ cách xử lý (đo thêm hay giữ làm giới hạn đã biết: E-034 ghi từ đến làn cũ trước lệnh vẫn ở làn cũ). Quyết định thuộc Orchestrator.

## Chưa làm (vì dừng)

- Biểu tượng (bảng P-012 bước 2) và so băm với `livetranslate.ico`.
- Logo thanh điều hướng chế độ sáng, và ảnh chế độ tối nằm trong `screens\`; chưa chụp chế độ sáng.
- Cài đè từ 4.0.1 và từ P-012 `593c16c`; gỡ cài (và `/KEEPDATA`); `packaging/tests` trên HEAD.
- Kiểm bằng mắt người: các mục "chưa kiểm" của P-012 vẫn còn.

## Việc ngoài kế hoạch cần biết

- Tôi chạy trình cài tương tác (cho ảnh) vào `E:\LiveTranslate_build\p015\wizard_run\{app,data}`, rồi mở `LiveTranslate.exe` từ đó. Ứng dụng dùng **thư mục dữ liệu thật** `%LOCALAPPDATA%\LiveTranslate` (không phải `/DataRoot`): sinh thêm `logs\engine-20261129T022939Z-34004.jsonl` và tệp `webview2\`; `settings.json` và `packs` không đổi. Giống ghi chú P-012. Tôi đã đóng cửa sổ bằng `CloseMainWindow` trên đúng PID.
- Bản cài thử `wizard_run` và `app_smoke` đang nằm trên máy: mục gỡ cài đăng ký hiện chỉ trỏ tới `E:\LiveTranslate_build\p015\app_smoke\app` (cài sau); `wizard_run\app` là thư mục mồ côi chưa gỡ. Chưa gỡ cả hai.
- Thao tác Enter thừa khi chụp ảnh làm hiện hộp "Exit Setup"; tôi bấm "No" bằng chuột, cài tiếp bình thường.

## Khối checkpoint

```
session: P-015 (wave 99), packaging, local — STOPPED (D19 de lane)
head: a96f555 (clean); only results/packaging/p015_* added
installer: E:\LiveTranslate_build\p015\LiveTranslate-Setup-a96f555-20261129.exe 2205968052 B sha256 c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6
build clean/notices: OK, unresolved 0, notices diff vs P-012 empty; ui/dist tree 622359df… (differs from e7b5eb23…, method differs)
wizard screenshots: logo on welcome/installing/finished, 4 languages, no "Click Next to install."
smoke_installer x5: 5/5 PASSED
app smoke (engine, installed): PASS; 3-lane RAM ws 2453.1 / commit 5045.9 MB
D19 installed: en lane OK, de lane FAIL ("Wenn man" lost to old lane at +402 ms)
not done: icon table, light-mode nav logo, upgrades (4.0.1, 593c16c), uninstall, packaging/tests
```


## D19: decision (Orchestrator, sau lần dừng đầu)

**D19-installed: pre-roll active: PASS; timing of driver: not reliable.**

Orchestrator quyết: không phải lỗi sản phẩm. Phân tích từ nhật ký engine `s20261129T024032-e957.jsonl`:
- `speech_start` của làn 3 (stream 108106) ghi đúng lúc lệnh chuyển làn và nằm **trước** nó, nên bộ đệm trước hoạt động trên bản cài.
- Làn 2 nghe thấy tiếng nói từ 107898. Bộ đệm 600 ms chạm tới 107898 sẽ khiến làn 3 cũng bắt đầu ở đó. Làn 3 bắt đầu ở 108106 nghĩa là lệnh thật sự rơi vào khoảng stream 108,7 s, tức khoảng 0,8 s sau lúc tiếng nói bắt đầu. Ước lượng độ lệch đồng hồ 0,3 s của tôi (lấy từ lần 1) sai.
- Mất quá 600 ms là giới hạn thiết kế.
Trình điều khiển tạm (`d19_installed.py`) nằm ngoài kho và không vào kho; thời điểm gửi lệnh của nó không đáng tin, nên không dùng số +402/+419 ms làm bằng chứng.


## Phần tiếp tục sau quyết định D19 (29/11, không đổi mã)

### Bảng biểu tượng (`p015_icon_static.txt`, `p015_icon_after_upgrade_b.txt`)
Cách đo như P-012: `PrivateExtractIcons` ở 16/32/48/256, băm PNG của bitmap, so với `.plans/v5/brand/livetranslate.ico`. Đối chứng: bộ cài cũ `d4c3ac1` không khớp ở cả 4 cỡ.

| Chỗ | Kết quả | Ghi chú |
|---|---|---|
| `LiveTranslate-Setup-a96f555-*.exe` | Đạt | khớp 4 cỡ |
| `LiveTranslate.exe`, `engine.exe`, `unins000.exe` (bản cài) | Đạt | khớp 4 cỡ |
| Lối tắt Start Menu | Đạt | `IconLocation` = `{app}\LiveTranslate.exe,0` (P-014) |
| Lối tắt Desktop | Đạt | cùng cách; Desktop bị OneDrive chuyển hướng, lần quét đầu bỏ sót rồi tìm lại |
| Settings → Apps (`DisplayIcon`) | Đạt | `{app}\LiveTranslate.exe` |
| Sau cài đè (b): ba exe, lối tắt, `DisplayIcon` | Đạt | |
| Thanh tác vụ / góc cửa sổ app (`WM_GETICON`) | **Chưa kiểm** | không mở `LiveTranslate.exe` đã cài (quy tắc 6) |
| Tab trình duyệt (favicon) | Chưa kiểm lại | `ui/dist` có 5 tệp; chỉ thấy tab "Live Translate" |

### Logo thanh điều hướng
Chế độ tối: `screens\10_app_default.png` (cửa sổ desktop lần mở tay đầu, xem phần trên). Chế độ sáng: `screens\11_nav_light.jpg`, `12_nav_light_zoom.png` (logo xanh), chụp từ `engine.exe` đã cài chạy chế độ web với `--data-root` thử và `LOCALAPPDATA` giả, `ui_theme=light` đặt qua `PUT /settings` trên dữ liệu thử. Engine đó đã dừng bằng đúng PID.

### Cài đè (`p015_upgrade_steps.txt`, `p015_upgrade_{a,b}_{before,after}.json`)
- **(a) từ 4.0.1:** cài đè exit 0; 12 khóa cài đặt cũ giữ nguyên, khóa thêm duy nhất `ui_theme: "system"`; `subtitle_theme` cũ không làm hỏng gì; 11 gói (có de, punct); assess 86,2 s; phiên vi→en 8/8 có `punct`; phiên de 1/1. **Đạt.**
- **(b) từ P-012 `593c16c`:** cài đè exit 0 (`BUILD_INFO` = `a96f555`); 13 khóa cài đặt giữ nguyên, không khóa mới; 11 gói; assess 0,5 s (dấu vân tay gói không đổi); phiên vi→en 8/8; de 1/1; biểu tượng đúng. **Đạt.**
- Chưa chụp trang trình cài khi cài đè bằng mắt (cài đè chạy im lặng); logo trình cài thấy ở lần cài mới (ảnh phần trên).

### Gỡ cài
- `app_smoke` (đã đăng ký): gỡ mặc định exit 0, app và dữ liệu thử biến mất.
- Ca (a): gỡ mặc định exit 0.
- Ca (b) `/KEEPDATA`: exit 0; thư mục app biến mất; mục registry hết; lối tắt Start Menu và Desktop hết; **dữ liệu giữ nguyên: 93 tệp, 2 180 770 551 B trước và sau** (`E:\LiveTranslate_build\p015\upgrade_b\data`).
- Không xóa tay gì. **Thư mục mồ côi `E:\LiveTranslate_build\p015\wizard_run\app` (cùng `wizard_run\data`) còn đó, báo cáo, không xóa.**
- Hai tiến trình Setup của lần chạy trình cài tương tác (PID 23096 và `.tmp` 12268, từ 09:26) còn sống vì trang "Completing" chưa được đóng (Enter của tôi không bấm Finish); đã dừng đúng hai PID đó. Sau đó không còn tiến trình nào từ `p015\`; không còn bản đăng ký nào.
- Thư mục dữ liệu thật: `settings.json` mtime 28/11 09:56, không đổi bởi phiên này (chỉ `logs` và `webview2` có tệp mới từ lần mở tay, đã nêu).

### `packaging/tests` trên HEAD (không sửa gì)
`p015_unittest.txt`: **Ran 183 tests, OK** (29,9 s, 10:04:54), khớp mốc P-014.

### RAM 3 làn so với P-012
Working set 2453,1 MB / commit 5045,9 MB so với P-012 2304,0 / 4893,5 MB (khoảng +149 / +152 MB). **Chưa giải thích; nằm trong dao động giữa các lần chạy nhưng dao động đó chưa được đo.** Không tìm được nguyên nhân từ nhật ký và không chạy thêm gì mới. (Ghi chú: phiên này có 21 đoạn so với 18 của P-012, khác lịch chuyển làn của harness; chưa kiểm là có liên quan.)

### Chưa kiểm
- `WM_GETICON` của cửa sổ app và thanh tác vụ; favicon trong tab thật; mọi phép kiểm bằng mắt người trên giao diện của P-012.
- Hành vi chuyển làn trên bản cài với micro thật; D19 chỉ được ghi nhận "pre-roll active: PASS" theo phân tích của Orchestrator, thời điểm lệnh của trình điều khiển tạm không đáng tin.
- Ngưỡng Bảng 7.2 trên máy tối thiểu (ITM); chưa ký số.

### Khối checkpoint cuối
```
session: P-015 (wave 99), packaging, local — finished after D19 decision
head: a96f555 (clean; only results/packaging/p015_* added); installer sha256 c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6, 2205968052 B
icons: all exe + shortcuts + DisplayIcon = logo (4 sizes); window/taskbar icon not checked
nav logo: dark + light captured (outside repo)
smoke_installer x5: 5/5 PASSED; app smoke (engine): PASS; D19 installed: pre-roll active PASS (driver timing unreliable)
upgrade (a) 4.0.1 PASS, (b) 593c16c PASS; uninstall default + /KEEPDATA PASS (93 files kept)
packaging/tests: 183 OK
RAM 3 lanes +~150 MB vs P-012: not explained
orphan: wizard_run\app (+data) left, not deleted
```
