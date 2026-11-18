# U-015 — báo cáo (ui, trên máy, 18/11/2026)

**Kết luận:** khối cấu hình là **một cây** với hai trạng thái, dòng thu gọn đúng một hàng (nút Dừng luôn cuối hàng đầu), đã bỏ bung/mũi tên/câu "Đang nghe", vũ đạo Start/Dừng chạy bằng Web Animations API theo bảng D-E; `npm run check` ×3: **1549 passed**, build đạt, ảnh và đo khung hình có đủ. Hai chỗ **chưa đạt/chưa làm được** ở mục "Chưa kiểm và lưu ý" (không có `.webm`; hàng thu gọn ba làn rớt hàng khi gói còn đang nạp).

## Bảng A-H

| Mục | Làm | Ở đâu |
|---|---|---|
| A. một cây | `CompactBar` nay là bố cục duy nhất (`compact` true/false, thuộc tính `data-layout`); micro, thanh âm lượng, nút Start/Stop là các nút DOM **cố định** (`CompactSlot`/ô `end`); test so nút DOM trước/sau Start và sau Dừng | `kit/components/CompactBar/*`, `SessionPage.tsx` |
| B. một hàng | cụm `cluster` (wrap) + ô `end` ngoài cụm: phần tử `flex: 0 0 auto`, chỉ wrap khi hẹp, Dừng ở cuối hàng đầu; nút làn không còn bọc `Stack` dọc; bỏ câu "Đang nghe" (cả chữ hiện và ẩn); cảnh báo từ chối đổi làn nằm dưới hàng (`after`) | idem |
| C. bỏ bung | xóa `use_config_peek.ts`, nút mũi tên, chữ i18n `session.config.show/hide` (vi, en) và test của chúng; focus sang Dừng khi chạy chuyển sang `use_stop_focus.ts` | `use_stop_focus.ts` |
| D. Start | `use_block_morph.ts`: mờ+lên 6 px (dòng 2-3, hai nút) 0-150; FLIP micro/thanh/Start 0-240; nút biến hình tại chỗ (CSS màu + glyph/nhãn mờ vào 150); phần mới 80-260 (nút làn so le 30 ms); `grid-template-rows` 1fr→0fr 100-380 | `use_block_morph.ts` |
| E. Dừng | khối giãn 0-200; dòng 2, 3 mờ vào so le 60/110; hai nút 100; ba phần tử trượt về 200; thông báo lý do mờ vào sau cùng (220) nếu đã có lúc đó; ~300 ms | idem |
| F. không trì trệ | chỉ `transform`, `opacity` (+ giữ `visibility` cho lúc mờ) và một `grid-template-rows`; ngắt giữa chừng: hủy các `Animation` đang chạy, bắt đầu lại **từ ảnh chụp vị trí hiện tại** (kể cả tỷ lệ `fr` đang hiển thị); focus sang Dừng ngay | idem |
| G. không hiệu ứng | `prefers-reduced-motion`: đổi ngay, không gọi `animate` (không giữ lần mờ ≤ 100 ms: chọn không làm); tải lại giữa phiên: vào thẳng `compact` | idem |
| H. token | 17 token `--base-morph-*` + bí danh `--duration-morph-*`, `--ease-morph`, `--distance-morph-*` trong `tokens.css`; mã chỉ đọc tên token (stylelint cấm số rời trong CSS) | `tokens.css` |

## Số thời lượng cuối (token)
Giữ **đúng số của plan, không chỉnh**: mờ 150; trượt 240 (Dừng 200); phần mới trễ 80, dài 180, so le 30; khối co trễ 100, dài 280 (tổng 380); khối giãn 200; dòng mở trễ 60, bước 50, dài 140; hai nút mở trễ 100; thông báo trễ 220, dài 120; đường cong `cubic-bezier(0.2, 0, 0, 1)`; nâng 0,375 rem, trượt vào 0,5 rem. Lý do không chỉnh: xem phim (`u015_film_*.html`) không thấy chỗ nào cần; ±20 % chưa dùng.

## Test cũ đổi/gỡ (đã nêu trong yêu cầu B, C)
| Test | Khẳng định cũ | Mới | Lý do |
|---|---|---|---|
| `u014_collapse.test.tsx` (cả tệp) | dòng thu gọn có mũi tên; "bung bằng tay"; mở lại khi kết thúc | thay bằng `u015_block.test.tsx` (26 test): cùng ý kiểm "mở lại ở mọi lý do kết thúc", "vào thẳng compact khi tải lại", Space/1-9, nút làn đổi làn và `aria-pressed`, focus về Dừng; **gỡ**: 3 test của mũi tên/bung tay (C) | C |
| `u007b_listen` "a button for each language…" | `getByText('Đang nghe: Tiếng Việt.')` có | `queryByText` **không có**; giữ `aria-pressed` | B |
| `u007b_listen` "Không nghe" is written | chữ "Không nghe" có | không có chữ; không nút nào nhấn | B |
| `u008_board` "the language heard is named in words" | câu trong dòng thu gọn | không có câu; nút nhấn báo làn đang nghe | B |
| `page.test`, `u007a`, `u008_start`, `main_u007a` | gọi `openSettings()` / bấm "Xem cấu hình phiên" rồi kiểm ô bị khóa | bỏ lời gọi; ô cùng nằm trong khối (gấp, `inert`, `disabled`), kiểm khóa giữ nguyên | C |
| `support.tsx` | helper `openSettings` | gỡ (và gỡ import thừa) | C |

Không sửa ngưỡng hay nới khẳng định nào khác.

