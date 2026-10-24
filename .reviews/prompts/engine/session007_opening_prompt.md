# Prompt mở đầu — phiên 007, engine (E-007a: máy chủ web cục bộ + điểm HTTP + `manage_settings`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy **song song** với phiên bench B-003b (hai làn rời nhau). Chỉ mở sau khi đợt 3 đã commit. Thời gian dự kiến 6-8 giờ; không cần máy yên.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng 1.1.0 đã duyệt). Chuỗi xử lý đã chạy ở chế độ `cli` (`engine replay`). Phiên **E-007a** mở **chế độ `web`**: máy chủ cục bộ chỉ nghe `127.0.0.1`, có mã phiên (token) và kiểm Host/Origin ở mọi điểm, phục vụ trang tĩnh, bọc 15 điểm HTTP của các Router đã có, và thêm workflow `manage_settings`. WebSocket phụ đề là phiên E-007b, **không làm ở đây**.

Lưu ý: `POST /session/start` sẽ trả `503 ERR_NOT_READY` ở engine chạy thật cho tới khi E-008 làm hồ sơ máy. Đó là hành vi đúng của hợp đồng; **không** thêm đường vòng.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-8 của `.plans/engine/session007_plan.md`. **Chỉ ghi** trong danh sách `allow` ở mục "Làn và phạm vi ghi" của plan (workflow `manage_settings`, `engine/cross_cutting/web_server/`, test của chúng, `engine/main.py`, `README_dev.md`, `requirements*.txt`, bảng `[web]` của `configs/engine.toml`; và, chỉ cho Việc 6, `translate_live` + test của nó). Mọi nơi khác chỉ đọc. Trước khi bắt đầu (một lần; **không** chụp lại khi làn kia đang chạy):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave3b.toml snapshot
```

Bạn là chủ `engine\requirements.txt`: cài bằng đúng lệnh quy ước 16 vào `engine\.venv`.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/engine/session007_plan.md` (toàn bộ) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) → hợp đồng 1.1.0 (các mục plan liệt kê ở Việc 0) → tài liệu 02 mục 4.12 và Bảng 7.1 → checkpoint của `engine/main.py` và `routers.py` của năm workflow sẽ bọc.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Không để FastAPI tự kiểm hình dạng (422 sai nhãn); tắt `/docs`, `/redoc`, `/openapi.json`.
2. Kiểm cả Host **và** Origin **và** token, thứ tự Host → Origin → Sec-Fetch-Site → token; mọi lỗi cùng một thân 401.
3. Token chỉ trong tiêu đề `X-LT-Token` cho điểm HTTP thường (không query); không bao giờ vào tệp, nhật ký, stderr ngoài đúng một dòng `listening:`; tắt nhật ký truy cập uvicorn.
4. Bind `127.0.0.1` bằng ổ cắm tự tạo, không `SO_REUSEADDR`; test luôn cổng 0.
5. Router đồng bộ chạy trong threadpool để `start_session` không chặn các yêu cầu khác.
6. Không thêm tên sự kiện nhật ký, điểm giao tiếp, mã lỗi hay trường; test đối chiếu hợp đồng chống cả bịa lẫn sót.
7. `manage_settings`: ghi nguyên tử; tệp hỏng không bị ghi đè cho tới khi người dùng lưu; `bool` không lẫn `int`.
8. Main chỉ ráp; bảo mật và bảng tuyến ở `cross_cutting/web_server/`.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `bench/`, `scripts/`, `results/`, `ui/`. Không đọc `bench/` (làn B-003b đang chạy). Không thêm thư viện ngoài `fastapi`, `uvicorn`, `python-multipart` (và `httpx` ở dev). Không `pip install` ngoài `engine\.venv`. Không `git add/commit/push/stash/checkout/reset/clean`; không giết tiến trình theo mẫu tên (L10). Chạy pytest chỉ trên các thư mục test của làn (liệt kê ở Tiêu chí hoàn tất của plan).

## 7. Ghi chú bàn giao

Khối checkpoint theo Việc 8 của plan; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#007a`.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave3b.toml check
```

Dán kết quả thật; phần chưa kiểm ghi "chưa kiểm" kèm lý do.
