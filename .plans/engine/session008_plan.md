# Plan phiên 008 — engine (E-007b: WebSocket phụ đề, `render_ack`, `clock_probe`, nhiều giao diện, ghim thư viện)

Mã trong roadmap: E-007b · Soạn: Orchestrator, 24/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng 1.1.0 (Điều khoản B `publish_subtitles`; `endpoint_forms.websocket` và `ws_message`; `mandatory_rules` về nhiều giao diện và `clock_probe`), `audit_engine_session007.md` (F1-F3, mục 8), `audit_engine_session006.md` (F4, F5), `CLAUDE.md` quy ước 4, 6, 7, 13, điều cấm 3, 6, 12, 13.

## Bối cảnh và phạm vi

E-007a đã có máy chủ cục bộ với 15 điểm HTTP, cổng kiểm token/Host/Origin và `guard.check_websocket` (chưa ai gọi). Phiên này thêm **ba điểm giao tiếp còn lại của `publish_subtitles`** và bật WebSocket ở máy chủ:

| Điểm | Form | Việc |
|---|---|---|
| `WS /ws/subtitles` | websocket | nhận `subscribe_request` (query), đẩy `stream_message` tới giao diện |
| `WS-MSG render_ack` | ws_message | giao diện báo đã vẽ một bản tin → sự kiện nhật ký `ui_rendered` |
| `POST /clock/probe` | http | trả `clock_probe_reply`; ghi `clock_offset_estimated` |

Sau phiên này, các điểm `external` còn hoãn chỉ thuộc E-008 (4 điểm máy) và E-009 (chẩn đoán); test đối chiếu hợp đồng của E-007a phải cập nhật tập "hoãn" cho đúng.

**Sự thật cần nhớ:** `start_session` vẫn trả `503 ERR_NOT_READY` cho tới E-008, nên engine chạy thật ở chế độ `web` vẫn chưa phát được phụ đề. Vì vậy phần đầu-cuối của phiên này dùng **phiên trong tiến trình** (Router giả hoặc chuỗi thật nối bằng `apply_profile` do test gọi) và client WebSocket thật nối qua ổ cắm thật. Không thêm lối tắt nào vào Main để vượt 503.

Lưu ý bench: `bench score_run` hiện **từ chối** nhật ký có `ui_rendered` ("chưa hỗ trợ", chờ B-004). Chuỗi `engine replay` ở chế độ `cli` không có giao diện nên không sinh sự kiện này; **không** sửa bench ở phiên này.

## Làn và phạm vi ghi

