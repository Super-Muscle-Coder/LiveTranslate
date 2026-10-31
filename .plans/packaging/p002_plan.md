# Plan phiên P-002 — bộ cài `.exe` (Inno Setup, cài theo người dùng, gói mô hình đi cùng)

Mã trong roadmap: P-002 · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức (rà sau audit đợt 15, 31/10)

**Căn cứ:** quyết định chủ dự án 31/10: bộ cài `.exe` cho người dùng lạ, **không đòi hỏi họ làm gì**; gói ngôn ngữ/mô hình **đi cùng bộ cài và tự nạp**; không ký số; cấu hình tùy chọn (standard/custom) để sau. `.plans/owner/common_cases.md` (tiêu chí nghiệm thu: mục A); tài liệu 02 mục 4.12, 5.2; tài liệu 03 Bảng 6.1 số 1, 2, 3, 10 và Bảng 8.1; hợp đồng 1.2.0 (**không đổi**); `CLAUDE.md` quy ước 5, 6, 9, 14, 16; điều cấm 2, 4, 5, 6, 7, 8, 12.

## Bối cảnh và phạm vi

Sau E-010 (`--mode desktop`) và P-001b (script dựng chắc), phiên này tạo **`LiveTranslate-Setup-<phiên bản>.exe`**: người dùng bấm đúp → cài xong → mở được ứng dụng với đủ gói tiếng Anh/Việt và dịch hai chiều, **không phải chọn gì, không chạy lệnh, không cần quyền admin, không cần mạng** (trừ trường hợp thiếu WebView2, xem Việc 4).

