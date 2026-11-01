# Plan phiên 006 — ui (U-006a: nền kit tối, thanh điều hướng trái, trang "Mở phiên" gộp, ẩn các trang không dùng)

Mã trong roadmap: U-006a · Soạn: Orchestrator, 01/11/2026 · Bản 1.0 · Trạng thái: chính thức
Phiên kế tiếp cùng đợt cải tạo: U-006b (`session007_plan.md`: Cài đặt, mất kết nối, câu chữ, xuất báo lỗi một bước). **Chạy tuần tự, U-006b sau khi U-006a được audit.**

> **Đợt 18 (01/11):** một làn (U-006a). Ước 5-8 giờ. Không cần micro thật, không cần máy yên.

**Căn cứ:** bản thiết kế của chủ dự án trong `.plans/ui/u006_design/` (đọc README ở đó trước); hợp đồng **1.2.0, không đổi**; `CLAUDE.md` quy ước 2, 4, 12, 13, 14 và điều cấm 1, 3, 11, 13; skill **iWCA** (I3, I4, I5, I6); `.plans/ui_ux_polish_backlog.md` (P1-P6, quyết P2 bên dưới); `.plans/open_items_20261101.md` mục B.

## Bối cảnh và phạm vi

Bản giao ứng viên `70147a1` chạy đúng nhưng giao diện còn như bản kỹ thuật: tám trang, thanh tab ngang, nhiều thông tin chỉ có ích khi phát triển. Chủ dự án đã xem lại như một người dùng mới và chốt thiết kế: **sạch, dễ dùng, không thông tin thừa**. Phiên này dựng **nền** (token tối, thành phần kit mới), **khung** (thanh trái), và **trang chính** (Mở phiên). Cài đặt, lớp phủ mất kết nối và các chỉnh câu chữ để U-006b.

### Quyết định đã chốt (đừng hỏi lại)

