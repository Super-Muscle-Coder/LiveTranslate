# Plan phiên 016 — engine (E-010: chế độ `desktop`, cửa sổ ứng dụng thay cho cmd + trình duyệt)

Mã trong roadmap: E-010 · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** quyết định chủ dự án 31/10: **ưu tiên bộ cài exe** (người dùng là người lạ, tự nguyện dùng thử, không ký số, không ai hướng dẫn); hợp đồng 1.2.0 (**không đổi**): `cross_cutting.native_dialogs` (3 lối vào `js_bridge`), `data_schema` mục "ba chế độ chạy"; tài liệu 04 mục 1.2; tài liệu 03 Bảng 6.1 số 10 (thiếu WebView2); `CLAUDE.md` quy ước 6, 9, 12, 13, 14, 16; điều cấm 3, 6, 7, 8, 12, 13.

## Bối cảnh và phạm vi

Bản hiện tại chạy `--mode web`: cửa sổ cmd đen, đóng cmd mới tắt engine, đóng tab trình duyệt thì engine vẫn chạy. Người dùng thường không dùng được. Phiên này thêm chế độ **`desktop`**: **một cửa sổ ứng dụng** (pywebview, WebView2) chứa đúng giao diện hiện có; **đóng cửa sổ là engine tắt êm và thoát**; không cmd. Workflow giữ **nguyên** (quy ước 14, hợp đồng: "workflow giống hệt nhau ở cả ba chế độ"); chỉ đổi Main và hạ tầng cắt ngang.

Gồm sáu phần: (1) Main chạy `desktop`; (2) `native_dialogs` với ba lối vào hợp đồng đã có; (3) vòng đời cửa sổ và tắt êm; (4) khóa điều hướng để cầu nối JS không lộ cho trang lạ; (5) thiếu WebView2 thì tự lùi về `web`; (6) chỉ một bản chạy cùng lúc. Không ngoài phạm vi: đóng gói `.exe` cửa sổ (P-002), sửa giao diện gọi cầu nối (U-005, làn ui), Inno Setup.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave15.toml`, làn `E-010`. **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e010_*`. Làn này là chủ mọi tệp dùng chung của engine, gồm `engine/requirements.txt`.
- Làn song song: **P-001b** (`packaging/**`; đọc `engine/**` lúc dựng, không ghi). Luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng; pytest chỉ trên `engine/tests` (L2).
- **Được `pip`** chỉ để thêm `pywebview` và phụ thuộc của nó vào `engine/.venv` theo quy ước 16 (L3: làn là chủ `requirements`). Ghim chính xác; ghi giấy phép từng gói mới vào `results/engine/e010_licenses.md` (cho `THIRD_PARTY_NOTICES` của P-002). Nguồn tải: PyPI, không bản chuyển đổi cá nhân (điều cấm 8).

## Ràng buộc

- Không đổi hợp đồng, `shared_values`, ngưỡng, hành vi workflow. Không thêm điểm giao tiếp, mã lỗi, trường. Ba lối vào `js_bridge` đúng tên, đúng input/output hợp đồng (`pick_pack_archive`, `pick_save_path`, `open_system_settings`); mã lỗi duy nhất `ERR_INTERNAL`.
- Chế độ `desktop` vẫn chỉ bind `127.0.0.1`, vẫn kiểm token/Host/Origin như `web` (quy ước 13). Không dùng GPU/torch; `engine/.venv` sau khi cài **không** chứa `torch`, `faster-whisper`, `nvidia*` (kiểm và dán).
- Quy ước 6: không ghi âm thanh/chữ. Quy ước 12: cấu hình giao diện vẫn ở engine. **Mọi dữ liệu của WebView2 (bộ nhớ đệm, thư mục dữ liệu người dùng) phải nằm trong `<data_root>`** (đặt `storage_path` của pywebview), không ở `%LOCALAPPDATA%` hay cạnh `.exe`, để gỡ cài đặt/xóa thư mục là sạch.
- Không điều cấm 13: không nhánh riêng cho tình huống ứng dụng.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2n.
2. Skill WCA `SKILL.md`, `04`, `06`, `07`.
3. Hợp đồng: `api_contract.yaml` mục `cross_cutting.native_dialogs`; `data_schema.yaml` mục "ba chế độ chạy" (đọc, không sửa).
4. `engine/main.py` (khối checkpoint, `MODES`, `DESKTOP_NOT_AVAILABLE`, chỗ `accept_target_path`), `engine/cross_cutting/web_server/` (`launcher.py`: `page_url`, `_GracefulServer`, đóng WebSocket 1001), `engine/cross_cutting/process_qos.py`, `engine/configs/engine.toml`, `engine/README_dev.md`.
5. Tài liệu 04 mục 1.2 và mục về `native_dialogs`; tài liệu 03 Bảng 6.1 số 10.