## Test mới và phép cắn
`u015_block.test.tsx` (26) + `src/tests/kit_compact_bar_u015.test.ts` (1, đọc `.28s` = `280ms`: bản build của Vite viết lại số thời gian, phát hiện khi chạy Edge thật: mã lúc đầu đọc 0,28 ms nên hiệu ứng tắt ngay). Thứ tự pha kiểm bằng `Element.prototype.animate` giả, token đọc **từ chính `tokens.css`**.
- Phép cắn 1: thêm `key={String(running)}` vào `CompactBar` (render lại cây) → "một cây" **đỏ** (2 test). Đã hoàn lại.
- Phép cắn 2: bỏ `animation.cancel()` khi ngắt → hai test ngắt **đỏ**. Đã hoàn lại.
- Phép cắn `flex-shrink` mặc định: jsdom không bắt được, đã thay bằng ảnh (dưới) và một test chỉ kiểm quy tắc `flex: 0 0 auto` có trong CSS.

## Dòng tổng
`npm run check` ×3: **Test Files 96 passed (96) · Tests 1549 passed (1549)**, thoát 0, cả ba lần (typecheck, eslint, lint:deps, stylelint đều sạch). `npm run build`: đạt.

## Ảnh và đoạn quay (`results/ui/`)
Chạy `bench\.venv\Scripts\python results\ui\u015_capture.py <log engine>` với `engine --mode web --no-browser --data-root E:\LiveTranslate_work\try_ru`, Edge thật, micro thật, giao diện tiếng Anh (do `settings.json` của thư mục dữ liệu).
- `u015_shot_one_way_{expanded,compact}.png`, `u015_shot_conversation_{expanded,compact}.png` (3 làn EN, RU, VI) 1280×800; `u015_shot_conversation_{expanded,compact}_narrow.png` 800×700.
- `u015_film_{one_way_wide,conversation_wide,conversation_narrow}.html`: **đoạn quay thay `.webm`** (xem bên dưới), mở bằng trình duyệt, nút Play Start / Play Stop phát lại từng khung theo đúng thời gian.
- `u015_frames.json`: số đo khung hình.

## Đo khung hình (rAF trong trang, cửa sổ từ lúc đổi bố cục đến +600 ms, có bật screencast)
| Chế độ / cỡ | Chuyển | Số khung | Khung dài nhất | Khung > 32 ms |
|---|---|---|---|---|
| một chiều 1280×800 | Start | 93 | 7,1 ms | 0 |
| một chiều 1280×800 | Dừng | 94 | 7,3 ms | 0 |
| hội thoại 1280×800 | Start | 91 | 20,6 ms | 0 |
| hội thoại 1280×800 | Dừng | 94 | 7,4 ms | 0 |
| hội thoại 800×700 | Start | 93 | 14,0 ms | 0 |
| hội thoại 800×700 | Dừng | 93 | 7,3 ms | 0 |
Ngưỡng dừng (> 5 % khung trên 32 ms): **không chạm** (0 %). Đây là Edge headless trên máy phát triển, **không đại diện** máy yếu.

## Chưa kiểm và lưu ý
1. **Không có `.webm`:** `record_video` của Playwright cần ffmpeg (phải `playwright install ffmpeg`, plan cấm) và máy không có ffmpeg/Pillow. Thay bằng phim dạng HTML từ screencast CDP. Nếu chủ dự án muốn `.webm`, cần cho phép tải ffmpeg.
2. **Hàng thu gọn ba làn ở 1280×800 sát mép:** nội dung hàng (micro "System default microphone" 255 px + thanh + 3 nút làn + Dừng) rộng ~803 px so với 808 px sẵn có (đã trừ thanh bên). Khi hai làn còn đang nạp (nút có dấu ◐, rộng thêm ~22 px mỗi nút) hàng **rớt xuống hai dòng** (Dừng vẫn ở cuối hàng đầu, đúng B), rồi dồn lại một dòng khi nạp xong, panel Phụ đề nhảy lên ~52 px. Nếu muốn tránh: thu nhỏ gap hàng, ẩn nhãn phím gợi ý, hoặc đặt chỗ cố định cho dấu ◐. Chưa làm vì chưa được duyệt (đổi kích thước phần tử là đổi thiết kế B).
3. **Chồng nhau ngắn lúc Dừng:** khi ô micro giãn rộng tức thì còn thanh âm lượng/nút Start đang trượt về, thanh âm lượng đi qua phần phải của ô chọn micro khoảng 100 ms (thấy ở khung ~40 ms của phim Dừng). Chưa xử lý (cần co giãn chiều rộng ô, trái "không làm nhòe").
4. Thông báo lý do kết thúc chỉ mờ vào theo vũ đạo nếu đã có lúc phiên kết thúc; nếu bản tin tới sau (thường thấy), nó hiện không hiệu ứng.
5. Không giữ "lần mờ ≤ 100 ms" cho `prefers-reduced-motion` (được phép, không bắt buộc). Máy tối thiểu chưa kiểm.
6. Thư mục dữ liệu `try_ru`: script đổi chế độ phiên rồi trả về hội thoại (đúng như lúc tìm thấy); không có phiên nào bị bỏ chạy, engine thử đã tắt.
7. Sự cố trong phiên: một lệnh `cp` đã ghi đè nhầm `SessionPage.tsx` bằng tệp lạ trong `/tmp`; đã khôi phục từ `git show HEAD:` và áp lại đúng các sửa, test và `check` chạy sau đó đều đạt.

## Checkpoint (iWCA)
Phân khu kit: `CompactBar` (+`CompactSlot`, `use_block_morph`), token morph. Phân khu màn hình: `SessionPage`, `use_stop_focus`. Phân khu logic không đổi. Không sửa hợp đồng, engine, bench, `.claude`. Không `git add/commit/push` (một lệnh `git rm`/`git mv` đã thử rồi gỡ khỏi chỉ mục ngay; cây làm việc không có gì được stage). Còn lại cho Orchestrator: audit, quyết định mục 2 và 3 ở trên.

