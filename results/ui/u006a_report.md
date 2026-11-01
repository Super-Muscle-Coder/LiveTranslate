# Báo cáo U-006a — nền kit tối, thanh trái, trang "Mở phiên", ẩn trang không dùng

Agent: coding-agent ui · 01/11/2026 (đồng hồ máy) · mã nhãn `#U006a` · hợp đồng 1.2.0 **không đổi**.

## 1. Kết luận

**Xong Việc 0-7; chưa gọi là "đạt" khi chưa có audit.** `npm run check` xanh 3 lần liên tiếp (cộng 1 lần nữa sau khi sửa báo cáo: 4/4), `npm run build` xanh, dist không có URL ngoài, 6/6 phép cắn (a)-(f) bị bắt, `check_scope` sạch (86 tệp, tất cả trong `ui/**`). Hai chỗ lệch nhỏ khỏi chữ của plan được nêu ở mục 8 (cửa sổ đánh dấu cuộn tự động chỉ áp cho chiều cuộn xuống; chủ đề "Theo hệ thống" của vùng phụ đề phát ra `data-theme="system"`). Chưa kiểm: nhìn thật trong WebView2, engine thật, Windows 10, chữ 150% (mục 9).

## 2. Kết quả lệnh thật

| Lệnh | Kết quả |
|---|---|
| Mốc đầu phiên `npm run check` (trước khi sửa gì) | exit 0 · **57 tệp, 1027 test** |
| `npm run check` lần 1 / 2 / 3 (sau khi xong) | exit 0 ×3 · **61 tệp, 1098 test** mỗi lần (tsc, eslint `--max-warnings 0`, check_deps "ok", stylelint sạch, vitest) |
| `npm run check` lần 4 (sau khi viết xong EVIDENCE) | exit 0 · 61 tệp, 1098 test |
| `npm run build` | xanh: `dist/index.html` 0,45 kB, css 29,67 kB, js 382,83 kB (115 kB gzip) |
| Quét URL trong `dist` (`grep -rhoE "https?://[A-Za-z0-9._/-]+" dist`) | chỉ còn: 4 tên miền XML/SVG namespace của React (`www.w3.org/...`, chỉ là chuỗi định danh, không tải gì) và `https://react.dev/errors/` (chuỗi báo lỗi của React bản chạy, không tải). **Không** có Google Fonts, CDN, `@import`, URI `data:`; thẻ `<link>` duy nhất là css cục bộ `./assets/...` |
| `check_scope --lanes-file .plans\lanes\wave18.toml check` | `{"ok": true, "per_lane": {"U-006a": 86}, "outside_lanes": [], "forbidden": [], "ambiguous": [], "orchestrator_zone": []}` |

Số test tăng 1027 → 1098 (+71) dù đã bỏ hai tệp test cũ; không điều khẳng định nào bị nới (mục 5). `npm run build` ghi lại `ui/dist` (build output, nằm ngoài git; plan yêu cầu build để quét URL).

## 3. Tệp tạo / sửa / xóa (tóm tắt theo vùng)

