# I1 — Phân rã giao diện (iWCA) · Live Translate

Phiên U-001, 24/10/2026; cập nhật U-004, 27/10/2026. Căn cứ: `.contracts/api_contract.yaml` và `data_schema.yaml` bản **1.2.0** (`approved`; U-001..U-003 viết theo 1.1.0), skill iWCA, `CLAUDE.md`. Tài liệu này là đầu ra của I1 và là bản ghi I2.1 (bố cục) / I2.2 (công nghệ). Giao diện là bên gọi `external`; không có Điều khoản trong hợp đồng. Mọi trang đều tổng quát, không có trang hay nhánh dành riêng cho một tình huống ứng dụng (điều cấm 13).

## 1. Màn hình (trang) của bản đầu

| Khóa trang | Nội dung | Workflow giao diện dùng | Phiên | Trạng thái |
|---|---|---|---|---|
| `connection_status` | Đã/chưa kết nối engine, `client_id`, số khung, `seq` cuối, độ lệch đồng hồ, độ trễ khứ hồi (trang "Kết nối", phụ; từ U-002 không còn giữ kết nối, chỉ hiển thị và cho nối lại) | `connect_engine` | U-001/U-002 | `hoàn_tất` đề xuất (U-001: chờ bằng chứng chạy thật) |
| `session` (U-006a, thay `session_setup` và `subtitle_view`) | Trang "Mở phiên": thẻ Micro (chọn, thử, làm mới, mức âm, thông báo micro/phiên), thẻ Chiều dịch với một nút Bắt đầu / Đang khởi động… / Dừng, cảnh báo máy chỉ khi cần, bảng Phụ đề tự theo câu mới (xóa, mở cửa sổ lớn). Hai hook cũ `use_session_setup`, `use_subtitle_view` nằm ở `pages/session/` và được `use_session` dùng chung | `choose_session`, `check_machine_ui`, `connect_engine`, `show_subtitles`, `manage_settings_ui`, `native_dialogs_ui` | U-006a | `hoàn_tất` đề xuất (chờ audit; nhìn thật trong cửa sổ ứng dụng: chưa kiểm) |
| `subtitles_only` | Cửa sổ chỉ có phụ đề (màn hình phụ, chia sẻ màn hình); bố cục `bare`, không nằm trong menu; mở bằng `#...&view=subtitles_only`; `client_id` riêng | `connect_engine`, `show_subtitles`, `manage_settings_ui` | U-002 | `hoàn_tất` đề xuất (như trên) |
| `packs` (U-003 đổi tên từ `pack_manager`) | Gói ngôn ngữ đã cài, kiểm tra toàn vẹn, thêm (tải lên zip, hai pha), gỡ (có hỏi lại), và mục Giấy phép (mở/đóng được) | `manage_packs_ui` | U-003 | `hoàn_tất` đề xuất (chạy thật bằng proxy thử, xem NOTES của `main`) |
| `settings` | Cỡ chữ (nhỏ hơn / lớn hơn / mặc định), chủ đề, hiện dòng nguồn, chế độ đo (hỏi lại khi bật); xem thử | `manage_settings_ui` | U-003 | `hoàn_tất` đề xuất |
| `glossary` (tách khỏi `settings`) | Chọn chiều, bảng hai cột sửa được, thêm/xóa dòng, Lưu, Hoàn tác, hỏi lại khi rời trang hoặc đổi chiều với thay đổi chưa lưu | `manage_glossary_ui` (tên cũ `edit_glossary_ui`) | U-003 | `hoàn_tất` đề xuất |
| `machine_check` | Phần cứng (bảng 11 hàng), mức máy bằng chữ, nguồn (lần đo hay chọn tay), ba số đo kèm câu giải thích, lời khuyên, "Đo lại máy" (có hỏi lại), chọn mức bằng tay | `check_machine_ui`, `choose_session` (chỉ để biết có phiên) | U-004 | `hoàn_tất` đề xuất (đã chạy thật một phần, xem NOTES `main`) |
| `diagnostics` | Giải thích gói chẩn đoán gồm gì (không âm thanh, không chữ), tạo gói, tải về bằng `fetch` + Blob | `export_diagnostics_ui` | U-004 | `hoàn_tất` đề xuất (xem NOTES `main`) |
| `licenses` | Không còn là trang riêng: mục "Giấy phép" trong trang `packs` (quyết định P5 của plan U-003) | `manage_packs_ui` | U-003 | gộp vào `packs` |

