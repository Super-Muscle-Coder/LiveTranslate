# Audit phiên E-007a — engine (máy chủ web cục bộ, 15 điểm HTTP, `manage_settings`, khóa C5/C6)

Ngày audit: 24/10/2026 · Người audit: Orchestrator · Căn cứ: `.plans/engine/session007_plan.md`, báo cáo agent (lời khai), hợp đồng 1.1.0.
Phương pháp: dựng cây audit độc lập (`engine` + `bench` + `.contracts` với bản E-007a chồng lên, LF), venv riêng cài đúng các bản ghim; đọc toàn bộ mã `cross_cutting/web_server/` và `manage_settings/`; tự chạy test, thăm dò máy chủ thật, trình duyệt thật, phép cắn.

## Kết luận: **ĐẠT**

Không có lỗi chặn. Hai điểm nhẹ (F1, F2) chuyển cho E-007b. Những điều chỉ kiểm được trên Windows nằm ở mục 6 và chủ dự án chạy tại máy.

## 1. Số tự chạy lại

| Phép đo | Agent khai | Orchestrator tự chạy (Linux, Python 3.11) |
|---|---|---|
| Test của làn (`manage_settings`, `web`, `main`, `contract/test_manage_settings*`, `translate_live`) | 610 passed ×3 | **610 passed ×3** (17,5-18,9 s) |
| Cả bộ engine | (không khai) | **1348 passed + 20 skipped ×3** (26-27 s) |
| `check_contract.py` | 0 lỗi | **0 lỗi** (18 workflow, 53 điểm, 97 kiểu) |
| Phép cắn của agent | 34/35 bị bắt | không chạy lại; thay bằng 33 phép riêng (mục 3) |
| Khởi động 1,33 s; upload 2,0× | khai | **chưa tự đo** (số tham khảo, không phải ngưỡng) |

## 2. Rà mã và đối chiếu plan (W1-W18)

- **Cổng kiểm** (`guard.py`, `app.py`): đúng thứ tự Host → Origin → Sec-Fetch-Site → token; mọi lỗi cùng một thân 401; so token bằng `secrets.compare_digest`; Origin `null` bị từ chối; token query chỉ cho đường tải về; tiêu đề trùng lấy cái đầu. Middleware ASGI ngoài cùng nên lỗi định tuyến (404/405) cũng đi qua cổng kiểm trước.
- **Trang tĩnh** (`static.py`): hai lớp chống thoát thư mục (`_unsafe` và `relative_to` sau `resolve`), SPA fallback chỉ cho đường không có phần mở rộng, trang chẩn đoán cố định khi thiếu `ui/dist`. Hai lớp chồng nhau là có chủ ý (agent đã ghi).
- **Ổ cắm** (`launcher.py`): chỉ `127.0.0.1`, không `SO_REUSEADDR`, `SO_EXCLUSIVEADDRUSE` khi có; `access_log=False`; token chỉ trong fragment.
- **Phân tích yêu cầu** (`body.py`): query nghiêm (trùng khóa → 400), JSON từ chối `NaN`/`Infinity` và thân không phải đối tượng, multipart đúng hai phần, giới hạn kích thước đọc theo luồng.
- **`manage_settings`**: ghi nguyên tử (tệp tạm + fsync + `os.replace`), tệp hỏng → mặc định và **không ghi đè** cho tới khi lưu, đúng 9 khóa, `bool` ≠ số, tỉ lệ chữ hữu hạn trong [0,5; 3,0], tên thiết bị và host_api cùng null hoặc cùng có.
- **Main**: chỉ ráp (`build_web_routers`, `web_command`); `--port`/`--no-browser` bị từ chối ở `cli`; chế độ `web` từ chối lệnh con (mã 2).
- **Ba test cũ của `tests/main/` đã đổi**: chấp nhận. Cả ba khóa một tiền đề ("chế độ web chưa có") mà phiên này làm hết hiệu lực; test mới (`test_main_web.py`) thay đúng chức năng và nghiêm hơn (mã thoát 2, stdout rỗng, không khởi động máy chủ). Không nới ngưỡng nào.
- **Hai bổ sung ngoài plan** (GET ngoài bảng có `X-LT-Token` → qua cổng đủ rồi 404; web từ chối lệnh con): chấp nhận, nhỏ, đúng tinh thần quy ước 13 và có test.
- **Khóa C5/C6 của E-006** (điều kiện chuyển từ audit E-006): có sáu test mới, xanh ngay không đổi `services.py`. Orchestrator cắn lại (mục 3): C5 và C6 đều bị bắt. **Điều kiện E-007 đóng.**