Phạm vi: (1) hai tệp chạy từ cùng một thư mục dựng; (2) script Inno Setup; (3) nạp gói lúc cài; (4) WebView2; (5) nâng cấp/gỡ cài đặt; (6) `THIRD_PARTY_NOTICES`; (7) script dựng bộ cài lặp lại được. **Ngoài phạm vi:** ký số, trang chọn cấu hình standard/custom, tự cập nhật, đa ngôn ngữ trình cài, macOS/Linux, sửa mã nguồn engine/ui.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave16.toml` (soạn sau audit đợt 15), làn `P-002`. **Được ghi:** `packaging/**` (gồm thư mục mới `packaging/installer/`) và tệp **mới** `results/packaging/p002_*`. **Chỉ đọc:** `engine/**`, `ui/**` (chạy `npm run build` qua script P-001b), `bench/`, `scripts/`.
- Đầu ra dựng ngoài kho: `E:\LiveTranslate_build\p002\`. Gói nguồn: thư mục chủ dự án trỏ bằng `--packs-dir` (hiện `E:\LiveTranslate_models\packs\*.zip`, ~970 MB), **không** chép vào kho (quy tắc "mô hình không vào git").
- Luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng. Công cụ Inno Setup (`ISCC.exe`; máy chủ dự án cài **Inno Setup 7.1.1** tại `C:\Program Files\Inno Setup 7\ISCC.exe`) là chương trình cài trên máy, không phải thư viện Python: **không cài giúp**; nếu thiếu, dừng và báo (mục "Dừng và báo khi").

## Ràng buộc

- Cài **theo người dùng**: `PrivilegesRequired=lowest`, không UAC, không ghi HKLM. Thư mục cài mặc định `{localappdata}\Programs\LiveTranslate`; dữ liệu (cài đặt, gói, nhật ký, WebView2) ở **data_root mặc định của engine** (`%LOCALAPPDATA%\LiveTranslate`), tách khỏi thư mục cài.
- Bộ cài hỏi **ít nhất có thể**: không trang chọn thư mục, không trang chọn thành phần, không trang giấy phép riêng (bản đầu: một trang chào ngắn, tiến trình, hoàn tất có ô "Mở Live Translate" đã chọn sẵn). Biểu tượng Start Menu và màn hình nền tạo sẵn.
- Tiếng Việt cho chữ trình cài (`[CustomMessages]`); không phụ thuộc gói ngôn ngữ không chính thức của Inno nếu chưa có sẵn trên máy dựng (dùng Messages mặc định tiếng Anh cho chuỗi hệ thống, chuỗi của ta tiếng Việt).
- Không nén gì thêm vào gói mô hình (đã nén): `Compression` do agent chọn theo số đo (nén không lợi thì tắt, ghi số). Bộ cài phải dựng được khi lớn hơn ~1 GB.
- Không `--onefile`, UPX, torch/CUDA. Không chép âm thanh thử, phiếu, nhật ký vào bộ cài (điều cấm 4). `cal_vi.wav`/`cal_en.wav` (N2, giọng của chủ dự án) là đầu vào của phép đo máy: **mặc định đóng gói** như bản P-001a, trừ khi chủ dự án quyết định khác trước khi giao agent (nếu bỏ thì phép đo máy phải có lối thay thế đã kiểm, việc ngoài phạm vi phiên này). Ghi vào báo cáo hai tệp này có trong bộ cài.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không hỏi: mọi thứ đã chốt; chọn phương án an toàn nhất, ghi lý do.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6), plan này, `.plans/owner/common_cases.md`; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2o.
2. `results/packaging/p001a_report.md`, `p001b_report.md`, `results/engine/e010_licenses.md`; `packaging/` toàn bộ (`build_portable.py`, `engine.spec`, `smoke_portable.py`, `portable_kit/`); `engine/README_dev.md` mục "Chế độ desktop" và "Cho P-001 / E-010".
3. Tài liệu 02 mục 4.12, 5.2; tài liệu 03 Bảng 6.1 và Bảng 8.1.

## Việc 1 — Hai tệp chạy, một thư mục

`engine.spec` (hoặc spec thứ hai dùng chung phần phân tích) tạo trong cùng thư mục `_internal`: `LiveTranslate.exe` (**`console=False`**, mặc định `--mode desktop`, đây là tệp người dùng mở) và `engine.exe` (có console, dùng cho `--mode cli`, `import-pack`, bench, hỗ trợ kỹ thuật). **DLL VC++ nhất quán (F1 audit P-001b):** chọn **một** nguồn cho cả bộ `MSVCP140*`, `VCRUNTIME140*`, `CONCRT140` (không lẫn System32 với thư mục Python); ghi phiên bản từng DLL vào `BUILD_INFO`; lệch phiên bản giữa chúng thì dừng. Thêm ẩn import/dữ liệu cho `pywebview` và phụ thuộc Windows (theo `e010_licenses.md` và `engine/README_dev.md`): đúng DLL của WebView2 loader và runtime .NET-bridge mà pywebview cần; kiểm sạch (không torch/CUDA) và danh sách DLL VC++ như P-001b. Kiểm khói mới: `LiveTranslate.exe` từ thư mục dựng (đường dẫn có dấu cách) mở cửa sổ, `GET /` 200 không token, `GET /settings` 401, `WM_CLOSE` thoát mã 0 không tiến trình con (cách đo của E-010 Việc 8.3); `engine.exe --mode cli ... import-pack` chạy.

## Việc 2 — Script Inno Setup

`packaging/installer/LiveTranslate.iss` (khối checkpoint ở đầu bằng chú thích). Nội dung: `AppId` cố định (nâng cấp đè lên bản cũ nhận ra nhau), `DefaultDirName={localappdata}\Programs\LiveTranslate`, `DisableDirPage`, `DisableProgramGroupPage`, `PrivilegesRequired=lowest`, tệp từ thư mục dựng, lối tắt Start Menu và màn hình nền, mục "Mở Live Translate" lúc hoàn tất, `UninstallDisplayName`, phiên bản lấy từ `BUILD_INFO`. Tham số dòng lệnh thêm `/DataRoot=<thư_mục>` (để thử không đụng dữ liệu thật của chủ dự án): khi có, lối tắt truyền `--data-root` và bước nạp gói dùng thư mục đó; khi không có, dùng mặc định của engine.

### Lưu ý phiên bản Inno Setup (7.1.1, không phải 6)

Plan viết theo kiến thức về Inno Setup 6. Bản trên máy là **7.1.1**: trước khi viết `.iss`, chạy `ISCC.exe /?` và đọc tài liệu đi kèm bản cài (thư mục cài) để xác nhận từng chỉ thị dùng (`PrivilegesRequired=lowest`, `DefaultDirName`, `DisableDirPage`, `CloseApplications`, `[Code]`, `Compression`, `DiskSpanning`...) còn đúng cú pháp và mặc định; **ghi các điểm khác Inno 6 vào báo cáo**. Chỉ dùng nguồn là tài liệu cài kèm hoặc trang chính thức của tác giả. Chỉ thị nào không còn thì dừng và báo.

### Giọng thu mẫu (`cal_vi.wav`, `cal_en.wav`) là DỮ LIỆU, thay được

Chủ dự án (31/10): hai clip đi cùng bộ cài chỉ là giải pháp giai đoạn phát triển; sau này đổi được giọng. Do đó: `build_installer.py` lấy các clip từ một thư mục nguồn duy nhất (`engine/calibration/` mặc định, tham số `--calibration-dir` để đổi), tên tệp và danh sách đọc từ cấu hình hiện có của engine (quy ước 5), **không** viết cứng giọng hay tên trong `.iss`; SHA-256 từng clip ghi vào `BUILD_INFO`. Đổi giọng = thay tệp trong thư mục nguồn (hoặc chỉ thư mục khác) rồi dựng lại; không sửa mã. Trong báo cáo nêu rõ hai tệp này, độ dài, và việc thay nằm ở đâu.

## Việc 3 — Nạp gói lúc cài (không đòi người dùng làm gì)

1. Các `*.zip` gói được cài vào thư mục tạm (`{tmp}`, `deleteafterinstall`); sau khi chép xong chạy lần lượt `engine.exe --mode cli --data-root <data_root> import-pack --archive_path <zip>` (bước `[Run]` hoặc `[Code]`), hiện **thanh tiến trình thật** và tên gói đang nạp (trang tiến trình của Inno, không cửa sổ cmd nhấp nháy: `runhidden`).
2. Kiểm trước khi chép: ổ đích đủ chỗ (`GetSpaceOnDisk`); thiếu thì một câu tiếng Việt nói cần bao nhiêu GB, rồi dừng (không cài dở).
3. Gói nạp lỗi (mã thoát khác 0): hiện **một** hộp thoại tiếng Việt nêu tên gói và mã, rồi vẫn hoàn tất cài (ứng dụng có màn hình trạng thái gói ở lần mở đầu: tình huống #5); ghi vào `Log` của trình cài. Không bỏ lỗi trong im lặng.
4. Nâng cấp: nếu `import-pack` không idempotent (nạp lại cùng phiên bản gây lỗi hoặc chép đè vô ích), bỏ qua gói đã có cùng mã/phiên bản (đọc `GET /packs` bằng `engine.exe --mode cli` hoặc đọc thư mục `packs` theo manifest); ghi cách làm vào báo cáo.
5. Không đoán nguồn gói: `build_installer.py --packs-dir <thư_mục>` (script mới, Việc 7) từ chối nếu thư mục thiếu một trong ba gói đã khai (`asr-vi`, `asr-en`, `mt`); in và ghi SHA-256 từng gói vào `BUILD_INFO` của bộ cài.

## Việc 4 — WebView2 và chế độ lùi

Bản Windows 10/11 cập nhật có WebView2 Runtime (kèm Edge). Bộ cài **kiểm** runtime (khóa Registry EdgeUpdate chuẩn, chỉ đọc). Nếu thiếu: chạy `MicrosoftEdgeWebview2Setup.exe` (Evergreen **Bootstrapper**, nguồn duy nhất: trang tải chính thức của Microsoft, link ghi trong báo cáo, SHA-256 ghi vào `BUILD_INFO`; chủ dự án đã đồng ý nguồn này bằng plan này) cần mạng; không có mạng hoặc thất bại → **không chặn cài**: ứng dụng dùng chế độ lùi `web` của E-010 (mở trình duyệt). Ghi rõ trong báo cáo hành vi từng nhánh. Không đóng gói bản Standalone ~170 MB trong bản đầu (ghi như lựa chọn sau, nêu kích thước).

## Việc 5 — Nâng cấp và gỡ cài đặt

1. Cài đè cùng `AppId`: thay tệp chương trình, **không động** vào data_root (cài đặt, gói). Ứng dụng đang chạy lúc cài/gỡ: dùng cơ chế đóng ứng dụng của Inno (`CloseApplications`) hoặc kiểm tiến trình theo đường dẫn tệp (không giết theo tên, kể cả của người khác); không đóng được → nói rõ và dừng, không cài đè dở.
2. Gỡ cài đặt: xóa thư mục chương trình, lối tắt, mục gỡ cài đặt; hỏi **một câu**: "Xóa cả cài đặt và gói ngôn ngữ?" (mặc định **Có, xóa**, để gỡ là sạch). Chọn xóa → xóa data_root mà bộ cài biết (kể cả dữ liệu WebView2). Không để lại gì trong Registry ngoài mục gỡ của Windows.
3. Bộ cài gỡ không chạm tệp ngoài hai thư mục của nó.

## Việc 6 — `THIRD_PARTY_NOTICES`

Script tạo tệp từ **dữ liệu có thật**: metadata gói pip trong `engine/.venv` (tên, phiên bản, giấy phép, đường dẫn trang chủ), `results/engine/e010_licenses.md`, model card/giấy phép của ba gói mô hình (đọc từ manifest/`GET /packs/licenses` qua cli). Không tự suy đoán giấy phép; mục nào không tra được ghi "không tra được" và liệt kê trong báo cáo (điều cấm 3). Tệp nằm trong thư mục cài, có lối tắt "Giấy phép" trong Start Menu. Giấy phép Zipformer-vi và envit5 chỉ theo thẻ (rủi ro đã chấp nhận, CLAUDE.md mục 7): ghi nguyên văn, không diễn giải.

## Việc 7 — Script dựng bộ cài

`packaging/build_installer.py [--out E:\LiveTranslate_build\p002] [--packs-dir <thư_mục>] [--clean]`: dùng lại các bước của `build_portable.py` (nhập, không sao chép mã) → hai tệp chạy → `THIRD_PARTY_NOTICES` → gọi `ISCC.exe` (tìm theo thứ tự: tham số `--iscc`, `C:\Program Files\Inno Setup 7\ISCC.exe`, `C:\Program Files (x86)\Inno Setup 6\ISCC.exe`, `ISCC.exe` trên PATH; thiếu thì dừng nói rõ; ghi phiên bản `ISCC` vào BUILD_INFO) → `LiveTranslate-Setup-<commit>-<ngày>.exe` + tệp `BUILD_INFO` kèm theo (commit, `dirty_tree`, SHA-256 bộ cài, SHA-256 gói, phiên bản công cụ), thêm một dòng vào `index.jsonl`. Dùng lại các bảo vệ F3-F5 của P-001b (PATH tối thiểu, nguồn DLL VC++ hợp lệ, `--clean` an toàn). Bộ cài chính thức chỉ dựng từ cây git sạch (`dirty_tree: false`) và **không** dùng `--from-head` (`source_mode` phải là `worktree`; script từ chối ngược lại ở chế độ phát hành); bản dirty chỉ để thử và có tên cờ.

## Việc 8 — Kiểm thử và dựng thật

1. `unittest` (`packaging/tests/`) cho phần logic Python: kiểm thư mục gói thiếu, sinh `THIRD_PARTY_NOTICES` từ dữ liệu mẫu có cấu trúc thật (nêu nguồn mẫu), ghi `BUILD_INFO`/`index.jsonl`. Phép cắn cho kiểm gói thiếu.
2. Dựng thật bộ cài từ thư mục dựng hiện có (cây có thể dirty, đặt cờ trong tên). Dán kích thước, SHA-256, thời gian dựng.
3. **Cài thử thật tự động** trên máy phát triển với `/VERYSILENT /SUPPRESSMSGBOXES /DIR="<thư mục tạm có dấu cách>" /DataRoot="<thư mục tạm>"` (không đụng dữ liệu thật): kiểm các tệp được cài, `import-pack` đã nạp đủ ba gói (`GET /packs` hoặc đọc thư mục), `LiveTranslate.exe` từ lối tắt mở được (kiểm khói Việc 1), cài đè lần hai giữ nguyên `data`, gỡ cài đặt (cả hai lựa chọn giữ/xóa) để lại đúng những gì đã hứa (liệt kê thư mục trước/sau). Dán kết quả thật.
4. Không có máy sạch: ghi "chưa kiểm" cho tình huống #1 trên máy sạch, Windows 10, SmartScreen/Defender thật; chủ dự án sẽ kiểm tay.

## Điểm dễ sai

1. `LiveTranslate.exe` không console: `sys.stdout/stderr` có thể là `None` (E-010 đã lưu ý); đừng `print` trần trong script khởi động.
2. Không chạy bộ cài thử với tham số mặc định trên máy chủ dự án: sẽ ghi vào `%LOCALAPPDATA%\LiveTranslate` thật. Luôn `/DataRoot` và `/DIR`.
3. Bộ cài ~1 GB: kiểm giới hạn của `ISCC` (>2 GB), thời gian dựng, và dung lượng ổ trống dựng.
4. Dấu tiếng Việt trong tên người dùng/đường dẫn (tình huống #2): kiểm cài vào thư mục có dấu.
5. Gỡ cài đặt xóa nhầm: mọi xóa chỉ trong hai thư mục đã khai, so tiền tố, không xóa theo mẫu rộng.
6. Không giết tiến trình theo tên (chủ dự án có thể đang chạy ứng dụng khi thử).
7. Khối checkpoint ở mọi tệp mã mới; không nhánh xử lý riêng cho tình huống ứng dụng (điều cấm 13).

## Dừng và báo khi

- Không có `ISCC.exe` (báo; chủ dự án kiểm lại cài đặt Inno Setup).
- Cần đổi hợp đồng, mã nguồn `engine/` hay `ui/`, hoặc ghi ngoài vùng cho phép.
- `LiveTranslate.exe` đóng băng không mở được cửa sổ mà nguyên nhân nằm ở pywebview/PyInstaller (báo kèm đầu ra, đừng vòng).
- `import-pack` lúc cài cần quyền hoặc đường dẫn mà bộ cài theo người dùng không có.
- Gói mô hình thiếu hoặc SHA-256 lệch giữa các lần dựng.

## Tiêu chí hoàn tất

1. Bộ cài dựng được, kích thước và SHA-256 trong báo cáo; `unittest` xanh 3 lần liên tiếp.
2. Cài thử tự động đạt đủ các mục Việc 8.3 (cài, nạp đủ ba gói, mở được, cài đè giữ dữ liệu, gỡ hai kiểu đúng như hứa).
3. `THIRD_PARTY_NOTICES` đủ từ dữ liệu thật; mục không tra được liệt kê.
4. `check_scope ... wave16.toml check`: ghi chỉ trong `packaging/**` và `results/packaging/p002_*`.
5. Chưa kiểm, ghi thẳng: máy sạch, Windows 10, SmartScreen/Defender, thiếu WebView2 thật (nhánh bootstrapper), ổ gần đầy.

## Ghi chú bàn giao

Khối checkpoint ở tệp mới, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#P002`. Báo cáo kèm danh sách việc cho chủ dự án kiểm tay (khớp mục D của `common_cases.md`: 1, 3, 4, 6, 7).

## Báo cáo

Kết luận một dòng; danh sách tệp tạo/sửa/xóa; lệnh và đầu ra thật; kích thước/SHA-256 bộ cài và từng gói; bảng cài thử (trước/sau thư mục); nhánh WebView2; "Cần Orchestrator biết"; điều chưa kiểm.
