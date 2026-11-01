# P-002 — báo cáo (coding-agent, 31/10/2026)

**Kết luận:** bộ cài `LiveTranslate-Setup-4f5c3eb-dirty-20261031.exe` (1 069 542 865 byte) dựng được và cài thử tự động đạt 56/56 kiểm tra; unittest 79 test xanh ×3, 20/20 phép cắn bị bắt. Bản này `dirty_tree: true`, `source_mode: head`, ui/dist dùng lại (`--reuse-ui-dist`): **không phải bản giao**.

## Tệp
Tạo: `packaging/build_installer.py`, `installer_logic.py`, `launcher_desktop.py`, `pip_license_dump.py`, `smoke_installer.py`, `installer/LiveTranslate.iss`, `tests/test_installer_logic.py`, `results/packaging/p002_report.md`, `p002_mutations.json`.
Sửa: `engine.spec` (thêm `LiveTranslate.exe` console=False, cùng một Analysis và một `_internal`; ẩn import pywebview/pythonnet/clr_loader/`main`), `build_portable.py` (`step_source` nhận `calibration_dir`, tên clip đọc từ `translate_live/configs.toml`, SHA-256 clip vào BUILD_INFO), `build_guard.py` (`stage` vào `CLEAN_DIRS`, `SCRIPT_VERSION` P-002). Không xóa tệp nào. `launcher_desktop.py` thêm `--mode desktop` khi dòng lệnh không có `--mode` (main.py mặc định `web`, engine/ không được sửa).

## Lệnh và kết quả thật
```
py -3.11 -m unittest discover packaging\tests                      # ×3: Ran 79 tests ... OK
py -3.11 packaging\build_installer.py --from-head --reuse-ui-dist  # exit 0, 180,2 s tổng, ISCC 65,2 s
py -3.11 packaging\smoke_installer.py app --app-dir ...\dist\engine   # smoke app PASSED (10 kiểm tra)
py -3.11 packaging\smoke_installer.py installer --installer ...exe    # smoke installer PASSED (56 OK, 0 FAIL)
```
Nhật ký ngoài kho: `E:\LiveTranslate_build\p002_build3.log`, `p002_installer_smoke.log`; kết quả JSON `p002_smoke_work\smoke_installer_results.json`.

## Bộ cài
- Kích thước 1 069 542 865 B; SHA-256 `7c8431d0bec6d048471652b4ea95de96d3c71d25c7538316b8c713915e3ecf1a`. Cây chương trình 179 017 054 B. Inno Setup 7.1.1 (ISCC báo file version `0.0.0.0`, tên phiên bản lấy từ log setup).
- Gói (SHA-256 đầy đủ trong `BUILD_INFO.json`): asr-en-parakeet 661 193 581 B (`4eb1210e…`), asr-vi-zipformer 77 091 093 B (`67ec3717…`), mt-envit5 277 709 435 B (`502c83e1…`), vad-silero 645 493 B (`7ce8f6f8…`).
- `LiveTranslate.exe` `c42ecb10…`, `engine.exe` `2ae69a90…`. DLL VC++: MSVCP140 14.52.37025.0 (System32), VCRUNTIME140/140_1 14.38.33126.1 (Python dựng); một nguồn hợp lệ, qua kiểm P-001b.
- `cal_vi.wav` (`ff0c28ad…`) và `cal_en.wav` (`113cc674…`), mỗi clip 13,0 s, **có trong bộ cài** (`_internal\calibration`). Đổi giọng: thay tệp trong `engine\calibration` hoặc `--calibration-dir <thư mục>` rồi dựng lại; tên lấy từ `translate_live/configs.toml`.
- Nén: ứng dụng `lzma2/max` solid; gói `nocompression`. Đo lát cắt 24 MB bằng lzma preset 1: asr-en 0,75, asr-vi 0,80, mt 0,92, vad 0,86 so với gốc, tức nén thêm được khoảng 8-25 %, nhưng chưa dựng thử biến thể nén gói (dựng thêm vài phút, giải nén chậm hơn). **Quyết định giữ không nén gói; chưa đo bộ cài nén.** Ghi cho Orchestrator.
- Giới hạn 2 GB của ISCC: bộ cài 1,07 GB, chưa chạm.