- **Làn:** E-007b (một mình). Cấu hình: `.plans/lanes/wave4a.toml`. Chụp `check_scope.py --lanes-file .plans\lanes\wave4a.toml snapshot` một lần trước khi mở phiên.
- **Được ghi** (`allow`): `engine/workflows/publish_subtitles/**`, `engine/tests/publish_subtitles/**`, `engine/tests/contract/test_publish_subtitles*.py`, `engine/cross_cutting/web_server/**`, `engine/tests/web/**`, `engine/tests/e2e/**`, `engine/tests/main/**`, `engine/main.py`, `engine/README_dev.md`, `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/engine.toml`.
- **Chỉ đọc:** mọi workflow khác (gọi qua Router đã khai báo), `shared_values.toml`, `bench/`, `ui/`, `.contracts/`.
- Mười luật L1-L10 của `.plans/lanes.md` áp dụng. Làn này là chủ `requirements*.txt` nên được `pip install` vào `engine\.venv` (quy ước 16). **L10:** chỉ dừng tiến trình do chính test khởi động.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 nguyên văn. **Cấm 3:** không thêm điểm, trường, mã lỗi, tên sự kiện ngoài hợp đồng (các tên cần dùng đều đã có: `ui_rendered`, `clock_offset_estimated`, `message_sent`). **Cấm 6:** vẫn chỉ `127.0.0.1`. **Cấm 12:** không gửi gì ra ngoài máy.
- Quy ước 4: nhận input thì từ chối trường thừa; bản tin sai định dạng **bị bỏ và ghi một dòng stderr** (không kèm nội dung bản tin, token, chữ phụ đề). Quy ước 6: không ghi chữ phụ đề, token ra đĩa hay stderr. Quy ước 7: mốc so với giao diện dùng đồng hồ hệ thống (`wall_ms`).
- Quy ước 3: lớp máy chủ chỉ gọi **phương thức Router đã khai báo**; không import `services/adapters/entities` của `publish_subtitles`.
- Thư viện mới: **`wsproto`** (thuần Python, chỉ cần `h11` đã có) — ghim một bản ổn định mới nhất đã phát hành từ 14 ngày trở lên, ghi ngày phát hành vào NOTES. **Không** thêm `websockets` (bản dựng có phần mở rộng C). Nếu `uvicorn==0.54.0` với `ws="wsproto"` không chạy được, dừng và báo (đừng đổi sang gói khác).
- Không `torch`; không tải gì ngoài `pip`.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2. 2. Skill WCA (`SKILL.md`, `04`, `06`, `07`). 3. Hợp đồng 1.1.0: `endpoint_forms`, Điều khoản B `publish_subtitles` (5 điểm), kiểu `subscribe_request`, `stream_message`, `render_ack`, `clock_probe`, `clock_probe_reply`, `log_event` (chú thích ở trên nó), `mandatory_rules` về nhiều giao diện và đồng hồ. 4. Khối checkpoint và NOTES của `engine/cross_cutting/web_server/app.py`, `guard.py`, `launcher.py`, `engine/workflows/publish_subtitles/services.py` (EXP-001..004 và dòng "render_ack … probe_clock chưa làm"). 5. `engine/README_dev.md` mục "Chế độ web". `audit_engine_session007.md` **không đọc** (CLAUDE.md mục 4); các hạng mục cần làm đã chép ở đây.

## Việc cần làm, theo thứ tự

### Việc 1 — Thư viện và ghim (F1, F2 của audit E-007a)

- Cài `wsproto` vào `engine\.venv`; ghim vào `requirements.txt`.
- **F1:** ghim thêm **toàn bộ thư viện kéo theo thời gian chạy** của `fastapi`, `uvicorn`, `python-multipart`, `wsproto` (lấy từ `pip freeze` của venv, trừ gói chỉ-dev), cùng cách `requirements-dev.txt` đang làm. Bản đã kiểm trong audit E-007a: `starlette==1.9.0`, `pydantic==2.14.1`, `pydantic_core==2.50.1`, `anyio==4.15.1`, `h11==0.16.0`, `click==8.5.0`, `idna==3.20`, `typing_extensions==4.16.0`, `typing-inspection==0.4.4`, `annotated-types==0.8.0`, `annotated-doc==0.0.5`. Dựng venv sạch thứ hai từ `requirements.txt` + `requirements-dev.txt` và chạy test làn để chứng minh ghim đủ (ghi kết quả).
- **F2:** `certifi` dev: ghim bản cũ nhất thỏa `httpx==0.28.1`, phát hành ≥ 14 ngày; không được thì ghi lý do trong NOTES.
- Cập nhật chú thích đầu `requirements.txt`.

