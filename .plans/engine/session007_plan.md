# Plan phiên 007 — engine (E-007a: máy chủ web cục bộ + điểm giao tiếp HTTP + `manage_settings`)

Mã trong roadmap: E-007a · Soạn: Orchestrator, 24/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0 (Điều khoản A `mandatory_rules` về kết nối cục bộ; `endpoint_forms`), `audit_engine_session006.md` (F1-F6), `audit_engine_integration_wave3.md`, `CLAUDE.md` quy ước 12-14, điều cấm 6, tài liệu 02 mục 4.12 và Bảng 7.1 dòng 2b.

## Bối cảnh và phạm vi

E-006 đã nối chuỗi xử lý ở chế độ `cli`. Phiên này mở **chế độ `web`**: Main dựng một máy chủ cục bộ, đặt các Router đã có sau cổng kiểm token/Host/Origin, và thêm `manage_settings`. Roadmap ghi E-007 là một phiên; Orchestrator **tách thành hai** (quyết định 24/10, thẩm quyền ủy quyền của chủ dự án) vì một workflow mới, một khung bảo mật và một giao thức WebSocket nhiều người nhận trong một lần audit là quá lớn:

| Phiên | Làm | Không làm |
|---|---|---|
| **E-007a (phiên này)** | Khung máy chủ (cổng, token, Host/Origin, trang tĩnh, mở trình duyệt, tắt êm); 15 điểm HTTP của `translate_live`, `manage_packs`, `manage_settings`, `manage_glossary`, `inspect_audio_input`; workflow `manage_settings`; hai test khóa còn thiếu của E-006 | WebSocket, `publish_subtitles` HTTP/WS, hồ sơ máy |
| E-007b (sau audit E-007a) | `WS /ws/subtitles`, `WS-MSG render_ack`, `POST /clock/probe`, nhiều giao diện, nối lại | — |

**Sự thật cần nhớ khi thiết kế:** `translate_live.start_session` trả `503 ERR_NOT_READY` cho tới khi có hồ sơ máy (`apply_profile`, do `assess_machine` của **E-008** gọi). Vì vậy ở E-007a, một engine chạy thật ở chế độ `web` **chưa bắt đầu được phiên** (đúng hành vi hợp đồng, không phải lỗi). Phiên đầu-cuối chỉ làm được ở mức trong tiến trình (Việc 7b), nơi test tự gọi `apply_profile`. **Không** thêm đường vòng nào (cờ dev, biến môi trường nạp hồ sơ, tệp hồ sơ giả) vào Main.

## Làn và phạm vi ghi