Trang hiện trong menu (U-006a, quyết định Q1-Q3): chỉ `session` và `settings`; `packs`, `glossary`, `machine_check`, `diagnostics`, `connection_status` **ẩn, không xóa** (còn trong bảng điều hướng, có mã, logic, test và walkthrough; bật lại bằng cách thêm khóa vào `LAYER_CONFIGS.enabledPages`).

## 2. Workflow giao diện

Tất cả là workflow nghiệp vụ có đủ năm lớp (trừ workflow nền tảng). Tên và đối ứng chỉnh theo phân tích; không có workflow theo tình huống.

| Workflow | Loại | Workflow đối ứng (engine) | Điểm giao tiếp gọi | Quyết định trình bày chính | Phiên |
|---|---|---|---|---|---|
| `scaffold_ui` | nền tảng | — | (HTTP client, socket opener, `sessionStorage`, `history`, hẹn giờ, đồng hồ, sinh mã) | `resolveLaunchValues`: đọc `#api=…&token=…`, xóa fragment trước mọi mạng, giữ trong `sessionStorage` | U-001 ✔ |
| `connect_engine` | nghiệp vụ | `publish_subtitles`, `translate_live` | `GET /session/current`, `WS /ws/subtitles`, `WS-MSG render_ack`, `POST /clock/probe` | máy trạng thái kết nối, lùi nối lại, phân loại mã đóng, nhãn tiếng Việt | U-001 ✔ |
| `show_subtitles` | nghiệp vụ | `publish_subtitles` | (nhận khung từ `connect_engine` qua tài nguyên Main trao) | gom `display_item` thành dòng hiển thị theo `segment_id`; dùng `stable_prefix_chars`; thay chữ tạm bằng chữ chốt | U-002 |
| `choose_session` | nghiệp vụ | `translate_live`, `inspect_audio_input`, `manage_packs` | `GET /audio/devices`, `POST /audio/probe`, `GET /packs`, `GET /session/current`, `POST /session/start`, `POST /session/stop` | danh sách chiều dịch suy từ gói đã cài; câu cho `ERR_NOT_READY`, `ERR_PACK_MISSING`… | U-002/U-003 |
| `manage_packs_ui` | nghiệp vụ | `manage_packs` | `GET /packs`, `POST /packs/verify`, `POST /packs/upload`, `POST /packs/remove`, `GET /packs/licenses` (không gọi `POST /packs/import`: chế độ web nhập bằng tải lên) | sắp xếp theo loại, kích thước đọc được, tiến trình hai pha, câu hỏi gỡ gói | U-003 ✔ |
| `manage_settings_ui` | nghiệp vụ | `manage_settings` | `GET /settings`, `PUT /settings` | từng thay đổi là đọc-sửa-ghi đủ 9 khóa; bước cỡ chữ (không có dải trong giao diện); phát cài đặt đã xác nhận cho người nghe | U-002 / U-003 ✔ |
| `manage_glossary_ui` (tên cũ `edit_glossary_ui`) | nghiệp vụ | `manage_glossary`, `manage_packs` | `GET /glossary`, `PUT /glossary`, `GET /packs` (chọn chiều) | chiều chọn từ gói dịch; kiểm ô rỗng/trùng tại chỗ; mọi giới hạn khác do engine | U-003 ✔ |
| `check_machine_ui` | nghiệp vụ | `inspect_hardware`, `assess_machine` | `GET /machine/hardware`, `POST /machine/assess`, `GET /machine/profile`, `PUT /machine/tier` | diễn giải bậc `tier_name` và mã `advice` thành chữ | U-002 (phần tối thiểu: `ensureProfile`, hiện mức máy) / U-004 |
| `export_diagnostics_ui` | nghiệp vụ | `export_diagnostics` | `POST /diagnostics/export`, `GET /diagnostics/download` | tên tệp, kích thước đọc được | U-004 |