### Việc 2 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| X1 | Địa chỉ | `WS /ws/subtitles?client_id=<id>&last_seq=<n>&token=<token>`. `client_id` khớp mẫu `shared_values`/`formats` của `client_id` (1..64 ký tự `a-z0-9-`); `last_seq` số nguyên ≥ 0 (không dấu, không phần thập phân, không khoảng trắng); khóa thiếu/thừa/trùng → từ chối |
| X2 | Cổng kiểm | Gọi `guard.check_websocket` **trước khi chấp nhận** kết nối (Host, Origin, Sec-Fetch-Site, token trong query). Thất bại → không `accept`: đóng bằng mã chính sách; trình duyệt thấy bắt tay bị từ chối. Tham số hỏng (X1) → cùng cách; thử trả bắt tay HTTP 400 `ERR_VALIDATION` bằng phần mở rộng `websocket.http.response` nếu uvicorn+wsproto cho phép, nếu không thì đóng trước `accept` và **ghi rõ trong NOTES** hợp đồng 400 được hiện thực bằng cách nào |
| X3 | Vòng gửi | Mỗi kết nối: `Router.subscribe(client_id, last_seq)` → một vòng gửi lấy từng bản tin từ `Subscriber` và gửi **một khung văn bản JSON** đúng hình `stream_message` (`ensure_ascii=False`). **Không chờ bận**; không chặn vòng sự kiện (lấy tin bằng luồng/hàm chờ có thời gian chờ `ws_poll_interval_s`). Gửi quá `ws_send_timeout_s` → đóng kết nối (mã 1013), `unsubscribe`; người nhận chậm không được làm chậm người phát hay giao diện khác |
| X4 | Dọn dẹp | Mọi đường kết thúc (giao diện đóng, mạng đứt, lỗi, tắt máy chủ, bị thay bằng cùng `client_id`) đều gọi `unsubscribe` đúng một lần, kết thúc vòng gửi, không rò luồng. Đăng ký lại cùng `client_id`: kết nối cũ đóng (mã 1000, lý do ngắn "replaced"), kết nối mới chạy |
| X5 | Số kết nối | Tối đa `ws_max_clients` (16): vượt → từ chối trước `accept` như X2. Kích thước khung nhận tối đa `ws_max_message_bytes` (4096); vượt → đóng 1009 |
| X6 | Nhận bản tin | Khung văn bản JSON đối tượng, đúng 4 khóa của `render_ack` (`client_id`, `session_id`, `seq`, `rendered_wall_ms`), đúng kiểu (`bool` không phải số); `client_id` **phải bằng** `client_id` của kết nối (khác → bỏ). Hợp lệ → `Router.acknowledge_render(payload)`. Sai: bỏ + một dòng stderr `ignored malformed render_ack` (không kèm nội dung). Khung nhị phân/loại tin lạ: bỏ như trên. Kết nối **không** đóng vì bản tin sai (hợp đồng: bỏ và ghi) |
| X7 | `acknowledge_render` (Router mới) | Ghi sự kiện `ui_rendered` (stage `ui`): `session_id` = của bản tin, `count` = `seq`, `peer_wall_ms` = `rendered_wall_ms`, `client_id`. Không có kết quả trả. Lỗi nhật ký không làm hỏng kết nối (cảnh báo stderr một lần, như EXP-003) |
| X8 | `probe_clock` (Router mới) | `POST /clock/probe`, input `clock_probe` đúng 2 khóa (`client_id` hợp lệ theo X1, `client_wall_ms` số nguyên) → 200 `{client_wall_ms: <nguyên văn>, engine_wall_ms: <đồng hồ hệ thống lúc nhận>}`; sai → 400 `ERR_VALIDATION`. Mỗi lần gọi ghi `clock_offset_estimated` (stage `session`): `client_id`, `clock_offset_ms = client_wall_ms − engine_wall_ms`, `session_id` của phiên đang chạy hoặc null. Ghi rõ trong README: ước lượng một chiều, gồm độ trễ gửi (cỡ ms trên loopback); chọn lượt tốt nhất là việc của bên đọc nhật ký |
| X9 | Đồng hồ | `engine_wall_ms` lấy từ `SystemClock` đã có (tiêm được cho test). Không dùng `time.time()` trực tiếp trong Services |
| X10 | Cấu hình | Thêm vào bảng `[web]` của `engine.toml`: `ws_max_clients = 16`, `ws_max_message_bytes = 4096`, `ws_send_timeout_s = 5`, `ws_poll_interval_s = 0.25`. `WebConfig` và test khóa "đúng các khóa" cập nhật theo. Không đổi giá trị đã có |
| X11 | Launcher | `ws="none"` → `ws="wsproto"`. Giữ `lifespan="off"`, `access_log=False`. Tắt êm: đóng mọi kết nối WebSocket (mã 1001) **trước** khi dừng máy chủ, `unsubscribe` hết, thoát mã 0 trong thời gian ngắn (test: có 3 kết nối mở mà SIGINT vẫn thoát trong 5 s) |
| X12 | Main | Dùng **cùng một** `PublishSubtitlesRouter` của chuỗi phiên cho WebSocket (không dựng bản thứ hai); Main chỉ ráp. Thêm ba điểm vào bảng `routes.py`/bộ WebSocket theo cách E-007a đã làm (một bảng dữ liệu, test đối chiếu hợp đồng) |