- **Làn:** E-007a · **Làn song song:** B-003b (bench; ghi `bench/workflows/run_replay`, `summarize_runs`, `bench/tests`; agent **không đọc, không sửa**). Cấu hình: `.plans/lanes/wave3b.toml` (hai làn).
- **Được ghi** (`allow`): `engine/workflows/manage_settings/**`, `engine/tests/manage_settings/**`, `engine/tests/contract/test_manage_settings*.py`, `engine/cross_cutting/web_server/**`, `engine/tests/web/**`, `engine/tests/e2e/**`, `engine/main.py`, `engine/tests/main/**`, `engine/README_dev.md`, `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/engine.toml`; **chỉ cho Việc 6**: `engine/tests/translate_live/**` và `engine/workflows/translate_live/**` (sửa mã chỉ khi test mới chứng minh một lỗi, mục Việc 6).
- **Tệp dùng chung mà làn này là chủ:** `engine/main.py`, `engine/README_dev.md`, `engine/requirements*.txt`, `engine/configs/engine.toml` (chỉ thêm bảng `[web]`; không đổi `environment_config` đã có).
- **Chỉ đọc:** các workflow khác (chỉ gọi qua Router), `engine/configs/shared_values.toml`, `engine/tests/contract/` khung chung, `engine/tests/conftest.py`, `bench/`, `ui/`.
- Mười luật L1-L10 của `.plans/lanes.md` mục 2 áp dụng nguyên văn. **L2:** pytest chỉ trên các thư mục test của làn (liệt kê ở Tiêu chí hoàn tất), không chạy `engine\tests` cả bộ. **L3:** làn này là chủ `requirements*.txt` nên được `pip install` vào `engine\.venv` (quy ước 16). **L10:** máy chủ do test khởi động chỉ được dừng theo PID/đối tượng của chính test.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 nguyên văn; nhắc: **cấm 6** (chỉ bind `127.0.0.1`, không `0.0.0.0`, không `::`), **cấm 3** (không thêm điểm giao tiếp, mã lỗi, trường, tên sự kiện nhật ký ngoài hợp đồng — `log_event_names` đã khóa nên **không** ghi sự kiện máy chủ vào `event_log`), **cấm 12** (không gửi gì ra ngoài máy), **cấm 13**.
- Quy ước 4: không gửi trường thừa; nhận input thì từ chối trường thừa (400). Quy ước 6: không ghi chữ nhận dạng/dịch hay token ra đĩa, nhật ký, stderr. Quy ước 13-14: kiểm token/Host/Origin trên **mọi** điểm, không phụ thuộc pywebview.
- Quy ước 3: lớp máy chủ chỉ gọi **phương thức Router đã khai báo** của từng workflow; không import `services/adapters/entities` của workflow.
- Main chỉ ráp (CLAUDE.md mục 2): không chứa kiểm token, định tuyến hay logic nghiệp vụ; những thứ đó ở `cross_cutting/web_server/`.
- Thư viện mới chỉ: `fastapi`, `uvicorn` (**không** `[standard]`: tránh `uvloop` và `httptools` — thêm DLL native cho PyInstaller), `python-multipart`; dev: `httpx` (cho `TestClient`). Mỗi gói ghim **đúng một bản**, chọn bản ổn định mới nhất đã phát hành **từ 14 ngày trở lên** (tra PyPI, ghi ngày phát hành vào NOTES). Cần gói khác thì dừng và báo.
- Không `torch`; không tải gì từ mạng ngoài `pip` cho ba gói trên.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill WCA (`SKILL.md`, `04`, `05` mục tác vụ nền, `06`, `07`).
3. Hợp đồng 1.1.0: Điều khoản A trọn vẹn (`endpoint_forms`, `error_codes`, `cross_cutting`); **mọi** `mandatory_rules` liên quan "Kết nối cục bộ" (dòng "Engine có ba chế độ" tới "Nhãn 401 và 500"); điểm giao tiếp của `translate_live`, `manage_packs`, `manage_settings`, `manage_glossary`, `inspect_audio_input`; kiểu `user_settings`, `session_request`, `session_state`, `session_started`, `session_summary`, `pack_upload`, `import_order`, `removal_order`, `glossary_query`, `glossary_update`, `probe_request`, `machine_profile`, `error_body`.
4. `.docs/LiveTranslate_02_KyThuat.md` mục 4.12 (kết nối), Bảng 7.1 (dòng 2b), Bảng rủi ro dòng "Trang web lạ"; `.docs/LiveTranslate_04_PhanRaWorkflow.md` mục `manage_settings`.
5. Khối checkpoint của `engine/main.py` và `routers.py` của năm workflow sẽ bọc; `audit_engine_session006.md` **không đọc** (CLAUDE.md mục 4); các hạng mục F1-F5 cần làm đã chép ở Việc 6 và Bàn giao.
6. `engine/README_dev.md` phần "Chạy Main" và "Thêm lệnh con".

## Việc cần làm, theo thứ tự

