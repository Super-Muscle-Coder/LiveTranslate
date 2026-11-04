# U-007a — báo cáo (cloud, nhánh `cloud/u007a`)

Soạn: coding agent ui, 04/11/2026. Hợp đồng **2.0.0**. Chạy trên **cloud (Linux, Node 22, Python 3.13)**; **không** có engine thật.

## Kết luận một dòng

Trang **Mở phiên** có hai chế độ (Một chiều / Hội thoại) gửi `lanes`, ngôn ngữ giao diện **English / Tiếng Việt** hoạt động (lưu qua `manage_settings`, đổi ngay không tải lại), Thuật ngữ và mã chết đã gỡ; `npm run check` ×3: typecheck, eslint, check_deps, stylelint **qua**, test **1287 qua / 8 đỏ** (lần cuối sau khi thêm 2 test: 1289 / 8), 8 đỏ này là **đúng 8 test của trang Chẩn đoán mà `.gitignore` đang giữ ngoài git** (có từ mốc đầu, không do phiên này); **chưa kiểm với engine thật**.

## Phát hiện cần Orchestrator quyết (đọc trước)

1. **Mặc định ngôn ngữ giao diện không thể theo trình duyệt khi engine mặc định là `vi`.** `engine/workflows/manage_settings/configs.toml`: `default_ui_language = "vi"`, và `GET /settings` luôn trả `ui_language`. Giao diện không phân biệt được "chưa lưu" với "đã lưu vi". Kiểm trong Chromium (`u007a_05_gap_english_browser_default_vi.png`): trình duyệt `en-US`, chưa lưu gì → trang tiếng **Việt**. Đã làm đúng plan: giá trị đã lưu (hợp lệ) thắng; trình duyệt chỉ quyết khi không đọc được cài đặt hoặc giá trị lưu không phải `en`/`vi`. Muốn Q2 đúng ý "mặc định theo ngôn ngữ Windows" cần một trong: (a) engine tạo cài đặt lần đầu với ngôn ngữ Windows (không đổi hình dạng hợp đồng, chỉ đổi giá trị mặc định ở engine); (b) hợp đồng cho `ui_language` nhận `null` = chưa chọn. Tôi **không** tự thêm trường và **không** lưu bằng localStorage (quy ước 12).
2. **`ui/src/screens/pages/diagnostics/` chưa từng vào git**: `.gitignore` dòng 88 có mẫu `diagnostics/` (cùng loại với bài học "audit trên cây không thấy tệp bị .gitignore bỏ qua", `CLAUDE.md` mục 9). Bản clone `origin/master` vì thế **không biên dịch được** (`navigation.ts` import `DiagnosticsPage`). Tôi không sửa `.gitignore` (cấm). Để chạy được trên cloud tôi đặt **một tệp thay thế tối thiểu** `DiagnosticsPage.tsx` (trả `null`) ở đúng đường dẫn đó; tệp này cũng bị ignore nên **không vào commit**. Hệ quả: 8 test của trang Chẩn đoán đỏ (4 `walkthrough_format` của `diagnostics`, 2 trong `main_u004`, 2 trong `main_u005`); mốc đầu cũng đỏ đúng 8 test này. Cần chủ dự án: sửa mẫu ignore thành `/diagnostics/` (chỉ gốc kho) rồi `git add` trang thật. Trên máy Windows của chủ dự án, nơi trang thật đang có, 8 test này phải xanh; **chưa kiểm** ở đó.
3. Engine thật **chưa có** `GET /packs/languages`: giao diện dùng đúng hình dạng hợp đồng; mọi thứ chạy với adapter giả.

## Mốc và ×3

Mốc trước khi sửa (stub `DiagnosticsPage` đã đặt): typecheck qua; **72 tệp test, 1275 test: 1245 qua, 30 đỏ** — 22 do hợp đồng 2.0.0 (đỏ có chủ đích theo plan) + 8 do trang Chẩn đoán vắng.

Sau khi xong, `npm run check` chạy **3 lần liên tiếp**, kết quả giống nhau từng lần:
- `tsc --noEmit`, `eslint --max-warnings 0`, `check_deps` (ok), `stylelint`: qua.
- vitest: **1295 test: 1287 qua, 8 đỏ** (8 đỏ = trang Chẩn đoán, như trên).
- Sau đó thêm 2 test đối chiếu `lane_switch_*` (khai sẵn kiểu) và chạy lại một lần cuối: **74 tệp, 1297 test: 1289 qua, 8 đỏ** (cùng 8 test), `tsc` và `eslint` sạch.

`npm run build`: thành công. `dist`: **427.497 B → 435.901 B** (+8.404 B, +2,0%; baseline dựng từ `origin/master` với cùng stub). Quét URL ngoài trong `dist`: chỉ `w3.org` (namespace SVG/MathML/XLink) và `react.dev/errors/` của React; không URL nào gọi ra ngoài.

## Việc 1 — Hợp đồng 2.0.0

- `connect_engine`, `choose_session`, `shared/frames.ts`, `manage_settings_ui`: kiểu `lane_id`, `lane_request`, `lane_info`, `language_support`, `session_request.lanes`, `session_started.lanes/active_lane_id`, `display_item.lane_id`, `notice_code` thêm `lane_ready`/`lane_switched`, `user_settings` 12 trường. Test đối chiếu YAML đổi sang `2.0.0` và **xanh**.
- `lane_switch_request`, `lane_switch_result`: khai sẵn trong `choose_session/entities.ts` (U-007b dùng) và có test đối chiếu YAML. Điểm giao tiếp `POST /session/lane` **chưa** có Configs/Adapters (không có nơi dùng ở phiên này).
- `maxLanes = 2` đặt tên trong Configs của `choose_session` và `connect_engine`, có test đối chiếu `shared_values.max_lanes` (phép cắn (h), (h2)).
- Cổng `GET /packs/languages` (`getLanguageSupport`); `choose_session` **không còn gọi `GET /packs`** để suy chiều dịch.
- Mọi lời gọi `POST /session/start` dùng `lanes` (một chiều = một làn một đích); không còn `direction` trong thân gửi đi.
- `lane_ready`/`lane_switched` không có chữ (bảng thông báo có mục, `text: null`); bảng phụ đề giữ nguyên khi nhận chúng (U-007b dùng).
- Lỗi/ràng buộc: `lanes` ngoài 1..`maxLanes`, `lane_id` < 1, thiếu `ready` → `contract_violation` (test adapter).