### Việc 3 — `publish_subtitles` (Router, Services, test)

Thêm `acknowledge_render(payload)` và `probe_clock(payload)` vào Router theo khuôn các Router khác (kiểm chặt, `(nhãn, thân)`), kiểu thân ở Entities, nhật ký qua `event_log` hiện có. Cập nhật khối checkpoint (xóa dòng "chưa làm"). Test: hình dạng chặt cho cả hai (thiếu/thừa khóa, sai kiểu, `bool`, `client_id` sai mẫu), nhãn 200/400 đúng hợp đồng, sự kiện nhật ký đúng trường, `clock_offset_ms` tính đúng với đồng hồ giả (công thức X8), lỗi nhật ký không ném.

### Việc 4 — Máy chủ: WebSocket (`cross_cutting/web_server/`)

Làm X1-X6, X10-X12. Mỗi dòng dưới đây có ít nhất một test đỏ khi bỏ đoạn mã tương ứng:

1. Không token / token sai / Host lạ / Origin lạ / `Origin: null` / `Sec-Fetch-Site: cross-site` → bắt tay bị từ chối, **không** có bản tin nào gửi đi, Router không bị `subscribe`. Client thật: thư viện WebSocket thuần Python tối thiểu trong test (gói dev `websockets` **không** được thêm; dùng ổ cắm thô + khung viết tay, hoặc `wsproto` làm client) — chọn một, ghi NOTES.
2. Kết nối đúng → nhận được: bản tin phát sau khi nối; `last_seq` trong lịch sử (3 trường hợp EXP-004: 0, còn trong lịch sử, quá cũ/lớn hơn); thứ tự `seq` tăng, không trùng, không nhảy; từng khung đúng hình `stream_message`.
3. Hai/ba giao diện cùng lúc: cùng nhận mọi bản tin; một giao diện đóng không ảnh hưởng giao diện khác; cùng `client_id` đăng ký lại thay kết nối cũ (X4).
4. Người nhận chậm (không đọc khung): người phát không bị chặn (đo thời gian `publish_item` với người nhận bị treo), chữ tạm bị bỏ theo EXP-002, câu chốt vẫn tới khi đọc lại.
5. Tham số hỏng (X1): thiếu/thừa/trùng khóa, `client_id` hoa/dài/ký tự lạ, `last_seq` âm/thập phân/chữ → từ chối; vượt `ws_max_clients` → từ chối.
6. `render_ack` hợp lệ → có đúng một sự kiện `ui_rendered` với trường đúng (đọc từ nhật ký thật ghi vào thư mục tạm); sai hình/sai `client_id`/nhị phân/quá lớn → bỏ, kết nối còn sống, có dòng stderr không chứa nội dung.
7. Dọn dẹp: sau mỗi kịch bản (đóng bình thường, đứt đột ngột, bị thay, tắt máy chủ) số `Subscriber` của Router về 0 và số luồng của tiến trình về mức trước kịch bản (có chờ ngắn).
8. Token không lộ: chạy chuỗi kết nối có token, bắt toàn bộ stderr/logging, khẳng định token và chữ phụ đề không xuất hiện.
9. `POST /clock/probe`: qua cổng kiểm như mọi điểm HTTP; 200 đúng hình; sai → 400; nằm trong test đối chiếu hợp đồng.
10. `tests/web/test_contract_coverage.py`: tập "hoãn" chỉ còn E-008 và E-009; ba điểm mới nằm trong tập "đã làm"; điểm WebSocket kiểm cả địa chỉ `WS /ws/subtitles` lẫn `WS-MSG render_ack`.

### Việc 5 — F4: khóa toàn cục khi nhiều giao diện (đo, không sửa trừ khi có lỗi)

