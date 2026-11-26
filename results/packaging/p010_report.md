# Báo cáo P-010 — bộ cài phát hành 5.0.0 (wave 92, cục bộ, một làn)

Không `git add/commit/push`, không worktree, không ghi đè log, không xóa bản dựng cũ, không tắt diệt virus, không ký số. Chỉ ghi `packaging/p010_*.py` (2 script mới), `results/packaging/p010_*`, `E:\LiveTranslate_build\p010\`.

## Kết luận

- Bộ cài 5.0.0 dựng xong, **2 205 874 345 B (2,21 GB) ≤ 2,5 GB**; kiểm sạch đạt; notices `unresolved` rỗng.
- Cài ×5: **5/5 PASSED, 82 OK / 0 FAIL, lần đầu (ngay sau dựng) sạch.** N4 không tái hiện.
- Kiểm khói app ở mức **engine của bản đã cài (HTTP)**: đạt. Kiểm khói **bằng mắt** (cửa sổ desktop, Sáng/Tối/Theo Windows, nút "Mở trang Gói ngôn ngữ", tự kiểm gói khi mở) **chưa làm**: yêu cầu cấp quyền điều khiển cửa sổ Live Translate bị người dùng từ chối, tôi không thử lại.
- Cài đè 4.0.1 → 5.0.0: đạt. Gỡ cài: đạt (xem lưu ý chế độ giữ dữ liệu).
- `packaging/tests`: **159 OK ×3** (mốc 159).

## 1. Phiên bản 5.0.0

Chủ dự án đổi `engine/configs/engine.toml` `app_version = "5.0.0"` ở commit `d4c3ac1` (`CAC: app_version 5.0.0`), ngoài làn của tôi nên tôi đã dừng và hỏi trước. Nơi đọc: `build_installer.read_app_version`. Đã thấy 5.0.0 ở: `BUILD_INFO.json` (`app_version`), tiêu đề `THIRD_PARTY_NOTICES.txt` ("Live Translate 5.0.0"), Inno (`AppVersion`, `VersionInfoVersion`) và mục gỡ cài trong registry ("Live Translate 5.0.0" trước khi gỡ), `BUILD_INFO.json` cài đặt (`5.0.0`), tham số `app_version` của engine (assess_machine, translate_live). `ui/package.json` ghi `0.1.0` (không phải số hiển thị của sản phẩm; **chưa kiểm** cửa sổ hoặc trang Cài đặt có hiện số phiên bản hay không). Không có test phủ `app_version` thật (test dùng "0.1.0"), nên không có phép cắn.

## 2. Dựng `--release` (`p010_build_log.txt`)

- Lệnh: `build_installer.py --release --out E:\LiveTranslate_build\p010 --packs-dir E:\LiveTranslate_models\packs_release_v5`; cây sạch (`dirty_tree false`); 183,6 s.
- Commit `d4c3ac1184b831038a19245d92c4020728926d5f`. Bộ cài `E:\LiveTranslate_build\p010\LiveTranslate-Setup-d4c3ac1-20261126.exe`, mtime 17:05:05.
- **Kích thước 2 205 874 345 B**; **SHA-256 `63beda47c4c570407a25d269375fc8cde678f5b77d6c086d16732b6a0cb7b8d1`**.
- `BUILD_INFO`: `git_head` như trên; `release true`; `ui_release_rebuild true` (npm ci + npm run build thật, node v24.14.1, npm 11.11.0); `ui_dist_tree_sha256 e55c1dfe6a232e4b699c291ae77f2f6baa8c5f8e19c2f5fc445c236a1bb79d0b` (3 tệp, 499 783 B), `ui_dist_index_sha256 fa18e6f4…8949b`, `ui_source_commit 6217314b…`; `exe_sha256`: LiveTranslate.exe `a852de6e…8736`, engine.exe `207b7566…5229`; PyInstaller 6.22.3 onedir; Inno Setup 7; bootstrapper WebView2 `fc2972da…22e` (chữ ký Microsoft hợp lệ); `app_bytes` 234 998 136; `space_need_mb` app 275 / temp 2092 / data 2380.
- Gói: 11 gói `packs_release_v5` (băm trong `BUILD_INFO.packs`, khớp `p009_packs_sha256.txt`).
- Kiểm sạch: `forbidden_found 0` (không torch/whisper/nvidia/cuda/huggingface_hub), `onnxruntime_dll_count 2` (sherpa + pip), `tokenizers_present true`, DLL VC++ ×3 đều từ System32 v14.52.37025.0, PYZ quét 1248 mô-đun.
- Notices: 37 pip, 3 npm, 11 gói; `unresolved: []`. So với 4.0.1 (`p010_notices_diff.txt`): thêm 9 (asr-de-fastconformer, mt-opus-de-en, mt-opus-en-de, punct-horizon-small, flatbuffers, onnxruntime, packaging, protobuf, tokenizers), bớt 0, đổi phiên bản 0, đổi giấy phép 0. Trùng danh sách P-009.

## 3. Kiểm khói app trên bản đã cài (engine.exe đã cài, chế độ web, trên **bản sao** dữ liệu; `LOCALAPPDATA` trỏ thư mục mồi)

Cách làm: cài 5.0.0 vào `E:\LiveTranslate_build\p010\app_smoke\{app,data}` (cài im lặng, 30 s, 11 gói), `packaging/p010_app_smoke.py`. Dữ liệu thử: clip dev vi/en (`v5dev-*-longform-v3`) và mẫu tiếng Đức của chính mô hình (`de-german.wav`, không dùng bộ `v5chk` đã khóa). `log_text` bật trên dữ liệu thử vứt đi.

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| assess_machine (hiệu chuẩn) trên bản cài | 200, tier `recommended`, 86 s | `p010_app_prepare_*.json` |
| Một chiều vi→en (45 s, `oneway`) | `source_ended`, 8 final / 8 dịch, `chunks_dropped 0` | `p010_app_oneway_20261126_173138.json` |
| `pack_loaded` gói `punct` | có (`punct-horizon-small@1.0.0`) | cùng tệp |
| `sentence_committed` | 8 (có `mark=.`), `punct_applied` 92 | cùng tệp |
| Phụ đề có dấu câu | có (câu kết thúc bằng dấu chấm, viết hoa đầu câu, ví dụ vi: "Nền ẩm thực của Maak … thịt h…", en: "The cuisine of Maak is similar…") | `final_texts` trong JSON |
| Hội thoại 3 làn vi→en, en→vi, de→en (130 s, đổi làn qua `POST /session/lane` lúc 62 s và 122 s) | `source_ended`, 20 final / 20 dịch, `chunks_dropped 0`, `lane_switched` ×2, gói nạp: envit5, asr-vi, punct, mt-opus-de-en, asr-en, asr-de | `p010_app_lanes3_20261126_173632.json` |
| Làn de | đã nghe: "Glück hat, kann eine einzelne Phantasie eine Million Realitäten völlig verwandeln." → "Fortunately, a single imagination can completely transform a million realities." (dấu câu, ä đúng). Hai đoạn de đầu rơi vào làn en vì chuyển làn muộn vài giây ở bước thử, không phải lỗi sản phẩm | cùng tệp; thêm một phiên de riêng sau cài đè (mục 5) |
| **RAM đỉnh phiên 3 làn** | working set **2304,4 MB**, commit **4894,7 MB** (cả cây tiến trình engine) | cùng tệp |
| Gói ASR hỏng (ghi đè `asr-vi-zipformer/encoder.onnx` bằng dữ liệu ngẫu nhiên cùng cỡ, trên bản sao `data_b_asr`) | `POST /session/start` → **422 `ERR_PACK_INVALID`** ("pack cannot be used for recognition", "cannot load model: RuntimeError") | `p010_app_brokenasr_20261126_173234.json` |
| Gói `punct` hỏng (ghi đè `model.onnx`, bản sao `data_c_punct`) | phiên **mở được** và chạy hết (10 final / 10 dịch), có `pack_load_failed` (`punct-horizon-small@1.0.0;… InvalidProtobuf`), **không có** `sentence_committed` và `punct_applied` | `p010_app_brokenpunct_20261126_173236.json` |
| Cửa sổ desktop (pywebview/WebView2) | cửa sổ "Live Translate" hiện ra từ `LiveTranslate.exe` đã cài (tiến trình thấy tiêu đề), đóng bằng `CloseMainWindow` không còn tiến trình. Các phép kiểm sâu hơn (GET / 200, /settings 401, WM_CLOSE thoát 0, không tiến trình mồ côi) do `smoke_installer` làm 5 lần: PASSED | `p010_smoke_installer_*.txt` |

Lần chạy `lanes3` đầu tiên (`…_173350.json`) chưa có bước đổi làn nên chỉ làn vi nghe (tiếng en/de bị nhận dạng bằng mô hình vi); giữ làm bằng chứng, **không** dùng làm kết quả.

**Chưa kiểm (cần mắt và quyền điều khiển cửa sổ, bị từ chối):** hình dạng cửa sổ desktop khi có phiên; chuyển Sáng / Tối / Theo Windows trên giao diện; nút "Mở trang Gói ngôn ngữ" hiện khi gặp `ERR_PACK_INVALID` (việc chuyển từ U-022); tự kiểm gói chạy khi mở app (chỉ có thể kiểm bằng giao diện); nút/trang số phiên bản; `engine/tests/e2e/test_e2e_desktop.py` (`LT_DESKTOP_E2E=1`, chạy trên mã nguồn, không phải trên bản cài) và 2 test `LT_HARDWARE_TESTS=1` chưa chạy. Phía engine của `ui_theme`: bản cài trả `ui_theme: "system"` mặc định (mục 5).

## 4. Cài ×5 (`smoke_installer.py installer`, mỗi lần `--work` mới)

| Lần | Bắt đầu → kết thúc | Kết quả |
|---|---|---|
| 1 (ngay sau dựng) | 17:05:46 → 17:08:52 | PASSED, 82 OK / 0 FAIL |
| 2 | 17:08:52 → 17:11:52 | PASSED, 82/0 |
| 3 | 17:11:52 → 17:14:52 | PASSED, 82/0 |
| 4 | 17:14:52 → 17:17:53 | PASSED, 82/0 |
| 5 | 17:17:53 → 17:20:53 | PASSED, 82/0 |

(`p010_smoke_installer_{1..5}.txt`, `p010_smoke_{start,end}_N.txt`; kết quả JSON ở `E:\LiveTranslate_build\p010\smoke_runN\`.) Không lần nào hỏng, nên không có nhật ký Inno của lần hỏng. Bộ smoke gồm cả cài đè cùng phiên (5.0.0 đè 5.0.0, dữ liệu giữ nguyên từng byte), gỡ cài `/KEEPDATA`, gỡ cài xóa dữ liệu, và ca C2.

Ghi chú vận hành: lần đầu tôi chạy bộ cài từ Git Bash; MSYS đổi `/VERYSILENT` … thành đường dẫn nên Setup mở cửa sổ hướng dẫn và đứng chờ (log đứng ở 17:23:09). Đó là lỗi cách gọi của tôi, không phải lỗi sản phẩm; tôi dừng đúng hai tiến trình Setup do mình mở (chưa cài gì), giữ log là `app_smoke\setup_aborted_gitbash_args.log`, rồi chạy lại bằng PowerShell (exit 0, 30 s).

## 5. Cài đè 4.0.1 → 5.0.0 (`E:\LiveTranslate_build\p010\upgrade`)

1. Cài `LiveTranslate-Setup-9f9f53e-20261119-2.exe` (4.0.1, 23 s; 7 gói: asr-en, asr-ru, asr-vi, mt-envit5, mt-opus-en-ru, mt-opus-ru-en, vad). Engine 4.0.1: assess 85,9 s; `PUT /settings` đổi `subtitle_theme=dark`, `subtitle_font_scale=1.5`, `show_source_line=false`; phiên vi→en 10/10 (`p010_upgrade_before_401.json`).
2. Cài 5.0.0 đè (25 s, exit 0): `BUILD_INFO` cài là 5.0.0; gói cũ còn; 4 gói mới vào đúng chỗ (asr-de-fastconformer, mt-opus-de-en, mt-opus-en-de, punct-horizon-small). `settings.json` trên đĩa còn nguyên tới khi engine 5.0.0 chạy.
3. Engine 5.0.0 trên dữ liệu cũ (`p010_upgrade_after_500.json`): cả 12 khóa cũ giữ đúng giá trị (gồm `subtitle_theme: "dark"`, tức `subtitle_theme` cũ không làm hỏng gì); khóa mới thêm duy nhất `ui_theme: "system"`; assess lại 86,1 s (dấu vân tay gói đổi); phiên vi→en 8/8 có `punct`; phiên de→en riêng 1/1, ra "Wenn man Glück hat, … völlig verwandeln." → bản dịch tiếng Anh.

## 6. Gỡ cài

- Gỡ bằng `unins000.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART` trên cả hai cài đặt thử (upgrade và app_smoke): exit 0, thư mục ứng dụng bị xóa, mục "Live Translate" trong registry biến mất, không còn lối tắt Start Menu và Desktop, không còn tiến trình từ `p010`.
- **Lưu ý chế độ dữ liệu:** thư mục dữ liệu do bộ cài tạo (marker `created_by_installer=1`) nên gỡ im lặng **không** có `/KEEPDATA` đã xóa luôn dữ liệu của hai bản thử (chỉ là dữ liệu thử; bản sao `work\data_a`, `data_b_asr`, `data_c_punct` không bị ảnh hưởng, các JSON kết quả đã sao vào `results/packaging/`). Đây là hành vi thiết kế mà `smoke_installer` kiểm (xóa dữ liệu mặc định, `/KEEPDATA` giữ nguyên byte, 5/5 lần PASSED); tôi **không** chạy riêng ca `/KEEPDATA` ngoài bộ smoke trong phiên này.

## 7. Test

`py -3.11 -m unittest discover -s packaging/tests` ×3 sau lần sửa cuối của script (`p010_unittest_{1,2,3}.txt`; 159 test, OK; 23,5 / 23,3 / 23,4 s). Hai script mới `p010_app_smoke.py`, `p010_upgrade_check.py` là công cụ chạy tay, chưa có test đơn vị.

## mtime

Bộ cài 17:05:05 · `packaging/p010_app_smoke.py` 17:36:32 · `packaging/p010_upgrade_check.py` 17:44:57 · `p010_unittest_3.txt` 17:52:00 (26/11/2026). Test chạy sau lần sửa cuối của mọi tệp `packaging/`.

## Chưa kiểm

- Mọi phép kiểm bằng mắt trên giao diện (mục 3, cuối) — cần chủ dự án (nghiệm thu đợt 93) hoặc cấp quyền điều khiển cửa sổ.
- `/KEEPDATA` riêng lẻ trong phiên này (chỉ có ở bộ smoke).
- Ngưỡng Bảng 7.2 trên máy tối thiểu (N15, ITM).
- Số phiên bản hiển thị trong giao diện.
- Phiên micro thật (không có phiên micro; chỉ phát lại tệp).
- Chưa ký số (giới hạn đã biết).

## Khối checkpoint

```
session: P-010 (wave 92), packaging, local
head: d4c3ac1184b831038a19245d92c4020728926d5f (cây sạch trước dựng; nay thêm tệp chưa theo dõi: packaging/p010_*.py, results/packaging/p010_*)
installer: E:\LiveTranslate_build\p010\LiveTranslate-Setup-d4c3ac1-20261126.exe  2205874345 B  sha256 63beda47c4c570407a25d269375fc8cde678f5b77d6c086d16732b6a0cb7b8d1
smoke_installer x5: 5/5 PASSED (82 OK / 0 FAIL)
app smoke (engine, installed): oneway PASS, lanes3+de PASS (RAM ws 2304 MB / commit 4895 MB), ERR_PACK_INVALID PASS, punct-broken PASS
upgrade 4.0.1->5.0.0: PASS; uninstall: PASS (data-delete mode)
packaging/tests: 159 OK x3
not verified: GUI by eye (themes, packs button, auto pack check), version display in UI, /KEEPDATA standalone, N15
```
