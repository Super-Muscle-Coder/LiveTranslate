# Plan phiên 011 — ui (U-007a: ngôn ngữ giao diện, trang Mở phiên hai chế độ, dọn mã chết)

Mã trong roadmap v2: U-007a · Soạn: Orchestrator, 04/11/2026 · Bản 1.0 · Trạng thái: chính thức
**Hợp đồng 2.0.0**. Chạy **song song** với E-014a (đợt 24, `.plans/lanes/wave24.toml`, làn U-007a). Ước 5-7 giờ, một phiên. Roadmap: `.plans/roadmap_v2.md`.

## Quyết định của chủ dự án (04/11)

| # | Quyết định |
|---|---|
| Q1 | Một phiên có N làn. Trang **Mở phiên** có hai chế độ: **Một chiều** (chọn ngôn ngữ nghe và ngôn ngữ đích, như Google Translate) và **Hội thoại** (chọn **tập ngôn ngữ** tham gia; làn tự sinh: mỗi ngôn ngữ là một làn nghe, đích là các ngôn ngữ còn lại). Người dùng **không** chọn số làn, nguồn/đích từng làn |
| Q2 | Ngôn ngữ giao diện chọn được: **English / Tiếng Việt**, mặc định theo ngôn ngữ hiển thị của Windows, đổi ở Cài đặt, lưu bằng `user_settings.ui_language` (engine, không localStorage) |
| Q3 | Xóa Thuật ngữ và mã chết của các trang ẩn; engine và hợp đồng giữ workflow glossary |
| Q4 | Phiên này **chưa** làm màn phiên hội thoại (nút làn, Space, dòng thời gian, ngôn ngữ đọc, sao chép): đó là U-007b |

**Nguyên tắc** (giữ từ U-006): giao diện gọn, chỉ hiện thông tin người dùng làm được gì đó; không thêm chữ ngoài các câu plan cho phép ở dưới (các câu mới được liệt kê ở Việc 2 và ghi cả hai ngôn ngữ).

## Hiện trạng cần kiểm lại bằng mắt (grep, không đoán)

- Chữ giao diện nằm ở đâu: các tệp texts/configs theo màn hình (U-006c/d đã gom nhiều chuỗi). Kiểm kê **toàn bộ** chuỗi người dùng nhìn thấy trước khi sửa (kể cả `aria-label`, `title`, thông báo lỗi, tên chiều dịch).
- `user_settings` mới (hợp đồng 2.0.0): `ui_language`, `session_mode` ('one_way'|'conversation'), `conversation_languages`, `read_language`, `direction` giữ cho chế độ một chiều. `session_request.lanes: list[lane_request]`; `session_started.lanes/active_lane_id`.
- `GET /packs/languages` → `language_support { speech_languages, reachable }` (chưa có ở engine thật: dùng adapter giả đúng hình dạng).

## Việc 0 — Đọc và đo mốc