## Bổ sung 18/11 (góp ý của chủ dự án sau khi dùng thử)

**Kết luận:** giả thuyết "phình" **được xác nhận một phần** (đo trước khi sửa), đã sửa cả ba mục; ở 1280×800, 1280×600, 1100×700 và 800×700 không còn khung nào đổi `clientWidth`, không còn thanh cuộn chớp trong lúc chuyển và dòng thu gọn không còn rớt hàng giữa lúc chuyển (trừ khi cửa sổ thật sự quá hẹp). `npm run check` ×3: **96 tệp, 1556 test passed**, build đạt.

### 1. Đo trước khi sửa (giả thuyết của Orchestrator)
`u015_capture.py` nay ghi theo từng khung `scrollHeight`/`clientHeight`/`clientWidth` của vùng cuộn (`.main`) và của tài liệu, cùng số hàng của dòng thu gọn (so điểm giữa từng phần với ô micro). Thêm hai cỡ để tái hiện (`--diag`: 1280×600 và 1100×700); 1280×800 **không** tái hiện được (dư chỗ). Mỗi chữ là một khung (~7 ms): `S` = vùng cuộn đang tràn, `.` = không; số = số hàng.

| Cỡ | Chuyển | Cuộn theo khung (trước khi sửa) | Số hàng theo khung (trước khi sửa) |
|---|---|---|---|
| 1280x600 | Start | `SSSSSSSSSSSSSSSSSSSSSSSSSSSS.................` | `111111112211111111111111111111111111111111111` |
| 1280x600 | Dừng | `..............SSSSSSSSSSSSSSSSSSSSSSSSSSSSSSS` | `111111111111111111111111111111111111111111111` |
| 1100x700 | Start | `........SSSSSSSSSSSSSSSS.....................` | `111111112222222222222222222222222222222222222` |
| 1100x700 | Dừng | `.............................................` | `222222211111111111111111111111111111111111111` |

- 1100×700, Start hội thoại: số hàng đổi 1 → 2 ngay khi đổi bố cục **cùng lúc** vùng cuộn tràn 10 px suốt ~16 khung (đến khi khối gấp co xong): **đúng cơ chế giả thuyết** (hàng thu gọn rớt hai dòng trong khi khối gấp chưa co → trang cao hơn cửa sổ → thanh cuộn chớp; với thanh cuộn cổ điển của Windows, bề ngang bị dồn ~15 px). Headless Edge dùng thanh cuộn chồng nên `clientWidth` không đổi trong phép đo; hiệu ứng bề ngang chỉ suy ra từ cơ chế, **chưa đo trực tiếp**.
- Nguyên nhân gốc của hàng thứ hai ở 1280: nút làn đang nạp có dấu ◐ rộng thêm ~22 px mỗi nút, và hàng thu gọn ba làn chỉ dư 5 px.
- Phát hiện thêm khi sửa: lúc Start ô micro còn rộng (bề rộng của biểu mẫu) và đang co dần cũng đẩy các nút làn xuống hàng hai khoảng 200 ms (số hàng `2` giữa chừng, sau đó về `1`); đã xử lý ở mục 2.

### Sửa
- **(a)** `ChoiceToggles`: dấu ◐ chiếm **chính chỗ của chữ phím gợi ý** (một ô cố định `--size-toggle-slot`, hai thứ chồng cùng một ô), nên nút làn rộng như nhau khi đang nạp và khi đã sẵn sàng.
- **(b)** `AppShell`: `scrollbar-gutter: stable` ở vùng cuộn và `overflow-y: hidden` khi bên trong có `data-animating` (`:has`), nên không có thanh cuộn chớp hay đổi bề ngang giữa lúc chuyển. Thanh cuộn vẫn hiện sau khi chuyển xong nếu nội dung thật sự cao hơn cửa sổ (đúng: trang biểu mẫu cao hơn cửa sổ 600 px).
- **Mục 2:** dòng thu gọn: micro giữ bề rộng theo tên, **thanh âm lượng `flex: 1 1 0` giãn hết phần còn lại** (vạch giữ cỡ, khoảng cách giữa vạch giãn: `space-between`), phần còn lại giữ kích thước, Stop `flex: 0 0 auto` ở cuối hàng đầu; cửa sổ hẹp vẫn xuống hàng, Stop vẫn ở hàng đầu. Để ba nút làn vừa một dòng ở 1280, khoảng cách ngang trong hàng thu gọn giảm từ md xuống sm, các vạch được phép co tới 2 px khi thiếu chỗ (`--size-meter-bar-min`) và hàng tính bề rộng tối thiểu của thanh là `--size-meter-min` (5,75 rem). Ở 1280×800 với ba làn, thanh âm lượng chỉ ~112 px (vạch co nhẹ); ở một chiều nó giãn gần hết hàng.
- **Vũ đạo cho mục 2 (khác gợi ý, có lý do):** **không dùng `scaleX`** cho thanh âm lượng vì vạch 4 px bị kéo méo rồi bật về cỡ cũ ở cuối. Start: bề rộng mới có ngay, các vạch được **mở dần từ trái** bằng `clip-path` (`inset(0 100% 0 0)` → `inset(0)`, chỉ vẽ, không bố cục) trong lúc trượt. Dừng: chỉ ô micro animate bề rộng một lần (`flex-basis`, chỉ trên đúng phần tử đó); các phần còn lại là dòng chảy. Start: ô micro co ngay (nếu co dần thì nút làn bị đẩy xuống hàng hai khoảng 200 ms, đã đo).
- **Mục 3:** hết chồng: lúc Dừng ô micro giãn **trong dòng chảy** của hàng nên thanh âm lượng và các phần sau bị đẩy theo, không đi xuyên qua; trong lúc đó hàng được giữ một dòng (`data-hold`, chỉ khi kết quả cuối là một dòng; cửa sổ quá hẹp thì xuống hàng như thường). Xem ở khung ~50 ms và ~100 ms của phim Dừng: ô micro rộng dần, thanh âm lượng bị đẩy sang phải, không chồng.