## Việc 1 — Main chạy `desktop`

1. Thay `DESKTOP_NOT_AVAILABLE` bằng nhánh thật. Thứ tự: bind cổng, ráp web routers **giống `web`**, chạy máy chủ ở **luồng nền**, đợi sẵn sàng, rồi tạo cửa sổ pywebview ở **luồng chính** (pywebview bắt buộc chạy vòng lặp giao diện ở luồng chính).
2. URL trang giống `page_url(port, token)` của `web` (fragment `#api=...&token=...`), mở trong cửa sổ, không mở trình duyệt.
3. `accept_target_path` bật ở `desktop` (đường dẫn từ `pick_save_path` đi vào `export_diagnostics` như dữ liệu từ end_user); giữ False ở `web`/`cli`.
4. Tiêu đề, kích thước mặc định, kích thước tối thiểu của cửa sổ là con số có tên ở `engine.toml`. Kích thước cửa sổ **không** lưu giữa các lần chạy trong phiên này.
5. **Khi chạy đóng băng không cửa sổ cmd, `sys.stdout`/`sys.stderr` có thể là `None`**: mọi `print` của Main/hạ tầng phải an toàn khi đó (không sập). Dòng `listening:` chỉ in khi stderr tồn tại.
6. Bao `process_qos` như ở `web` (E-009e) cho `desktop`; xác nhận bằng test hiện có rằng nó chạy ở cả ba chế độ.

## Việc 2 — `native_dialogs` (hạ tầng cắt ngang)

1. Gói `engine/cross_cutting/native_dialogs/` (khối checkpoint, Configs/adapters/services tách như `web_server/`). Một đối tượng cầu nối đưa vào pywebview làm `js_api`, **chỉ ba phương thức công khai** đúng tên hợp đồng. Mọi hàm phụ gạch dưới đầu để pywebview không lộ ra.
2. `pick_pack_archive()` → `{path: str|None}` (hộp chọn tệp zip, lọc `*.zip`; hủy thì `path: None`). `pick_save_path(suggested_name)` → `{path: str|None}` (hộp "Lưu thành"; tên gợi ý bị làm sạch ký tự đường dẫn). `open_system_settings(target)` với `target == 'microphone_privacy'` mở `ms-settings:privacy-microphone` bằng API hệ điều hành; giá trị `target` khác → lỗi định dạng đúng kiểu hợp đồng (không mở gì).
3. Chỉ **trình bày**: không đọc, không ghi, không diễn giải nội dung tệp (mô tả hợp đồng). Lỗi bất ngờ → `ERR_INTERNAL` với `error_body` đúng hình dạng, không sập cửa sổ.
4. Hộp thoại thật đứng sau một cổng (adapter) để test thay bằng hàm giả có kiểm soát.

## Việc 3 — Vòng đời và tắt êm

1. Đóng cửa sổ → yêu cầu máy chủ tắt êm (WebSocket đóng mã 1001 như `web`) → chờ đúng thời hạn đã có (`WS_CLOSE_WAIT_S`) → tiến trình thoát mã 0, **không còn tiến trình con mồ côi** (kiểm cây tiến trình).
2. Tín hiệu bất ngờ (máy chủ chết, ngoại lệ ở luồng nền) → đóng cửa sổ, thoát mã khác 0 (con số có tên), không để cửa sổ trắng treo.
3. Phiên dịch đang chạy khi đóng cửa sổ: dừng phiên êm trước khi thoát (dùng đường dừng phiên có sẵn của Main, không logic mới).