**Tạo (kit):** `kit/components/{Icon, Card, CardRow, Panel, SideNav, AppShell, Alert, FollowScroll, EmptyNote}/` (mỗi cái `.tsx` + `.module.css`).
**Viết lại (kit):** `kit/tokens/tokens.css` (bảng tối, rem, bộ phông hệ thống), `kit/styles/global.css` (`color-scheme: dark`, lớp `lt-visually-hidden`), `Select` (combobox + listbox tự dựng; props cũ giữ, thêm `hideLabel`, `grow`), `Button` (biến thể `primary | ghost | warning | stop`, `icon`, `iconOnly`, `busyLabel`; prop cũ `secondary` còn chạy), `Heading` (`visuallyHidden`), `SubtitleStage` (`size`, `framed`), `ThemeScope` (`stretch`, `data-theme` luôn có), `Page` (`fill`), `LevelMeter` (màu/đường viền theo token), `kit/index.ts` (xuất mới, bỏ `NavTabs`).
**Xóa (kit):** `NavTabs/` (không có test riêng nào; chức năng nay ở `SideNav`).
**Màn hình:** tạo `pages/session/{SessionPage.tsx, use_session.ts, walkthrough.yaml}`, `shared/MicBlockedAlert.tsx`, `layer_settings.ts`, `navigation_icons.ts`; chuyển `use_session_setup.ts`, `use_subtitle_view.ts` sang `pages/session/` (hook cũ, chỉ bỏ `goTo(subtitleView)` sau Bắt đầu); sửa `app_root.tsx`, `navigation.ts`, `navigation_context.ts`, `page_keys.ts`, `layouts/main_layout/MainLayout.tsx`, `shared/SubtitleBoard.tsx`, `pages/subtitles_only/SubtitlesOnlyPage.tsx` + walkthrough, `<Heading … visuallyHidden />` ở 6 trang còn lại (Q10).
**Xóa (màn hình):** `pages/session_setup/` (trang, test, walkthrough), `pages/subtitle_view/` (trang, test, walkthrough), `layouts/main_layout/use_main_layout.ts` (chỉ phục vụ huy hiệu "Đã kết nối" đã bỏ; không có test riêng).
**Cấu hình / Main:** `configs/layer_configs.ts` (`enabledPages`, `subtitleFollowResumeMs`, `ERR_PACK_MISSING`, `ERR_PACK_INVALID`, `guides.micPermission`), `main.tsx` (đưa hai giá trị xuống `AppRoot`; `start(container, hash, enabledPages = LAYER_CONFIGS.enabledPages)`), `logic/workflows/choose_session/configs.ts` (hai câu, mục 7), `docs/i1_decomposition.md`.
**Test mới:** `pages/session/tests/{page.test.tsx (84), support.tsx}`, `pages/subtitles_only/tests/page.test.tsx (8)`, `screens/tests/app_root.test.tsx (9)`, `src/tests/{kit_components_u006a (35), kit_follow_scroll (13), hidden_pages (6), select_support.ts, all_pages.ts}`.
**Khối checkpoint:** `kit/index.ts` (EXP-008, EV-002), `screens/navigation.ts` (EXP-008, EV-005, NOTES), `main.tsx` (NOTES), `last_updated_by: coding-agent@2026-11-01#U006a`.

## 4. Quyết định Q1-Q10 — chỗ làm

Q1 menu 2 mục + tên ứng dụng giữa trên cùng, không huy hiệu kết nối (`SideNav`, `MainLayout`). Q2/Q3 `enabledPages` ở `LAYER_CONFIGS` → Main → `AppRoot` (lọc menu, `goTo` từ chối, `isEnabled`). Q4 `:root` luôn tối; "Màu cửa sổ phụ đề" chỉ qua `ThemeScope` quanh bảng phụ đề và cửa sổ chỉ-phụ-đề. Q5 mọi độ dài là `rem`; ngoại lệ có tên duy nhất là viền 1px (`--base-border-1`) và `100vh`. Q6 không phông/CSS/script ngoài. Q7 nút "Mở cửa sổ phụ đề lớn" giữ `openWindow`. Q8 nút sang trang Gói chỉ khi `isEnabled(packs)`. Q9 `MachineWarning`: chỉ hiện khi `caution`/`problem`/`failed`. Q10 `Heading visuallyHidden`.

## 5. Bảng test cũ → mới

Số điều khẳng định không giảm; hành vi bị bỏ có chủ ý thì test của nó bị thay bằng test khẳng định hành vi mới.