`CLAUDE.md` (2, 4, 5, 6); plan này; hợp đồng 2.0.0 (changelog 2.0.0; luật nhiều làn; `lane_request`, `lane_info`, `language_support`, `user_settings`, `session_request`, `session_started`, `max_lanes`); `session010_plan.md`, `results/ui/u006e_report.md`; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`), WCA `07`. Chạy `npm run check` trước khi sửa, dán mốc. Test đối chiếu hợp đồng của ui đổi sang 2.0.0 ở Việc 1; đỏ có chủ đích tới khi xong.

## Việc 1 — Lên hợp đồng 2.0.0

1. Hằng số phiên bản hợp đồng và kiểu TypeScript: `lane_id`, `lane_request`, `lane_info`, `language_support`, `lane_switch_request/result` (dùng ở U-007b, khai sẵn), `user_settings` mới, `session_request`, `session_started`, `display_item` (có `lane_id`), `stream_message`. Test đối chiếu hình dạng như các phiên trước.
2. Cổng/adapter cho `GET /packs/languages` và `user_settings` mới. Hằng số `maxLanes` đặt tên trong Configs, có test đối chiếu với `shared_values.max_lanes` của hợp đồng (cách đang làm với `subtitle_font_scale_range`).
3. Mọi chỗ đang gọi `POST /session/start` bằng `direction` đổi sang `lanes`: một chiều = một làn một đích.

## Việc 2 — Trang Mở phiên hai chế độ (Q1)

1. Hai chế độ chọn bằng nhóm chọn trượt hiện có (không thêm thư viện). Nhớ lựa chọn gần nhất trong `session_mode` và (`direction` | `conversation_languages`).
2. **Một chiều:** chọn ngôn ngữ nghe (từ `speech_languages`) và ngôn ngữ đích (từ `reachable` theo ngôn ngữ nghe, thêm chính ngôn ngữ nghe = chỉ phụ đề). Hành vi như v1.
3. **Hội thoại:** chọn tập ngôn ngữ (đa chọn, ≥ 2, ≤ `maxLanes`; ở v2 `maxLanes = 2` nên đúng hai ngôn ngữ). Chỉ cho chọn tập mà **mọi cặp có thứ tự** đều nằm trong `reachable`; ngôn ngữ không hợp lệ với lựa chọn hiện tại bị khóa (có chữ lý do ngắn). Dựng `lanes`: với mỗi ngôn ngữ L, `{source_lang: L, target_langs: các ngôn ngữ còn lại}` theo thứ tự đã chọn. Nút Bắt đầu chỉ bật khi hợp lệ. **Một thao tác duy nhất** là chọn ngôn ngữ; không có ô chọn làn.
4. Câu mới (cả hai ngôn ngữ giao diện): tên chế độ ("Một chiều"/"One way", "Hội thoại"/"Conversation"), nhãn "Ngôn ngữ tham gia"/"Languages", lý do khóa ("Chưa có gói dịch giữa các ngôn ngữ này"/"No translation pack between these languages"). Không thêm câu hướng dẫn dài.
5. Phiên đã chạy (`GET /session/current` có phiên): hiển thị như v1 bằng thông tin `lanes` (chi tiết màn hội thoại là U-007b; ở phiên này màn phiên chỉ cần **không vỡ** khi `lanes` có một hoặc hai làn và hiện làn đang nghe bằng tên ngôn ngữ).

## Việc 3 — Ngôn ngữ giao diện (Q2)

1. Từ điển hai ngôn ngữ (`en`, `vi`) tự viết, không thư viện i18n, không `npm install`. Khóa chuỗi có tên ổn định; hàm dịch có kiểm thiếu khóa (test: mọi khóa có đủ hai ngôn ngữ; không chuỗi người dùng nhìn thấy ngoài từ điển — quét mã).
2. Mặc định: `ui_language` trong cài đặt đã lưu; nếu chưa lưu, theo `navigator.language` (bắt đầu bằng `vi` → `vi`, khác → `en`). Lưu qua `manage_settings` (không localStorage; quy ước 12).
3. Cài đặt có một lựa chọn "Ngôn ngữ / Language" (nhóm chọn trượt English | Tiếng Việt); đổi có hiệu lực ngay, không tải lại trang.
4. Bản English do agent dịch **ngắn, tự nhiên, đúng thuật ngữ**; kèm bảng chuỗi vi/en trong báo cáo để chủ dự án rà. Định dạng ngày giờ, số theo ngôn ngữ giao diện nếu có hiển thị.
5. Nhãn cũ "Màu cửa sổ phụ đề" đổi thành "Màu khung phụ đề"/"Subtitle panel color" (N-3 của audit E-012/U-006e).

## Việc 4 — Dọn mã chết (Q3)

1. Xóa trang và mã **Thuật ngữ** (trang ẩn, walkthrough, test, khóa trang, mục menu nếu còn), cùng `setGlossaryEnabled` nếu không còn nơi dùng; giữ nguyên `glossary_enabled` trong kiểu `user_settings` (hợp đồng) và cổng engine nếu còn dùng ở nơi khác (grep trước).
2. Xóa mã chết đã biết **sau khi grep chứng minh không còn dùng**: `EmptyNote`, `levelText` của `ProbeView`, `iconOnly` của `Button`, `progressText` của `AlertDialog`, `lostConnection.trying`, `StatusBadge`/`BoardStatus`, `stepFontScale`. Mỗi mục: bằng chứng grep ở báo cáo; mục còn dùng thì giữ và ghi lại.
3. **Không** xóa trang Gói ngôn ngữ (U-007b mở lại trong Cài đặt → Nâng cao); không đụng Chẩn đoán/Kết nối (chỉ liệt kê vào kiểm kê của báo cáo).
4. Test của phần bị gỡ xóa cùng phần đó, ghi từng cái (bảng cũ → mới).

## Việc 5 — Test, phép cắn, báo cáo

1. `npm run check` ×3 xanh, `npm run build`, quét URL ngoài, kích thước `dist` trước/sau.
2. Phép cắn (mỗi phép đỏ ≥ một test): (a) dựng `lanes` sai thứ tự hoặc thiếu đích; (b) cho chọn tập có cặp không tới được; (c) cho chọn quá `maxLanes`; (d) thiếu khóa dịch en hoặc vi; (e) lưu ngôn ngữ vào localStorage; (f) mặc định ngôn ngữ sai khi `navigator.language` là `vi-VN`/`en-US`/`ru`; (g) gọi `/session/start` bằng `direction`; (h) hằng số `maxLanes` lệch hợp đồng; (i) chế độ một chiều với đích trùng nguồn không còn là chỉ phụ đề; (j) mã chết xóa nhầm thứ còn dùng.
3. Kiểm trong **trình duyệt thật** (Chromium có sẵn qua Playwright), cửa sổ ở **phía trước** (Windows hạ tốc độ cửa sổ bị che): trang Mở phiên hai chế độ, đổi ngôn ngữ giao diện, tập hợp lệ/không hợp lệ, với adapter giả. Dán ảnh chụp hoặc mô tả quan sát. **Chưa kiểm với engine thật** (E-014b chưa xong): ghi thẳng.
4. Báo cáo `results/ui/u007a_report.md`: kết luận một dòng; mốc và ×3; danh sách tệp xóa/sửa; bảng phép cắn; bảng test cũ → mới; bảng chuỗi vi/en; kiểm kê chuỗi; `check_scope --lanes-file .plans\lanes\wave24.toml check`; phần chưa kiểm.

## Điểm dễ sai

1. Bỏ sót chuỗi (đặc biệt `aria-label`, thông báo lỗi, tên chiều dịch sinh từ mã ngôn ngữ).
2. Chọn tập ngôn ngữ chỉ dựa vào `speech_languages` mà bỏ `reachable` (nghe được nhưng không dịch tới nhau).
3. Làm lộ khái niệm "làn" ra cho người dùng ở trang Mở phiên.
4. Lưu ngôn ngữ giao diện ở localStorage (cổng đổi ngẫu nhiên → mất).
5. Xóa mã chết mà chưa grep.

## Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không tiến trình nền ngoài repo; dừng máy chủ thử **đúng PID**; **cấm `taskkill /IM`** (phiên engine chạy song song); không tệp tạm ngoài repo. Khối checkpoint `last_updated_by: coding-agent@<ngày>#U007a`.

## Dừng và báo khi

Cần trường, mã lỗi hay điểm giao tiếp ngoài hợp đồng 2.0.0; hợp đồng mâu thuẫn với màn hình theo cách không làm được; `maxLanes` hay quy tắc dựng làn cần khác với Việc 2.

## Tiêu chí hoàn tất

`npm run check` ×3 xanh; bảng phép cắn (a)-(j); bảng chuỗi vi/en; kiểm kê chuỗi; `check_scope` đạt (làn U-007a chỉ `ui/**` và `results/ui/u007a_*`); phần "chưa kiểm" ghi thẳng (engine thật, bản đóng gói, máy yếu).