## Việc 4 — Khóa điều hướng (bảo mật cầu nối)

Cầu nối JS cho phép trang gọi hộp thoại hệ điều hành. Trang lạ lọt vào cửa sổ phải **không** gọi được.

1. Chỉ cho cửa sổ ở nguồn của chính engine (`http://127.0.0.1:<cổng>`). Liên kết ra ngoài (`http(s)` khác nguồn) mở bằng trình duyệt mặc định, **không** tải trong cửa sổ.
2. Tắt công cụ nhà phát triển, menu chuột phải kiểu trình duyệt và `debug` (nếu cấu hình mặc định bật thì đổi qua tham số).
3. Nếu phiên bản pywebview đã ghim **không** chặn được điều hướng hay không cho tách `js_api` theo nguồn: **dừng và báo** (mục "Dừng và báo khi"), đừng tự bịa cách vòng.
4. Test: một trang giả ở nguồn khác cố gọi cầu nối → bị từ chối (ở mức pywebview/adapter nếu kiểm được, ghi rõ phần nào chỉ kiểm bằng tay).

## Việc 5 — Thiếu WebView2: lùi về `web`

1. Trước khi tạo cửa sổ: xác nhận có WebView2 Runtime (đọc khóa Registry chuẩn của EdgeUpdate / `GetAvailableCoreWebView2BrowserVersionString` qua ctypes; chỉ **đọc**). Thiếu, hoặc `webview.start()` ném lỗi **trước khi cửa sổ hiện** → ghi nhật ký một dòng (không chữ nhận dạng), chạy như `--mode web` (mở trình duyệt mặc định). Bảng 6.1 số 10.
2. Lỗi **sau khi** cửa sổ đã hiện không lùi (tránh hai giao diện): thoát theo Việc 3.2.
3. Nếu không có cmd (đóng băng, không stderr) thì lùi vẫn phải hoạt động và không sập vì `print`.

## Việc 6 — Một bản chạy cùng lúc

1. Mutex tên (Windows) theo băm của `<data_root>` đã giải quyết. Bản thứ hai cùng `data_root`: hiện một hộp thông báo hệ điều hành (`MessageBoxW` qua ctypes; chữ là giá trị có tên ở `engine.toml`, tiếng Việt) rồi thoát với mã có tên (không phải 0, không phải mã lỗi bind). Hai `data_root` khác nhau chạy song song được (để test và bench không chặn nhau).
2. Chỉ áp dụng cho `desktop`; `web` và `cli` giữ nguyên (bench chạy nhiều engine).

## Việc 7 — Thư viện và giấy phép

`engine/requirements.txt` ghim `pywebview` và phụ thuộc trực tiếp cần cho Windows; kiểm `engine/.venv` sạch (dán danh sách `pip list` trước/sau). `results/engine/e010_licenses.md`: từng gói mới, phiên bản, giấy phép, nơi lấy. Gói có giấy phép không cho dùng với doanh nghiệp (điều cấm 5) → dừng và báo.

## Việc 8 — Kiểm thử

1. Test đơn vị/hợp đồng: ba lối vào đúng tên/input/output; hủy hộp thoại ra `null`; `target` sai bị từ chối; lỗi bất ngờ ra `ERR_INTERNAL`; chỉ ba phương thức công khai trên đối tượng cầu nối; mutex; lùi về `web`; chạy không có `stdout`/`stderr`.
2. Test vòng đời bằng cửa sổ **giả** (đối tượng thay cho pywebview): đóng giả → máy chủ tắt êm → thoát 0; ngoại lệ nền → thoát mã khác 0.
3. **Chạy thật trên Windows** (không giả): `engine\.venv\Scripts\python engine\main.py --mode desktop --data-root <thư mục tạm>`. Bằng Win32 qua ctypes (`EnumWindows`, `GetWindowThreadProcessId`, `PostMessage WM_CLOSE`), chứng minh: cửa sổ có tiêu đề đã đặt hiện ra; `GET /` của trang tĩnh trả 200 không token; `GET /settings` không token trả 401; gửi `WM_CLOSE` thì tiến trình thoát mã 0 trong thời hạn và không còn tiến trình con. Dán kết quả thật. Phần cần mắt người (nhìn giao diện, bấm hộp thoại) ghi vào "chủ dự án kiểm".
4. Phép cắn cho: khóa điều hướng, chỉ-ba-phương-thức, tắt êm (gỡ → test đỏ).
5. Bộ test engine xanh **3 lần liên tiếp** (dán số; số hiện tại là cơ sở).