### Việc 1 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| W1 | Vị trí mã | `engine/cross_cutting/web_server/` (hạ tầng cắt ngang theo CLAUDE.md mục 2; **không** phải workflow, không có năm lớp). Các tệp: `config.py` (kiểu `WebConfig`), `guard.py` (kiểm Host/Origin/token), `routes.py` (bảng điểm giao tiếp → phương thức Router), `app.py` (`create_app`), `static.py` (trang tĩnh), `launcher.py` (ổ cắm, uvicorn, mở trình duyệt, tắt êm). Tên tệp có thể gộp/tách nếu gọn hơn; ranh giới trách nhiệm giữ nguyên |
| W2 | Công nghệ | FastAPI + uvicorn (h11) đúng công nghệ chốt, nhưng **dùng tối thiểu**: handler nhận `Request` thô, **không** mô hình pydantic (kiểm hình dạng đã ở Routers, quy ước 4; để FastAPI tự kiểm sẽ trả 422 sai nhãn hợp đồng). Tắt `docs_url`, `redoc_url`, `openapi_url` (ba đường này nếu để mặc định là điểm giao tiếp ngoài hợp đồng và không có token). Đặt `exception_handler` cho mọi lỗi của FastAPI/Starlette để thân luôn là `error_body` đúng nhãn hợp đồng |
| W3 | Bảng điểm giao tiếp | `routes.py` là **một bảng dữ liệu** `(method, path, form, router_attr, method_name)` cho 15 điểm ở Việc 4. Không viết tay 15 hàm handler; một bộ điều phối chung đọc bảng. Test đối chiếu bảng với `api_contract.yaml` (Việc 4) |
| W4 | Cổng kiểm (`guard.py`) | Thứ tự **Host → Origin → Sec-Fetch-Site → token**, mọi lỗi cùng một thân `401 ERR_UNAUTHORIZED` với `message = "unauthorized"` (không nói thiếu gì, tránh làm phép thử). Host: khớp không phân biệt hoa thường với `127.0.0.1:<cổng>` hoặc `localhost:<cổng>`; thiếu Host → 401. Origin: nếu có thì thuộc `{http://127.0.0.1:<cổng>, http://localhost:<cổng>}` ∪ `{dev_ui_origin}` (chỉ khi cấu hình khác rỗng); `Origin: null` → 401; không có Origin → cho qua. `Sec-Fetch-Site`: nếu có và bằng `cross-site` → 401 (`same-origin`, `same-site`, `none`, vắng → qua). Token: tiêu đề `X-LT-Token` so bằng `secrets.compare_digest` trên bytes; **form http, http_upload không chấp nhận token trong query** (tránh token lọt vào lịch sử, nhật ký truy cập, Referer); form http_download dùng tham số query `token` (E-009 sẽ dùng; E-007a chưa có điểm download nên chỉ cần hàm và test đơn vị) |
| W5 | Trang tĩnh | Chỉ kiểm Host (chống DNS rebinding), không kiểm token (trình duyệt điều hướng không gắn tiêu đề tùy ý). Phục vụ thư mục `ui_dist_dir` (cấu hình, tương đối với gốc kho = cha của `engine/`). Không có thư mục hoặc thiếu `index.html`: trả **một trang chẩn đoán cố định** (chuỗi trong mã, không JavaScript) nêu "UI chưa biên dịch: chạy build trong `ui/`" và địa chỉ API; **không** tự chế giao diện thay. Phòng thủ: chuẩn hóa đường dẫn, từ chối `..`, `%2e%2e`, `\`, ổ đĩa tuyệt đối, liên kết trỏ ra ngoài thư mục (test); đường dẫn không phải tệp → trả `index.html` (SPA) **chỉ khi** không có phần mở rộng; có phần mở rộng mà không tồn tại → 404 `ERR_NOT_FOUND` |
| W6 | Tiêu đề phản hồi | Mọi phản hồi: `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. Trang tĩnh thêm `Content-Security-Policy: default-src 'self'; connect-src 'self' ws://127.0.0.1:<cổng> ws://localhost:<cổng>; frame-ancestors 'none'; base-uri 'none'; object-src 'none'` (+ `style-src 'self' 'unsafe-inline'` chỉ nếu giao diện sau này cần; mặc định không). Không có CORS middleware. Với `dev_ui_origin` đặt: phản hồi đúng origin đó có `Access-Control-Allow-Origin: <origin>` và `Vary: Origin`; yêu cầu tiền kiểm `OPTIONS` (không mang token) chỉ được trả 204 khi Host đúng **và** Origin đúng bằng `dev_ui_origin`, kèm `Access-Control-Allow-Headers: X-LT-Token, Content-Type`, `Access-Control-Allow-Methods` đúng tập phương thức của bảng; ngược lại 401 |
| W7 | Phân tích yêu cầu | GET: tham số query là chuỗi, gom thành dict, **tham số lạ → 400** (Router sẽ từ chối trường thừa; điểm có `input: none` mà có query → 400). POST/PUT: `Content-Type: application/json`, thân ≤ `json_body_max_bytes` (1 MiB), phân tích bằng `json.loads` với `parse_constant` từ chối `NaN`/`Infinity`; thân không phải đối tượng JSON → 400. Điểm `input: none` mà có thân khác rỗng → 400. Tất cả lỗi này là `400 ERR_VALIDATION` (hợp đồng không có 413/415) |
| W8 | Phản hồi | Router trả `(nhãn, thân)`; máy chủ ánh xạ **nhãn → mã HTTP cùng số** và thân → JSON UTF-8 (`ensure_ascii=False`). Nhãn 200 với `ref: none` → thân JSON `null` (ghi README). Danh sách → mảng JSON. Ngoại lệ không bắt được (kể cả `ValueError` của điểm không có nhãn 400) → `500 ERR_INTERNAL`, `message = "internal error"`, `details = null`; ghi stderr **chỉ** tên lớp ngoại lệ và `method path` (không thân, không query, không tiêu đề) |
| W9 | Chạy Router chặn | Mọi lời gọi Router chạy bằng `run_in_threadpool` (Router đồng bộ; `start_session` chặn vài giây khi nạp mô hình — F3). Test: Router giả ngủ 2 s ở `start_session`; trong lúc đó `GET /session/current` trả lời dưới 250 ms |
| W10 | Ổ cắm và cổng | Launcher tự tạo ổ cắm TCP, `bind(("127.0.0.1", server_port))` (`server_port = 0` → cổng ngẫu nhiên; cố định được bằng cấu hình hoặc `--port`), đọc cổng thật, rồi trao ổ cắm cho uvicorn (`Server.serve(sockets=[sock])`) — không có khoảng hở "chọn cổng rồi mới bind". **Không** đặt `SO_REUSEADDR` (trên Windows nó cho tiến trình khác bind cùng cổng); trên Windows đặt `SO_EXCLUSIVEADDRUSE` nếu có. Cổng cố định bị chiếm → in lỗi ra stderr, thoát mã 1 |
| W11 | Token | `secrets.token_urlsafe(32)` mỗi lần khởi động; chỉ nằm trong bộ nhớ và trong đúng một dòng stderr (W12); không bao giờ vào tệp, `event_log`, báo lỗi hay phản hồi |
| W12 | Trao địa chỉ cho trang | Dòng stderr `listening: http://127.0.0.1:<cổng>/#api=http%3A%2F%2F127.0.0.1%3A<cổng>&token=<token>` và `webbrowser.open` đúng URL đó. **Dùng đoạn `#` (fragment) thay cho query**: fragment không bao giờ được trình duyệt gửi đi nên không lọt vào nhật ký truy cập, Referer hay lịch sử máy chủ. Hợp đồng ghi "tham số URL"; fragment thỏa điều đó và an toàn hơn. `api` thừa khi trang do chính engine phục vụ nhưng cần khi giao diện chạy ở máy chủ phát triển khác cổng. U-001 phải đọc rồi xóa fragment bằng `history.replaceState` |
| W13 | Mở trình duyệt | Chỉ sau khi máy chủ đã nhận kết nối (đợi cờ `started` của uvicorn, tối đa `browser_open_timeout_s` = 10 s), trong luồng riêng. `--no-browser` bỏ qua. Mở thất bại → cảnh báo stderr, engine vẫn chạy |
| W14 | Tắt êm | Ctrl+C / SIGTERM: uvicorn dừng nhận kết nối → Main kiểm phiên đang chạy (`get_session_state`), có thì `stop_session` → đóng `event_log` → thoát 0. Không có điểm `/shutdown` (hợp đồng không có; ghi backlog 1.2.0 cách người dùng thoát). Test trên POSIX; Windows ghi "chưa kiểm" |
| W15 | Ghi nhật ký máy chủ | Chỉ stderr, mức `warning` trở lên; **tắt nhật ký truy cập của uvicorn** (`access_log=False`) vì URL tải về mang token. Test: bắt toàn bộ stderr/logging trong một chuỗi yêu cầu có token, khẳng định token không xuất hiện ở đâu ngoài dòng `listening:` |
| W16 | Cấu hình | Bảng mới `[web]` trong `engine/configs/engine.toml`: `server_port = 0`, `ui_dist_dir = "ui/dist"`, `dev_ui_origin = ""`, `json_body_max_bytes = 1048576`, `upload_max_mb = 1024`, `browser_open_timeout_s = 10`. Main đọc, truyền xuống `WebConfig` (quy ước 2). Tham số dòng lệnh mới: `--port`, `--no-browser` (chỉ có nghĩa ở `--mode web`; dùng với `cli` → 400 như tham số lạ) |
| W17 | Tải tệp lên (`POST /packs/upload`) | Thân `multipart/form-data` với đúng hai phần: `file_name` (văn bản) và `content` (tệp). Phần thừa, thiếu, trùng → 400. Tên tệp gốc của phần `content` bị bỏ qua (hợp đồng: tên đi trong trường `file_name`). Giới hạn `upload_max_mb` (vượt → 400; hợp đồng không có 413). Đặt `max_part_size`/`max_files`/`max_fields` của bộ phân tích multipart tường minh (mặc định của Starlette quá nhỏ cho gói). Router nhận `content: bytes` nên **toàn bộ tệp nằm trong bộ nhớ một lần**; Việc 7c đo đỉnh bộ nhớ và ghi NOTES; nếu đỉnh > 2,5 × kích thước tệp thì ghi thêm vào `.plans/contract_1_2_backlog.md` đề xuất "tải lên theo luồng" (Orchestrator thêm), **không** tự đổi Router |
| W18 | Bản tin hợp đồng | Mọi lỗi dùng nhãn của hợp đồng: 400/401/404/409/422/424/503/500. Đường dẫn + phương thức không có trong bảng → `404 ERR_NOT_FOUND` (sau cổng kiểm); phương thức sai trên đường dẫn có → cũng 404 (hợp đồng không có 405) |