## 3. Phép cắn của Orchestrator

33 phép đơn đoạn, chạy `tests/web`, `manage_settings`, `main`, `contract/test_manage_settings*`, `e2e` (dừng ở test đỏ đầu tiên).

| Nhóm | Phép | Kết quả |
|---|---|---|
| guard (M01-M12) | Host luôn đúng; Host phân biệt hoa thường; Origin luôn đúng; thiếu Origin bị từ chối; bỏ Sec-Fetch-Site; token so tiền tố; token rỗng được nhận; `check_full` bỏ token; token query cho mọi đường; query trùng lấy cái đầu; preflight luôn đúng; CORS không kiểm Host | **12/12 bị bắt** |
| static/tiêu đề (M13-M16) | bỏ `relative_to`; `no-store` đổi; bỏ `frame-ancestors`; SPA fallback cho đường có phần mở rộng | **4/4 bị bắt** |
| launcher (M17-M21) | bind `0.0.0.0`; bỏ `SO_EXCLUSIVEADDRUSE`; bật `SO_REUSEADDR`; bật `access_log`; token vào query của URL trang | 3/5 bị bắt; **M18, M20 sống** |
| body (M22-M24) | nhận `NaN`; cho phép query trùng; cho phép phần multipart trùng | **3/3 bị bắt** |
| settings (M25-M30) | bỏ giới hạn tỉ lệ chữ; bỏ `isfinite`; `bool` thành số; ghi không nguyên tử; bỏ `fsync`; cho phép khóa thừa | 4/6 bị bắt; **M26, M29 sống** |
| C5/C6 (`translate_live`) | bỏ cờ `failing` chống lặp; `failing` không thắng lý do dừng; `source_ended` xóa cờ lỗi | 2/3 bị bắt; **C6b sống** |

Phân loại 5 phép sống: **M18** `SO_EXCLUSIVEADDRUSE` không tồn tại trên Linux nên phép cắn vô hiệu ở đây — chỉ Windows kiểm được (mục 6). **M20** `log_level="warning"` đã chặn dòng truy cập nên bật cờ không đổi hành vi; tương đương. **M26** NaN/Infinity đã bị `body.py` và phép so khoảng (`min <= nan <= max` sai) chặn; tương đương. **M29** `fsync` không quan sát được bằng test; chấp nhận (độ bền khi mất điện, không phải đúng sai). **C6b** phép cắn nhân tạo và có cuộc đua: luồng dừng đã được sinh trước khi `source_ended` tới, trạng thái đã rời `RUNNING`; coi tương đương.
Cả 33 phép: **28 bị bắt**, 5 sống đã phân loại (không lỗi thật).

## 4. Thăm dò máy chủ thật (tiến trình `main.py --mode web --no-browser`)

