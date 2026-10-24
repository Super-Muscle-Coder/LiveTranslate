# Plan phiên U-001 — ui (iWCA I1-I2 + workflow kết nối engine)

Mã roadmap: U-001 · Soạn: Orchestrator, 24/10/2026 · Bản 1.0 · Căn cứ: hợp đồng 1.1.0 (bên gọi `external`; cổng kiểm token/Host/Origin; `WS /ws/subtitles`), skill iWCA (`SKILL.md`, `iwca_theory.md`, `i1`-`i6`), `CLAUDE.md` quy ước 12, 13, 14, `audit_engine_session007/008` (Orchestrator đã đọc; **agent không đọc audit**).

## Phạm vi

Phiên đầu tiên của layer `ui/`. Làm: (1) I1 phân rã giao diện toàn bản đầu; (2) I2 dựng khung; (3) một workflow giao diện **`connect_engine`** (đọc `#api=…&token=…` từ fragment, `history.replaceState` xóa fragment, giữ token trong `sessionStorage`, gọi `GET`/xác thực thử, mở và duy trì `WS /ws/subtitles`); (4) một trang tối thiểu hiển thị trạng thái kết nối thật. **Chưa làm** màn hình phụ đề đầy đủ (U-002), gói/cài đặt (U-003), máy/chẩn đoán (U-004).

**Không làm / không đụng:** `engine/`, `bench/`, `scripts/`, `results/`, `.contracts/`... Mọi thứ hợp đồng không có (điểm, trường, mã lỗi) → dừng và báo (quay lui về hợp đồng theo skill). Cấm 13: không màn hình hay nhánh dành riêng một tình huống.

## Làn và phạm vi ghi

- **Làn:** U-001 · **Song song:** E-008 (engine). Hai làn không chung tệp. `--lanes-file .plans\lanes\wave5.toml`; snapshot một lần trước khi mở cả hai phiên.
- **Được ghi:** `ui/**` (không `node_modules/`, `dist/` vào git). **Chỉ đọc:** mọi thứ còn lại.
- **Không** đọc `engine/workflows/**`; engine chỉ được biết qua hợp đồng và qua tiến trình `engine\.venv\Scripts\python engine\main.py --mode web` chạy sẵn trên máy (xem Việc 5).

## Ràng buộc

- React + TypeScript + Vite (công nghệ chốt). Ghim phiên bản chính xác trong `package.json` + `package-lock.json`; `npm ci` tái lập được. Không thư viện trạng thái/UI nặng nếu không cần; mọi gói thêm vào ghi lý do trong NOTES.
- Quy ước 12: không `localStorage` cho cấu hình; token trong `sessionStorage`. Quy ước 13/14: không giả định pywebview. Quy ước 4: gửi/nhận đúng `type` hợp đồng (từ chối khóa thừa khi nhận input; bỏ qua khóa thừa khi nhận output) — kiểu TypeScript sinh tay từ hợp đồng và có **test đối chiếu** với `.contracts/api_contract.yaml` (đọc tệp YAML trong test bằng thư viện dev, chỉ đọc).
- Token không vào log, URL sau khi xóa fragment, hay console. Cổng ra: `fetch` kèm `X-LT-Token`; WebSocket kèm `token` trong query (đúng hợp đồng).
- Không ghi chữ phụ đề ra `localStorage`/đĩa/console.
- Lệnh kiểm duy nhất theo I2 (ví dụ `npm run check`): kiểu, lint, luật phụ thuộc phân khu (logic ↚ kit ↚ screens theo ma trận iWCA), test. **Chứng minh** mỗi luật bắt được vi phạm (cắn thử, dán kết quả).

## Việc 0 — Đọc và kiểm môi trường

1. `CLAUDE.md` (mục 2, 4b, 5, 6); `.plans/lanes.md` mục 2; skill iWCA đầy đủ; tối thiểu hiểu §0, §6, §8, §11 của `iwca_theory.md`. 2. Hợp đồng: Điều khoản `publish_subtitles`, `translate_live`, `manage_settings`, cổng web (mô tả token/Host/Origin), `shared_values`. 3. **Node ≥ 20 và npm**: `node -v`, `npm -v`. Thiếu → **dừng và báo** (đừng tự cài). Ghi phiên bản vào NOTES.

## Việc 1 — I1 Phân rã (tài liệu trong `ui/docs/i1_decomposition.md`)

Bốn bảng theo skill: màn hình bản đầu (phụ đề; chọn micro/chiều dịch; gói ngôn ngữ; cài đặt và thuật ngữ; kiểm tra máy; chẩn đoán; giấy phép), workflow giao diện (`connect_engine`, `show_subtitles`, `choose_session`, `manage_packs_ui`, `edit_glossary_ui`, `manage_settings_ui`, `check_machine_ui`, `export_diagnostics_ui` — chỉnh theo phân tích của bạn, **tổng quát, không màn hình theo tình huống**), ánh xạ điểm giao tiếp (53 điểm hợp đồng → workflow nào gọi), giá trị khởi động (`api`, `token`). Chỉ rõ cái gì **chưa** có trong engine khi U-001 chạy (`POST /session/start` 503; nhóm máy/chẩn đoán 404 cho tới E-008/E-009).