### Test mới (7)
Trong `u015_block.test.tsx`: Start không animate bề rộng ô micro, thanh âm lượng mở bằng `clip-path`; Dừng animate `flex-basis` ô micro (255 → 437 px, thời lượng token) và giữ hàng một dòng rồi nhả; cửa sổ hẹp (2 dòng) không giữ; quy tắc CSS (thanh `flex: 1 1 0`, `space-between`, micro/Stop không co, `nowrap` khi giữ, vạch `flex: 0 1 auto`); vùng cuộn có `scrollbar-gutter: stable` và bị cắt khi `data-animating`; `data-animating` bật rồi tắt; nút làn đang nạp dựng **y như** nút sẵn sàng (một ô cố định, dấu ◐ thay chữ phím trong cùng ô). Phép cắn: bỏ `root.dataset.hold = 'true'` → test Dừng **đỏ** (đã hoàn lại). Test bố cục thật (không co, không chồng) dựa vào ảnh và đo dưới đây vì jsdom không có bố cục. Test cũ không đổi (thêm `aria-hidden` ở chữ phím để giữ test `kit_components_u007b`).

### Đo lại (Edge thật, sau khi sửa)
| Chế độ / cỡ | Chuyển | Số khung | Khung dài nhất | Khung > 32 ms | `clientWidth` vùng cuộn (mọi khung) | Hàng tối đa |
|---|---|---|---|---|---|---|
| one_way 1280x800 | Start | 93 | 7.1 ms | 0 | 1045 | 1 |
| one_way 1280x800 | Dừng | 94 | 7.2 ms | 0 | 1045 | 1 |
| conversation 1280x800 | Start | 90 | 13.9 ms | 0 | 1045 | 1 |
| conversation 1280x800 | Dừng | 90 | 20.7 ms | 0 | 1045 | 1 |
| conversation 800x700 | Start | 92 | 21.0 ms | 0 | 609 | 2 |
| conversation 800x700 | Dừng | 94 | 7.2 ms | 0 | 609 | 2 |
| conversation 1280x600 | Start | 92 | 14.0 ms | 0 | 1045 | 1 |
| conversation 1280x600 | Dừng | 93 | 7.1 ms | 0 | 1045 | 1 |
| conversation 1100x700 | Start | 93 | 14.0 ms | 0 | 865 | 2 |
| conversation 1100x700 | Dừng | 94 | 7.4 ms | 0 | 865 | 2 |

- **Không khung nào đổi `clientWidth`** (mỗi dòng chỉ có một giá trị: 1045, 609, 865).
- Thanh cuộn thấy được: chỉ 6 khung **trước** lúc đổi bố cục (trang biểu mẫu vốn cao hơn cửa sổ 600 px) và sau khi Dừng xong ở 800×700 và 1280×600 (trang biểu mẫu thật sự cao hơn cửa sổ). Không khung nào chớp **trong** lúc chuyển.
- 1100×700 và 800×700: hàng thu gọn **hai dòng ngay từ khung đầu** (cửa sổ thật sự quá hẹp cho ba làn), không rớt hàng giữa chừng; Stop vẫn ở cuối hàng đầu.
- Khung hình: 0 khung > 32 ms trong mọi chuyển (khung dài nhất 21 ms). Vẫn là Edge headless trên máy phát triển.
- Ảnh chụp lại: `u015_shot_{one_way,conversation}_{expanded,compact}.png` (1280×800), `u015_shot_conversation_{expanded,compact}_narrow.png` (800×700), thêm `..._short.png` (1280×600) và `..._medium.png` (1100×700); phim: `u015_film_*.html` (thêm `_short`, `_medium`); số đo: `u015_frames.json`, `u015_frames_diag.json`.

### Còn lại / lưu ý
- Ba làn ở 1280×800 chỉ vừa một dòng nhờ giảm khoảng cách và cho vạch co; còn ~17 px dư. Cửa sổ hẹp hơn ~1200 px (trừ thanh bên) thì hàng thu gọn ba làn xuống hai dòng (đúng thiết kế, Stop ở hàng đầu).
- Khi hàng thu gọn rớt hai dòng ở cửa sổ hẹp, khối gấp vẫn co sau 100 ms nên trang có thể cao hơn một nhịp ngắn; vùng cuộn bị cắt trong lúc đó nên không thấy thanh cuộn.
- Lưu ý 2 và 3 ở phần "Chưa kiểm và lưu ý" phía trên (rớt hàng khi đang nạp; chồng lúc Dừng) **đã được xử lý** bởi mục này; lưu ý 1 (không có `.webm`), 4, 5 vẫn nguyên.

## Bổ sung lần ba (18/11)

**Kết luận:** nguyên nhân nghi ngờ được **xác nhận và chỉ đích danh phần tử**: thanh âm lượng. Đã sửa cả bốn mục, chọn **mức B**. Đo lại trong Edge thật: ở mọi cỡ và hai chế độ, `scrollWidth` không bao giờ lớn hơn `clientWidth` trong lúc chuyển và không phần tử nào vượt cạnh phải vùng nội dung (0 khung vượt). `npm run check`: **97 tệp, 1568 test**; ba lần đạt, một lần khác bị quá hạn 5 s ở `main_u007b` (test chậm ~1,7 s khi chạy riêng, 5,4 s khi máy bận; chạy lại đạt; không liên quan thay đổi này).