- Token/Host/Origin: không token, Host lạ, Host thiếu cổng, Origin lạ, Origin `null`, `Sec-Fetch-Site: cross-site`, preflight từ Origin lạ, token ở query cho đường API, token sai → **401 cùng một thân**. Host `LOCALHOST:<cổng>` viết hoa → 200.
- `/docs`, `/openapi.json` → 404. Traversal (`%2f`, `%2e%2e`, `\`, NUL) → 404. Đường SPA → 200.
- Tiêu đề: `Cache-Control: no-store`, `nosniff`, `Referrer-Policy: no-referrer`, CSP đúng chuỗi plan.
- Thân: PUT thiếu Content-Type → 400; `NaN` → 400; thân 2 MB → 400 "too large"; khóa lạ → 400. Tải lên: rác → 422 `ERR_PACK_INVALID`; phần lạ → 400; sai Content-Type → 400.
- Ổ cắm thứ hai bind cùng cổng → bị từ chối. Tiêu đề 70 KB được nhận, 1 MB → 400 (giới hạn của h11); 200 kết nối rảnh không làm chậm.
- `POST /session/start` hợp lệ → **503 `ERR_NOT_READY`** (đúng thiết kế, chưa có hồ sơ máy). `GET /session/current` → `active:false`.
- Cài đặt: PUT rồi **SIGINT → thoát 0**, khởi động lại → còn nguyên; **SIGTERM → thoát 0** (tắt êm, không phải "bỏ qua tín hiệu"). Tệp hỏng → 200 mặc định, tệp giữ nguyên chưa bị ghi đè.
- CL+TE cùng lúc: h11 không bị lừa, máy chủ vẫn sống.

## 5. Trình duyệt thật (Chromium của Playwright)

Mở đúng URL `listening:` → trang chẩn đoán hiện, fetch cùng origin kèm token → 200. Trang ở **origin khác** (cổng khác) gọi `fetch` sang API kèm token → **bị chặn** ("Failed to fetch": preflight 401). Nhúng máy chủ vào `<iframe>` ở trang khác → **bị chặn** (`frame-ancestors 'none'`). Host `localhost:<cổng>` tải trang được (200).

## 6. Chưa kiểm — chủ dự án chạy trên Windows

1. `SO_EXCLUSIVEADDRUSE` với cổng bị tiến trình khác chiếm thật (cố định `--port` đang bận → mã 1, thông báo rõ). 2. Mở trình duyệt thật (chạy `engine\.venv\Scripts\python engine\main.py` không `--no-browser`; thấy trang chẩn đoán). 3. Ctrl+Break/Ctrl+C trong cửa sổ dòng lệnh Windows: agent khai thoát 0, test e2e của agent đã chạy trên Windows (4 passed). 4. Upload gói thật cỡ lớn và đỉnh bộ nhớ (agent mới đo 300 MB ngẫu nhiên: 2,0×).

## 7. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ | `requirements.txt` chỉ ghim ba gói cấp một mới thêm; thư viện kéo theo thời gian chạy (`starlette`, `pydantic`, `pydantic_core`, `anyio`, `h11`, `click`, `idna`, `typing_extensions`, `typing-inspection`, `annotated-types`, `annotated-doc`) không ghim, trong khi `requirements-dev.txt` ghim cả thư viện kéo theo. Bản dựng lại sau này có thể kéo bản khác (quy ước 9, bộ cài tái lập được) | E-007b là chủ `requirements*.txt`: ghim đúng các bản đã kiểm trong audit này (liệt kê trong plan E-007b Việc 1) |
| F2 | Rất nhẹ | `certifi==2026.10.23` (dev) phát hành 1 ngày trước ngày ghim, trái luật "≥ 14 ngày" của plan. Chỉ dev, `httpx` kéo theo; không vào bộ cài | E-007b hạ xuống bản cũ nhất thỏa `httpx==0.28.1` và ≥ 14 ngày, hoặc ghi lý do trong NOTES |
| F3 | Thông tin | `render_ack`, `clock_probe` chưa có phương thức Router trong `publish_subtitles` (checkpoint E-006 đã ghi "chưa làm") | Việc của E-007b (Việc 3) |

Không có phát hiện nào về token, Host/Origin, đường dẫn tệp, ghi tệp hay nhật ký.

## 8. Hạng mục mang sang

E-007b: WebSocket, `render_ack`, `clock_probe` (hợp đồng ghi `clock_offset_estimated`/`ui_rendered`), đo F4 (khóa toàn cục khi nhiều giao diện), lưu ý F5 cho giao diện (U-001: không giả định `session_ready` đến trước `source_ended` với tệp rất ngắn), ghim thư viện (F1, F2). P-000 chạy **sau** E-007a: giờ có thể (thêm `fastapi`, `uvicorn`, `pydantic_core`, bước `--mode web --no-browser`). Backlog 1.2.0: không thêm mục (mục 8 chưa cần: đỉnh 2,0× dưới ngưỡng 2,5×).