Quyết định thực hiện ở U-003 (workflow vẫn không import nhau; mỗi tài nguyên mới là một dòng ở Main):
- `scaffold_ui` thêm `UploadClient` (XMLHttpRequest, có tiến trình), `VisibilitySource` (thẻ hiện lại) và `createSignal`.
- `manage_packs_ui` báo "gói đã đổi" qua tín hiệu `packsChanged`; `choose_session` nghe và dựng lại chiều (không đo lại máy; lần bắt đầu phiên sau trả 503 thì luồng `ensureProfile` của U-002 xử lý).
- `manage_settings_ui.subscribe` phát cài đặt đã xác nhận cho trang Phụ đề cùng thẻ; thẻ khác đọc lại khi `visibilitychange`.
- ~~`glossary_enabled` không hiện trên trang nào~~ — từ U-004 (hợp đồng 1.2.0, E-009b) hiện thành công tắc "Dùng bảng thuật ngữ khi dịch" ở trang Cài đặt; trang Thuật ngữ nhắc khi công tắc tắt.
- Trang có việc dở dang đăng ký "chốt chặn rời trang" qua `NavigationContext.setLeaveGuard`; `AppRoot` hỏi trước khi đổi trang.

Quyết định thực hiện ở U-002 (workflow không import nhau, R2; Main trao tài nguyên, mỗi cái một dòng):
- `show_subtitles` nhận khung qua tài nguyên `frames` (`connectEngine.onFrame`), báo vẽ xong qua `acknowledger` (`connectEngine.acknowledgeRender`) và mở cửa sổ qua `windows` (`createWindowOpener` của `scaffold_ui`). Nó đăng ký nhận khung ngay khi được tạo, nên khung tới lúc chưa có trang nào mở không mất.
- `choose_session` dùng `frames` (biết engine tự kết thúc phiên), `settings` (`manageSettings.load/saveSelection`) và `machine` (`checkMachine.reassess`, dùng khi `POST /session/start` trả 503).
- Kiểu khung (`stream_message` ...) dùng chung nằm ở `logic/shared/frames.ts` và có test đối chiếu YAML riêng.
- `acknowledgeOnReceipt` đã tắt: chỉ trang đã vẽ mới báo (`use_subtitle_view`: hai `requestAnimationFrame` sau khi React commit).
- Kết nối do gốc ứng dụng giữ (`screens/use_app_startup.ts`), không phải trang trạng thái; cửa sổ chỉ phụ đề chỉ nghe, không bao giờ đo máy.

## 3. Ánh xạ điểm giao tiếp

Hợp đồng có **56** điểm: 53 điểm trong Điều khoản B/C cộng 3 điểm `native_dialogs`. Bên gọi `external` có **31**. Giao diện chỉ gọi **24** điểm (HTTP/WS) dưới đây; 4 điểm `cli` của bench thuộc layer bench, 3 điểm `js_bridge` chỉ có ở chế độ `desktop` (chặng đóng gói) — **không** gọi trong chế độ web (quy ước 14).

| Điểm | Form | Workflow giao diện | Có trong engine khi U-001 chạy? |
|---|---|---|---|
| `GET /session/current` | http | `connect_engine` (xác thực thử, đọc lại định kỳ) và `choose_session` (phiên đang chạy khi mở trang) | có (E-007a) |
| `POST /session/start` | http | `choose_session` | **503 `ERR_NOT_READY`** tới khi E-008 nạp hồ sơ máy |
| `POST /session/stop` | http | `choose_session` | có |
| `WS /ws/subtitles` | websocket | `connect_engine` | có (E-007b) |
| `WS-MSG render_ack` | ws_message | `connect_engine` | có (E-007b) |
| `POST /clock/probe` | http | `connect_engine` | có (E-007b) |
| `GET /packs`, `POST /packs/verify`, `POST /packs/import`, `POST /packs/upload`, `POST /packs/remove`, `GET /packs/licenses` | http / http_upload | `manage_packs_ui` (và `choose_session` cho `GET /packs`) | có |
| `GET /settings`, `PUT /settings` | http | `manage_settings_ui` | có |
| `GET /glossary`, `PUT /glossary` | http | `edit_glossary_ui` | có |
| `GET /audio/devices`, `POST /audio/probe` | http | `choose_session` | có |
| `GET /machine/hardware`, `POST /machine/assess`, `GET /machine/profile`, `PUT /machine/tier` | http | `check_machine_ui` | có (E-008, E-009) |
| `POST /diagnostics/export`, `GET /diagnostics/download` | http / http_download | `export_diagnostics_ui` | có (E-009) |