## Việc 2 — Trang Mở phiên hai chế độ

- Nhóm chọn trượt có sẵn (`SegmentedControl`): **Một chiều** | **Hội thoại**; nhớ lựa chọn qua `session_mode`, `direction`, `conversation_languages`.
- **Một chiều:** hai ô chọn (ngôn ngữ nghe từ `speech_languages`; đích từ `reachable` theo ngôn ngữ nghe, thêm chính ngôn ngữ nghe = **chỉ phụ đề**). Đổi ngôn ngữ nghe: chỉ phụ đề giữ chỉ phụ đề; bản dịch giữ đích nếu còn dịch tới được, không thì bản dịch đầu tiên.
- **Hội thoại:** mỗi ngôn ngữ nghe được là một công tắc (`Switch` có sẵn); quy tắc ở logic (`evaluateConversation`): tập 2..`maxLanes`, **mọi cặp có thứ tự** trong `reachable`; ngôn ngữ không thêm được bị khóa, **có lý do ngắn** khi khóa vì không có gói dịch, không chữ khi chỉ vì tập đã đầy. Làn dựng ở logic (`buildConversationLanes`): với mỗi ngôn ngữ L, `{source_lang: L, target_langs: các ngôn ngữ còn lại theo thứ tự đã chọn}`. Nút Bắt đầu chỉ bật khi hợp lệ. Người dùng chỉ chọn ngôn ngữ; không có chữ "làn"/"lane" ở trang (test chặn).
- Phiên đang chạy: chế độ và công tắc bị khóa; câu đọc cho người dùng đọc màn hình ghi ngôn ngữ và ngôn ngữ đang nghe ("Đang chạy: Tiếng Anh ⇄ Tiếng Việt. Đang nghe: Tiếng Anh."); màn phiên không vỡ với một hoặc hai làn.
- **Lỗi tìm thấy khi viết test và đã sửa:** đổi ngôn ngữ nghe `vi→en` khi đích đang là `en` làm đích rơi lặng lẽ thành `en→en` (chỉ phụ đề). Nay đích của bản dịch không bao giờ là chính ngôn ngữ nghe.
- Chữ mới (cả hai ngôn ngữ), ngoài các câu plan liệt kê: nhãn truy cập "Chế độ phiên"/"Session mode", "Ngôn ngữ nghe"/"Spoken language", "Dịch sang"/"Translate to" (không hiện, chỉ tên điều khiển), và câu đọc "Đang chạy: …" / "Đang nghe: …". Các câu plan liệt kê: "Một chiều/One way", "Hội thoại/Conversation", "Ngôn ngữ tham gia/Languages", "Chưa có gói dịch giữa các ngôn ngữ này/No translation pack between these languages".

## Việc 3 — Ngôn ngữ giao diện

- Từ điển tự viết, không thư viện: `logic/shared/i18n/` (`translator.ts`, `texts_vi.ts`, `texts_en.ts`), **164 khóa**. Cấu hình giữ **khóa**, không giữ câu; Services/màn hình gọi `messages.text(key)` / `useText()`. `texts_en` kiểu `Record<TextKey, string>` nên thiếu khóa là lỗi biên dịch; test so khóa và `{placeholder}` hai bản.
- Đổi ngôn ngữ: Cài đặt có nhóm trượt `Ngôn ngữ / Language` (English | Tiếng Việt); lưu bằng `PUT /settings` (12 trường, các trường khác y nguyên) rồi mới áp; engine từ chối thì **không đổi**. Trang hiện tại được dựng lại (`key={language}`) nên mọi chữ lấy lại bằng ngôn ngữ mới, không tải lại trang, không ngắt kết nối. Không dùng localStorage (test: `Storage.setItem` không được gọi).
- Mặc định: giá trị lưu hợp lệ thắng, không thì `navigator.language` (`vi`, `vi-VN` → vi; khác → en); xem phát hiện 1.
- Nhãn "Màu cửa sổ phụ đề" → "Màu khung phụ đề"/"Subtitle panel color" (N-3).
- Định dạng số/ngày: giao diện không còn hiển thị số có phần thập phân (mức dBFS của ProbeView đã bỏ, xem Việc 4); tên ngôn ngữ theo `Intl.DisplayNames` của ngôn ngữ giao diện.
- **Phạm vi dịch (nêu thẳng):** đã dịch mọi chữ của **hai trang đang bật** (Mở phiên, Cài đặt), khung ứng dụng, hộp thoại mất kết nối, màn lỗi khởi động, thông báo phiên, lỗi dùng chung và các workflow chúng dùng (`choose_session`, `show_subtitles`, `manage_settings_ui`, `check_machine_ui`, phần Hỗ trợ của `export_diagnostics_ui`, `native_dialogs_ui`). **Chưa dịch** ba trang **ẩn** (Gói ngôn ngữ, Chẩn đoán, Kết nối) và Configs của chúng (`manage_packs_ui`, `connect_engine`, phần còn lại của `export_diagnostics_ui`): vẫn tiếng Việt, liệt kê trong test quét (`i18n_source_scan.test.ts`, danh sách `HIDDEN_PAGE_FILES`). U-007b mở lại Gói ngôn ngữ trong Cài đặt thì phải dịch (test quét sẽ đỏ nếu quên gỡ khỏi danh sách).
- `walkthrough.yaml` giữ tiếng Việt (tài liệu kiểm tay, không phải chữ người dùng thấy).
- Quét mã (`src/tests/i18n_source_scan.test.ts`): không chữ cái tiếng Việt trong mã ngoài tệp trang ẩn và từ điển; mọi chuỗi dạng khóa là khóa có thật; mọi khóa có nơi dùng; không câu gõ thẳng vào JSX (chữ giữa thẻ, thuộc tính `aria-label`/`title`/`label`/… ) ở màn hình trang đang bật. Thử cắn: thêm `<span>Chữ rời</span>`, một chuỗi tiếng Việt trong `services.ts`, `title="Ngôn ngữ"` → cả ba làm test đỏ.
- Test Main-level: trình duyệt `en-US` + cài đặt đã lưu `en`: không còn chữ cái tiếng Việt trên hai trang (trừ tên "Tiếng Việt" và câu mẫu xem trước, cố ý).
- `src/tests/setup_language.ts` đặt `navigator.language = 'vi-VN'` cho test (các test cũ đọc chữ tiếng Việt); test của chính ngôn ngữ đổi nó có chủ đích.

