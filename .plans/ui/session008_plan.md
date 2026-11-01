# Plan phiên 008 — ui (U-006c: chuốt giao diện, bớt chữ, trạng thái trực quan, component động)

Mã trong roadmap: U-006c · Soạn: Orchestrator, 01/11/2026 · Bản 1.0 · Trạng thái: chính thức
**Chạy sau khi U-006b đã audit (`audit_ui_session007.md`, Đạt có điều kiện) và commit.** Plan này giả định kit, `SegmentedControl`, `Slider`, `Switch`, `AlertDialog`, `FollowScroll`, trang `session` và `settings` của U-006a/b đã có trong cây.

> **Đợt 20 (01/11 trở đi):** một làn (U-006c). Ước 4-6 giờ.

**Căn cứ:** bản thiết kế `.plans/ui/u006c_design/` (chủ dự án duyệt 01/11 tối: "đúng gu", "không cần đẹp hơn"); báo cáo nghiên cứu "Component động cho Live Translate" (tóm tắt ở mục Quyết định); hợp đồng **1.2.0, không đổi**; `CLAUDE.md` quy ước 6, 12, 13, 14, điều cấm 1, 3, 6, 11, 13; skill iWCA; điều kiện C-1 của `audit_ui_session007.md`.

**Ý đồ của chủ dự án (nguyên văn rút gọn):** giữ nguyên khung và mẫu hiện có; **gạt bỏ thông tin thừa** ("Phiên dịch đã dừng", "Đã dừng phiên. 0 câu đã chốt.", "Đang nghe. Hãy bắt đầu nói.", "Bấm Bắt đầu rồi nói — phụ đề hiện ở đây."); gu **minimalist modern, ưu tiên visual communication: icon, component động, trạng thái trực quan, hạn chế chữ**; **không thêm thư viện ngoài**, chỉ mượn ý tưởng viết thành CSS + JS của ta; ứng dụng phải gọn nhẹ.

## Quyết định

| # | Quyết định | Nguồn |
|---|---|---|
| S1 | **Không thêm thư viện** (không `motion`, GSAP, three.js, Radix, shadcn...). Mọi chuyển động viết bằng CSS (`transform`, `opacity`) + một ít JS. Không canvas, không WebGL, không nền hiệu ứng | chủ dự án; nghiên cứu |
| S2 | **Chính sách chữ.** Chữ nhìn thấy chỉ được là: (a) tên điều khiển/trường, (b) giá trị, (c) cảnh báo hoặc lỗi **cần người dùng hành động**, (d) nội dung phụ đề. Mọi thứ khác (thông báo trạng thái bình thường, câu hướng dẫn, mô tả dưới điều khiển, tiêu đề trang, số đếm kỹ thuật) **bỏ khỏi mắt nhìn**. **Bớt chữ nhìn thấy, không bớt tên truy cập**: mọi thứ bỏ vẫn còn `aria-label`/`title`/vùng `aria-live` chữ-ẩn để người đọc màn hình biết trạng thái | chủ dự án; WCAG |
| S3 | **Trạng thái của nút Bắt đầu/Dừng** nói bằng hình + màu + chuyển động (không chỉ màu), theo bảng ở Việc 2. Dùng dữ liệu **đã có** của giao diện (kết quả bắt đầu, thông báo `session_notice`); **không** thêm trường hay điểm giao tiếp | chủ dự án; WCAG 1.4.1 |
| S4 | **Hợp đồng không có luồng mức tiếng trong phiên.** Chỉ có `mic_probe_result.rms_dbfs` (một lần, "Thử micro"). Vì vậy: (a) trong phiên, thanh trên dải điều khiển là **chỉ báo có tiếng nói** (bật khi có `display_item` nguồn mới đến trong `speechActivityHoldMs`, tắt khi không), **không phải mức to nhỏ** và không được mô tả là mức tiếng; (b) "Thử micro" dùng `rms_dbfs` đổ lên thanh một lần rồi giữ, kèm biểu tượng theo `status`. Mức tiếng sống trong phiên là **việc của hợp đồng 1.3.0 + engine, chưa làm** (chủ dự án quyết riêng, mục "Cần Orchestrator biết") | hợp đồng; Orchestrator |
| S5 | **Phụ đề đang hiện chữ** (Việc 3): phần ổn định (`stable_prefix_chars`) đứng yên và đậm hơn, đuôi đang đoán mờ hơn; từ mới chỉ chạy một keyframe ngắn; **từ cũ không bao giờ chạy lại** khi câu được sửa; khung câu hiện tại cao cố định hai dòng để không giật bố cục | nghiên cứu (flicker, Google); thiết kế |
| S6 | Nút Start/Stop **giữ dạng nút rộng trong dải điều khiển** như `Main.dc.html`. Nút tròn 76 px ở `Motion.dc.html` chỉ là **bảng từ vựng trạng thái** (hình, màu, chuyển động), không đổi bố cục | Orchestrator, báo cho chủ dự án |
| S7 | Nhóm chọn màu cửa sổ phụ đề: **chỉ biểu tượng** (màn hình, trăng, mặt trời) + `title` + `aria-label` ("Theo hệ thống", "Tối", "Sáng"); ô sáng **trượt** sang ô được chọn | chủ dự án (icon-first) |
| S8 | Điều kiện **C-1** của audit U-006b: bỏ số đếm "câu đã chốt" khỏi câu dừng; theo S2, câu dừng không hiện chữ nào (trạng thái trở lại "Bắt đầu" đã đủ) | chủ dự án |
| S9 | Lớp phủ mất kết nối rút gọn: tiêu đề "Ứng dụng đang gặp sự cố", một dòng "Đang thử kết nối lại.", nút "Thử lại ngay" (như `Components.dc.html`); bỏ đoạn mô tả dài | chủ dự án (ít chữ) |
| S10 | **Không đưa vào ứng dụng:** viên trạng thái kết nối (`StatusPill`; lớp phủ đã làm việc đó), nút tròn lớn, mọi nền hiệu ứng. Chúng còn nằm trong bản thiết kế để quyết sau | Orchestrator |