Mã đóng WebSocket (1000/1001/1009/1013) **không** nằm trong hợp đồng; lấy từ plan U-001 và `engine/README_dev.md`. Ghi nhận cho Orchestrator (backlog hợp đồng 1.2).

## 4. Giá trị khởi động

| Giá trị | Môi trường chủ | Cách trao | Kiểm định dạng | Thiếu/sai thì |
|---|---|---|---|---|
| `api` | engine (Main) → trình duyệt | fragment URL `#api=<url mã hóa>` | `^http://(127.0.0.1\|localhost):<cổng>$` (không nhận host khác: chống rò token qua liên kết giả) | màn hình lỗi khởi động, nêu `api`, dừng |
| `token` | như trên | fragment `&token=<mã>` | `^[A-Za-z0-9_-]{8,256}$` | như trên, nêu `token` |

Sau khi đọc: xóa fragment bằng `history.replaceState` **trước mọi mạng**; giữ `api`/`token` trong `sessionStorage` (khóa `lt.api`, `lt.token`) để tải lại trang vẫn chạy; `client_id` sinh mới mỗi thẻ (khóa `lt.client_id`); thẻ mở bằng fragment (kể cả cửa sổ chỉ phụ đề do `window.open`) luôn sinh `client_id` mới, vì trình duyệt có thể chép `sessionStorage` sang thẻ mở bằng `window.open` và trùng `client_id` thì engine đóng kết nối cũ bằng mã 1000. Khóa fragment `view` (`subtitles_only`) chỉ của giao diện ([UI-ONLY]), cũng được xóa khỏi thanh địa chỉ và giữ ở `lt.view`. Không `localStorage` (quy ước 12). Token đi trong tiêu đề `X-LT-Token` (HTTP) hoặc query `token` (WebSocket, đúng hợp đồng); không vào URL trang, console, hay chữ hiển thị.

## 5. I2.1 Bố cục và I2.2 Công nghệ (chốt trước khi viết workflow)

```
ui/
  src/main.tsx                        Main (checkpoint `main`)
  src/configs/layer_configs.ts
  src/logic/shared/{results,resources,frames,readers}.ts + tests/ (đối chiếu hợp đồng, đồ giả)
  src/logic/workflows/{scaffold_ui,connect_engine,show_subtitles,choose_session,check_machine_ui,manage_settings_ui}/{configs,entities,adapters,services,routers}.ts + tests/
  src/kit/{index.ts, tokens/tokens.css, styles/global.css, components/*}
  src/screens/{navigation.ts, page_keys.ts, navigation_context.ts, logic_context.ts, assert_never.ts, app_root.tsx, use_app_startup.ts, layouts/, pages/, shared/, tests/}
  src/tests/                          kiểm thử Main đầu-cuối trong jsdom
  scripts/check_deps.mjs              R1, R2, R3, R6, R8, R9, R14, CSS trong screens
  docs/i1_decomposition.md
```

Công nghệ: TypeScript 5.9 `strict` (+ `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`), React 19, Vite 7 (`base: './'`, build vào `ui/dist` — đúng `[web].ui_dist_dir = "ui/dist"` của engine), Vitest 3 + jsdom + Testing Library, ESLint 9 (typescript-eslint, eslint-plugin-react), stylelint 16. Lệnh kiểm duy nhất: `npm run check` = `tsc` → `eslint` → `check_deps` → `stylelint` → `vitest`. Ghim chính xác trong `package.json` + `package-lock.json`; `npm ci` tái lập.

Phiên bản chọn bảo thủ (TS 5.9, ESLint 9, Vite 7, Vitest 3) dù có bản mới hơn trên npm: hệ plugin typescript-eslint/eslint-plugin-react chưa chắc tương thích TS 7/ESLint 10.

## 6. Bảng luật ↔ cơ chế kiểm