### 1. Đo trước khi sửa (1280×800 và 1100×700, hai chế độ, từng khung lúc Start)
Phép đo thêm vào `u015_capture.py`: mỗi khung ghi `scrollWidth`/`clientWidth` (tài liệu và vùng cuộn) và `getBoundingClientRect().right` của khối, ô micro, thanh âm lượng, nút Stop và của **mọi phần tử** trong khối so với cạnh phải vùng nội dung (cạnh vùng cuộn trừ đệm), báo phần tử vượt lớn nhất. Trước khi sửa:

| Chế độ / cỡ | Chuyển | scrollWidth − clientWidth (tài liệu / vùng cuộn) | Vượt cạnh phải lớn nhất | Số khung vượt |
|---|---|---|---|---|
| one_way 1280x800 | Start | 0 / 140 | 179.9 px (DIV[meter]) | 5 |
| conversation 1280x800 | Start | 0 / 140 | 179.9 px (DIV[meter]) | 3 |
| one_way 1100x700 | Start | 0 / 0 | 0 px (DIV) | 0 |
| conversation 1100x700 | Start | 0 / 20 | 59.8 px (DIV[meter]) | 3 |
| conversation 1280x800 | Start | 0 / 140 | 179.9 px (DIV[meter]) | 2 |

- Phần tử vượt: **thanh âm lượng** (`[meter]`) ở 1280×800 (cả một chiều lẫn hội thoại, tới 179,9 px, cuộn ngang vùng cuộn 140 px trong 2-5 khung) và ở hội thoại 1100×700 (59,8 px). Ô micro, khối và nút Stop **không** vượt. Một chiều 1100×700 chỉ sát mép (-0,1 px).
- Cơ chế: bản sửa trước cho thanh âm lượng bề rộng mới (giãn `flex: 1`) ngay lúc đổi bố cục, trong khi vị trí vẽ vẫn là vị trí cũ (FLIP `translate` từ chỗ của biểu mẫu, ở bên phải): vị trí cũ cộng bề rộng mới vượt cạnh phải. Đúng hướng nghi ngờ của Orchestrator.

### 2. Bố cục hàng thu gọn (mức B), bỏ giãn
- Bỏ: `flex: 1` của thanh âm lượng, `clip-path` mở dần, bề rộng tối thiểu và vạch co được (token `--size-meter-min`, `--size-meter-bar-min` đã xóa), `space-between` trong thanh. Thanh âm lượng về cỡ cũ (vạch 4 px, 124 px).
- Hai cụm ở hai đầu: **trái** micro · thanh âm lượng; **phải** cặp ngôn ngữ hoặc nút làn · chip đồng hồ · Stop. Cụm phải luôn ở cạnh phải (`margin-inline-start: auto`); khi hẹp nó xuống hàng **nguyên khối**, Stop ở cuối cụm; khi cụm phải rộng hơn cả hàng (800 px, ba làn) nó tự xuống dòng bên trong (`flex-wrap`, `max-inline-size: 100%`) thay vì tràn (lỗi tràn 107 px ở 800×700 phát hiện lúc đo, đã sửa).
- Khoảng cách ngang giữ **sm**: với chip, cụm phải ba làn dài ~680 px, cộng cụm trái ~390 px vượt 980 px của 1280×800 dù khoảng cách md hay sm, nên ba làn ở 1280 vẫn xuống hai dòng (cụm phải nguyên khối). Một chiều vừa một dòng.

### Vũ đạo Start (mục 1)
Không phần tử nào đổi bề rộng thật: ô micro nhận bề rộng cuối ngay; thanh âm lượng và các phần chỉ **trượt bằng `transform`** từ vị trí cũ (về phía trái, nên không thể vượt cạnh phải); phần mới (cặp ngôn ngữ/nút làn/chip) mờ vào, trượt từ **bên trái** 8 px (trước là từ bên phải). Start chỉ có `transform`, `opacity` (cộng `visibility` giữ lúc mờ) và `grid-template-rows` của khối gấp; test kiểm tập thuộc tính và cấm `flexBasis`, `width`, `clipPath`, `scale`. Dừng giữ như cũ: ô micro giãn bằng `flex-basis` trong dòng chảy (Dừng không thuộc nguyên tắc này).

### 3. Chip đồng hồ phiên `● hh:mm:ss`
- Kit `SessionClock` (chấm đỏ thở bằng `--duration-pulse`, đứng yên khi `prefers-reduced-motion`; `role="timer"`, `aria-live="off"`, nhãn "Thời gian phiên" / "Session time" trong i18n vi, en) và `SessionClockChip` ở màn hình **giữ giờ riêng**: mỗi giây chỉ chip vẽ lại (`setInterval` 1 s, dọn khi phiên kết thúc).
- Giờ bắt đầu lấy từ `session_id` (`s` + `yyyymmddThhmmss` UTC + `-` + 4 hex): `session_clock.ts` (`sessionStartMs`, `formatElapsed`); mã sai (tiền tố, thiếu, hex hoa, ngày không tồn tại) thì không vẽ gì; tải lại giữa phiên đúng vì mã nằm trong trạng thái phiên của engine. Để có mã, `SessionView` có thêm `sessionId: string | null` (workflow `choose_session`, chỉ trong layer ui; không đổi hợp đồng).
- Đồng hồ là giờ **máy** trừ giờ trong mã phiên (do engine đặt): máy lệch giờ thì lệch, hiện 00:00:00 nếu máy chạy sớm (không âm).
- Test: `session_clock.test.ts` (ví dụ của hợp đồng, UTC, mã sai, định dạng, giờ > 99, giờ âm) và `u015_block.test.tsx` (có/không chip theo trạng thái, nhãn và vai trò, đếm từ mã phiên với giờ giả 00:00:05 → 00:00:06 → 01:00:06, mỗi giây chỉ chip vẽ lại (MutationObserver), dọn interval, chấm thở/đứng yên, i18n); cập nhật `visible_text.test.tsx` (thêm `00:00:00` vào danh sách chữ cho phép, giờ cố định), `support.tsx` và vài fixture có `sessionId`, `services.test.ts` (`sessionId: null` khi chưa chạy). Test cũ của Start (số phần "enter", tập thuộc tính, hướng trượt) và của bố cục (CSS hai cụm) viết lại theo thiết kế mới.