Số đo `px` trong bản thiết kế → token `rem` (quy tắc U-006a; stylelint cấm số đo thô ngoài `tokens.css`). Thiết kế gọi `lt.css` và `support.js` của công cụ thiết kế: **không đưa vào ứng dụng**; `lt.css` chỉ để đọc màu, khoảng cách, đường vẽ biểu tượng.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave20.toml`, làn `U-006c`. **Được ghi:** `ui/**` (trừ `ui/node_modules`, `ui/dist`) và tệp **mới** `results/ui/u006c_*`. Mọi ràng buộc 1-8 của plan U-006a áp dụng nguyên văn (hợp đồng không đổi, không localStorage, không mạng lúc chạy, không sửa test cho qua, không thư viện mới, không git).

## Việc 0 — Đọc

`CLAUDE.md` (mục 2, 4, 5, 6); plan U-006a, U-006b và hai báo cáo `results/ui/u006a_report.md`, `u006b_report.md` (đặc biệt "Cần Orchestrator biết"); plan này; skill iWCA (I3-I6); bản thiết kế `.plans/ui/u006c_design/` (README rồi `Main`, `Settings`, `Components`, `Motion` `.dc.html` như văn bản); mã: `kit/`, `screens/pages/session/`, `screens/pages/settings/`, `logic/workflows/choose_session/`, `show_subtitles/`, `check_machine_ui/` (kết quả thử micro), `connect_engine/`. **Chạy `npm run check` trước khi sửa và dán dòng tổng kết.**

## Việc 1 — Kit: từ vựng chuyển động và thành phần mới

1. **Token chuyển động** trong `tokens.css`: thời lượng (`--dur-fast`, `--dur-base`, `--dur-slow`), đường cong, độ trễ so le của thanh; không số đo thô ở nơi khác.
2. **`LevelMeter`** (hai kiểu): `activity` (thanh nhảy khi `active`, nghỉ khi không; mỗi thanh một biến CSS chiều cao và độ trễ) và `fill` (đổ tới tỉ lệ cho trước rồi giữ, có kiểu `warn`). 12-24 thanh bằng DOM; **chuyển động chỉ bằng CSS**, React chỉ đổi class/biến khi `active` hoặc giá trị đổi, **không render lại mỗi khung hình**. `aria-hidden` (trạng thái nằm ở chỗ khác).
3. **`RecordButton`** (nút Bắt đầu/Dừng): trạng thái `idle`, `starting`, `listening`, `nosound`, `error` (Việc 2). Mỗi trạng thái **một hình, một màu, một kiểu chuyển động**; vòng sóng của `listening` chỉ dùng `transform` + `opacity`; `nosound` thở chậm bằng `transform`; `starting` quay vòng cung; `error` rung một lần. Nhãn chữ hiển thị chỉ "Bắt đầu" hoặc "Dừng" (S2).
4. **`SegmentedControl`**: ô sáng trượt bằng `transform` (không đổi `left`), hỗ trợ lựa chọn chỉ biểu tượng; bàn phím mũi tên; `radiogroup` giữ nguyên.
5. **`IconButton`** (nút biểu tượng có `title` + `aria-label`, vùng bấm đủ lớn) cho "Làm mới", "Xóa phụ đề", "Mở cửa sổ phụ đề lớn".
6. **Giảm chuyển động:** một quy tắc chung `@media (prefers-reduced-motion: reduce)` tắt các keyframe lặp (vòng sóng, thở, quay, thanh) và đặt chuyển tiếp về 0, thay bằng đổi `opacity` hoặc không đổi; mọi lớp có keyframe phải nằm trong quy tắc đó.
7. Test kit cho từng thành phần (vai trò, tên truy cập, bàn phím, trạng thái → class).

## Việc 2 — Trang Mở phiên (như `Main.dc.html`)

1. **Dải điều khiển một hàng** (xuống dòng khi hẹp): trường micro có biểu tượng (+ nút làm mới), "Thử micro" (nút nhẹ), thanh mức, trường chiều dịch, `RecordButton`. **Bỏ** tiêu đề thẻ "Micro", "Chiều dịch" và thẻ bao ngoài; tên truy cập giữ bằng `aria-label`.
2. **Bảng trạng thái nút** (lấy từ dữ liệu có sẵn; đọc `choose_session` và `show_subtitles` để ánh xạ đúng, rồi nêu bảng cuối cùng trong báo cáo):

| Trạng thái | Khi nào | Hình / màu / chuyển động |
|---|---|---|
| `idle` | không có phiên | micro / xanh dương / tĩnh |
| `starting` | đã bấm Bắt đầu, chưa có `session_started` | vòng cung / xám / quay; nút khóa |
| `listening` | phiên chạy | ô vuông dừng / đỏ nhạt + chấm / vòng sóng lan |
| `nosound` | thông báo `mic_silent` hoặc `mic_lost` còn hiệu lực (đến khi có `mic_recovered`) | micro gạch chéo / hổ phách / thở chậm |
| `error` | bắt đầu bị từ chối hoặc thông báo mức `error` | tam giác cảnh báo / đỏ / rung một lần |

   Khi `nosound` hoặc `error`, **một dòng chữ ngắn có hành động** (nguồn: câu có sẵn của thông báo) hiện dưới dải; các mức `info` bình thường **không hiện chữ** (S2). Cảnh báo quyền micro (`MicBlocked`) giữ như U-006a.
3. **Thanh mức:** theo S4. `listening` + có tiếng nói → `active`; "Thử micro" → `fill` theo `rms_dbfs` (dải dBFS ánh xạ nằm trong **cấu hình có tên**, kẹp ở hai đầu; `status` ≠ `ok` → kiểu `warn` + biểu tượng: `digital_silence` micro gạch chéo, `too_quiet` micro nhỏ, `open_failed` cảnh báo). **Không còn câu "Micro thu được tiếng bình thường."**; câu đó chuyển thành tên truy cập/`aria-live` chữ-ẩn.
4. **Khi dừng:** không câu "Phiên dịch đã dừng" và không câu "Đã dừng phiên. N câu đã chốt." (S8, C-1); trạng thái quay về `idle`, phụ đề cũ còn nguyên. Vùng `aria-live` chữ-ẩn đọc "Đã dừng".
5. **Bảng phụ đề rỗng:** chỉ một biểu tượng mờ (như `Main.dc.html`), **không có câu hướng dẫn**; `aria-hidden`, tên truy cập của vùng giữ.
6. Công cụ ở góc bảng: hai `IconButton` ("Xóa phụ đề", "Mở cửa sổ phụ đề lớn"); nút "Câu mới nhất (n)" của `FollowScroll` giữ hành vi, hiển thị biểu tượng mũi tên + số, tên truy cập đầy đủ.

Test: bảng trạng thái (từng dòng, kể cả chuyển `listening` → `nosound` → `listening` khi có `mic_recovered`); thanh `active` chỉ khi có `display_item` nguồn trong `speechActivityHoldMs` (đồng hồ giả), tắt khi hết; "Thử micro" đủ bốn `status`, kẹp dBFS ngoài dải; khi dừng không còn chữ nào ngoài nhãn nút; bảng rỗng không có câu hướng dẫn nhưng có tên truy cập.

## Việc 3 — Phụ đề đang hiện chữ (S5)

1. Dòng của **câu hiện tại** tách `stable_prefix_chars`: phần trước đứng yên, phần sau mờ hơn (token màu/độ mờ). Câu chốt: tất cả đậm đủ.
2. **Từ mới** (so với bản trước của cùng `segment_id`): bọc `span` có keyframe ngắn (`opacity` + `translateY`, thời lượng token). **Từ đã hiện không bao giờ chạy lại**: khi `text` mới **không bắt đầu bằng** `text` cũ (bị sửa), thay phần đổi **không hoạt ảnh**. Chuỗi rất dài/đợt bùng nổ: giới hạn số `span` có hoạt ảnh (cấu hình có tên).
3. Khung câu hiện tại cao tối thiểu hai dòng; **không dịch chuyển bố cục** khi chữ đến. `FollowScroll` giữ nguyên (đã có test U-006a).
4. Giảm chuyển động: từ mới hiện không dịch chuyển.
5. Vùng đọc màn hình: một vùng chữ-ẩn `role="log"`, chỉ nhận **câu đã chốt**, không đọc chữ tạm (tránh đọc dồn).

Test: từ mới có lớp hoạt ảnh, từ cũ không; câu bị sửa không phát lại hoạt ảnh phần cũ; `stable_prefix_chars` tách đúng (kể cả 0 và bằng độ dài); khung hai dòng; vùng `log` chỉ có câu chốt.

## Việc 4 — Cài đặt (như `Settings.dc.html`)

1. **Bỏ** dòng mô tả dưới "Hiện câu gốc", tiêu đề trang "Cài đặt" (chỉ còn tên truy cập), câu hướng dẫn dài ở "Hỗ trợ" rút còn **một dòng ngắn đúng sự thật** (giữ nguyên nguyên tắc U-006b Việc 2.2: chỉ khẳng định điều hợp đồng khẳng định; khi `measurementMode` bật vẫn dùng hàng cảnh báo R2).
2. Nhóm màu: S7 (chỉ biểu tượng, ô sáng trượt).
3. Nút "Lưu tệp báo lỗi" có biểu tượng tải xuống; trạng thái kết quả giữ gọn như U-006b.
4. Xem trước và thanh trượt giữ như U-006b (chỉ chuốt hình theo thiết kế). Sửa lỗi nhỏ đã ghi ở audit: **khung xem trước bị cắt và từ bị bẻ giữa chữ ở cỡ lớn** (cho khung cuộn hoặc co chữ theo khung, không bẻ giữa từ).

## Việc 5 — Lớp phủ mất kết nối (S9) và câu chữ

1. Rút gọn lớp phủ theo S9; giữ hành vi U-006b (không chớp khi khởi động, tự tắt, `inert`, tiêu điểm).
2. **Quét chữ nhìn thấy toàn bộ hai trang và lớp phủ:** lập danh sách cho phép (allowlist) từng chuỗi hiển thị ở từng trạng thái; chuỗi nào ngoài danh sách là test đỏ (Việc 6). Liệt kê trong báo cáo từng chuỗi đã bỏ/đổi (có "Phiên dịch đã dừng", "Đã dừng phiên…", "Đang nghe. Hãy bắt đầu nói.", "Bấm Bắt đầu rồi nói…", "Micro thu được tiếng bình thường.", các dòng mô tả).
3. Các điểm nhỏ còn lại từ báo cáo U-006b ("Cần Orchestrator biết"): tương phản công tắc **tắt** (viền đủ 3:1 với nền; ghi số), chữ "engine" trong câu mặc định → "ứng dụng"/"phần dịch", tên tệp gợi ý `livetranslate-diagnostics.zip`, `retryNow` khi token bị từ chối (dừng thử vô hạn, nói rõ một câu). Cái nào chưa làm được, ghi vào báo cáo.

## Việc 6 — Test, phép cắn, ngân sách chuyển động, checkpoint

1. **`visible_text` test:** với từng trang và trạng thái trong Việc 2-5 (idle, starting, listening, nosound, error, stopped, bảng rỗng, mic bị chặn, Cài đặt thường, Cài đặt có đo, lớp phủ), thu mọi nút chữ **hiển thị** (loại `aria-hidden` và chữ-ẩn) và so với allowlist trong tệp test (mỗi chuỗi một dòng, có lý do). Thêm chuỗi mới phải sửa allowlist một cách có ý thức.
2. **`motion_budget` test:** đọc các `@keyframes` trong CSS của kit/màn hình và khẳng định chỉ dùng thuộc tính trong danh sách cho phép (cấu hình có tên: `transform`, `opacity`); mọi lớp có `animation` nằm trong khối `prefers-reduced-motion`; không có `will-change` ngoài danh sách; không có `canvas`/`WebGL` trong `src`.
3. **Bảng phép cắn bắt buộc** (sửa tạm, chạy, hoàn lại; ghi kết quả; mỗi phép làm ít nhất một test đỏ): (a) thanh `active` khi không có tiếng nói; (b) khôi phục câu "câu đã chốt" khi dừng (`visible_text` đỏ); (c) thêm `box-shadow` vào một keyframe (`motion_budget` đỏ); (d) bỏ một lớp hoạt ảnh khỏi khối `prefers-reduced-motion` (đỏ); (e) từ cũ chạy lại hoạt ảnh khi câu bị sửa; (f) bỏ tách `stable_prefix_chars`; (g) không kẹp `rms_dbfs` ngoài dải; (h) `nosound` không trở lại `listening` khi có `mic_recovered`; (i) vùng `log` nhận cả chữ tạm.
4. Test cũ đổi theo giao diện mới: bảng cũ → mới, không nới điều khẳng định, không bỏ test; `walkthrough.yaml` của `session` và `settings` cập nhật theo I6.
5. Khối checkpoint ở mọi workflow/tệp bạn sửa: `last_updated_by: coding-agent@<ngày>#U006c`.

## Điểm dễ sai

1. **Thanh không phải mức tiếng.** Trong phiên nó là chỉ báo có tiếng nói; đừng mô tả hay đặt tên như "mức âm lượng" (S4).
2. **Hoạt ảnh phá bố cục** khi chữ đến: khung hai dòng cố định, `transform`/`opacity` thôi.
3. **Phát lại hoạt ảnh từ cũ** khi câu bị sửa (nhấp nháy, mệt mắt).
4. **Render lại React mỗi khung hình** cho thanh: dùng CSS, không `setState` theo nhịp.
5. **Bớt chữ làm mất tên truy cập:** mọi thứ bỏ khỏi mắt vẫn phải còn cho người đọc màn hình (S2).
6. **Chỉ dùng màu** để phân biệt trạng thái: mỗi trạng thái khác nhau cả hình và chuyển động.
7. Câu mô tả gói báo lỗi phải còn đúng sự thật (U-006b).
8. Không tải phông/CSS/script ngoài; không `localStorage`; không số đo thô ngoài `tokens.css`; không URL ngoài trong `dist`.

## Dừng và báo khi

Như U-006a/b, thêm: cần một trường hoặc điểm giao tiếp mới để phân biệt trạng thái nút (S3); cần luồng mức tiếng thật cho thanh (S4: **dừng, đừng bịa dữ liệu**); test cũ mâu thuẫn trực tiếp với thiết kế mà không chuyển được.

## Tiêu chí hoàn tất

- `npm run check` **xanh 3 lần liên tiếp** (dán số mốc đầu phiên và 3 lần cuối); `npm run build` xanh; không URL ngoài trong `dist`; kích thước `dist` trước/sau (ghi).
- Bảng phép cắn (a)-(i); bảng test cũ → mới; danh sách chuỗi đã bỏ/đổi; bảng trạng thái nút cuối cùng; bốn cặp màu tương phản mới.
- `check_scope --lanes-file .plans\lanes\wave20.toml check`: chỉ `ui/**` và `results/ui/u006c_*`.
- **Chưa kiểm, ghi thẳng:** hoạt ảnh trong WebView2 thật và trên máy CPU yếu (chủ dự án nhìn trên bản dựng); thanh `active` với giọng thật; hộp thoại lưu và lớp phủ khi tắt engine thật; ngủ/thức.

## Báo cáo (`results/ui/u006c_report.md`)

Kết luận một dòng; tệp tạo/sửa/xóa; bảng test cũ → mới; kết quả lệnh thật; bảng trạng thái nút; danh sách chuỗi đã bỏ/đổi; tương phản; kích thước `dist`; "Cần Orchestrator biết" (kể cả mã chết cho đợt rà soát mã); điều chưa kiểm.

## Phụ lục vá (01/11 tối, sau audit; cùng phiên coding, cùng làn wave20)

Chủ dự án quyết **không mở phiên mới**: vá tiếp trong phiên U-006c (điều kiện C-1, C-2 của `audit_ui_session008.md`). Phạm vi ghi không đổi; cập nhật `results/ui/u006c_report.md` (tệp của chính phiên này) thay vì tạo báo cáo mới.

- **V1 (C-1).** Khung "Xem trước" ở cỡ chữ 100% phải cho thấy **cả hai dòng** (gốc và dịch) không cần cuộn; chiều cao khung theo nội dung hai dòng ở cỡ đang chọn, có trần hợp lý (cấu hình có tên) và chỉ cuộn khi vượt trần (cỡ rất lớn). Không bẻ chữ giữa từ (giữ như hiện nay). Test: dựng với cỡ mặc định → cả hai dòng nằm trong vùng nhìn thấy của khung; cỡ lớn → khung cuộn được; phép cắn: khung cao cố định thấp → test đỏ.
- **V2 (C-2).** Hiện lại thông báo **`low_quality_microphone`** theo kiểu gọn của bộ thành phần (`Components.dc.html`, "Thông báo nhẹ, không khung"): một dòng dưới dải điều khiển, biểu tượng hổ phách + một câu ngắn có hành động (ví dụ "Micro có thể kém chất lượng. Thử đổi micro."; chỉ khẳng định điều hợp đồng khẳng định, đọc `detail` nếu có), `aria-live` lịch sự, không khung, không nhấp nháy. Một dòng tại một thời điểm, ưu tiên: lỗi > không có tiếng > micro kém. Tự tắt khi phiên dừng. Ba mã còn lại (`audio_dropped`, `mt_fallback_active`, `partials_paused_overload`) **giữ ẩn**. Kiểm xem `low_quality_bluetooth_suspected` của kết quả "Thử micro" đã được hiện chưa; nếu chưa, dùng chung dòng này, đừng thêm câu thứ hai. Test và một phép cắn (j): bỏ dòng này khi thông báo đến → test đỏ.
- **V3 (bằng chứng).** Trích **tên test đỏ** của từng phép cắn (a)-(j) vào báo cáo; nếu công cụ chạy phép cắn nằm ngoài kho thì chép một bản vào `results/ui/u006c_mutants/` (tệp mới, trong làn).
- **V4 (kiểm lại).** Lớp phủ mất kết nối: xác nhận bằng test rằng tiêu điểm chuyển vào nút "Thử lại ngay" ngay khi hiện (lúc kiểm tay, `activeElement` còn là `BODY` cho đến khi bấm Tab); nếu test không bắt được, sửa cho đúng.
- Tiêu chí: như phần chính (check ×3, build, quét URL, check_scope) chạy lại sau vá; cập nhật báo cáo, thêm mục "Vá sau audit".