## Việc 2 — I2 Khung layer

Bố cục theo `i2-scaffold.md`; Main (`main.tsx`) đọc giá trị khởi động, tạo Routers, trao cho screens; `shared/results.ts`, `resources.ts`; kit rỗng nhưng có `tokens.css` và `index.ts`; màn hình lỗi khởi động khi thiếu `api`/`token` (cố ý, có test). Khối checkpoint ở `main`, `kit`, `screens`, `services.ts`. Cắn thử các luật phụ thuộc và dán kết quả.

## Việc 3 — Workflow `connect_engine` (I3, năm lớp)

- Configs: tên khóa fragment (`api`, `token`), khóa `sessionStorage`, thời gian chờ, lùi nối lại (tăng dần có trần, có tên).
- Entities: `ConnectionState` (idle/connecting/open/reconnecting/failed) và hình dạng khung nhận.
- Adapters: `fetch`/`WebSocket`; chỉ ở đây chạm trình duyệt (`location`, `history`, `sessionStorage`).
- Services: đọc fragment → xóa bằng `history.replaceState` **trước** mọi mạng; xác thực thử bằng một điểm GET cho phép (đọc hợp đồng chọn điểm đúng, không bịa); mở WS với `client_id` ổn định (tạo mới mỗi tab, giữ trong `sessionStorage`) và `last_seq` đúng khi nối lại; gửi `render_ack` đúng hình khi nhận được khung (kể cả để thử); `POST /clock/probe` định kỳ cấu hình được; nối lại có lùi; phân loại đóng 1000/1001/1009/1013 (1000 do thay thế bởi giao diện khác → **không** nối lại tự động, báo trạng thái).
- Routers: bề mặt hẹp cho screens (`connect`, `disconnect`, `subscribeState`, `onFrame`).
- Test (Vitest/Testing Library hoặc tương đương) với máy chủ giả **trong test**: fragment bị xóa trước mạng; token không rò vào URL/console; mọi nhánh đóng; `last_seq`; hình dạng chặt hai chiều.

## Việc 4 — Trang trạng thái tối thiểu (I5)

Một trang hiện: đã/ chưa kết nối, `client_id`, số khung nhận được, `seq` cuối, độ lệch đồng hồ gần nhất (nếu probe chạy). Chỉ dùng kit và logic qua bề mặt đã khai báo. Tiếng Việt cho chữ hiển thị; mã định danh tiếng Anh. Tiếp cận cơ bản: nhãn, tương phản đủ, không chỉ dựa màu.

## Việc 5 — Chạy thật với engine thật

Trên Windows: khởi động `engine\.venv\Scripts\python engine\main.py --mode web` (đọc tiêu chuẩn đầu ra để lấy URL kèm fragment), build giao diện, đặt vào nơi engine phục vụ trang tĩnh **chỉ khi hợp đồng/README_dev engine nói cách** (nếu không có cách → dừng và báo; **không** sửa `engine/`). Nếu chưa phục vụ được, chạy `vite dev` và trỏ `api` vào engine bằng fragment thủ công (cho phép CORS? **không**: hợp đồng chặn Origin lạ → ghi nhận kết quả thật và báo; đừng nới). Dán kết quả: kết nối thật, `last_seq`, `render_ack`/`probe` có ghi vào nhật ký engine (`ui_rendered`, `clock_offset_estimated`) nếu quan sát được; phần nào chưa kiểm ghi rõ.

## Dừng và báo khi

Hợp đồng thiếu thứ giao diện cần; Node/npm thiếu; không có đường phục vụ giao diện hợp lệ với Origin; muốn nới cổng kiểm của engine; cần sửa ngoài `ui/**`.

## Tiêu chí hoàn tất

- `npm ci` + lệnh kiểm duy nhất xanh **3 lần** (dán số); cắn thử các luật phụ thuộc (≥ 3 luật) đều bị bắt.
- Test đối chiếu kiểu với hợp đồng xanh; cắn thử (đổi tên một khóa trong kiểu) bị bắt.
- `check_scope.py --lanes-file .plans\lanes\wave5.toml check`: không tệp ngoài `allow`.
- `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U001` trong các khối checkpoint.

## Báo cáo

Theo khuôn plan v2: kết quả lệnh thật, bảng cắn thử, danh sách "Cần Orchestrator biết" (đặc biệt điều hợp đồng còn thiếu, phiên bản Node), phần chưa kiểm.
