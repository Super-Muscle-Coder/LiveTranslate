# Prompt mở đầu — phiên 008, engine (E-007b: WebSocket phụ đề + `render_ack` + `clock_probe` + ghim thư viện)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy **một mình** (một làn), sau khi E-007a đã commit. Dự kiến 5-6 giờ; không cần máy yên. Có thể chạy cùng lúc với phiên S-002 hoặc P-000 (không ghi `engine/`), nhưng P-000 nên chờ phiên này xong.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng 1.1.0 đã duyệt). E-007a đã mở chế độ `web` với 15 điểm HTTP và cổng kiểm token/Host/Origin. Phiên **E-007b** thêm ba điểm còn lại của `publish_subtitles`: `WS /ws/subtitles` (đẩy phụ đề tới nhiều giao diện), `WS-MSG render_ack` (ghi `ui_rendered`) và `POST /clock/probe` (ghi `clock_offset_estimated`); bật WebSocket ở máy chủ bằng `wsproto`; ghim đủ thư viện kéo theo của `requirements.txt`; đo khóa toàn cục F4.

Lưu ý: `POST /session/start` vẫn trả `503 ERR_NOT_READY` ở engine chạy thật cho tới khi E-008 làm hồ sơ máy. Đó là hành vi đúng của hợp đồng; **không** thêm đường vòng. Phần phát phụ đề thật được kiểm bằng test trong tiến trình (plan Việc 6).

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-7 của `.plans/engine/session008_plan.md`. **Chỉ ghi** trong `allow` ở mục "Làn và phạm vi ghi" của plan (workflow `publish_subtitles`, `engine/cross_cutting/web_server/`, test của chúng, `engine/main.py`, `README_dev.md`, `requirements*.txt`, bảng `[web]` của `configs/engine.toml`). Mọi nơi khác chỉ đọc. Trước khi bắt đầu (một lần):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave4a.toml snapshot
```

Bạn là chủ `engine\requirements*.txt`: cài bằng đúng lệnh quy ước 16 vào `engine\.venv`.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/engine/session008_plan.md` (toàn bộ) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `06`, `07`) → hợp đồng 1.1.0 (các mục plan liệt kê ở Việc 0) → checkpoint và NOTES của `app.py`, `guard.py`, `launcher.py` (web_server) và `services.py` của `publish_subtitles`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. `check_websocket` phải chạy **trước** `accept`; kiểm cả Host, Origin, Sec-Fetch-Site và token (query). Token không vào nhật ký, stderr hay phản hồi.
2. Vòng gửi không chờ bận và không chặn vòng sự kiện; người nhận chậm không làm chậm người phát (nhớ F4: nhật ký ghi khi giữ khóa toàn cục).
3. Mọi đường kết thúc kết nối đều `unsubscribe` đúng một lần; đăng ký lại cùng `client_id` thay kết nối cũ; tắt máy chủ đóng hết kết nối trước khi dừng.
4. `render_ack` sai hình/sai `client_id` thì **bỏ** (không đóng kết nối), một dòng stderr không kèm nội dung.
5. Chỉ dùng tên sự kiện đã có (`ui_rendered`, `clock_offset_estimated`); không thêm trường, mã lỗi, điểm giao tiếp. `clock_offset_ms = client_wall_ms − engine_wall_ms`.
6. Dùng **một** `PublishSubtitlesRouter` cho cả chuỗi phiên lẫn WebSocket. Main chỉ ráp.
7. Thư viện: chỉ `wsproto` (không `websockets`); ghim thêm toàn bộ thư viện kéo theo thời gian chạy; chứng minh bằng venv sạch.
8. Quy ước 4 và 6: không ghi chữ phụ đề hay token ra đĩa/stderr.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `bench/`, `scripts/`, `results/`, `ui/`, các workflow khác (đặc biệt `translate_live`). Không `pip install` ngoài `engine\.venv`. Không `git add/commit/push/stash/checkout/reset/clean`; không giết tiến trình theo mẫu tên (L10). Chạy pytest chỉ trên các thư mục test của làn (liệt kê ở Tiêu chí hoàn tất). Không sửa test hay ngưỡng cũ để test qua; test cũ phải đổi vì tiền đề hết hiệu lực thì ghi rõ vào NOTES.

## 7. Ghi chú bàn giao

Khối checkpoint theo Việc 7 của plan; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#008`.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave4a.toml check
```

Dán kết quả thật; phần chưa kiểm ghi "chưa kiểm" kèm lý do.