| Test cũ (tệp, ca) | Test mới | Lý do |
|---|---|---|
| `session_setup` — mở trang ok / rejected / unreachable / contract_violation / chờ đọc | `session/page.test` — cùng 5 ca | Chuyển; đổi cách truy vấn (`getByLabelText('Micro')` giờ là thẻ; chọn bằng `optionTexts`/`selectedValue`) |
| `session_setup` — "không có gói": thẻ + bắt đầu khóa | cùng ca (+ không có nút "Mở trang Gói ngôn ngữ") và ca mới "trang Gói **bật** → nút hiện, bấm `goTo('packs')`" | Q8; không nới |
| `session_setup` — phiên đang chạy: Bắt đầu khóa, Dừng bật | "Dừng thế chỗ Bắt đầu", chữ đang chạy, hai danh sách khóa | Bảng bốn trạng thái của nút chủ đạo: khi chạy chỉ còn Dừng |
| `session_setup` — theo dõi `session` khi engine tự dừng | cùng ca (Dừng biến mất, Bắt đầu bật, danh sách mở khóa) | Chuyển |
| `session_setup` — thử micro ×9 (ok, 3 mức, chất lượng thấp, rejected, unreachable, contract) | cùng 9 ca (+ "không đo được thì không có thanh rỗng") | Chuyển; câu kết quả nằm trong thẻ Micro (được kiểm) |
| `session_setup` — làm mới ×2 | cùng 2 ca | Chuyển |
| `session_setup` — Bắt đầu ok: gửi nháp, **`goTo('subtitle_view')`**, câu "Phiên đã bắt đầu. Phụ đề hiện ở trang Phụ đề." | "gửi nháp; **không** `goTo`; không có câu 'Phiên đã bắt đầu' hay 'ở trang …'" | **Bỏ có chủ ý** (không tự chuyển trang, bỏ câu); thay bằng khẳng định hành vi mới |
| `session_setup` — chờ "Đang nạp mô hình và mở micro…" + không bấm hai lần | "nút đổi thành 'Đang khởi động…', khóa, `aria-busy`, không gọi lần hai, rồi thành Dừng cùng chỗ" + "gắn với lời gọi thật: 60 s giả vẫn giữ, lời gọi xong thì bỏ ngay" | ProgressNote thay bằng nhãn nút (plan); thêm kiểm "không hẹn giờ cứng" |
| `session_setup` — Bắt đầu rejected input / system / unreachable (thử lại cùng nháp) / contract | cùng 4 ca (bỏ `goTo` ở khẳng định; thêm "nút trở lại Bắt đầu") | Chuyển |
| `session_setup` — Dừng ok / rejected / unreachable / contract | cùng 4 ca; ok kiểm thêm `role="status"` và **không có ▲**; thêm 1 ca "đang dừng: nút bận, khóa" | A2 (câu "Phiên đã dừng" là thông tin) |
| `session_setup` — máy: chờ; ready (hiện bậc, nguồn, lời khuyên); dưới tối thiểu có hình ■; failed; idle | chờ, failed, idle: chuyển. ready-ok: **thay** bằng "không hiện gì về máy". `caution`/`problem`: **thay** bằng "đúng MỘT thẻ cảnh báo kèm bậc và lời khuyên" | **Bỏ có chủ ý** (Q9: khối đo máy không hiện khi tốt); hình ■ của huy hiệu bậc không còn vì không còn huy hiệu |
| `session_setup` — "nhãn gắn với ô; ô là `<select>`" | "hai danh sách là `combobox` có tên; các nút là `<button>`" | Select tự dựng |
| `session_setup` — hủy đăng ký khi gỡ trang | cùng ca (2 lần đăng ký phiên: hook chuẩn bị + hook phụ đề; 1 hủy bảng) | Hai hook cùng dùng trong một trang |
| `session_setup` — hướng dẫn quyền micro ×2 (digital_silence, open_failed): tiêu đề, bước, liên kết, ghi chú | cùng 2 ca: thẻ cảnh báo (tiêu đề, câu, **mục "Làm thủ công" đóng** chứa 3 bước và ghi chú) + 3 ca mới: liên kết trình duyệt, nút cầu nối, cầu nối lỗi | Thiết kế `MicBlocked`; logic chọn nút/liên kết giữ nguyên |
| `session_setup` — "nhắc 'Hãy nói bình thường…' luôn cạnh nút" | **bỏ**; thay bằng "nhắc cũ không còn" | **Bỏ có chủ ý** (plan Việc 4: không còn probeReminder) |
| `session_setup` — thử ok không hướng dẫn; không gọi `getUserMedia` | cùng 2 ca | Chuyển |
| `subtitle_view` — "cái được vẽ" ×7 | cùng 7 ca (`region 'Phụ đề'` → `'Dòng phụ đề'`; câu trống mới; +1 ca "chủ đề theo hệ thống là phạm vi riêng", +1 "phiên đã dừng không có ▲") | Chuyển; vùng sống đổi tên để không trùng tên với bảng "Phụ đề" |
| `subtitle_view` — vẽ và báo vẽ ×6 (gộp bảng, hai khung sau commit, seq cao nhất, không báo hai lần, không mục tiêu, rời trang) + D3 | cùng 7 ca | Chuyển nguyên |
| `subtitle_view` — kết quả cài đặt ×4 + "cài đặt ở trang khác áp ngay" | cùng 5 ca | Chuyển |
| `subtitle_view` — nút: mở cửa sổ (ok/chặn/3 loại lỗi) ×5 + Xóa | cùng 6 ca (tên nút "Mở cửa sổ phụ đề lớn", có `title`) | Đổi tên nút theo thiết kế |
| `subtitle_view` — kết nối ×2 | cùng 2 ca (cảnh báo trên cùng trang) | Chuyển |
| `subtitle_view` — "nhãn Đang ghi chữ để đo" ×3 + H6 ×3 | cùng 5 ca (nhãn ở tiêu đề bảng) + đọc phiên 1 lần | Chuyển |
| `subtitle_view` — L1 mic_silent: hướng dẫn ở cả hai cửa sổ ×2 + "không có hướng dẫn" | cửa sổ chính: thẻ cảnh báo trong thẻ Micro (+ ca không hướng dẫn); cửa sổ chỉ-phụ-đề: ca riêng | Chuyển; cửa sổ chính dùng thẻ mới |
| `subtitle_view` — cửa sổ chỉ-phụ-đề ×4 | `subtitles_only/tests/page.test` — 4 ca cũ + 4 ca mới (câu trống không nhắc trang cũ, nhãn đo, hướng dẫn quyền, vùng cuộn) | Chuyển sang tệp riêng |
| `settings`, `glossary`, `machine_check`, `main_u003/4` — `fireEvent.change(select)` / `(…as HTMLSelectElement).value` | `chooseOption` / `selectedValue` / `optionTexts` (`src/tests/select_support.ts`) | Select tự dựng; điều khẳng định giữ nguyên |
| `main_boot` — "Đã kết nối" thấy ngay trên đầu | mở trang Kết nối (dựng với đủ trang) rồi mới chờ "Đã kết nối" | Huy hiệu đã bỏ (Q1) |
| `main_boot` — token bị từ chối: một `alert` | `some(alert chứa 'Engine từ chối mã phiên')` | Cảnh báo kết nối + lỗi chuẩn bị cùng hiện |
| `main_u003` — "trang mới có trong menu" (8 mục) | 2 ca: cấu hình thật = `['Mở phiên', 'Cài đặt']` + tên ứng dụng; đủ trang = 7 mục | Q1-Q3 |
| `main_u003/4/5` — tab "Chuẩn bị phiên"/"Phụ đề"; `boot()` | tab "Mở phiên"; `boot` dựng `start(container, HASH, ALL_PAGES)` | Việc 3.6 |
| `main_u004` — "bấm chọn mức tay thì trang chuẩn bị hiện bậc mới ngay" | trang Kiểm tra máy vẫn hiện "Chọn bằng tay"; trang Mở phiên **không** có khối máy khi máy tốt | **Bỏ có chủ ý** (Q9) |
| `main_u004` — session_stopped: Dừng khóa, Bắt đầu bật | Dừng **biến mất**, Bắt đầu bật | Nút chủ đạo |
| `walkthrough_format` — `session_setup`, `subtitle_view` | `session` | Việc 4 |