## Bảng cài thử (thư mục có dấu: `…\Thư mục cài thử\Live Translate`, data `…\dữ liệu thử\Live Translate dữ liệu`)
| Bước | Kết quả |
|---|---|
| Cài lần 1 (`/VERYSILENT /DIR /DataRoot`) | mã 0, 127,9 s (gồm nạp 4 gói ~16 s/gói) |
| Thư mục cài sau | `BUILD_INFO.json LiveTranslate.exe THIRD_PARTY_NOTICES.txt _internal data_root.txt engine.exe ui unins000.dat unins000.exe`; không có `data`, `run_web.cmd`, README thử |
| data_root sau | `.lt_data_root logs packs` (4 gói nạp); registry gỡ cài đặt có; 3 lối tắt có (Start, Giấy phép, Desktop) |
| Mở từ lối tắt | cửa sổ hiện, `GET /` 200, `/settings` 401, WM_CLOSE thoát 0, không tiến trình mồ côi; replay vi→en trên gói đã cài, data_root có dấu: 2 câu dịch |
| Cài đè lần 2 | mã 0, 56,1 s; data_root **giống từng byte** (băm cây), sentinel còn, cả 4 gói bị bỏ qua vì đã đúng phiên bản |
| Gỡ `/KEEPDATA` | thư mục cài mất hoàn toàn; data_root giữ nguyên; khóa Registry và 3 lối tắt mất |
| Cài lại → gỡ (xóa dữ liệu) | bỏ qua 4 gói đã có; sau gỡ data_root mất, thư mục cha của hai thư mục thử còn; `%LOCALAPPDATA%\LiveTranslate` thật không đổi |

Cách xử lý nâng cấp (Việc 3.4): `import-pack` thay gói cùng mã; bộ cài đọc `packs\<id>\manifest.json` và bỏ qua gói đã đúng `pack_id`+`version` (nhanh, không chép đè); không kiểm lại toàn vẹn nội dung gói đã có.

## WebView2 (Việc 4)
Registry EdgeUpdate (HKLM32/HKLM64/HKCU) được kiểm chỉ đọc. Thiếu: chạy `MicrosoftEdgeWebview2Setup.exe /silent /install` ẩn; lỗi/không mạng không chặn cài, ứng dụng lùi về `web` (E-010). Bootstrapper: link `https://go.microsoft.com/fwlink/p/?LinkId=2124703` (tải lúc dựng, 1 888 976 B, SHA-256 `00c6e5a7…`, chữ ký Valid, Microsoft Corporation), nằm trong bộ cài. Máy thử có sẵn WebView2 nên log ghi "no bootstrapper run". Bản Standalone ~170 MB không đóng gói (lựa chọn sau).

## THIRD_PARTY_NOTICES
32 gói pip (phụ thuộc kéo theo của `engine/requirements.txt`), 3 gói npm chạy, 4 gói mô hình (giấy phép và văn bản nguyên văn từ manifest/tệp trong zip), 4 thành phần runtime. **Không tra được:** `pip clr_loader: license` (siêu dữ liệu đã cài không có trường giấy phép; `e010_licenses.md` ghi MIT nhưng tôi không chép sang để khỏi đoán). Lối tắt "Live Translate - Giấy phép" mở tệp này.

## Khác biệt Inno Setup 7.1.1 so với kiến thức Inno 6
Không giải nén được `ISetup.chm` (`hh.exe -decompile` không ra tệp), nên xác minh bằng trình biên dịch và các ví dụ kèm bản cài. Mọi chỉ thị dùng đều biên dịch: `PrivilegesRequired=lowest`, `DisableDirPage/ProgramGroupPage/ReadyPage/WelcomePage=…`, `CloseApplications`, `ArchitecturesAllowed=x64compatible`, `Compression=lzma2/max`, `GetSpaceOnDisk64`, `StringSplit`, `SaveStringsToUTF8File`. Khác biệt gặp: cờ dòng lệnh ISCC dạng `-q` (không `/Q` khi qua shell kiểu Git Bash); không có `Vietnamese.isl` đi kèm (chuỗi hệ thống tiếng Việt viết bằng `[Messages]`); `{userprofile}` không phải hằng (dùng `GetEnv('USERPROFILE')`); trong `[Code]`, chú thích `{ }` bị cắt ở `}` đầu tiên nên dùng `//`. **Chưa kiểm** `CloseApplications` với ứng dụng đang chạy thật (Restart Manager).