## Việc 4 — Dọn mã chết (bằng chứng grep ở `ui/src`, 04/11)

| Mục | Kết quả grep | Quyết định |
|---|---|---|
| Trang và mã **Thuật ngữ** (`pages/glossary`, `manage_glossary_ui`, khóa trang, mục menu, `setGlossaryEnabled`, trường `glossaryEnabled` của view) | chỉ test và Main dùng; không màn nào khác | **Xóa** (14 tệp). `glossary_enabled` giữ trong kiểu `user_settings` và được ghi lại nguyên; cổng `/glossary` của engine không đụng |
| `EmptyNote` | chỉ `kit/index.ts` và 1 test kit | **Xóa** (thành phần, CSS, export, test) |
| `levelText` của `ProbeView` | không màn nào đọc (chỉ fixture test) | **Xóa** |
| `iconOnly` của `Button` | chỉ 1 test kit | **Xóa** (prop, CSS, test) |
| `progressText` của `AlertDialog` | `app_root` luôn truyền `null`; chỉ test kit khác `null` | **Xóa** (prop, CSS `.progress`, 2 test) |
| `lostConnection.trying` | **còn dùng** (`app_root.tsx` chọn câu "đang thử"/"không kết nối lại") | **Giữ** |
| `StatusBadge` | dùng bởi `PacksPage` và `ConnectionStatusPage` (trang ẩn, **giữ**) | **Giữ** (phép cắn (j): gỡ khỏi kit → 36 test đỏ) |
| `BoardStatus`, `stepFontScale` | grep không ra kết quả (đã không còn trong mã) | không có gì để xóa |
| Trang Gói ngôn ngữ; Chẩn đoán; Kết nối | không đụng (theo plan) | liệt kê vào kiểm kê dưới đây |

Kiểm kê trang ẩn còn giữ: `packs/PacksPage.tsx` + `manage_packs_ui`; `connection_status/ConnectionStatusPage.tsx` + `connect_engine` (workflow này **đang chạy** vì mọi trang cần kết nối); `diagnostics/` (**không có trong git**, xem phát hiện 2) + `export_diagnostics_ui` (phần Hỗ trợ trong Cài đặt đang dùng).

## Phép cắn (a)–(j)

Mỗi phép sửa mã thật, chạy test liên quan, xác nhận đỏ, rồi khôi phục (`git diff` sạch sau đó).