Test mới không thay ca cũ: FollowScroll (a)-(h) + 3 ca; Select (ARIA, mọi phím, bấm ngoài, khóa, 1/0 tùy chọn, lỗi, `hideLabel`); SideNav, Button, Alert, Card, Panel, Heading, Icon, EmptyNote, AppShell, ThemeScope; AppRoot (9); quét trang ẩn (6).

## 6. Phép cắn (sửa tạm → chạy → hoàn lại)

| | Sửa tạm | Kết quả |
|---|---|---|
| (a) | `FollowScroll`: bỏ cửa sổ đánh dấu cuộn tự động (`if (false) return`) | **Bắt**: `kit_follow_scroll` ca (f) đỏ |
| (a′) | cửa sổ đánh dấu mù chiều (che cả cuộn lên) | **Bắt**: ca (f2) đỏ |
| (b) | không đặt lại bộ hẹn khi cuộn tiếp | **Bắt**: ca (d) đỏ |
| (c) | `goTo` nhận trang ẩn (bỏ `enabledPages.includes`) | **Bắt**: `app_root` "goTo trang ẩn bị từ chối" đỏ |
| (d) | nút Bắt đầu không khóa/bận khi `busy === 'start'` | **Bắt**: 2 ca đỏ ("Đang khởi động…" khóa và gắn với lời gọi thật) |
| (e) | nút sang trang Gói hiện khi `isEnabled` là false | **Bắt**: ca "không có gói … KHÔNG có nút" đỏ |
| (f) | `width: 123px` trong `Card.module.css` | **Bắt**: `lint:style` exit 2, `Unexpected unit "px"` |