### Việc 2 — Workflow `manage_settings` (năm lớp, nghiệp vụ)

Hợp đồng: `get_settings` (`GET /settings`), `save_settings` (`PUT /settings`, nhãn 400), `get_settings_local` (`get_user_settings`, in_process, `called_by: export_diagnostics`). Mô tả hợp đồng: "Không có tệp thì trả giá trị mặc định; tệp hỏng thì dùng giá trị mặc định và không ghi đè cho tới khi người dùng lưu."

- **Configs** (`configs.toml`): giá trị mặc định (`ui_language`, hướng dịch mặc định `default_source_lang`/`default_target_lang`, `subtitle_font_scale = 1.0`, `subtitle_theme = "system"`, `show_source_line = true`, `measurement_mode = false`, `glossary_enabled = true`, thiết bị `null`), khoảng cỡ chữ `font_scale_min = 0.5`, `font_scale_max = 3.0`, độ dài tối đa chuỗi thiết bị (256). Mặc định là **giá trị cấu hình, không phải danh sách ngôn ngữ**: không kiểm ngôn ngữ có gói hay không (ngôn ngữ là dữ liệu của gói, quy ước 5), chỉ kiểm đúng định dạng `language_code` lấy từ `formats` của `shared_values`.
- **Entities:** `UserSettings` bất biến, chuyển qua lại với dict **chặt**: đúng 9 khóa, đúng kiểu (`bool` không lẫn `int`), `subtitle_theme` thuộc ba giá trị, `subtitle_font_scale` hữu hạn và trong khoảng, `input_device_name`/`input_host_api` cùng null hoặc cùng chuỗi không rỗng (hợp đồng: lưu theo tên + loại driver; một trong hai null mà hai không cùng null → 400).
- **Adapters:** kho tệp JSON UTF-8 tại `settings_file`: đọc (thiếu tệp → "chưa có"; không đọc được/không phải JSON/sai hình dạng → "hỏng"), ghi **nguyên tử** (tệp tạm cùng thư mục, `flush` + `fsync`, `os.replace`). Hỏng thì **không tự ghi đè** (kể cả khi `get_settings` được gọi nhiều lần); chỉ `save_settings` thay thế. Tệp tạm mồ côi do lần ghi dở trước đó bị bỏ qua khi đọc.
- **Services:** `get` → đã lưu hoặc mặc định; `save` → kiểm, ghi, trả bản đã ghi; một khóa (`threading.Lock`) cho đọc-ghi. Không dùng `event_log` (không có tên sự kiện; cũng không có nội dung cần ghi).
- **Routers:** khuôn như `manage_glossary`: `get_settings() -> (200, dict)`, `save_settings(payload) -> (200|400, ...)`, `get_settings_local()`. Trường thừa/thiếu/sai kiểu → `400 ERR_VALIDATION`. Không thể ghi đĩa (quyền, đầy đĩa) → `500 ERR_INTERNAL` (hợp đồng không có nhãn khác).
- **Test:** mặc định khi không có tệp; vòng ghi-đọc; ghi nguyên tử (giả lỗi giữa chừng: tệp cũ còn nguyên, không còn tệp tạm); tệp hỏng → mặc định và **tệp hỏng còn nguyên** sau `get`; lưu xong thì thay; mọi ràng buộc ở Entities (mỗi cái một test: thừa khóa, thiếu khóa, `bool`↔`int`, NaN/Infinity/âm/vượt khoảng, chủ đề lạ, thiết bị lệch cặp, mã ngôn ngữ sai định dạng); hai luồng lưu đồng thời không làm hỏng tệp; test hợp đồng `tests/contract/test_manage_settings_contract.py` theo khuôn các workflow trước (địa chỉ, form, nhãn, tên kiểu, `called_by`).