| # | Quyết định | Nguồn |
|---|---|---|
| Q1 | Menu chỉ còn **hai** mục: **Mở phiên** (gộp "Chuẩn bị phiên" + "Phụ đề") và **Cài đặt**. Thanh điều hướng **dọc bên trái**, giữa trên cùng chữ "Live Translate"; **không** còn huy hiệu "Đã kết nối" ở đầu trang | chủ dự án |
| Q2 | **Ẩn, không xóa**: Gói ngôn ngữ, Thuật ngữ, Chẩn đoán, Kết nối, Kiểm tra máy. Mã, logic, test của chúng giữ nguyên; chỉ không có trong menu và không tới được bằng `goTo`. Bật lại bằng một dòng cấu hình (Q3) | chủ dự án |
| Q3 | Cách ẩn: danh sách `enabledPages` trong `LAYER_CONFIGS` (cấu hình cấp layer), **Main** đọc và đưa xuống `AppRoot`; test mức Main của trang bị ẩn dựng `AppRoot` với danh sách đầy đủ. Không cờ build, không nhánh theo tình huống | Orchestrator |
| Q4 | Giao diện chính **luôn tối** (không theo hệ thống). "Màu cửa sổ phụ đề" (Theo hệ thống / Tối / Sáng) vẫn chỉ tác động lên **bảng phụ đề** và cửa sổ chỉ-phụ-đề, qua `ThemeScope` như hiện nay | thiết kế |
| Q5 | **P2: giữ `rem`.** Bản thiết kế viết `px`; chuyển sang token `rem` (cỡ chữ, khoảng cách, bán kính). Viền 1px là ngoại lệ có tên. Không có số đo thô ngoài `tokens.css` (P1) | Orchestrator (chủ dự án giao quyền) |
| Q6 | **Không tải phông ngoài.** Ứng dụng chạy không cần mạng. Bỏ `<link>` Google Fonts của bản thiết kế; dùng bộ phông hệ thống: `"Segoe UI Variable", "Segoe UI", system-ui, sans-serif` (token) | CLAUDE.md điều cấm 12; Orchestrator |
| Q7 | Nút "Mở cửa sổ phụ đề lớn" (biểu tượng) **giữ hành vi hiện tại** của `openWindow`. B3 (mở cửa sổ ứng dụng thứ hai) **chưa quyết, không làm** trong U-006 | open_items B3 |
| Q8 | Khi gói ngôn ngữ chưa có chiều dịch nào (`noDirectionText`), **không** nút "Mở trang Gói ngôn ngữ" (trang bị ẩn): chỉ thẻ cảnh báo với câu của logic. Dùng `NavigationContext.isEnabled(key)` để quyết định có nút hay không (nút xuất hiện lại tự động nếu trang được bật) | Orchestrator |
| Q9 | Kết quả đo máy (`MachineBlock`) **không hiện khi tốt**; chỉ hiện **một thẻ cảnh báo** khi mức là `caution` hoặc `problem`, kèm lời khuyên có sẵn. Việc gọi đo máy lúc khởi động (`use_app_startup`) giữ nguyên | Orchestrator (chủ dự án phủ quyết được) |
| Q10 | Mọi trang còn hiện có **tiêu đề trang ẩn về thị giác** nhưng còn cho trình đọc màn hình (`h1`). Không tiêu đề lớn trên màn | chủ dự án |

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave18.toml`, làn `U-006a`. **Được ghi:** `ui/**` (trừ `ui/node_modules`, `ui/dist`) và tệp **mới** `results/ui/u006a_*`. **Chỉ đọc:** `engine/**`, `packaging/`, `.contracts/`, `.plans/`.
- Luật L1-L10 của `.plans/lanes.md` mục 2. **Không thêm thư viện** (không `npm install`).

## Ràng buộc

1. **Hợp đồng 1.2.0 không đổi.** Cần điểm giao tiếp, trường hay mã lỗi mà hợp đồng không có: dừng và báo (iWCA: quay về Giai đoạn 2, không tự bịa).
2. Quy ước 12: không `localStorage`; token trong `sessionStorage` như cũ. Quy ước 13-14: không phụ thuộc pywebview ngoài cầu nối đã có (`native_bridge`), nhận biết cầu nối chỉ bằng hiện diện.
3. Không sửa test hoặc ngưỡng cho qua (điều cấm 11). **Test chỉ được đổi để theo giao diện mới** (đổi cách truy vấn, đổi nơi dựng); mỗi test đổi phải được ghi trong báo cáo (bảng "test cũ → test mới", lý do) và **không được nới điều khẳng định**. Hành vi bị bỏ có chủ ý (ví dụ tự chuyển trang sau Bắt đầu) thì test của nó bị thay bằng test khẳng định hành vi mới.
4. **Không yêu cầu mạng lúc chạy**: không `<link>` hay `@import` tới Google Fonts hay CDN; không URL ngoài trong CSS. Không URI `data:`.
5. Mọi con số khoảng cách/cỡ chữ/bề rộng nằm ở `kit/tokens/tokens.css`; component dùng `var(--…)`. Dựng bố cục co giãn bằng `flex-wrap`/`grid`/`minmax()`/`clamp()` như bản thiết kế (không cần media query cố định); thanh trái tự xếp lên trên khi hẹp.
6. Tôn trọng `prefers-reduced-motion`: vòng xoay chỉ còn biểu tượng tĩnh hoặc xoay chậm không gây khó chịu; cuộn mượt đổi thành nhảy.
7. Bàn phím và trình đọc màn hình: mọi điều khiển thao tác được bằng bàn phím, có tên truy cập; `:focus-visible` thấy rõ; danh sách thả đúng mẫu WAI-ARIA (Việc 2).
8. Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, `results/` cũ. Không `git add/commit/push/stash/checkout/reset/clean`.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2.
2. Skill iWCA: `SKILL.md`, `iwca_theory.md`, `i3-logic.md`, `i4-kit.md`, `i5-screens.md`, `i6-self-check.md`; skill WCA `07` (checkpoint).
3. `.plans/ui/u006_design/README.md` rồi **cả bốn** tệp `*.dc.html` (đọc như văn bản: màu, khoảng cách, SVG, và khối `<script>` của `Main.dc.html`).
4. Mã hiện tại: `ui/src/screens/` (app_root, navigation, navigation_context, layouts, pages/session_setup, pages/subtitle_view, pages/subtitles_only, shared/), `ui/src/kit/` (tokens, Select, NavTabs, Button, SubtitleStage, SubtitleLine, LevelMeter, Notice, Heading), `ui/src/configs/layer_configs.ts`, `ui/src/main.tsx`, `ui/docs/i1_decomposition.md`, `.plans/ui/session005_plan.md`.
5. **Chạy `npm run check` một lần trước khi sửa gì và dán dòng tổng kết** (số test gốc): đó là mốc để so.

## Việc 1 — Token và nền kit (phân khu kit, I4)

1. `kit/tokens/tokens.css`: đổi sang **bảng màu tối** của bản thiết kế. Đặt tên theo vai trò, không theo màu (ví dụ nền ứng dụng, nền thanh trái, nền thẻ, nền bảng phụ đề, viền, viền mạnh, chữ chính/phụ/mờ, nhấn, nhấn khi rê, chữ trên nhấn, cảnh báo/nền cảnh báo/viền cảnh báo, mục đang chọn, nền khi rê). Giá trị lấy từ các tệp thiết kế (ví dụ nền `#0F1115`, thanh trái `#14171C`, thẻ `#171A20`, nhấn `#5B9BFF`, cảnh báo `#FFB074`). Giữ độ tương phản như bản thiết kế (chữ phụ nhỏ nhất vẫn ≥ 4,5:1 trên nền của nó; tự tính và ghi trong báo cáo cho bốn cặp chữ-nền quan trọng nhất).
2. Token cỡ chữ, khoảng cách, bán kính, chiều cao điều khiển (≥ 2,75rem ≈ 44px cho nút/danh sách thả), bề rộng tối thiểu của thẻ (dùng cho `flex: 1 1 …`), bộ phông hệ thống (Q6). Viền 1px là ngoại lệ có tên.
3. `kit/styles/global.css`: nền, màu chữ, `color-scheme: dark`, `:focus-visible`, lớp ẩn thị giác dùng chung.
4. Thành phần mới hoặc đổi (mỗi cái có `.module.css`, export qua `kit/index.ts`, có test kit):
   - `Icon` — các biểu tượng SVG nội tuyến từ bản thiết kế (micro, cài đặt, làm mới, cảnh báo, phát, dừng, mũi tên xuống, cửa sổ lớn, vòng xoay, xóa). `aria-hidden` mặc định.
   - `Button` — thêm biến thể: chính (nhấn), phụ/ghost, cảnh báo (nền cam), **chỉ-biểu-tượng** (bắt buộc `ariaLabel`, vuông ≥ 44px), trạng thái `busy` có vòng xoay. Giữ prop hiện có để không vỡ nơi dùng.
   - `Card` (thẻ có tiêu đề nhỏ, nền thẻ, viền) và `Panel` (bảng phụ đề: tiêu đề + hành động bên phải + thân).
   - `SideNav` — thanh dọc: tên ứng dụng giữa trên cùng, mục có biểu tượng, mục đang chọn nền nổi + biểu tượng phát sáng nhẹ (`aria-current="page"`). **Thay `NavTabs`** (xóa `NavTabs` và chuyển test của nó sang `SideNav`).
   - `Select` — **danh sách thả tự dựng** (Việc 2).
   - `Heading` — thêm chế độ `visuallyHidden`.
   - `FollowScroll` (Việc 6).
   - `Alert` (thẻ cảnh báo có biểu tượng, tiêu đề, nội dung, vùng nút, thu gọn "Làm thủ công") cho trường hợp micro bị chặn; `Notice` hiện có đổi kiểu theo token mới.
5. Stylelint (`npm run lint:style`) phải chặn đơn vị thô trong `*.module.css` đúng như P1 nếu chưa chặn; nếu luật hiện có chưa chặn `px/rem` thô ngoài tokens, **thêm luật** (đây là việc của lớp kit). Phép cắn: chèn `width: 123px` vào một module CSS → `lint:style` đỏ; hoàn lại.

## Việc 2 — Danh sách thả tự dựng (`kit/Select`)

Hợp đồng hành vi (mẫu "select-only combobox" của WAI-ARIA):
- Nút mở có `role="combobox"`, `aria-haspopup="listbox"`, `aria-expanded`, `aria-controls`; danh sách `role="listbox"` với `role="option"` (`aria-selected`).
- Bàn phím: Enter/Space/↓ mở; ↑/↓ di chuyển; Home/End; Enter chọn; Esc đóng và trả tiêu điểm; Tab đóng; gõ chữ nhảy tới mục bắt đầu bằng chữ đó.
- Chuột/chạm: bấm ngoài thì đóng; chọn xong đóng. Danh sách không tràn khỏi màn hình (cuộn trong khi quá dài; mở lên trên nếu thiếu chỗ dưới).
- Giữ **cùng giao diện props** với `Select` cũ (`id`, `label`, `options`, `value`, `onChange`, `disabled`, `error`) để nơi dùng không phải đổi. `label` vẫn gắn đúng cho trình đọc màn hình.
- Trạng thái lỗi: viền cảnh báo (như `MicBlocked.dc.html`).
- Test: mọi phím trên; bấm ngoài; `disabled`; một tùy chọn; không tùy chọn (nút bị khóa và nói rõ); nhãn truy cập được.

## Việc 3 — Khung: `MainLayout`, điều hướng, ẩn trang (phân khu màn hình, I5)

1. `MainLayout`: thanh trái `SideNav` + vùng nội dung, bố cục `flex-wrap` như `Main.dc.html` (thanh trái `flex: 1 1 <min>`, nội dung `flex: 999 1 <min>`; hẹp thì thanh lên trên). **Bỏ** `StatusBadge` kết nối và chữ "Live Translate" ở đầu nội dung (tên ứng dụng nằm trong `SideNav`). `use_main_layout` giữ nếu còn dùng; nếu không còn dùng thì xóa cùng test của nó, ghi trong báo cáo.
2. `LAYER_CONFIGS.enabledPages` (cấu hình cấp layer): `['session', 'settings']` cho menu **cộng** `subtitles_only` (cửa sổ không menu). Main đọc, chuyển cho `AppRoot` (prop). `AppRoot` lọc `NAVIGATION` theo danh sách: trang không có trong danh sách **không vào menu và `goTo` từ chối** (như `key` lạ hiện nay). Trang ẩn vẫn nằm trong `NAVIGATION` để bảng, walkthrough và test cấu trúc còn nguyên.
3. `NavigationContext` thêm `isEnabled(key): boolean` (Q8).
4. `page_keys.ts`: thêm `session` (trang gộp). `session_setup` và `subtitle_view` bị **thay** bởi `session` (Việc 4); gỡ khỏi `PAGE_KEYS` và `NAVIGATION`.
5. `SideNav` lấy biểu tượng theo khóa trang từ một bảng ở màn hình (không ở kit).
6. Test: hai mục menu; trang ẩn không có trong menu; `goTo` tới trang ẩn bị từ chối (và `goTo` hợp lệ vẫn chạy); `AppRoot` dựng với danh sách đầy đủ thì trang ẩn vẫn dùng được (test mức Main cũ của packs/glossary/diagnostics/machine_check/connection chuyển sang dựng như vậy); cửa sổ chỉ-phụ-đề không bị ảnh hưởng.

## Việc 4 — Trang "Mở phiên" (`screens/pages/session/`)

Một trang, **hai vùng dọc** (thiết kế `Main.dc.html`, `MicBlocked.dc.html`). **Dùng lại hai hook hiện có** (`use_session_setup`, `use_subtitle_view`) trong hook mới `use_session` (đổi tên/di chuyển thì giữ lịch sử logic; **không sao chép** logic, không nghiệp vụ trong hook: hook chỉ gọi Routers và giữ kết quả, theo iWCA).

**Vùng 1 — hai thẻ cạnh nhau (xuống hàng khi hẹp):**
- **Thẻ "Micro"**: danh sách thả micro (giãn) + nút "Thử micro" (ghost) + nút biểu tượng "Làm mới danh sách micro". Dưới: thanh mức âm (`LevelMeter`) và câu kết quả thử micro khi có. Mọi **thông báo liên quan micro/phiên** (thông báo từ bảng phụ đề `noticeText`/`noticeSeverity`/`noticeGuide`, kết quả thử micro, lỗi làm mới) hiện **trong thẻ này, ngay dưới các điều khiển**, một chỗ duy nhất. Không thêm trường: dùng đúng `ProbeView`/`SubtitleBoardView` hiện có.
- **Thẻ "Chiều dịch"**: danh sách thả chiều dịch + **một nút chủ đạo** có bốn trạng thái, cùng một vị trí:
  | Trạng thái | Nhãn | Ghi chú |
  |---|---|---|
  | chưa chạy, đủ điều kiện | "Bắt đầu" (biểu tượng phát, nút chính) | |
  | chưa chạy, thiếu micro/chiều dịch hoặc `noDirectionText` | "Bắt đầu" khóa | |
  | đang gọi `start` (`busy === 'start'`) | "Đang khởi động…" + vòng xoay, khóa | **dùng trạng thái thật** của lệnh gọi, không hẹn giờ cứng |
  | đang chạy | "Dừng" (nút phụ) + nhãn trạng thái "Đang nghe" cạnh đó (từ `phaseText`/`runningText` có sẵn) | `busy === 'stop'` thì hiện vòng xoay, khóa |
  Sau khi dừng: câu "Phiên đã dừng" là **thông tin** (không biểu tượng cảnh báo ▲ — gộp A2 vào đây vì nó nằm trên trang này).
- Danh sách thả micro và chiều dịch bị **khóa** khi đang chạy hoặc đang bận (như `disabled` hiện nay).
- **Không còn** các nội dung: nhắc "probeReminder", khối đo máy khi tốt (Q9), câu "Phiên đã bắt đầu. Phụ đề hiện ở trang Phụ đề.", tiêu đề lớn. **Không tự chuyển trang** sau Bắt đầu (bỏ `goTo(subtitleView)`).
- **Micro bị chặn** (thông báo/kết quả có `guide` quyền micro): `Alert` trong thẻ Micro như `MicBlocked.dc.html`: tiêu đề "Không mở được micro", nút cảnh báo **"Mở cài đặt quyền micro"** (cầu nối có thì `openMicrophoneSettings`, không thì liên kết `ms-settings:`; giữ đúng logic của `GuideBlock` hiện nay), mục thu gọn **"Làm thủ công"** chứa các bước. Viền danh sách thả micro chuyển sang màu cảnh báo. Câu chữ lấy từ cấu hình UI-only của logic (`layer_configs.ts` → `guides.micPermission`: cập nhật theo bản thiết kế; câu "Quyền micro của trình duyệt không liên quan" giữ ở cuối mục "Làm thủ công").
- **Cảnh báo máy** (Q9): khi `caution`/`problem`, một thẻ cảnh báo duy nhất trên vùng 1 (hoặc trong thẻ chiều dịch) với lời khuyên có sẵn; khi `failed`, thẻ nói thất bại kèm "Kiểm tra máy lại" (giữ `retryMachine`).
- **Không có chiều dịch** (`noDirectionText`): thẻ cảnh báo với câu của logic; nút sang trang gói **chỉ khi `isEnabled(packs)`** (Q8).
- `ConnectionWarning` (kết nối không mở) **giữ** trong phiên này, đặt ngay trên vùng 1; U-006b thay bằng lớp phủ.

**Vùng 2 — bảng "Phụ đề" (`Panel`):**
- Tiêu đề trái "Phụ đề"; phải: nút "Xóa phụ đề" (ghost, khóa khi không có dòng) và nút biểu tượng "Mở cửa sổ phụ đề lớn" (Q7; `WindowNotice` hiện có giữ cho trường hợp trình duyệt chặn cửa sổ).
- Nhãn "Đang ghi chữ để đo" (`recordsText`) **giữ**: hiện nhỏ ở tiêu đề bảng khi bật. (Đây là chỉ báo an toàn về quy ước 6; không được mất.)
- Thân bảng: chiều cao **lấp phần còn lại của khung nhìn** với tối thiểu bằng token; cuộn **bên trong**, trang không cuộn dài. Rỗng: "Bấm Bắt đầu rồi nói — phụ đề hiện ở đây." (thay câu cũ "…ở trang Chuẩn bị phiên").
- Dòng phụ đề dùng `SubtitleLine`/`SubtitleStage` hiện có trong `ThemeScope` (Q4) với cỡ chữ và "hiện câu gốc" từ cài đặt (như `SubtitleBoard`). Chỉnh `SubtitleBoard` dùng chung cho cả trang này và cửa sổ chỉ-phụ-đề.
- Hành vi cuộn: Việc 6.

`SessionSetupPage` và `SubtitleViewPage` được **thay** bởi `SessionPage`; `SubtitlesOnlyPage` giữ nguyên chức năng và dùng `SubtitleBoard`/`FollowScroll` mới. Mỗi trang có `walkthrough.yaml` (I6): viết cho `session`, xóa của hai trang bị thay; `walkthrough_format.test.ts` phải còn xanh.

## Việc 5 — Cổng trang ẩn: không còn chỗ rò

Tìm mọi nơi mã dẫn người dùng tới trang bị ẩn (nút "Mở trang Gói ngôn ngữ", văn bản "ở trang Gói ngôn ngữ", "ở trang Chẩn đoán", câu lỗi `ERR_PACK_MISSING` nhắc trang Gói…). Với mỗi nơi: hoặc chỉ hiện khi `isEnabled`, hoặc đổi câu không nhắc trang ẩn. `layer_configs.ts` `errors.ERR_PACK_MISSING` nói "Hãy thêm gói còn thiếu ở trang Gói ngôn ngữ": đổi thành câu không nhắc trang (ví dụ "Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy cài lại ứng dụng.") — **câu thay thế ngắn gọn, chỉ cho chế độ trang bị ẩn**; báo cáo liệt kê từng nơi đã đổi. Test: không có chuỗi nhắc tới trang ẩn trong màn nào khi danh sách chỉ có hai trang (quét chuỗi trong các cây React dựng của trang `session` và `settings`).

## Việc 6 — `FollowScroll`: bảng phụ đề tự theo câu mới

**Ý của chủ dự án (nguyên văn tinh thần):** bình thường bảng tự cuộn theo câu mới nhất. Khi người dùng lật lên xem lịch sử thì **nhả ra**, cho tự do cuộn. Nếu họ **ngừng cuộn 10 giây** thì tự cuộn xuống câu mới nhất.

Hành vi (đã chạy đúng trong bản thiết kế `Main.dc.html`, đọc đúng khối script; **không** suy đoán cử chỉ chuột/chạm — chỉ dựa vào vị trí cuộn):
1. **Ở đáy (trong ngưỡng token, tương đương ~24px) và không tạm dừng:** có dòng mới (hoặc dòng cuối đổi) → cuộn mượt xuống đáy.
2. **Cuộn do chính thành phần gây ra** được đánh dấu bằng một cửa sổ thời gian ngắn (tên có nghĩa, token; bản thiết kế dùng ~900ms) và **không được tính là người dùng cuộn**.
3. **Sự kiện cuộn không phải do thành phần, và vị trí xa đáy hơn ngưỡng** → vào trạng thái **tạm dừng**: ngừng theo dõi, hiện nút "↓ Câu mới nhất" **khi có dòng mới chưa xem** (đếm), và **đặt/đặt lại bộ hẹn 10 giây** (mỗi lần người dùng cuộn lại thì đếm lại từ đầu).
4. Hết 10 giây không cuộn → thoát tạm dừng, cuộn mượt xuống đáy.
5. Người dùng tự kéo về đáy, hoặc bấm nút "↓ Câu mới nhất" → thoát tạm dừng ngay, hủy bộ hẹn.
6. `prefers-reduced-motion`: cuộn không mượt (nhảy).
7. Hủy bộ hẹn khi gỡ thành phần (không rò hẹn giờ). 10 giây là **cấu hình** (`LAYER_CONFIGS`, nêu tên, đi qua Main → context/prop), không số rải rác.
8. Có hai chỗ dùng: bảng ở trang `session` và cửa sổ chỉ-phụ-đề (cùng hành vi).

Kiểm thử (jsdom không có bố cục thật): dựng phần tử với `scrollHeight`, `clientHeight`, `scrollTop` định nghĩa tay, `scrollTo` giả, và **đồng hồ giả** (`vi.useFakeTimers`). Các ca bắt buộc: (a) ở đáy + dòng mới → `scrollTo` được gọi; (b) cuộn lên → không gọi `scrollTo` khi có dòng mới, nút hiện, đếm tăng; (c) cuộn lên rồi đợi 10 s giả → `scrollTo` được gọi; (d) cuộn lên, đợi 9 s, cuộn tiếp, đợi 9 s → **chưa** gọi, thêm 1 s → gọi; (e) bấm nút → gọi ngay, hẹn giờ hủy; (f) sự kiện cuộn do chính nó gây ra (trong cửa sổ đánh dấu) không vào tạm dừng; (g) gỡ thành phần → không còn hẹn giờ; (h) reduced motion → không `behavior: 'smooth'`.

## Việc 7 — Kiểm thử, di trú test, checkpoint

1. Di trú test của hai trang bị thay (`session_setup` 35 ca, `subtitle_view` 23 KB test) sang `session`: **mỗi ca hoặc được chuyển (đổi cách truy vấn), hoặc được thay bằng ca tương đương cho hành vi mới, hoặc bỏ có lý do** (ví dụ hành vi tự chuyển trang). Bảng đối chiếu trong báo cáo. Số điều khẳng định không được giảm trừ khi bỏ có lý do.
2. Các test mức Main cũ (`main_u003/u004/u005`) có dùng menu để tới trang ẩn: dựng lại như Việc 3.6.
3. **Phép cắn** (sửa tạm, chạy test, hoàn lại; ghi kết quả từng phép): (a) bỏ cửa sổ đánh dấu cuộn tự động ở `FollowScroll`; (b) bỏ đặt lại bộ hẹn khi cuộn tiếp; (c) cho `goTo` nhận trang ẩn; (d) cho nút Bắt đầu không khóa khi `busy === 'start'`; (e) hiện nút sang trang gói khi `isEnabled` là false; (f) đưa `px` thô vào một module CSS. Mỗi phép phải làm ít nhất một test (hoặc lint) đỏ.
4. Khối checkpoint theo skill iWCA/`07` ở các tệp có checkpoint mà bạn sửa (`navigation.ts`, workflow bị đổi, `kit/index.ts` nếu có): `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U006a`, ghi quyết định Q1-Q10 liên quan vào EXPERIENCES, bằng chứng thật vào EVIDENCE.

## Điểm dễ sai

1. **Cuộn:** đừng bắt sự kiện chuột/chạm để đoán ý người dùng (bản đầu của thiết kế sai vì thế). Chỉ dựa vào vị trí cuộn và cửa sổ đánh dấu cuộn tự động.
2. **Phông:** bản thiết kế gọi Inter từ Google. Ứng dụng phải chạy khi không có mạng (Q6); kiểm bằng cách đọc `dist` sau `npm run build`: không URL `http(s)://` trong CSS/HTML dựng ra ngoài `ms-settings:` và địa chỉ cục bộ.
3. **Ẩn trang chưa kín:** văn bản dẫn tới trang bị ẩn (Việc 5); `ConfirmDialog` "Rời trang này?" gắn với trang Thuật ngữ vẫn đúng khi trang được bật lại.
4. **Danh sách thả tự dựng và trình đọc màn hình:** nhãn phải gắn được; test bằng truy vấn theo vai trò, không theo lớp CSS.
5. **Kích thước thật:** ghi và dùng được ở 900, 1280, 1920, 2560 px và khi chữ trình duyệt 150%. Orchestrator sẽ chụp bằng Playwright ở audit; bạn tự kiểm bằng cách mở bản `npm run dev` hoặc `build` trong trình duyệt nếu có.
6. **`LAYER_CONFIGS` chỉ Main nhập** (R14): `enabledPages` và 10 giây đi qua Main.
7. Không `localStorage`. Trạng thái "đã cuộn lên" là trạng thái màn hình, không lưu.
8. Cỡ chữ phụ đề: dải 0,5-3,0 chỉ nằm ở `manage_settings_ui/configs.ts` (test `no_engine_ranges`); đừng chép số vào kit.

## Dừng và báo khi

- Cần trường/điểm giao tiếp/mã lỗi mà hợp đồng 1.2.0 không có.
- Cần sửa ngoài `ui/**` hoặc cần thư viện mới.
- Một test cũ mâu thuẫn trực tiếp với thiết kế mà bạn không thể chuyển theo ràng buộc 3 (dán test đó).
- `useSessionSetup`/`useSubtitleView` không thể dùng chung một trang mà không phá nguyên tắc iWCA (dán chỗ vướng).

## Tiêu chí hoàn tất

- `npm run check` (tsc, eslint, check_deps, stylelint, vitest) **xanh 3 lần liên tiếp**; dán số của mốc đầu phiên và từng lần cuối (số test **không thấp hơn** mốc trừ phần bỏ có lý do trong bảng đối chiếu).
- `npm run build` xanh; không URL ngoài trong `dist` (lệnh quét nêu trong báo cáo, dán kết quả).
- Bảng phép cắn (a)-(f) có kết quả.
- `check_scope --lanes-file .plans\lanes\wave18.toml check`: chỉ ghi trong `ui/**` và `results/ui/u006a_*`.
- Chưa kiểm, ghi thẳng: nhìn thật trong cửa sổ ứng dụng WebView2 (chủ dự án kiểm tay sau U-006b); Windows 10; chữ 150% (Orchestrator chụp).

## Báo cáo (`results/ui/u006a_report.md`)

Kết luận một dòng; tệp tạo/sửa/xóa; bảng test cũ → mới; kết quả lệnh thật (mốc đầu, 3 lần cuối, build, quét URL, phép cắn, check_scope); độ tương phản bốn cặp màu; các nơi đã đổi câu nhắc trang ẩn; "Cần Orchestrator biết"; điều chưa kiểm. Không đọc `.reviews/audits/`.