Luật stylelint cấm `px/rem/em/…` ngoài `tokens.css` **đã có sẵn** từ trước; không cần thêm luật.  (a′) là phép cắn thêm sau khi tôi sửa cửa sổ đánh dấu (mục 8.1); (a) và (b) được chạy lại sau sửa đó.

## 7. Nơi đã đổi câu nhắc trang ẩn (Việc 5)

| Nơi | Cũ → mới |
|---|---|
| `configs/layer_configs.ts` `errors.ERR_PACK_MISSING` | "…Hãy thêm gói còn thiếu ở trang Gói ngôn ngữ." → "Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy cài lại ứng dụng." (đúng câu plan gợi ý) |
| `configs/layer_configs.ts` `errors.ERR_PACK_INVALID` | "…Hãy nhập lại gói." → "…Hãy cài lại ứng dụng." (nút nhập gói nằm ở trang ẩn) |
| `logic/workflows/choose_session/configs.ts` `noDirectionText` | "…Hãy thêm gói ở trang Gói ngôn ngữ." → "…Hãy cài lại ứng dụng." |
| `logic/workflows/choose_session/configs.ts` `ERR_PACK_INVALID` | "…Hãy nhập lại gói." → "…Hãy cài lại ứng dụng." |
| `SessionPage` — nút "Mở trang Gói ngôn ngữ" | giữ, nhưng **chỉ khi `isEnabled('packs')`** |
| `pages/packs/PacksPage.tsx` (trang ẩn) | "các chiều dịch ở trang Chuẩn bị phiên" → "…ở trang Mở phiên" (trang đổi tên) |
| `SubtitleBoard` câu trống | "…ở trang Chuẩn bị phiên." → "Bấm Bắt đầu rồi nói — phụ đề hiện ở đây." (bảng) / "Chưa có phụ đề. Hãy bắt đầu phiên ở cửa sổ chính." (cửa sổ phụ) |
| `guides.micPermission` | tiêu đề "Không mở được micro", nút "Mở cài đặt quyền micro", 3 bước theo bản thiết kế, ghi chú giữ |

Giữ nguyên (chỉ hiện ở trang ẩn): câu `manage_glossary_ui` nói "trang Gói ngôn ngữ" (trang Thuật ngữ đang ẩn); sẽ đúng lại khi hai trang cùng được bật. Test `hidden_pages` (6 ca) quét toàn bộ chuỗi của `LAYER_CONFIGS`, ba `configs` logic tới trang Mở phiên, và văn bản đã dựng của `SessionPage`/`SettingsPage` ở các trạng thái có lời khuyên: không còn "trang|mục|tab + tên trang ẩn".

## 8. Cần Orchestrator biết