| Luật | Cơ chế | Tệp |
|---|---|---|
| R1, R2, R3, R6, R9 | so đường dẫn đã giải quyết của mọi import tương đối | `scripts/check_deps.mjs` |
| R4, R5 | `no-restricted-globals` (+ `globalThis`/`self`) theo vùng; ngoại lệ đúng `scaffold_ui/adapters.ts` (liệt kê lại danh sách trừ mục được miễn; từ U-002 vẫn cấm `localStorage` và `indexedDB` ở đó) | `eslint.config.js` |
| R7 | stylelint: hex, tên màu, hàm màu, đơn vị tuyệt đối/thời lượng, và `var(--base-*)` ngoài tệp token | `.stylelintrc.json` |
| R8, R14 | `check_deps`: chỉ kiểu, chỉ từ `routers`; giá trị Configs chỉ Main + test | `scripts/check_deps.mjs` |
| R10 | ESLint cấm prop `style`/`className`; `check_deps` cấm import CSS trong screens | cả hai |
| R11 | `no-restricted-globals` trong screens | `eslint.config.js` |
| R12 | `no-restricted-syntax` cấm `import.meta.env` ngoài Main/test; `location` bị R4/R11 cấm | `eslint.config.js` |
| R13 | `@typescript-eslint/switch-exhaustiveness-check` (default không tính là đủ) + `assertNever` | `eslint.config.js` |

Mở rộng so với ma trận gốc (ghi để Orchestrator biết): R4 cấm thêm `location`, `history` (và R5 cấm thêm `EventSource`, `indexedDB`); không import `main.tsx` từ đâu cả. Bằng chứng "cắn" của từng luật nằm ở EVIDENCE của khối checkpoint `main` (`src/main.tsx`).


## 7. Quyết định thực hiện ở U-004 (27/10/2026)

- **Hợp đồng 1.2.0:** `notice_code` thêm `session_stopped` (đổi trạng thái phiên ngay ở mọi thẻ); `session_started.log_text` (nhãn "Đang ghi chữ để đo" lấy từ phiên engine báo, kể cả cửa sổ chỉ phụ đề; `choose_session.readSession` chỉ đọc `GET /session/current`, không liệt kê micro hay gói); nhãn 422 của `POST /machine/assess`; nhãn 409 của `POST /packs/upload`; dải cỡ chữ `subtitle_font_scale_range` (chỉ nằm ở `manage_settings_ui/configs.ts`, kẹp ở `services.ts`, nút tắt ở biên); bốn mã đóng WebSocket (`replaced` → `client_id` mới rồi nối lại một lần, lần hai trong 10 s thì dừng; `engine_stopping` → tối đa 5 lần rồi hướng dẫn mở lại; `message_too_big` → ghi một dòng vi phạm rồi nối lại; `try_later` → nối lại).
- **Workflow mới:** `export_diagnostics_ui` (năm lớp). `check_machine_ui` mở rộng: `loadDetails`, `remeasure`, `chooseTier`. Cả hai dùng chung bảng lỗi ở `LAYER_CONFIGS.resultMessages.errors` (11 mã, có test đối chiếu YAML) và ba câu riêng (mất kết nối, hết hạn chờ, vi phạm hợp đồng).
- **Tài nguyên nền tảng mới:** `FileDownloader` (`scaffold_ui/adapters.createFileDownloader`): `fetch` → `Blob` → thẻ `<a download>` tạm. Cần `document`, nên luật `no-restricted-globals` của riêng tệp đó được nới đúng một chữ (`document`). Token chỉ được thêm vào query ở đây.
- **Hướng dẫn quyền micro:** nội dung ở `LAYER_CONFIGS.resultMessages.guides.micPermission`; hiện ở thử micro (`digital_silence`, `open_failed`) và thông báo `mic_silent`. Không `getUserMedia` (test quét mã).
- **`ViewResult` 'rejected'** có thêm trường `details?: string` (chỉ origin `system`, chỉ khi engine gửi). Trang hiện trong mục "Chi tiết kỹ thuật" đóng sẵn cùng mã lỗi. Không dùng `details` để chọn câu.
- **M8:** không cần tín hiệu chéo workflow: trang Kiểm tra máy và trang Chuẩn bị phiên cùng đọc `check_machine_ui`, nên đo lại hay chọn mức xong, `subscribeState` báo ngay cho cả hai.