| Phép cắn | Tệp | Kết quả | Test | Test đỏ (2 đầu) |
|---|---|---|---|---|
| (a1) conversation lanes in the wrong order | `logic/workflows/choose_session/services.ts` | ĐỎ | 2 failed | 61 passed (63) | services.test.ts > start and stop > a conversation sends one lane for each language, in the order chosen, and; services.test.ts > the conversation mode: a set of languages, every ordered pair translatable > the lanes of  |
| (a2) conversation lane without its targets | `logic/workflows/choose_session/services.ts` | ĐỎ | 2 failed | 61 passed (63) | services.test.ts > start and stop > a conversation sends one lane for each language, in the order chosen, and; services.test.ts > the conversation mode: a set of languages, every ordered pair translatable > the lanes of  |
| (b) a set with an unreachable pair is allowed | `logic/workflows/choose_session/services.ts` | ĐỎ | 3 failed | 73 passed (76) | services.test.ts > the conversation mode: a set of languages, every ordered pair translatable > a pair that c; services.test.ts > the conversation mode: a set of languages, every ordered pair translatable > prepare offer |
| (c) more than max_lanes allowed | `logic/workflows/choose_session/services.ts` | ĐỎ | 1 failed | 62 passed (63) | services.test.ts > the conversation mode: a set of languages, every ordered pair translatable > more than max |
| (c2) max_lanes not checked in startable | `logic/workflows/choose_session/services.ts` | ĐỎ | 1 failed | 62 passed (63) | services.test.ts > the conversation mode: a set of languages, every ordered pair translatable > more than max |
| (d) a key missing in English | `logic/shared/i18n/texts_en.ts` | ĐỎ | 3 failed | 19 passed (22) | i18n.test.ts > the translator > speaks the language it was made with and changes at once, telling the lis; i18n.test.ts > the two dictionaries > give every key a sentence in both languages, with the same {placeho |
| (e) the language saved in localStorage | `logic/workflows/manage_settings_ui/services.ts` | ĐỎ | 2 failed | 27 passed (29) | ui_language.test.ts > setUiLanguage > never touches browser storage; main_u007a.test.tsx > the interface language (Q2) > Settings -> English: one PUT with ui_language "en" and the o |
| (f) default language reversed | `logic/shared/i18n/translator.ts` | ĐỎ | 17 failed | 18 passed (35) | i18n.test.ts > the language of the browser decides when nothing is saved > a saved language of ours wins ; i18n.test.ts > the language of the browser decides when nothing is saved > navigator.language "" -> en |
| (g) /session/start sent with direction | `logic/workflows/choose_session/adapters.ts` | ĐỎ | 2 failed | 70 passed (72) | adapters.test.ts > what is sent has exactly the contract fields > session_request (nested audio_source and la; main_u007a.test.tsx > the "Mở phiên" page: two modes (Q1) > one way: the language heard and the language to show |
| (h) maxLanes differs from the contract | `logic/workflows/choose_session/configs.ts` | ĐỎ | 1 failed | 25 passed (26) | contract_conformance.test.ts > values Configs copy from the contract > maxLanes is the contract max_lanes (bite: a differ |
| (h2) maxLanes of connect_engine differs | `logic/workflows/connect_engine/configs.ts` | ĐỎ | 1 failed | 155 passed (156) | adapters.test.ts > getSessionState (GET /session/current) > body with more lanes than max_lanes is a contract |
| (i) the language itself no longer subtitles only | `logic/workflows/choose_session/services.ts` | ĐỎ | 1 failed | 62 passed (63) | services.test.ts > the languages come from GET /packs/languages (language_support), never from code > vi + en |
| (i2) subtitles-only request sends no same-language target | `logic/workflows/choose_session/services.ts` | ĐỎ | 2 failed | 74 passed (76) | services.test.ts > start and stop > subtitles only: the target is the language itself, and it stays a subtitl; main_u007a.test.tsx > the "Mở phiên" page: two modes (Q1) > subtitles only: the target is the language itself |
| (j) StatusBadge removed from the kit (a hidden page still uses it) | `kit/index.ts` | ĐỎ | 36 failed | 3 passed (39) | page.test.tsx > ConnectionStatusPage > buttons follow canConnect / canDisconnect and a busy retry cannot b; page.test.tsx > ConnectionStatusPage > contract_violation: shows the message and never presents the connec |
| (j2) Button.ariaLabel removed (the packs table still uses it) | `kit/components/Button/Button.tsx` | ĐỎ | 9 failed | 53 passed (62) | page.test.tsx > adding a pack (plan P1) > progress: a bar named after the task, the stage in words, and no; page.test.tsx > opening the page > ok: a row for every pack with its kind, size, integrity and a Remove bu |

Ghi chú: (a) = dựng `lanes` sai thứ tự / thiếu đích; (b) = cho chọn tập có cặp không tới được; (c) = chọn quá `maxLanes`; (d) = thiếu khóa en; (e) = lưu ngôn ngữ vào localStorage; (f) = mặc định ngôn ngữ sai; (g) = gọi `/session/start` bằng `direction`; (h) = `maxLanes` lệch hợp đồng; (i) = một chiều với đích trùng nguồn không còn là chỉ phụ đề; (j) = xóa nhầm thứ còn dùng. (Phép cắn (d) bằng cách xóa một dòng của `texts_en.ts` làm test so khóa đỏ; chạy `tsc` cũng đỏ vì kiểu `Record<TextKey,string>`.) Phép (f) cũng làm đỏ các test Main-level vì trình duyệt thử là `vi-VN`/`en-US`.

## Test cũ → mới (không sửa test hay ngưỡng cho qua; mỗi dòng là thay đổi do giao diện mới)

| Test cũ (tệp) | Thay đổi | Lý do |
|---|---|---|
| `connect_engine/tests/*`, `shared/tests/frames_conformance`, `contract_support` | phiên bản `1.3.0`→`2.0.0`; fixture `direction`/`pivot_used` → `lanes`/`active_lane_id`; `lane_id` trong frame; 12→14 mã thông báo; test "undefined direction" → 4 trường hợp `lanes` sai (rỗng, quá `maxLanes`, `lane_id` 0, thiếu `ready`) | hợp đồng 2.0.0 |
| `choose_session/tests/services.test.ts` | khối "directions come from the installed packs" (6 test) → khối "languages come from GET /packs/languages" (5 test) + khối "conversation" (6 test, mới) ; mọi `start({directionId})` → `oneWay(...)`; thân gửi đi `direction` → `lanes`; `CFG.errorMessages[x]` → câu qua từ điển | Q1, Q2, hợp đồng |
| `choose_session/tests/packs_changed.test.ts` | `GET /packs` → `GET /packs/languages`; `subscribeDirections` → `subscribeLanguages` | `language_support` |
| `choose_session/tests/adapters.test.ts`, `contract_conformance.test.ts`, `mic_guide.test.ts`, `support.ts` | `listPacks`/`installed_pack` → `getLanguageSupport`/`language_support`, `lane_request`, `lane_info`; test mới `maxLanes` = hợp đồng; so câu qua từ điển | hợp đồng, Q2 |
| `manage_settings_ui/tests/changes.test.ts`, `services_routers.test.ts` | "chín trường" → "mười hai trường"; test H5 (công tắc thuật ngữ) **xóa**; nhập `sessionMode`, `conversationLanguages` | hợp đồng; Q3 |
| `show_subtitles/tests/*` | `lane_id` trong fixture; "12 mã thông báo" → "14" (hai mã làn không có chữ); so câu qua từ điển; test "mọi thông báo khác xóa hướng dẫn" bỏ hai mã làn | hợp đồng; Q2 |
| `export_diagnostics_ui/tests/*`, `check_machine_ui/tests/machine.test.ts`, `native_dialogs_ui/tests/*`, `shared/tests/error_messages.test.ts` | `CFG.xxxText` (câu) → `MESSAGES.text(key)` / `sentenceOf(...)`; `error_messages` đọc từ `createResultMessages` | Q2 |
| `screens/pages/session/tests/*` (`page`, `support`, `u006c`, `u006d`, `u006e`, `visible_text`) | "Chọn chiều dịch" (một ô) → hai ô "Ngôn ngữ nghe" + "Dịch sang"; bản nháp `{deviceId, directionId}` → `{deviceId, mode, sourceLang, targetLang, conversationLanguages}`; danh sách chữ được phép thêm "Một chiều", "Hội thoại", tên ngôn ngữ; bỏ `levelText` | Q1; Việc 4 |
| `screens/pages/settings/tests/page.test.tsx` | "Màu cửa sổ phụ đề" → "Màu khung phụ đề"; thêm thẻ "Ngôn ngữ / Language" vào thứ tự thẻ và danh sách chữ | N-3; Q2 |
| `screens/tests/app_root.test.tsx`, `connection_lost.test.tsx` | bảng menu giả dùng `titleKey`; câu hộp thoại mất kết nối đọc từ từ điển | Q2 |
| `tests/main_boot`, `main_u003`, `main_u004`, `main_u005` | engine giả thêm `GET /packs/languages` (`fake_language_support.ts`), cài đặt 12 trường, `lanes`, `lane_id`; menu không còn "Thuật ngữ"; 3 test Thuật ngữ + 1 phần của D1 **xóa**; "chín trường" → mười hai | hợp đồng; Q3 |
| `tests/hidden_pages`, `technical_strings` | quét câu thật qua từ điển (`text_support.ts`) thay vì chuỗi trong Configs | Q2 |
| `tests/kit_components_u006a/b/c` | bỏ test `EmptyNote`, `iconOnly`, `progressText` | Việc 4 |
| **Xóa cùng phần bị gỡ** | `manage_glossary_ui/tests/*` (3 tệp), `pages/glossary/tests/page.test.tsx` | Q3 |
| **Mới** | `shared/tests/i18n.test.ts` (22), `manage_settings_ui/tests/ui_language.test.ts` (16), `session/tests/u007a.test.tsx` (15), `tests/main_u007a.test.tsx` (13), `tests/i18n_source_scan.test.ts` (8) và các test mới trong `services.test.ts` | Q1, Q2 |

## Kiểm trong trình duyệt thật (Chromium của Playwright, engine **giả**)

Kịch bản `results/ui/u007a_browser_check.mjs` chạy với `results/ui/u007a_fake_engine.mjs` (engine giả đúng hợp đồng 2.0.0; **không phải** engine sản phẩm). Máy cloud, ảnh chụp 1100×760. Ảnh: `results/ui/u007a_01…09_*.png`.
1. Trình duyệt `vi-VN`: trang một chiều tiếng Việt; không có gì trong `localStorage`; ngôn ngữ nghe "Tiếng Việt", đích "Tiếng Anh". (01)
2. Chế độ Hội thoại: hai công tắc bật (Tiếng Việt, Tiếng Anh); trang không có chữ "làn"/"lane". (02; ảnh chụp giữa lúc nhóm trượt đang chuyển, ảnh 04 cho thấy trạng thái cuối)
3. Bắt đầu hội thoại: yêu cầu gửi đi `lanes: [{vi→[en]}, {en→[vi]}]`, **không** có `direction`; nhóm chế độ bị khóa khi đang chạy. (03)
4. Engine giả báo thêm tiếng Pháp (chỉ dịch được `fr→en`): bỏ Tiếng Việt, Tiếng Pháp bị **khóa kèm lý do** "Chưa có gói dịch giữa các ngôn ngữ này", Bắt đầu bị khóa. (04)
5. Trình duyệt `en-US`, engine mặc định `vi`: trang tiếng **Việt** (khoảng trống, phát hiện 1). (05)
6. Cài đặt → English: menu thành "Open session / Settings" ngay, **cùng tài liệu** (không tải lại), engine lưu `ui_language: "en"`, `localStorage` trống. (06)
7. Trình duyệt `en-US` mới (đã lưu `en`): toàn trang English; chế độ "Conversation", nhãn "Languages". (07, 08)
8. Cài đặt → Tiếng Việt: trở lại tiếng Việt. (09)
Quan sát phụ: một dòng console "404" lúc mở trang là `favicon` của engine giả, không phải của giao diện. Ý "cửa sổ ở phía trước" của plan không áp dụng (Linux, không có cửa sổ).

## `check_scope`

`python3 .reviews/tools/check_scope.py --lanes-file .plans/lanes/wave24c.toml snapshot` chụp ở đầu phiên (cây sạch); `check` chạy sau khi xong (Python 3.13):

```
{"ok": true, "per_lane": {"E-014a": 0, "U-007a": 137, "R-001": 0}, "outside_lanes": [], "forbidden": [], "ambiguous": [], "orchestrator_zone": []}
```

Làn U-007a: 137 tệp đổi (tính cả tệp của báo cáo này), **không** tệp nào ngoài làn, cấm, mơ hồ hay trong vùng Orchestrator. (Lần `check` này chạy trước khi thêm báo cáo; báo cáo nằm trong `results/ui/u007a_*`, thuộc `allow`.)

## Bảng chuỗi vi/en (cho chủ dự án rà)

| Khóa | Tiếng Việt | English |
|---|---|---|
| `result.unreachable` | Không kết nối được tới engine. Hãy kiểm tra engine còn đang chạy rồi thử lại. | Cannot reach the engine. Check that it is still running, then try again. |
| `result.timed_out` | Engine không trả lời kịp. Hãy thử lại; nếu máy đang bận, chờ một lát rồi thử lại. | The engine did not answer in time. Try again; if the computer is busy, wait a moment first. |
| `result.contract_violation` | Engine trả về dữ liệu không đúng hợp đồng. Đây là lỗi phần mềm; hãy báo cho người phát triển. | The engine sent data that does not match the contract. This is a software error; please tell the developer. |
| `result.input_summary` | Dữ liệu nhập chưa hợp lệ. | The input is not valid. |
| `error.ERR_VALIDATION` | Engine không chấp nhận yêu cầu vì sai định dạng. Đây là lỗi phần mềm. | The engine rejected the request because of its format. This is a software error. |
| `error.ERR_UNAUTHORIZED` | Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra. | The engine refused the session code. Open the interface again with the new address the engine prints. |
| `error.ERR_NOT_FOUND` | Không tìm thấy thứ cần tìm (phiên, gói hoặc tệp). | Could not find what was asked for (session, pack or file). |
| `error.ERR_CONFLICT` | Việc này chưa làm được lúc này (ví dụ đang có phiên dịch). Hãy dừng phiên rồi thử lại. | This cannot be done right now (for example, a session is running). Stop the session and try again. |
| `error.ERR_NOT_READY` | Máy chưa được kiểm tra xong nên chưa làm được. Hãy thử lại sau ít giây. | The computer has not finished its check yet. Try again in a few seconds. |
| `error.ERR_PACK_MISSING` | Thiếu gói ngôn ngữ hoặc tài nguyên đi kèm. Hãy cài lại ứng dụng. | A language pack or a bundled resource is missing. Reinstall the application. |
| `error.ERR_PACK_INVALID` | Gói ngôn ngữ hoặc tài nguyên đi kèm bị hỏng hay không dùng được. Hãy cài lại ứng dụng. | A language pack or a bundled resource is damaged or unusable. Reinstall the application. |
| `error.ERR_DEVICE_UNAVAILABLE` | Không mở được micro hoặc nguồn âm thanh. Có thể quyền micro đang bị chặn, hoặc thiết bị đang bận hay đã rút ra. | Could not open the microphone or sound source. Microphone permission may be blocked, or the device is busy or unplugged. |
| `error.ERR_DATASET_INVALID` | Bộ dữ liệu thử không đạt kiểm tra. | The test dataset failed its check. |
| `error.ERR_ENGINE_FAILED` | Tiến trình engine bị lỗi hoặc chạy quá hạn. | The engine process failed or ran out of time. |
| `error.ERR_INTERNAL` | Engine báo lỗi nội bộ. Đây là lỗi phần mềm; hãy báo cho người phát triển. | The engine reported an internal error. This is a software error; please tell the developer. |
| `input.required` | Cần nhập giá trị. | A value is required. |
| `input.not_integer` | Cần một số nguyên. | A whole number is required. |
| `input.not_number` | Cần một số. | A number is required. |
| `input.not_date` | Cần một ngày hợp lệ. | A valid date is required. |
| `input.not_timestamp` | Cần một thời điểm hợp lệ. | A valid time is required. |
| `input.not_in_list` | Giá trị không nằm trong danh sách cho phép. | The value is not in the allowed list. |
| `input.violates_type_constraint` | Giá trị vượt giới hạn cho phép. | The value is outside the allowed limit. |
| `guide.mic.title` | Không mở được micro | The microphone cannot be opened |
| `guide.mic.step1` | Cài đặt Windows → Quyền riêng tư và bảo mật → Micro. | Windows Settings → Privacy & security → Microphone. |
| `guide.mic.step2` | Bật “Cho phép ứng dụng máy tính truy cập micro”. | Turn on “Let desktop apps access your microphone”. |
| `guide.mic.step3` | Quay lại đây, bấm Thử micro. | Come back here and press Test microphone. |
| `guide.mic.step4` | Nếu quyền đã bật: chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới. | If the permission is already on: choose another microphone, or unplug and replug it, then press refresh. |
| `guide.mic.link` | Mở cài đặt quyền micro | Open the microphone permission settings |
| `session.stop.user_stop` | Đã dừng phiên. | The session was stopped. |
| `session.stop.source_ended` | Phiên đã dừng vì nguồn âm thanh kết thúc. | The session stopped because the sound source ended. |
| `session.stop.error` | Phiên đã dừng vì có lỗi. | The session stopped because of an error. |
| `session.probe.ok` | Micro thu được tiếng bình thường. | The microphone picks up sound normally. |
| `session.probe.digital_silence` | Micro không thu được chút tiếng nào. Thường là do Windows đang chặn quyền micro, hoặc micro bị tắt tiếng. | The microphone picks up no sound at all. Usually Windows is blocking microphone permission, or the microphone is muted. |
| `session.probe.too_quiet` | Tiếng thu được quá nhỏ. Hãy nói to hơn, lại gần micro hoặc tăng âm lượng micro trong Windows. | The sound is too quiet. Speak louder, move closer to the microphone, or raise its volume in Windows. |
| `session.probe.open_failed` | Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra. | Windows may be blocking microphone permission, or the microphone is busy or unplugged. |
| `session.probe.reminder` | Hãy nói bình thường trong lúc thử. | Speak normally during the test. |
| `session.probe.bluetooth` | Micro có vẻ chất lượng thấp. Thử micro có dây. | The microphone seems to be of low quality. Try a wired one. |
| `session.device.default` | Micro mặc định của hệ thống | System default microphone |
| `session.subtitles_only` | Chỉ phụ đề | Subtitles only |
| `session.no_language` | Chưa có gói nhận dạng giọng nói nên chưa chọn được ngôn ngữ. Hãy cài lại ứng dụng. | There is no speech recognition pack, so no language can be chosen. Reinstall the application. |
| `session.running` | Đang chạy | Running |
| `session.running_with` | Đang chạy: {languages}. | Running: {languages}. |
| `session.listening` | Đang nghe: {language}. | Listening: {language}. |
| `session.conversation.locked` | Chưa có gói dịch giữa các ngôn ngữ này | No translation pack between these languages |
| `session.error.validation` | Engine không chấp nhận lựa chọn này vì sai định dạng. | The engine rejected this choice because of its format. |
| `session.error.pack_missing` | Chưa có gói ngôn ngữ cho chiều dịch này. Hãy chọn chiều khác. | There is no language pack for this direction. Choose another one. |
| `session.error.conflict` | Đang có một phiên chạy rồi. Hãy dừng phiên đó trước. | A session is already running. Stop it first. |
| `session.error.pack_invalid` | Gói ngôn ngữ bị hỏng hoặc không nạp được. Hãy cài lại ứng dụng. | A language pack is damaged or could not be loaded. Reinstall the application. |
| `session.error.device_unavailable` | Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra. | Windows may be blocking microphone permission, or the microphone is busy or unplugged. |
| `session.error.not_ready` | Máy chưa được kiểm tra xong nên chưa bắt đầu phiên được. Hãy thử lại sau ít giây. | The computer has not finished its check, so the session cannot start yet. Try again in a few seconds. |
| `session.error.not_found` | Không còn phiên nào đang chạy với mã này. | No session is running with this code any more. |
| `session.error.internal` | Engine báo lỗi nội bộ. | The engine reported an internal error. |
| `nav.session` | Mở phiên | Open session |
| `nav.packs` | Gói ngôn ngữ | Language packs |
| `nav.settings` | Cài đặt | Settings |
| `nav.diagnostics` | Chẩn đoán | Diagnostics |
| `nav.connection` | Kết nối | Connection |
| `nav.aria` | Các trang | Pages |
| `leave.title` | Rời trang này? | Leave this page? |
| `leave.confirm` | Rời trang, bỏ thay đổi | Leave and discard changes |
| `leave.cancel` | Ở lại trang | Stay on this page |
| `lost.title` | Ứng dụng đang gặp sự cố | The application has a problem |
| `lost.trying` | Đang thử kết nối lại. | Trying to reconnect. |
| `lost.gave_up` | Không kết nối lại được. Hãy đóng rồi mở lại ứng dụng. | Could not reconnect. Close and reopen the application. |
| `lost.retry` | Thử lại ngay | Try now |
| `startup.title` | Không khởi động được giao diện | The interface could not start |
| `startup.missing` | Thiếu hoặc sai giá trị khởi động | A start-up value is missing or wrong |
| `startup.hint` | Hãy mở giao diện bằng địa chỉ do engine in ra khi khởi động (có đoạn #api=...&token=...). | Open the interface with the address the engine prints when it starts (it contains #api=...&token=...). |
| `session.heading` | Mở phiên | Open session |
| `session.announce.preparing` | Đang chuẩn bị | Preparing |
| `session.announce.starting` | Đang khởi động | Starting |
| `session.announce.stopped` | Đã dừng | Stopped |
| `session.record.start_preparing` | Bắt đầu (đang chuẩn bị) | Start (preparing) |
| `session.record.start_starting` | Bắt đầu (đang khởi động) | Start (starting) |
| `session.record.stop_nosound` | Dừng (không có tiếng) | Stop (no sound) |
| `session.record.start` | Bắt đầu | Start |
| `session.record.stop` | Dừng | Stop |
| `session.meter.level` | Mức âm của micro | Microphone level |
| `session.meter.speech` | Có tiếng nói | Speech detected |
| `session.loading` | Đang đọc danh sách micro và gói ngôn ngữ… | Reading the microphones and language packs… |
| `session.device.label` | Chọn micro | Choose microphone |
| `session.device.refresh` | Làm mới danh sách micro | Refresh the microphone list |
| `session.probe.button` | Thử micro | Test microphone |
| `session.open_packs` | Mở trang Gói ngôn ngữ | Open the Language packs page |
| `session.retry.probe` | Thử micro lại | Test microphone again |
| `session.retry.refresh` | Làm mới lại | Refresh again |
| `session.retry.start` | Thử bắt đầu lại | Try to start again |
| `session.retry.stop` | Thử dừng lại | Try to stop again |
| `session.retry.prepare` | Thử lại | Try again |
| `session.mode.aria` | Chế độ phiên | Session mode |
| `session.mode.one_way` | Một chiều | One way |
| `session.mode.conversation` | Hội thoại | Conversation |
| `session.language.from` | Ngôn ngữ nghe | Spoken language |
| `session.language.to` | Dịch sang | Translate to |
| `session.conversation.label` | Ngôn ngữ tham gia | Languages |
| `subtitles.title` | Phụ đề | Subtitles |
| `subtitles.recording` | Đang ghi chữ để đo | Recording text for measurement |
| `subtitles.copy` | Sao chép toàn bộ | Copy everything |
| `subtitles.clear` | Xóa phụ đề | Clear subtitles |
| `subtitles.reload_settings` | Đọc cài đặt lại | Read the settings again |
| `subtitles.lines` | Các dòng phụ đề | Subtitle lines |
| `subtitles.newest` | Câu mới nhất | Newest sentence |
| `subtitles.stage` | Dòng phụ đề | Subtitle line |
| `subtitles.settled` | Câu đã chốt | Settled sentences |
| `notice.manual` | Làm thủ công | Do it by hand |
| `notice.details` | Chi tiết kỹ thuật | Technical details |
| `notice.error_code` | Mã lỗi: {code} | Error code: {code} |
| `settings.heading` | Cài đặt | Settings |
| `settings.loading` | Đang đọc cài đặt… | Reading the settings… |
| `settings.load_failed` | Không đọc được cài đặt | The settings could not be read |
| `settings.read_again` | Đọc lại | Read again |
| `settings.saved` | Đã lưu cài đặt. | Settings saved. |
| `settings.subtitles` | Phụ đề | Subtitles |
| `settings.font_size` | Cỡ chữ | Text size |
| `settings.panel_color` | Màu khung phụ đề | Subtitle panel color |
| `settings.theme.system` | Theo hệ thống | Follow the system |
| `settings.theme.dark` | Tối | Dark |
| `settings.theme.light` | Sáng | Light |
| `settings.show_source` | Hiện câu gốc | Show the original sentence |
| `settings.preview` | Xem trước | Preview |
| `settings.preview_label` | Xem thử phụ đề | Subtitle preview |
| `settings.preview_vi` | Xin chào các bạn. | Xin chào các bạn. |
| `settings.preview_en` | Hello, everyone. | Hello, everyone. |
| `settings.recording_title` | Đang ghi chữ để đo | Recording text for measurement |
| `settings.recording_switch` | Ghi chữ để đo | Record text for measurement |
| `settings.recording_warning` | Chữ nhận dạng và bản dịch của phiên đang được ghi vào nhật ký trên máy này (dùng để đo chất lượng). Tắt khi dùng bình thường. | The recognised text and translations of the session are being written to the log on this computer (to measure quality). Turn this off for normal use. |
| `settings.language` | Ngôn ngữ / Language | Ngôn ngữ / Language |
| `settings.language.en` | English | English |
| `settings.language.vi` | Tiếng Việt | Tiếng Việt |
| `settings.error.validation` | Engine không chấp nhận cài đặt này vì sai định dạng. | The engine rejected this setting because of its format. |
| `settings.error.internal` | Engine báo lỗi nội bộ khi đọc hoặc lưu cài đặt. | The engine reported an internal error while reading or saving the settings. |
| `settings.error.font_scale` | Engine không nhận cỡ chữ này. Cỡ chữ giữ nguyên như cũ. | The engine did not accept this text size. The size stays as it was. |
| `support.title` | Hỗ trợ | Support |
| `support.save` | Lưu tệp báo lỗi… | Save the bug report file… |
| `support.saving` | Đang lưu… | Saving… |
| `support.retry` | Thử lại | Try again |
| `support.text` | Tệp gửi kèm khi báo lỗi. Không có âm thanh; lời nói và bản dịch chỉ có nếu đã bật ghi chữ. | A file to attach when you report a problem. It has no sound; speech and translations are in it only if text recording was on. |
| `support.text_recording` | Tệp gửi kèm khi báo lỗi. Không có âm thanh, nhưng đang bật ghi chữ nên có thể chứa lời nói và bản dịch. | A file to attach when you report a problem. It has no sound, but text recording is on, so it may contain speech and translations. |
| `support.downloaded` | Đã tải {file} về máy. | Downloaded {file} to this computer. |
| `support.saved` | Đã lưu {file}. | Saved {file}. |
| `support.error.validation` | Engine không tạo được gói chẩn đoán vì yêu cầu sai định dạng. | The engine could not make the diagnostics file because the request was malformed. |
| `support.error.not_found` | Gói này không còn (engine chỉ giữ 5 gói mới nhất). Tạo gói mới. | This file is gone (the engine keeps only the newest 5). Make a new one. |
| `native.dialog_failed` | Không mở được hộp chọn của Windows. Hãy thử lại; nếu vẫn không được, khởi động lại ứng dụng. | The Windows dialog could not be opened. Try again; if it still fails, restart the application. |
| `native.settings_failed` | Không mở được Cài đặt của Windows. Hãy mở thủ công theo các bước ở trên. | Windows Settings could not be opened. Open it by hand with the steps above. |
| `machine.error.not_found` | Chưa có hồ sơ máy. | There is no machine profile yet. |
| `machine.error.pack_missing` | Thiếu tệp của ứng dụng. Hãy cài lại Live Translate. | A file of the application is missing. Reinstall Live Translate. |
| `machine.error.conflict` | Đang có phiên dịch hoặc đang đo. Dừng phiên rồi thử lại. | A session is running, or a measurement is. Stop the session and try again. |
| `copy.done` | Đã sao chép | Copied |
| `copy.failed` | Không sao chép được. | Could not copy. |
| `phase.waiting` | Chưa có phiên | No session |
| `phase.running` | Đang nghe | Listening |
| `phase.ended` | Phiên đã dừng | The session has ended |
| `notice.session_ready` | Đang nghe. Hãy bắt đầu nói. | Listening. Start speaking. |
| `notice.source_ended` | Nguồn âm thanh đã kết thúc. | The sound source has ended. |
| `notice.session_stopped` | Phiên dịch đã dừng. | The session has stopped. |
| `notice.mic_silent` | Micro đang im lặng. Hãy kiểm tra micro, và quyền micro của Windows dành cho ứng dụng máy tính. | The microphone is silent. Check the microphone, and the Windows microphone permission for desktop apps. |
| `notice.mic_lost` | Mất micro, đang chờ kết nối lại. | The microphone was lost; waiting for it to come back. |
| `notice.mic_recovered` | Micro đã hoạt động trở lại. | The microphone works again. |
| `notice.audio_dropped` | Máy xử lý không kịp nên đã bỏ một đoạn âm thanh. | The computer could not keep up and dropped a piece of sound. |
| `notice.low_quality_microphone` | Micro có vẻ chất lượng thấp. Thử micro có dây. | The microphone seems to be of low quality. Try a wired one. |
| `notice.partials_paused_overload` | Máy đang quá tải: tạm dừng chữ hiện dần, chỉ hiện câu đã chốt. | The computer is overloaded: gradual text is paused, only settled sentences are shown. |
| `notice.mt_fallback_active` | Đang dùng đường dịch dự phòng; bản dịch có thể kém hơn. | A backup translation route is in use; the translation may be worse. |
| `notice.recognition_failed` | Nhận dạng giọng nói bị lỗi nên phiên đã dừng. | Speech recognition failed, so the session stopped. |
| `notice.translation_failed` | Dịch bị lỗi nên phiên đã dừng. | Translation failed, so the session stopped. |


## Chưa kiểm (nói thẳng)

- **Chưa chạy với engine thật** (E-014b chưa xong): `GET /packs/languages`, `lanes` trong `session_started`, `lane_id` trong frame, 12 trường `user_settings` chỉ thử với engine giả và test.
- Ngôn ngữ giao diện lần đầu trên Windows tiếng Anh (phát hiện 1); bản đóng gói/cửa sổ pywebview; máy yếu; micro thật; nhiều giọng.
- 8 test trang Chẩn đoán trên máy Windows của chủ dự án (trang thật chỉ ở đó).
- Bản dịch English do agent tự dịch, chưa người nói tiếng Anh rà.
- Số đo của cloud không đưa vào báo cáo như số đo hiệu năng (chỉ kích thước `dist`, kết quả đúng/sai).