`publish_item` ghi nhật ký **khi đang giữ khóa toàn cục** (EXP-001; đúng thiết kế để `seq` và thứ tự `message_sent` khớp nhau). Đo: một phiên phát 2 000 bản tin với 1, 3 và 8 người nhận (một nửa chậm), ghi `publish_item` p50/p99/max (đồng hồ đơn điệu, ghi CPU/RAM/số nhân vào NOTES theo quy ước 8). **Không đặt ngưỡng mới**; báo số cho Orchestrator. Chỉ sửa `services.py` nếu thấy người nhận chậm làm chậm người phát (đó là lỗi thật, ghi lý do).

### Việc 6 — Đầu-cuối thật (`@pytest.mark.e2e`, bỏ qua mặc định)

Khởi động `main.py --mode web --no-browser` bằng `subprocess`, đọc `listening:`, nối WebSocket thật bằng client của Việc 4.1; kiểm: bắt tay đúng/sai, `POST /clock/probe` qua HTTP, tắt êm với kết nối mở (X11). Phần phát phụ đề có thật cần phiên dịch, mà `start_session` còn 503: dùng **test trong tiến trình** (máy chủ trong luồng test, chuỗi thật của E-006 nối bằng `apply_profile` do test gọi, nguồn là tệp WAV thật của E-004/E-006) để một client WebSocket thật nhận ≥ 1 câu chốt và bản dịch (vi→en) khớp thứ tự `seq`, sau đó gửi `render_ack` và thấy `ui_rendered` trong nhật ký. Không có mô hình → bỏ qua có ghi lý do.

### Việc 7 — Tài liệu và checkpoint

`engine/README_dev.md`: mục "Chế độ web" thêm WebSocket (địa chỉ, tham số, bản tin, mã đóng), `render_ack`, `clock/probe` và hạn chế của `clock_offset_ms`. Khối checkpoint ở đầu `services.py` của `publish_subtitles` và các tệp `app.py`, `main.py` được cập nhật; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#008`; nêu cho U-001: F5 (giao diện không giả định `session_ready` đến trước `source_ended` với tệp rất ngắn) và quy tắc `client_id`.

## Dừng và báo khi

Cần sửa ngoài phạm vi ghi; `wsproto` không chạy với `uvicorn==0.54.0`; hợp đồng không cho cách hiện thực nhãn 400 của WebSocket mà không thêm trường/mã; test cũ ngoài `tests/web` và `tests/main` phải đổi; sửa `translate_live` hay workflow khác mới qua được.

## Tiêu chí hoàn tất

- `engine\.venv\Scripts\python -m pytest engine\tests\publish_subtitles engine\tests\web engine\tests\main engine\tests\contract\test_publish_subtitles_contract.py engine\tests\manage_settings engine\tests\translate_live -q` xanh **3 lần liên tiếp** (dán số).
- Chạy đầu-cuối (Việc 6) trên Windows, dán kết quả thật; phần chưa chạy được ghi "chưa kiểm".
- Cắn thử một đoạn (dán kết quả, khôi phục mã sau đó), tối thiểu: bỏ `check_websocket`; bỏ kiểm `client_id` của `render_ack`; bỏ `unsubscribe` khi ngắt; gửi đồng bộ trong vòng sự kiện; bỏ `last_seq` khi nối lại; `ws_max_clients` không áp dụng; `ws="none"`; bỏ ghi `ui_rendered`; công thức `clock_offset_ms` đảo dấu.
- `check_contract.py`: 0 lỗi. `check_scope.py --lanes-file .plans\lanes\wave4a.toml check`: không tệp ngoài `allow`.
- Venv sạch dựng lại từ hai tệp requirements chạy được test làn (Việc 1).

## Báo cáo

Khuôn như E-007a: việc đã làm, số test 3 lần, kết quả cắn, số đo F4 (p50/p99/max theo số người nhận, máy đo), danh sách tệp tạo/sửa/xóa, NOTES (nhãn 400 của WebSocket hiện thực thế nào; client WebSocket của test), điều chưa kiểm, mục "Cần Orchestrator biết".