1. **FollowScroll lệch nhẹ khỏi chữ của plan (có lý do).** Cửa sổ 900 ms của bản thiết kế bị làm mới mỗi lần có chữ mới; khi engine gửi chữ nhiều lần mỗi giây (chữ tạm), người dùng không bao giờ thoát ra được (thử trong DOM thật: cuộn lên bị kéo xuống lại). Tôi giữ cửa sổ đánh dấu nhưng chỉ coi là "của thành phần" nếu vị trí **không đi lên** (`scrollTop` không giảm so với lần trước): cuộn của thành phần luôn đi xuống, cuộn lên luôn là của người dùng. Vẫn chỉ dựa vào vị trí cuộn, không bắt chuột/chạm. Ca (f)/(f2) khóa hai chiều.
2. **`ThemeScope` "Theo hệ thống" nay có `data-theme="system"`** (trước: không thuộc tính). Cần vì `:root` luôn tối; bảng màu sáng cho "system" chỉ khi hệ thống sáng, bằng `@media (prefers-color-scheme: light) [data-theme='system']`. Không test cũ nào kiểm "không có thuộc tính".
3. **Select**: props cũ giữ; thêm `hideLabel`, `grow`. Đóng khi bấm ngoài dựa vào `blur` của nút (kit không được dùng `document`). Trang Mở phiên đặt nhãn "Chọn micro"/"Chọn chiều dịch" (ẩn thị giác) để không trùng tên với tiêu đề thẻ; trang Cài đặt/Thuật ngữ/Kiểm tra máy giữ nhãn hiện cũ.
4. **Vùng sống phụ đề đổi tên** thành "Dòng phụ đề" (trước: "Phụ đề") vì bảng "Phụ đề" nay là một vùng có tên; tất cả test cập nhật.
5. **Cỡ chữ phụ đề trong bảng nhỏ hơn bản cũ** (nguồn 1 rem, dịch 1,75 rem, nhân `--subtitle-scale`) theo bản thiết kế; cửa sổ chỉ-phụ-đề và xem thử ở Cài đặt giữ cỡ lớn (2 rem / 2,75 rem).
6. **Hai câu trong `choose_session/configs.ts`** (vùng `logic/`, trong `ui/**`) đổi như mục 7; không đụng hợp đồng.
7. **Khối "Đã đo máy"** (bậc, nguồn) không còn trên Mở phiên khi tốt; trang Kiểm tra máy (ẩn) còn nguyên. Huy hiệu pha ("Đang nghe"/"Phiên đã dừng") của `BoardStatus` chỉ còn ở cửa sổ chỉ-phụ-đề; trang Mở phiên hiện `runningText` ("Đang chạy: …") cạnh nút Dừng.
8. **Khi token bị từ chối**, trang hiện hai cảnh báo (kết nối ở trên cùng + lỗi chuẩn bị): U-006b thay bằng lớp phủ.
9. Chữ vô hiệu (nút khóa) 4,23:1 (theo bản thiết kế, `#8A92A0` trên `#2A303B`); điều khiển bị khóa được miễn theo WCAG, nhưng ghi lại.
10. `Select` mở lên trên khi thiếu chỗ dưới chỉ qua kích thước thật: jsdom không có bố cục nên **không có test** cho nhánh đó (chưa kiểm).

### Độ tương phản bốn cặp chữ-nền chính (tính tay từ giá trị token)

| Cặp | Tỉ số |
|---|---|
| chữ chính `#F4F5F7` / nền ứng dụng `#0F1115` | 17,3 : 1 |
| chữ phụ `#A9B0BC` / thẻ `#171A20` | 8,0 : 1 |
| chữ mờ `#8A92A0` / bảng phụ đề `#12151A` | 5,8 : 1 |
| chữ trên nút chính `#0B1324` / nhấn `#5B9BFF` | 6,7 : 1 |
| (thêm) cảnh báo `#FFB074` / `#2A1F15` 9,0 · thân cảnh báo `#E3D3C4` 11,0 · mục menu chọn `#FFF`/`#1F2530` 15,4 · chữ ok `#5FD39A`/`#12301A` 7,7 · lỗi `#FFA3A3`/`#3D1414` 8,4 · sáng `#4A5560`/`#F4F6F8` 7,0 | |

## 9. Chưa kiểm (ghi thẳng)

- **Cửa sổ ứng dụng WebView2** (chủ dự án kiểm tay sau U-006b), **Windows 10**, **chữ trình duyệt 150%**, 900/1920/2560 px: tôi chỉ đo bố cục ở 1280×800 trong khung trình duyệt (xem dưới), không chụp các cỡ khác (Orchestrator chụp bằng Playwright).
- **Engine thật**: chưa chạy (không cần micro theo prompt); mọi test dùng Routers giả hoặc engine giả của test Main.
- Bản xem thử **tạm** (đã xóa): một trang dựng bằng `vite dev` với Routers giả trong khung trình duyệt của app (`_preview/`, không còn trong cây). Thấy được ở 1280×800: thanh trái 220 px + nội dung 1060 px, hai thẻ cạnh nhau, bảng phụ đề lấp phần cao còn lại (592 px), trang không cuộn dài (`scrollHeight` = 800); thẻ cảnh báo micro đúng thiết kế (tiêu đề, câu, liên kết/nút, "Làm thủ công" mở ra 3 bước); tự cuộn theo, tạm dừng, đếm "Câu mới nhất (n)" và nhảy về đáy hoạt động. **Hạn chế của khung đó**: nó không chạy `requestAnimationFrame` và cuộn mượt (nên tôi thay `rAF` bằng hẹn giờ và đặt "giảm chuyển động" để kiểm), sự kiện cuộn tới trễ — vì vậy chưa tin được các con số mượt/thời gian của cuộn trong trình duyệt thật.
- Mã thoát/nhật ký của engine, đo hiệu năng: không thuộc phiên này.