### 4. Lề hai bên
Bỏ `scrollbar-gutter: stable` thường trực. Chỉ khi một lần chuyển **bắt đầu lúc đã có thanh cuộn ở cạnh trang**, khối đặt `data-gutter` và `.main` giữ chỗ cho thanh cuộn trong lúc chuyển (cùng lúc cắt tràn); không có thanh cuộn thì không chừa. Đo ở 1280×800 lúc nghỉ: lề trái 40 px, lề phải 40 px (tính từ mép cửa sổ: 260 và 40, vì thanh bên 220 px); `clientWidth` vùng cuộn không đổi trong lúc chuyển ở mọi cỡ. Edge headless dùng thanh cuộn chồng nên đường `data-gutter` chỉ được kiểm bằng test (jsdom giả `offsetWidth`), **chưa kiểm với thanh cuộn cổ điển thật** của Windows.

### Đo lại (sau khi sửa)
| Chế độ / cỡ | Chuyển | Số khung | Khung dài nhất (ms) | Khung > 32 ms | scrollWidth − clientWidth (tài liệu / vùng cuộn) | Vượt cạnh phải lớn nhất (px) | Số khung vượt | Hàng tối đa |
|---|---|---|---|---|---|---|---|---|
| one_way 1280x800 | Start | 93 | 7.3 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1280x800 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Start | 92 | 20.8 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1280x800 | Dừng | 93 | 7.2 | 0 | 0 / 0 | 0 | 0 | 2 |
| one_way 1100x700 | Start | 93 | 7.2 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1100x700 | Dừng | 91 | 20.9 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1100x700 | Start | 92 | 13.9 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1100x700 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1280x800 | Start | 92 | 14.0 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1280x800 | Dừng | 94 | 7.5 | 0 | 0 / 0 | 0 | 0 | 2 |
| one_way 1280x800 | Start | 94 | 7.2 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1280x800 | Dừng | 93 | 7.3 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Start | 93 | 14.0 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1280x800 | Dừng | 94 | 7.3 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 800x700 | Start | 90 | 13.9 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 800x700 | Dừng | 94 | 7.1 | 0 | 0 / 0 | 0 | 0 | 2 |

Hai lượt đo: `--diag` (1280×800 và 1100×700, hai chế độ) rồi đo đầy đủ (1280×800 hai chế độ và hội thoại 800×700). "Vượt" 0 nghĩa là cạnh phải của mọi phần tử trong khối ≤ cạnh phải vùng nội dung + 0,5 px. `margins_at_rest` nằm trong `u015_frames.json` / `u015_frames_diag.json`.

Ảnh chụp lại: `u015_shot_{one_way,conversation}_{expanded,compact}.png` (1280×800), `..._narrow.png` (800×700), `..._medium.png` (1100×700); phim `u015_film_*.html`. Một chiều: micro · thanh · `VI → RU` · chip · Stop trên một dòng; ba làn ở 1280: cụm phải (làn · chip · Stop) xuống dòng thứ hai nguyên khối, căn phải.

### Còn lại
- Ba làn ở 1280×800 vẫn hai dòng (mục 2); muốn một dòng cần bỏ chip hoặc rút nút làn.
- `data-gutter` chưa kiểm với thanh cuộn thật; số đo tràn là Edge headless.
- Không có `.webm` (như trước); chưa kiểm máy tối thiểu.

## Bổ sung lần bốn (18/11)

**Kết luận:** nút làn trong dòng thu gọn nay hiện **mã ngôn ngữ viết hoa lấy từ dữ liệu** (`EN`, `RU`, `VI` + số gợi ý phím); hội thoại ba làn ở 1280×800 **vừa đúng một dòng** (số hàng tối đa 1 trong mọi khung của Start và Dừng). 1100×700 và 800×700 vẫn xuống hàng nguyên khối, Stop ở cuối cụm phải. `npm run check` ×3: **97 tệp, 1571 test passed**, ba lần đạt; build đạt.

### Sửa
- `SessionPage` (`ListenStrip`): `label` của nút là `o.language.toUpperCase()` (trường `language` của từng làn, không ghi cứng mã nào); `ariaLabel` vẫn là "Nghe <tên đầy đủ>" (tên lấy từ `Intl.DisplayNames` qua `o.label`); thêm `title` = tên đầy đủ.
- `ChoiceToggles`: thêm trường tùy chọn `title`; khi nút đang nạp, `title` vẫn là chữ chờ như trước. Dấu ◐ vẫn chiếm chỗ số gợi ý (một ô cố định, không đổi). Trạng thái hiện đầy đủ (biểu mẫu, tên ngôn ngữ trong ô chọn) không đổi: nút làn chỉ có trong dòng thu gọn.

### Test mới (3, trong `u015_block.test.tsx`)
Chữ của nút là `VI`, `EN`, `RU` (cùng số gợi ý `VI1`...), không còn chữ "Tiếng …" trong nhóm; `aria-label` là "Nghe Tiếng Việt/Anh/Nga" và `title` là tên đầy đủ; mã lấy từ dữ liệu (làn `de`, `pt-br` cho `DE`, `PT-BR`, nên không có bảng mã trong trang); nút đang nạp vẫn có ◐ trong ô của số gợi ý, `aria-pressed` và `aria-label` không đổi. Test cũ không phải sửa (chúng tìm nút theo `aria-label`).