## Phép cắn
`p002_mutations.json`: 20/20 bị bắt (bộ gói thiếu vad/ngôn ngữ/chiều dịch, khớp thư mục/tên tệp, lệch SHA-256, `--release`, tên bộ cài, bản ghi "không tra được", văn bản giấy phép nguyên văn, cờ `nocompression`, dấu nháy trong đường dẫn, làm tròn dung lượng, launcher). Vòng đầu 17/20 (thiếu test trùng `pack_id`, test khớp thư mục quá lỏng, mẫu cắn sai); đã thêm/siết test, không nới ngưỡng. Phần Pascal của `.iss` được phủ bằng cài thử thật, không có phép cắn riêng.

## Cần Orchestrator biết
1. Plan nêu ba gói; thư mục gói có thêm `vad-silero` mà engine cần, nên bộ gói bắt buộc là **bốn loại** (một vad, asr phủ vi+en, mt phủ hai chiều), kiểm theo manifest chứ không theo tên.
2. `--from-head`/`--reuse-ui-dist` chỉ để thử (cấm với `--release`); làn ui và engine đang sửa dở nên `step_ui` bản gốc dừng vì thấy tệp `ui/` đổi.
3. `smoke_installer.py installer` từ chối chạy nếu máy có bản Live Translate cài thật; nếu chạy dở rồi hỏng, phải gỡ bằng `unins000.exe` trong thư mục thử trước khi chạy lại.
4. Gỡ cài đặt chỉ xóa `{app}` và data_root có tệp `.lt_data_root` do bộ cài tạo; `/KEEPDATA` giữ dữ liệu, gỡ có giao diện hỏi một câu (mặc định Có), gỡ im lặng thì xóa.
5. `build_portable.py` cũng dựng thêm `LiveTranslate.exe` (spec dùng chung); `check_scope`: mọi tệp P-002 nằm trong `packaging/**` hoặc `results/packaging/p002_*`. `packaging/__pycache__` không theo dõi.

## Chưa kiểm
Máy sạch, Windows 10, SmartScreen/Defender thật; nhánh thiếu WebView2 thật (bootstrapper có cần UAC hay không); ổ gần đầy (nhánh `NeedSpace` chỉ đọc mã, chưa chạy); `CloseApplications` với ứng dụng đang chạy; hộp thoại gỡ có giao diện (hỏi xóa dữ liệu); giao diện trang cài (chỉ chạy `/VERYSILENT`); bộ cài dựng từ cây git sạch (`--release`); nhánh `npm ci`/`npm run build` trong bản dựng này; bộ cài biến thể nén gói.

## Việc cho chủ dự án kiểm tay (mục D của `common_cases.md`: 1, 3, 4, 6, 7)
Bấm đúp bộ cài không tham số trên máy sạch (nhìn trang chào, thanh tiến trình, ô "Mở Live Translate"); mở từ biểu tượng và nói thử; gỡ cài đặt từ "Ứng dụng đã cài" và trả lời câu hỏi xóa dữ liệu; cài đè lần hai; thử trên Windows 10 và với tên người dùng có dấu.

## P-002b (31/10/2026) — sửa C1, C2, F1, F2 của audit P-002