## Điểm dễ sai

1. pywebview chạy vòng lặp GUI ở luồng chính; máy chủ uvicorn ở luồng nền, không cài trình xử lý tín hiệu ở luồng phụ.
2. pywebview phơi **mọi phương thức công khai** của `js_api`: giữ đúng ba.
3. `storage_path` (dữ liệu WebView2) phải trong `<data_root>`; kiểm sau khi chạy thật rằng không tạo gì ở `%LOCALAPPDATA%`/cạnh `.exe` (so danh sách thư mục trước/sau).
4. Không giết tiến trình theo tên (chủ dự án có thể đang chạy engine): chỉ tiến trình do test mở.
5. Không đổi `web`: test `web` hiện có xanh nguyên.
6. Đường dẫn trả từ hộp thoại có thể có ký tự không ASCII: chuyển nguyên, không biến đổi (E-009f đã vá phía nạp mô hình, không liên quan).
7. Khối checkpoint ở mọi tệp mã mới.

## Dừng và báo khi

- Cần đổi hợp đồng, mã nguồn `ui/`, hoặc ghi ngoài vùng cho phép.
- pywebview đã ghim không khóa được điều hướng/cầu nối (Việc 4.3), hoặc cần cờ gỡ lỗi mở sẵn để chạy.
- Gói mới có giấy phép không dùng được (điều cấm 5) hoặc kéo `torch`/CUDA vào `engine/.venv`.
- Test `web` hay test cũ đỏ vì thay đổi này (không sửa test cho qua).
- WebView2 không phát hiện được trên máy dev nên không thể chạy thật (báo, đừng giả).

## Tiêu chí hoàn tất

1. Việc 1-8 xong; bộ test engine xanh 3 lần liên tiếp, dán số.
2. Chạy thật `--mode desktop` đạt các mục ở Việc 8.3, có đầu ra thật.
3. `engine/.venv` không `torch`/`nvidia*`/`faster-whisper`; `e010_licenses.md` đủ.
4. `check_scope --lanes-file .plans\lanes\wave15.toml check`: ghi chỉ trong `engine/**` và `results/engine/e010_*`.
5. Chưa kiểm, ghi thẳng: nhìn giao diện bằng mắt, hộp thoại thật, Windows 10, máy chưa cài WebView2, bản đóng băng `.exe`, DPI cao/nhiều màn hình.

## Chủ dự án kiểm (sau khi phiên xong, 10 phút)

Chạy `--mode desktop`, thấy cửa sổ, nói thử một phiên; nhập một gói zip qua nút chọn tệp (hộp thoại Windows); xuất chẩn đoán và chọn nơi lưu; tắt quyền micro rồi bấm liên kết mở trang cài đặt micro (cần U-005 để giao diện gọi cầu nối: nếu U-005 chưa xong thì ba thao tác này vẫn chạy bằng đường tải lên/tải về của chế độ web). Đóng cửa sổ: Task Manager không còn `python.exe`/`engine.exe` của phiên đó.

## Ghi chú bàn giao

Khối checkpoint ở tệp mới, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E010`; `engine/README_dev.md`: mục "Chế độ desktop" (cách chạy, cầu nối, vòng đời, lùi về web, một bản chạy) và cập nhật "Cho P-001 / E-010" (việc cho P-002: thêm `pywebview` vào `engine.spec` ẩn import, tệp thực thi cửa sổ `console=False`).

## Báo cáo

Kết luận một dòng; danh sách tệp tạo/sửa/xóa; lệnh và đầu ra thật; kết quả chạy thật Việc 8.3; `pip list` trước/sau; giấy phép; "Cần Orchestrator biết" (kể cả điều pywebview làm khác dự kiến); điều chưa kiểm.