### Đo (Edge thật, giữ phép đo lần ba)
| Chế độ / cỡ | Chuyển | Số khung | Khung dài nhất (ms) | Khung > 32 ms | scrollWidth − clientWidth (tài liệu / vùng cuộn) | Vượt cạnh phải lớn nhất (px) | Số khung vượt | Hàng tối đa |
|---|---|---|---|---|---|---|---|---|
| one_way 1280x800 | Start | 86 | 21.1 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1280x800 | Dừng | 93 | 14.1 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Start | 88 | 28.0 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Dừng | 91 | 14.5 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1100x700 | Start | 94 | 7.4 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1100x700 | Dừng | 93 | 7.2 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1100x700 | Start | 93 | 13.9 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1100x700 | Dừng | 94 | 7.3 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 1280x800 | Start | 89 | 27.8 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Dừng | 93 | 13.9 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1280x800 | Start | 94 | 7.1 | 0 | 0 / 0 | 0 | 0 | 1 |
| one_way 1280x800 | Dừng | 94 | 7.3 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Start | 92 | 13.9 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 1280x800 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 0 | 1 |
| conversation 800x700 | Start | 92 | 13.9 | 0 | 0 / 0 | 0 | 0 | 2 |
| conversation 800x700 | Dừng | 93 | 7.1 | 0 | 0 / 0 | 0 | 0 | 2 |

- **Hội thoại 1280×800: hàng tối đa 1** ở Start và Dừng (lần ba là 2); không tràn ngang, không phần tử nào vượt cạnh phải.
- **Hội thoại 1100×700 và 800×700: hàng tối đa 2**: cụm phải (làn · chip · Stop) xuống nguyên khối, căn phải, Stop ở cuối; không tràn.
- Khung dài nhất 28 ms (Start hội thoại 1280×800, trong lúc máy cũng đang nạp ba làn); **0 khung > 32 ms** ở mọi chuyển. Edge headless, máy phát triển.
- Ảnh chụp lại: `u015_shot_{one_way,conversation}_{expanded,compact}.png`, `..._narrow.png`, `..._medium.png`; phim `u015_film_*.html`; số đo `u015_frames.json`, `u015_frames_diag.json`. Chế độ phiên của `try_ru` đã trả về hội thoại.

### Còn lại
Không có `.webm`; thanh cuộn cổ điển thật chưa kiểm (`data-gutter`); máy tối thiểu chưa kiểm. Khi nút làn đang nạp, `title` là chữ chờ (tên đầy đủ vẫn có ở `aria-label`).

## Bổ sung lần năm (18/11)

**Kết luận:** gốc của thanh cuộn là chiều cao tối thiểu cố định 24 rem (384 px) của vùng Phụ đề; đã hạ xuống mức tối thiểu có tên 12 rem (192 px), vùng Phụ đề lấp phần còn lại và cuộn bên trong. Sau khi sửa, ở mọi cỡ đo (kể cả cửa sổ trình duyệt thấp và zoom 110 %) **không khung nào có thanh cuộn dọc ở cả hai trạng thái, `clientWidth` không đổi khi Start/Stop**. Thanh âm lượng dài thêm **30 %** (qua token) và Hội thoại ba làn ở 1280×800 vẫn **một hàng**, nhưng phải rút thêm chỗ ở nút làn (xem 2). `npm run check` ×3: **97 tệp, 1573 test passed**; build đạt.

### 1. Điều tra
Đo `scrollHeight`/`clientHeight` của vùng cuộn trang (`.main`, `block-size: 100vh`) và chiều cao từng phần. Ở khung nhìn 1280×800 và 1100×700 của Edge headless không tràn (khung nhìn là cả 800 hoặc 700 px). Cửa sổ trình duyệt thật cùng cỡ có khung nhìn thấp hơn ~150 px (thanh tab, thanh địa chỉ), nên đo thêm khung nhìn **1280×650** và **1100×560**:

| Khung nhìn | Trạng thái | scrollHeight | clientHeight | Tràn | Khối cấu hình | Vùng Phụ đề | Tối thiểu của Phụ đề |
|---|---|---|---|---|---|---|---|
| 1280×650 | đầy đủ | 658 | 650 | **8 px** | 174 | 384 (đang ở mức tối thiểu) | 384 px |
| 1280×650 | thu gọn | 650 | 650 | 0 | 44 | 506 | 384 px |
| 1100×560 | đầy đủ | 658 | 560 | **98 px** | 174 | 384 | 384 px |
| 1100×560 | thu gọn | 588 | 560 | **28 px** | 104 | 384 | 384 px |

Phần làm trang cao hơn cửa sổ: **vùng Phụ đề bị ghim ở 24 rem** (`--base-height-panel`; `.panel { flex: 1 1 var(--size-panel-min); min-height: var(--size-panel-min) }`), nên khi khối đầy đủ (174 px) cộng đệm trang (44 + 40) và khoảng cách không còn chỗ, phần dư thành thanh cuộn (8 px ở 1280×650, bóp bề ngang ~15 px lúc Stop, đúng triệu chứng ở zoom 100 %). Nghi ngờ của Orchestrator đúng.

### Sửa
- `--base-height-panel` 24 rem → **12 rem** (token `--size-panel-min`, nay là mức tối thiểu của Phụ đề). `.panel` vốn `flex: 1 1` với `min-height` theo token, thân `flex: 1 1 0; min-height: 0` và cuộn bên trong (FollowScroll neo câu mới nhất như cũ, không đổi). Trang chỉ cuộn khi cửa sổ thấp đến mức Phụ đề dưới 12 rem. Vùng Phụ đề chỉ có trên trang này (`Panel` chỉ dùng ở trang Mở phiên).
- Không đổi hành vi nào khác ở vùng Phụ đề.