### Việc 3 — Khung máy chủ (`cross_cutting/web_server/`)

Làm W1-W16, W18. Điểm nhấn kiểm thử (mỗi dòng ít nhất một test đỏ khi bỏ đoạn mã tương ứng):

1. Mọi điểm trong bảng: thiếu token → 401; token sai → 401; token đúng nhưng Host `evil.example:<cổng>` → 401; Host đúng cổng khác → 401; Origin `http://evil.example` → 401; `Origin: null` → 401; `Origin: http://127.0.0.1:<cổng khác>` → 401 (khi chưa đặt `dev_ui_origin`); `Sec-Fetch-Site: cross-site` → 401; token trong query của điểm form `http` → 401.
2. `dev_ui_origin` đặt: Origin đó qua, có `Access-Control-Allow-Origin`; origin khác vẫn 401; `OPTIONS` đúng/sai.
3. Thân 401 giống hệt nhau cho mọi nguyên nhân (không có oracle).
4. `/docs`, `/redoc`, `/openapi.json` trả 404 (và không phải trang của FastAPI).
5. Chạy thật: một máy chủ uvicorn trong luồng của test trên `127.0.0.1:0`; gửi yêu cầu thô bằng `http.client` với Host/Origin tùy ý (TestClient không đi qua ổ cắm). Kiểm: bind chỉ `127.0.0.1` (`getsockname()`), cổng thứ hai không bind được vào cùng cổng, thân phản hồi UTF-8 có dấu tiếng Việt nguyên vẹn.
6. Trang tĩnh: không có `ui_dist_dir` → trang chẩn đoán; có `index.html` → phục vụ; đường dẫn thoát (`/../`, `/%2e%2e/`, `/..%5c`, `C:\`, liên kết trỏ ngoài — bỏ qua phần liên kết nếu hệ điều hành không tạo được) → không bao giờ đọc ngoài thư mục; có phần mở rộng không tồn tại → 404; Host sai → 401.
7. Token không lộ (W15); JSON `NaN` → 400; thân quá lớn → 400; `Content-Type` sai → 400.
8. Router giả ném `ValueError` → 500 `internal error`, ngoại lệ không rò thông điệp; stderr chỉ có tên lớp + `method path`.

### Việc 4 — Bảng điểm giao tiếp và test đối chiếu hợp đồng

15 điểm của E-007a (nhãn lấy từ hợp đồng, **không** viết lại nhãn bằng tay: test đọc `api_contract.yaml`):

| Workflow | Điểm |
|---|---|
| `translate_live` | `GET /session/current`, `POST /session/start`, `POST /session/stop` |
| `manage_packs` | `GET /packs`, `POST /packs/verify`, `POST /packs/import`, `POST /packs/upload` (form `http_upload`), `POST /packs/remove`, `GET /packs/licenses` |
| `manage_settings` | `GET /settings`, `PUT /settings` |
| `manage_glossary` | `GET /glossary`, `PUT /glossary` |
| `inspect_audio_input` | `GET /audio/devices`, `POST /audio/probe` |

Hoãn (ghi tường minh trong test, mỗi điểm một phiên chủ): E-007b — `WS /ws/subtitles`, `WS-MSG render_ack`, `POST /clock/probe`; E-008 — `GET /machine/hardware`, `POST /machine/assess`, `GET /machine/profile`, `PUT /machine/tier`; E-009 — `POST /diagnostics/export`, `GET /diagnostics/download`.

Test `tests/web/test_contract_coverage.py` (khóa chống bịa và chống sót):
- Đọc `api_contract.yaml`; lấy mọi điểm có `called_by` chứa `external` và `form` thuộc `{http, http_upload, http_download, websocket, ws_message}`; **mỗi điểm phải nằm đúng một trong hai tập** "đã làm" (bảng `routes.py`) hoặc "hoãn" (tập tường minh trong test kèm tên phiên). Thêm điểm vào hợp đồng mà không xếp → test đỏ.
- Mọi tuyến đã đăng ký trên ứng dụng (trừ trang tĩnh/`OPTIONS`) phải có trong hợp đồng với đúng `METHOD path`. Tuyến dư → đỏ.
- Với mỗi điểm đã làm: thiết bị Router giả trả từng nhãn đã khai báo (200 và mọi nhãn lỗi) → HTTP trả đúng số và đúng `error_body.code` tương ứng; nhãn **không** khai báo mà Router giả trả → `500`.
- `ref: none` → thân `null`; `list[...]` → mảng.

### Việc 5 — Main, chế độ `web`

- `--mode web` (mặc định): đọc cấu hình, kiểm cấm PyTorch (như hiện nay), dựng Router (`manage_packs`, `manage_glossary`, `manage_settings`, `inspect_audio_input`, và chuỗi phiên bằng `build_session_router` đã có của E-006), tạo token, gọi `launcher`. Nhập mô-đun nặng (sounddevice, sherpa-onnx, ctranslate2) **chỉ khi** cần, như E-006; Router phiên được dựng nạp chậm nếu có thể mà không đổi hành vi (nếu không, dựng ngay lúc khởi động và ghi vào NOTES thời gian khởi động).
- `--mode cli` không đổi; `--mode desktop` vẫn "chưa có ở bản này (E-010)".
- Giữ nguyên `CLI_COMMANDS` và hành vi hai lệnh con hiện có. Ở `web` không có lệnh con.
- Main **không** chứa: kiểm token, bảng tuyến, đọc tệp hồ sơ máy, chọn gói. Hồ sơ máy do E-008 nạp; ở E-007a không ai gọi `apply_profile`.
- Test ở `engine/tests/main/`: `--mode web` ráp đúng năm Router và không ráp gì thừa; bảng lệnh con vẫn `{import-pack, replay}`; `--port`/`--no-browser` ở `--mode cli` → 400 (mã thoát 2); `--mode web` không có `--no-browser` trong test thì `webbrowser.open` được thay bằng bản giả (test không mở trình duyệt thật).

### Việc 6 — Khóa hai hành vi của E-006 chưa có test (F1, F2 của audit)

Chỉ test, trừ khi test lộ lỗi thật:
- **C5:** hai lỗi đến gần đồng thời (nhận dạng báo lỗi và thu âm báo mất micro cùng lúc, hoặc `_fail` gọi hai lần) → đúng **một** `session_notice` mã lỗi, đúng **một** `session_end`, đúng một lần dừng chuỗi. Cắn thử: bỏ cờ chặn chạy lại của `_fail` → test đỏ.
- **C6:** phiên đang `failing` mà `source_ended` đến sau (hoặc ngược lại) → `ended_reason = 'error'` và `error_code` giữ mã lỗi đầu. Cắn thử: bỏ quy tắc "lỗi thắng" → test đỏ.
Ghi kết quả cắn vào NOTES. Sửa `services.py` của `translate_live` **chỉ khi** test chứng minh lỗi; sửa tối thiểu, ghi lý do. Không thay đổi hành vi khác.

### Việc 7 — Đầu-cuối thật (`@pytest.mark.e2e`, bỏ qua mặc định)

Bật bằng `LT_PACKS_DIR` / `LT_PACK_ARCHIVES_DIR` / `LT_MODELS_DIR` như E-006 (đọc README).

- **7a. Tiến trình thật** (POSIX; Windows ghi "chưa kiểm"): khởi động `engine\.venv\Scripts\python engine\main.py --mode web --no-browser --data-root <tạm>` bằng `subprocess`, đọc stderr tới dòng `listening:`, tách cổng và token. Qua `http.client`: không token → 401; Host sai → 401; `GET /settings` → mặc định; `PUT /settings` rồi dừng và khởi động lại engine → còn nguyên; `POST /session/start` → `503 ERR_NOT_READY` (**đúng hợp đồng**, ghi rõ trong test vì sao); `GET /` → trang chẩn đoán 200; SIGINT → thoát 0 và không còn tiến trình con.
- **7b. Trong tiến trình**: dựng ứng dụng bằng `create_app` với Router thật (gói bốn thật từ `LT_PACKS_DIR`, `apply_profile` do **chính test** gọi với hồ sơ máy dựng tay theo kiểu `machine_profile`, `tuning` theo R1-R6 như E-006 Việc 5). Qua HTTP: `POST /session/start` (nguồn `file`, WAV ghép từ `test_wavs` của nhà phát hành trong thư mục tạm như E-006), thăm dò `GET /session/current` tới khi `active=false`, `POST /session/stop` → `session_summary`: `final_segment_count=3`, `translated_segment_count=3` (vi→en), như `engine replay`. Lần thứ hai `POST /session/start` khi đang chạy → 409. Lần start thứ hai **trong lúc** start đầu còn đang nạp mô hình → 409 hoặc chờ theo đúng hành vi E-006 (đọc mã, ghi lại).
- **7c. Tải lên:** `POST /packs/upload` với zip gói thật nhỏ nhất trong `LT_PACK_ARCHIVES_DIR` → 200 và `GET /packs` thấy gói; zip hỏng → 422; tệp 300 MB dữ liệu ngẫu nhiên đặt tên `x.zip` (dụng cụ đo truyền tải, **không** trình bày như số đo mô hình) → 422 và ghi **đỉnh cấp phát Python** (`tracemalloc`) so với kích thước tệp vào NOTES; thân quá `upload_max_mb` → 400.

### Việc 8 — Tài liệu và ghi chú bàn giao

README (`engine/README_dev.md`): mục "Chế độ web" — lệnh chạy, `--port`, `--no-browser`, dòng `listening:`, bảng 15 điểm, thân `null`, cách thêm điểm giao tiếp (một dòng vào bảng + Router), cách chạy test của làn, cách bật `dev_ui_origin`. Khối checkpoint ở đầu tệp chính của `cross_cutting/web_server/` (nếu nhiều tệp, ở `app.py`) và `services.py` của `manage_settings`; cập nhật khối `main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#007a`. NOTES bắt buộc: W1-W18 đã làm thế nào; phiên bản đã ghim + ngày phát hành; danh sách thư viện kéo theo có phần native (`pydantic-core`…) cho P-000; đỉnh bộ nhớ tải lên; thời gian khởi động `--mode web`; "Cần từ Orchestrator".

## Bàn giao giữa làn

Làn này không cần tệp của B-003b. Việc cần tệp ngoài `allow` thì **không làm**, ghi vào NOTES "Cần từ làn khác": `tệp | thay đổi chính xác | lý do | chặn việc nào`.

## Bàn giao cho E-007b (ghi vào NOTES "Cần cho E-007b")

- `create_app` nhận thêm bảng tuyến WebSocket mà không đổi cổng kiểm: viết `guard` để tái dùng cho `websocket` (token trong query `token`, vẫn kiểm Host và Origin **trước khi** chấp nhận kết nối; sai thì đóng 4401 hoặc từ chối bắt tay, không chấp nhận rồi mới đóng).
- Thư viện WebSocket (`websockets`) thêm ở E-007b, không ở phiên này.
- F4: `publish_subtitles` đang ghi nhật ký khi giữ khóa toàn cục; E-007b đo với nhiều giao diện và dời ra ngoài khóa nếu nghẽn.
- F5: giao diện không được giả định `session_ready` đến trước `source_ended` với tệp rất ngắn.

## Điểm dễ sai

1. Để FastAPI tự kiểm hình dạng → trả 422 sai nhãn; thân lỗi không phải `error_body`.
2. Quên tắt `/docs`, `/redoc`, `/openapi.json` → điểm giao tiếp không token, ngoài hợp đồng.
3. Kiểm Host nhưng không kiểm Origin (hoặc ngược lại): DNS rebinding và CSRF khác nhau; cần cả hai.
4. So token bằng `==` (rò thời gian); chấp nhận token trong query ở điểm không phải tải về (lọt vào lịch sử).
5. Nhật ký truy cập mặc định của uvicorn in URL (kèm token tải về).
6. `SO_REUSEADDR` trên Windows cho tiến trình khác chiếm cổng.
7. Chọn cổng bằng cách bind thử rồi đóng, rồi mới khởi động máy chủ (khoảng hở).
8. Handler đồng bộ gọi thẳng trong vòng lặp sự kiện → `start_session` chặn mọi yêu cầu khác.
9. Trang tĩnh trả tệp ngoài thư mục qua `..` hoặc ổ đĩa tuyệt đối.
10. Thêm tên sự kiện nhật ký mới cho "máy chủ khởi động" (cấm: `log_event_names` khóa).
11. Lưu cài đặt ghi thẳng đè tệp: mất điện giữa chừng làm hỏng cả bản cũ.
12. `bool` là `int` trong Python: `subtitle_font_scale: true` lọt qua kiểm số.
13. Nhầm "chưa bắt đầu được phiên" (503 chờ E-008) với lỗi; thêm đường vòng nạp hồ sơ vào Main.
14. Main chứa logic bảo mật hoặc bảng tuyến (phải ở `cross_cutting/web_server/`).
15. Test máy chủ dùng cổng cố định (chập chờn khi hai làn chạy cùng lúc): luôn cổng 0.

## Dừng và báo khi

- Cần sửa ngoài `allow`, hoặc Router của workflow khác thiếu phương thức hợp đồng liệt kê.
- Hợp đồng và `mandatory_rules` mâu thuẫn nhau ở điểm kết nối, hoặc cần thêm điểm/mã lỗi/trường.
- Bản FastAPI/uvicorn/python-multipart mới nhất ≥ 14 ngày không chạy được trên Python 3.11 hoặc kéo theo thư viện có giấy phép không cho doanh nghiệp dùng (ghi tên gói).
- Muốn thêm thư viện khác ba gói đã nêu.
- Test của workflow cũ phải đổi để qua.

## Tiêu chí hoàn tất

- `engine\.venv\Scripts\python -m pytest engine\tests\manage_settings engine\tests\web engine\tests\main engine\tests\contract\test_manage_settings_contract.py engine\tests\translate_live -q` xanh **3 lần liên tiếp** (dán số).
- Test e2e (Việc 7) xanh: dán đầu ra thật; phần chưa chạy được ghi "chưa kiểm" kèm lý do.
- Mỗi gạch ở Việc 3 và hai cắn thử của Việc 6 có kết quả "đỏ khi bỏ đoạn mã" (dán).
- `py -3.11 .contracts\tools\check_contract.py .contracts` vẫn 0 lỗi (đọc, không sửa).
- `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave3b.toml check` không báo tệp ngoài `allow` của làn E-007a.
- Danh sách tệp tạo/sửa/xóa; NOTES đủ mục ở Việc 8.

## Báo cáo

Khuôn như E-006: việc đã làm theo số Việc; số test 3 lần; kết quả cắn thử; số đo tham khảo (khởi động `--mode web`, đỉnh bộ nhớ tải lên); danh sách tệp; "Cần từ làn khác"/"Cần cho E-007b"/"Cần từ Orchestrator"; điều **chưa kiểm** (đặc biệt Windows: Ctrl+C, `SO_EXCLUSIVEADDRUSE`, mở trình duyệt thật).
