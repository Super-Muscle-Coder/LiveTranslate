# Audit phiên U-001 — ui (iWCA I1-I2 + `connect_engine`)

Orchestrator · 24/10/2026 · Bản cuối · **Kết luận: Đạt** (phát hiện nhẹ F1-F3 chuyển U-002).

Nguyên tắc: lời báo cáo của agent là lời khai. Orchestrator tự chạy với 61 tệp của `ui/` trên Linux, Node 22.22 / npm 10.9. Agent dùng Node 24; plan yêu cầu ≥ 20.

## 1. Số tự chạy lại

| Phép đo | Kết quả |
|---|---|
| `npm ci` từ `package-lock.json` | thành công (phiên bản ghim chính xác: React 19.3.1, TS 5.9.3, Vite 7.3.7, Vitest 3.2.7, ESLint 9.39.5) |
| `npm run check` (typecheck → eslint → `check_deps` → stylelint → vitest) ×3 | **exit 0 cả 3 lần; 8 tệp, 166 test** |
| `npm run build` | `dist/` 245 kB JS (77 kB gzip) |
| Test đối chiếu hợp đồng | đọc thẳng `.contracts/*.yaml` |

## 2. Đọc mã

- Main đọc fragment, `scaffold_ui.resolveLaunchValues` xóa fragment bằng `history.replaceState` **trước** khi có client mạng. `api` chỉ nhận `http://127.0.0.1|localhost:<cổng>`.
- Token chỉ ở `sessionStorage`, header `X-LT-Token` và query `token` của WebSocket. Lỗi mạng chỉ ghi tên lớp lỗi, vì thông điệp lỗi có thể chứa URL kèm token.
- `connect_engine`:
  - Máy trạng thái có `generation`, nên kết quả bất đồng bộ đến muộn bị bỏ.
  - Mã đóng 1000 → `replaced`, không tự nối lại; 1009 → `protocol`; còn lại nối lại có lùi và có trần.
  - Bắt tay thất bại thì hỏi `GET /session/current` để phân biệt 401 với mất mạng.
  - `clock_offset = client − engine`, đúng định nghĩa của engine.
- Lệch plan, agent tự khai: fragment đọc ở Main/`scaffold_ui`, không ở `connect_engine`, vì luật R12 của iWCA. Chấp nhận.
- I1 (`ui/docs/i1_decomposition.md`) đủ bốn bảng, không màn hình theo tình huống. Con số "56 điểm" = 53 điểm Điều khoản B/C + 3 điểm `native_dialogs` (hạ tầng cắt ngang); khớp hợp đồng.

## 3. Phép cắn (15, Orchestrator tự viết)

13/15 bị bắt, mỗi phép ở đúng tầng kiểm:

| Bị bắt ở | Phép cắn |
|---|---|
| `check_deps` | kit import logic; screens import Services |
| eslint | `fetch` trong screens; `window.localStorage` thay `sessionStorage`; mã đóng 1000 nối lại; `last_seq` không tăng |
| stylelint | mã màu hex trong CSS của kit |
| typecheck | bỏ xóa fragment |
| vitest | đổi tên `last_seq`; thừa trường trong `render_ack`; đảo dấu độ lệch đồng hồ; đổi tên header token; `console.log` giá trị khởi động |

Hai phép sống:

| Mã | Phép cắn | Phân loại |
|---|---|---|
| U03 | gọi `localStorage` trong `scaffold_ui/adapters.ts` (tệp duy nhất được dùng API trình duyệt) | **Sống thật**: ngoại lệ eslint của tệp này chỉ cấm lại `window`/`document`/`navigator`, nên `localStorage` (quy ước 12) lọt → F1 |
| U13 | bỏ tải lại khi `hashchange` | Agent đã khai: chưa có test → F2 |

## 4. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ | Lint cho phép `localStorage`/`indexedDB` trong `scaffold_ui/adapters.ts` | U-002: thêm vào danh sách cấm của tệp đó, cắn thử |
| F2 | Nhẹ | Tải lại khi `hashchange` (`main-EXP-004`) không có test | U-002: test jsdom cho `start` + sự kiện |
| F3 | Nhẹ | "Phiên dịch" trên trang trạng thái chỉ cập nhật lúc kết nối, nên trong khi phiên chạy vẫn có thể hiện "Chưa có phiên" | U-002: suy trạng thái phiên từ `session_ready`/`source_ended`/thông báo lỗi trong luồng khung, hoặc hỏi lại `GET /session/current` khi nhận thông báo |
| N1 | Ghi chú | `acknowledgeOnReceipt = true` gửi `render_ack` cho khung **chưa vẽ**. Đúng cho trang trạng thái, sai cho số đo độ trễ tới màn hình | U-002 tắt; ack sau khi vẽ xong |
| N2 | Ghi chú | `httpTimeoutMs = 5000`; `POST /machine/assess` cần ≥ 120 s | U-002 |
| N3 | Ghi chú | Agent dừng tiến trình engine theo dòng lệnh chứa thư mục dữ liệu riêng của nó. Không phải giết theo mẫu tên, nhưng sát luật L10 | Nhắc lại L10 trong prompt U-002: chỉ PID do chính mình khởi động |
| N4 | Ghi chú (lỗi công cụ của Orchestrator) | `check_scope.py` in tiếng Việt lỗi `UnicodeEncodeError` trên console cp1258 | **Đã sửa** (in UTF-8; 12/12 test của công cụ vẫn xanh; thử với `PYTHONIOENCODING=cp1258`) |
| N5 | Ghi chú | Mã đóng WebSocket không có trong hợp đồng | Backlog 1.2.0 mục 13 |

## 5. Chưa kiểm

`walkthrough.yaml` chưa đủ điều kiện `hoàn_tất` theo I6 (agent tự khai). Chrome/Edge thật trên Windows: chủ dự án kiểm khi U-002.