### 2. Thanh âm lượng +30 %
Token `--base-meter-bar` 0,25 → **0,325 rem** (vạch và khoảng cách cùng lớn 1,3 lần: 16 vạch, cùng tỷ lệ vạch/khoảng trống; độ dài 124 → 161 px). **Giải thích "cùng mật độ vạch":** tôi giữ nguyên số vạch (16) và tỷ lệ vạch/khoảng trống vì test cũ cố định 16 vạch; nếu cần giữ đúng 4 px mỗi bước (mật độ theo px) thì phải thêm vạch (21) và đổi các test cũ, chưa làm.
Thanh dài hơn làm hội thoại ba làn ở 1280 tràn hàng (dư chỉ ~20 px, thêm 37 px). Để vẫn một hàng tôi **thu đệm ngang nút làn từ lg xuống md** (`ChoiceToggles`): nút làn từ ~94 px còn ~77 px (nay chỉ chứa mã hai chữ + số). Sau đó ba làn 1280×800 và 1280×650 **một hàng**; 1100×700, 1100×560, 1164×590 (zoom 110 % của 1280×650) vẫn xuống hàng nguyên khối, Stop cuối; cửa sổ 800×700 như cũ. Lưu ý: cụm trái dài hơn nên **một chiều ở 1100×700 cũng xuống hai dòng** (trước đó một dòng).

### Test mới (2, trong `u015_block.test.tsx`)
Tối thiểu của Phụ đề là token đủ thấp cho cửa sổ 650 px (kiểm `tokens.css`: 12 rem ≤ 650 − 44 − 174 − 100 và < 24 rem), Phụ đề `flex: 1 1` + thân cuộn bên trong, vùng cuộn trang `block-size: 100vh`; thanh âm lượng = 1,3 × cỡ cũ theo token. Hình dạng thật (không thanh cuộn, một hàng) kiểm bằng đo dưới đây vì jsdom không có bố cục. Test cũ không đổi.

### Đo lại (Edge thật; khung nhìn thấp và zoom 110 % giả bằng cỡ khung nhìn)
`zoom 110 %` được đặt bằng cách thu khung nhìn 1,1 lần (1164×590), không dùng CSS zoom. Cột "cuộn dọc" là số khung có thanh cuộn dọc thấy được trong cửa sổ đo (mọi dòng bằng 0).

| Chế độ / khung nhìn | Chuyển | Số khung | Khung dài nhất (ms) | Khung > 32 ms | scrollWidth − clientWidth (tài liệu / vùng cuộn) | Số khung vượt cạnh phải | Hàng tối đa | Khung có cuộn dọc | clientWidth |
|---|---|---|---|---|---|---|---|---|---|
| one_way 1280x800 | Start | 94 | 7.1 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| one_way 1280x800 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x800 | Start | 93 | 13.8 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x800 | Dừng | 93 | 7.4 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| one_way 1100x700 | Start | 94 | 7.3 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| one_way 1100x700 | Dừng | 93 | 7.2 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| conversation 1100x700 | Start | 93 | 13.9 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| conversation 1100x700 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| one_way 1280x650 | Start | 94 | 7.2 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| one_way 1280x650 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x650 | Start | 93 | 13.8 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x650 | Dừng | 93 | 7.2 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| one_way 1100x560 | Start | 93 | 7.2 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| one_way 1100x560 | Dừng | 93 | 7.2 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| conversation 1100x560 | Start | 93 | 13.9 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| conversation 1100x560 | Dừng | 93 | 7.3 | 0 | 0 / 0 | 0 | 2 | 0 | 880 |
| one_way 1164x590 | Start | 94 | 7.1 | 0 | 0 / 0 | 0 | 1 | 0 | 944 |
| one_way 1164x590 | Dừng | 94 | 7.4 | 0 | 0 / 0 | 0 | 1 | 0 | 944 |
| conversation 1164x590 | Start | 93 | 13.8 | 0 | 0 / 0 | 0 | 2 | 0 | 944 |
| conversation 1164x590 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 2 | 0 | 944 |
| conversation 1280x800 | Start | 93 | 13.9 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x800 | Dừng | 93 | 7.3 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| one_way 1280x800 | Start | 93 | 7.2 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| one_way 1280x800 | Dừng | 94 | 7.2 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x800 | Start | 92 | 13.9 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 1280x800 | Dừng | 94 | 7.4 | 0 | 0 / 0 | 0 | 1 | 0 | 1060 |
| conversation 800x700 | Start | 92 | 13.8 | 0 | 0 / 0 | 0 | 2 | 0 | 624 |
| conversation 800x700 | Dừng | 93 | 7.2 | 0 | 0 / 0 | 0 | 2 | 0 | 624 |

- **Thanh cuộn dọc: 0 khung** ở cả hai trạng thái, mọi cỡ (1280×800, 1280×650, 1100×700, 1100×560, 1164×590, 800×700); `clientWidth` **một giá trị duy nhất** mỗi cỡ (không đổi khi Start/Stop). Trước khi sửa cùng phép đo cho 8-98 px tràn ở khung nhìn thấp (bảng mục 1).
- Tràn ngang: 0 khung ở mọi chuyển. Khung hình: 0 khung > 32 ms (dài nhất 13,9 ms).
- Ảnh chụp lại: `u015_shot_*` (1280×800, `_narrow`, `_medium`) và thêm `_chrome` (1280×650), `_medium_chrome` (1100×560), `_chrome_z110` (1164×590); phim `u015_film_*.html`.
- Chưa kiểm: thanh cuộn cổ điển thật của Windows ở cửa sổ trình duyệt thật (headless dùng thanh chồng; kết luận "không có thanh cuộn" không phụ thuộc loại thanh), `.webm`, máy tối thiểu.