**Việc 1 (C1, DLL VC++).** `build_guard.check_vc_consistency` + `choose_vc_folder`; `build_portable.unify_vc_dlls` gọi từ `step_vc_provenance`. Bản dựng thật lần này gặp đúng ca lẫn (2 thư mục, 14.38.33126.1 và 14.52.37025.0), script tự thay cả ba DLL bằng bộ System32 v14.52.37025.0 (chữ ký Valid), ghi `vc_unified` (nguồn, phiên bản, SHA-256 cũ/mới) vào BUILD_INFO. Không thư mục nào đủ bộ cùng phiên bản thì dừng, không tạo bộ cài/zip. Phép cắn (7): bỏ luật thư mục, bỏ luật phiên bản, chọn bản cũ nhất, cho thư mục thiếu DLL, cho thư mục lẫn phiên bản, so phiên bản dạng chuỗi, nhận phiên bản không rõ: 7/7 bị bắt.

**Việc 2 (C2, gỡ cài không xóa dữ liệu có từ trước).** `LiveTranslate.iss`: `/DataRoot` không rỗng chỉ nhận khi đã có `.lt_data_root` (thư mục mặc định luôn nhận); tệp đánh dấu ghi `created_by_installer=1` (thư mục mới/rỗng, tính lúc khởi động) hoặc `=0`; cài đè không ghi lại; gỡ im lặng chỉ xóa khi `=1`; `=0`, tệp đánh dấu cũ không có dòng cờ, giá trị lạ: không xóa im lặng, gỡ có giao diện hỏi mặc định Không; không có tệp đánh dấu: không xóa; `/KEEPDATA` luôn giữ. Test mới `tests/test_iss_data_root.py` biên dịch bộ cài nhỏ thật bằng ISCC (12 ca chạy thật + 2 kiểm nguồn). Phép cắn trên `.iss` (9): nhận lại `packs\`, gỡ im lặng xóa `=0`, luôn ghi `=1`, gỡ bỏ qua cờ, cài đè ghi lại tệp đánh dấu, cờ đảo, tệp đánh dấu cũ đọc là 1, hộp hỏi mặc định Có: 9/9 bị bắt (M3 chỉ bị bắt bởi kiểm nguồn vì đường duy nhất ghi cờ 0 là thư mục mặc định thật, không thử được an toàn).
Điều cần biết: Inno gỡ cả thư mục cha rỗng do nó tạo; kiểm "thư mục cha còn" ban đầu trong cài thử sai và đã sửa thành kiểm base + dữ liệu người dùng còn.

**Việc 3.** F1: `pip_license_dump.describe` lấy nhãn từ dòng đầu (≤ 60 ký tự) của `LICENSE*`/`COPYING*` khi siêu dữ liệu không nêu giấy phép (clr_loader: "MIT License (dòng đầu của tệp LICENSE)"); dòng đầu dài hoặc không có tệp: giữ "không tra được". Bản dựng: 32 pip, 3 npm, **unresolved 0**. F2: phiên bản ISCC lấy từ dòng đầu `ISCC.exe /?` = "7" khi file version là 0.0.0.0 (Inno 7 không in số nhỏ ở dòng đầu); dòng nguyên văn lưu ở `iscc_help_first_line`.

**Số đã chạy.** `py -3.11 -m unittest discover -s packaging/tests`: 117 test, OK ×3 (Windows). Bộ cài thử `LiveTranslate-Setup-4f5c3eb-dirty-20261031-2.exe` (1069,6 MB, SHA-256 `d2b79567…a71fe`, `--from-head --reuse-ui-dist`, 193 s). Cài thử tự động đầy đủ (cũ + ba ca C2a/b/c): lần 1 75 OK + 1 FAIL (lỗi trong kiểm tra mới của chính tôi, xem trên), lần 2 sau sửa kiểm tra: **77 OK, 0 FAIL, PASSED** (`p002_smoke_installer_p002b_run2.json`; lần 1 giữ làm bằng chứng `p002_smoke_installer_p002b.json`). `%LOCALAPPDATA%\LiveTranslate` thật không bị đụng.

**Chưa kiểm.** Đường `/DataRoot` mặc định thật đã có dữ liệu (ghi cờ 0): chỉ kiểm nguồn; hộp hỏi khi gỡ có giao diện; những mục "chưa kiểm" cũ của audit P-002 (máy sạch, Defender/SmartScreen, Win10...). F3 (engine HEAD, ui/dist cũ) vẫn đúng với bản thử này.
