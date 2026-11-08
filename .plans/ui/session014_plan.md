# Plan phiên 014 — ui, TRÊN MÁY (U-008: sửa thiết kế chế độ Hội thoại sau D-2)

Soạn: Orchestrator, 08/11/2026 · Bản 1.0 · Hợp đồng 2.0.0, **không đổi** · Làn U-008 (`.plans/lanes/wave32.toml`) · Ước 4-6 giờ · **Trên máy** (test ui chỉ đỏ trên Windows có thể xảy ra). **Điều kiện mở:** `git status --short` trống; chụp `snapshot`. Chạy một mình. **Đọc trước khi viết code:** `CLAUDE.md` (2, 4, 5, 6), skill `iwca-implementation`, `.plans/ui/session013_plan.md` (mẫu báo cáo), tệp mã nêu dưới đây.

## Nguồn gốc
Chủ dự án kiểm tay D-2 (08/11, chế độ web): cả 6 kịch bản chạy **đúng chức năng**. Phát hiện lỗi **thiết kế trải nghiệm** ở chế độ Hội thoại. Phiên này sửa thiết kế, không sửa chức năng sai. Chủ dự án đã duyệt toàn bộ thiết kế dưới đây (08/11).

## Dữ kiện đã kiểm trong mã (Orchestrator đọc 08/11)
- Hợp đồng đủ dữ liệu, **không đổi engine**: mỗi làn có `target_langs`; một câu chốt cho `display_item` `source_final` (ngôn ngữ nói) và `translation` cho từng đích. Với 2 ngôn ngữ, mỗi khung có 1 câu gốc + 1 bản dịch.
- `ui/src/logic/workflows/show_subtitles/services.ts` đã giữ `translations: Map<ngôn ngữ, chữ>` cho mỗi dòng ("a sentence can be translated into several") và `languageLabel`; chỉ `readLanguage` (đường `setReadLanguage`, `pending`) cắt xuống một bản dịch.
- Trường `read_language` của `user_settings` **còn trong hợp đồng**. Phải tiếp tục gửi/nhận đúng hình dạng khi lưu cài đặt (không có trường tùy chọn, quy ước 4), nhưng giao diện hội thoại **không còn dùng** nó.
- `SessionPage.tsx`: `LanguageChoice` (công tắc từng ngôn ngữ), `ListenStrip` (nút chọn lượt nghe, Space/1-9 qua `PageKeys` + `use_listen.ts`), `ReadLanguageChoice` (`use_read_language.ts`), `Panel id="subtitles"` + `SubtitleBoard`.
- `Disclosure.tsx` (kit) là `<details>`: mẫu nút "Nâng cao" của Cài đặt.

## Việc (làm theo thứ tự; mỗi bước xanh `npm run check` rồi mới sang bước sau)

### Bước 1 — Khóa Bắt đầu và dropdown Languages
1.1 **Nút Bắt đầu**: chủ dự án thấy nút còn bấm được khi chỉ chọn 1 ngôn ngữ ở Hội thoại (bấm không có gì xảy ra). Mã hiện có `disabled={... !canStart ...}` với `canStart = ... conversation.startable`. **Tìm nguyên nhân gốc** (`startable` đang là gì? kiểu `RecordButton` khi `disabled` có trông như bấm được?) bằng test tái hiện trước khi sửa. Sửa để: dưới 2 ngôn ngữ đã chọn thì nút **khóa thật** (thuộc tính `disabled`, nhìn thấy rõ là khóa). Không dùng thông báo nổi. Thêm một **dòng chữ cố định nhỏ** (`HintLine`) ngay dưới hàng điều khiển, chỉ hiện khi Hội thoại và đã chọn < 2: "Chọn ít nhất 2 ngôn ngữ" (khóa i18n mới, vi + en), và nối với nút bằng `aria-describedby` để người đọc màn hình biết lý do khóa.
1.2 **Dropdown Languages** (thay danh sách công tắc ở nhánh `conversation` của `LanguageChoice`). Thành phần kit **mới, chung, không có nghiệp vụ** (tên gợi ý `DropdownChecklist`, trong `ui/src/kit/components/`, theo quy ước kit hiện có: props thuần, CSS module, token màu):
- Nút gập với nhãn "Languages/Ngôn ngữ tham gia" + **tóm tắt đã chọn** (mã in hoa, tối đa 3 rồi "+N"; ví dụ "VI, EN"), `aria-expanded`, `aria-controls`; mũi tên xoay như `Disclosure`.
- Bấm thì thả xuống bảng chọn nhiều (`checkbox` có nhãn thật, mô tả `lockedReason` như `Switch` hiện nay, mục `locked` bị khóa). **Chiều cao tối đa cố định** (ví dụ ~ 6 hàng) với `overflow-y: auto` và `overscroll-behavior: contain`: cuộn trong danh sách **không cuộn trang**; thanh cuộn chỉ hiện khi dài. Người dùng chọn, chạm lại nút để thu gọn.
- Bàn phím: Enter/Space trên nút mở/đóng; Esc đóng và trả tiêu điểm về nút; bấm ra ngoài đóng; Tab đi vào các mục. **Lưu ý `listen_keys.ts`**: Space/1-9 là phím tắt chọn lượt nghe và bị bỏ qua khi tiêu điểm ở `[role="listbox"|"option"|"checkbox"...]`/`ACTIVATED_BY_SPACE`; kiểm hành vi này vẫn đúng khi bảng mở và khi đóng (phím tắt vẫn chạy khi tiêu điểm ngoài dropdown).
- Khóa cả nút khi `running || working` như `disabled` hiện tại. Chế độ Một chiều **không đổi** (hai `Select`).
- Test hành vi: mở/đóng bằng nút, Esc, bấm ngoài; chọn/bỏ chọn cập nhật tóm tắt; 12 ngôn ngữ giả thì hộp có thanh cuộn nội bộ (kiểm `max-height`/`overflow` qua style tính được hoặc thuộc tính dữ liệu); mục khóa không chọn được; tóm tắt "+N".

### Bước 2 — Khung phụ đề chung và gộp chọn lượt nghe
2.1 **Bỏ "Đọc phụ đề bằng"**: xóa `ReadLanguageChoice`, `use_read_language.ts`, khóa i18n `session.read.*` không còn dùng, và đường `readLanguage` chỉ phục vụ nó ở `show_subtitles` (`setReadLanguage`, `pending`, nhánh cắt bản dịch theo ngôn ngữ đọc) và `choose_session` (`readLanguageView`) **nếu không còn nơi nào gọi** (kiểm bằng tìm kiếm, nêu trong báo cáo). **Giữ** phần `manage_settings_ui` ghi/đọc trường `read_language` cho đúng hợp đồng (đi vòng khứ hồi, không có UI). Không để mã chết; không xóa test hợp đồng.
2.2 **Khung theo lượt nói** (chỉ ở phiên Hội thoại; phiên Một chiều **giữ nguyên** hiển thị v1 và tôn trọng `show_source_line`):
- Mỗi lượt nói là **một khung** (card) trong một dòng thời gian chung, thứ tự theo `startMs` như hiện nay (đổi làn ngay sau khi nói: câu cuối của làn cũ vẫn hiện đủ, đúng thứ tự: các test hiện có phải còn xanh).
- Trong khung: **câu gốc** ở trên (chữ to hơn câu dịch một cỡ, màu chữ chính của giao diện lấy từ token, **không phải màu đen cứng**, để nền tối vẫn đọc được; phần chữ tạm vẫn mờ như `SubtitleLine` hiện có), kèm **nhãn ngôn ngữ nói**; **câu dịch** ngay bên dưới, mỗi ngôn ngữ đích một dòng, chữ nhỏ hơn câu gốc, **mỗi ngôn ngữ một màu riêng** và **nhãn ngắn** (VI/EN...) bên cạnh để không chỉ dựa vào màu. Khung thiết kế cho **N-1 dòng dịch**; bản này thực tế chỉ có 1 dòng (hai ngôn ngữ). Khung chưa có bản dịch thì chỉ có câu gốc (bản dịch hiện ra khi đến), không chỗ giữ chỗ rỗng.
- Màu theo ngôn ngữ: bảng màu **ổn định** (cùng một ngôn ngữ luôn cùng một màu trong phiên, gán theo thứ tự ngôn ngữ của phiên), ít nhất 6 màu, định nghĩa thành token ở chủ đề sáng và tối. **Đạt độ tương phản ≥ 4,5:1** với nền khung ở cả hai chủ đề; thêm test tính tỉ lệ tương phản từ giá trị token (hàm thuần, không thư viện mới).
- Thay đổi ở logic tier: dòng của bảng nhìn (`SubtitleLineView`) có thêm danh sách bản dịch `{lang, label, text}` theo thứ tự ngôn ngữ của phiên thay cho `translation/translationLang` cho chế độ này (hoặc view riêng cho Hội thoại): chọn cách ít thay đổi nhất, nêu trong báo cáo. Đọc bản dịch từ `translations` đã có. `ReadingLog` (đọc cho trình đọc màn hình) nói câu chốt một lần gồm cả bản dịch.
2.3 **Gộp chọn lượt nghe vào cửa sổ Subtitles**: `ListenStrip` chuyển vào **đầu `Panel id="subtitles"`** (cố định phía trên vùng cuộn, không trôi theo cuộn), chỉ khi phiên Hội thoại đang chạy với ≥ 2 làn. Space/1-9 giữ nguyên hành vi (`PageKeys`, `use_listen.ts`, `lane_switched`, làn chờ nạp bị bỏ qua, trạng thái không làn nghe). Thanh này cũng cho thấy **làn nào đang nghe** rõ ràng. Xóa chỗ cũ ở `ControlStrip`.
2.4 Test: khung hiển thị gốc + dịch đúng thứ tự; hai ngôn ngữ nói luân phiên 10 lượt; câu của làn cũ vào sau khi đổi làn vẫn đúng thứ tự; phiên Một chiều không đổi (so ảnh chụp văn bản/DOM với v1); khung N-1 dòng với dữ liệu giả có 3 ngôn ngữ đích (chỉ test giao diện, không cần engine hỗ trợ).

### Bước 3 — Sao chép toàn bộ, chuỗi, tài liệu hướng dẫn, test
3.1 **Định dạng "Sao chép toàn bộ" cho Hội thoại** (câu chốt, theo thứ tự thời gian, các khung cách nhau một dòng trống):
```
[hh:mm:ss] <Ngôn ngữ nói>: <câu gốc>
→ <Ngôn ngữ đích>: <bản dịch>
→ <Ngôn ngữ đích 2>: <bản dịch>
```
Khung chưa có bản dịch thì chỉ dòng đầu. Phiên Một chiều **giữ nguyên** định dạng U-007a. Cập nhật `transcript_copy.test.ts`/`walkthrough_format.test.ts` cho định dạng mới (không nới khẳng định cũ của Một chiều).
3.2 **Chuỗi i18n** vi + en: khóa mới cho dropdown (tóm tắt, tên nút mở/đóng), dòng gợi ý tối thiểu 2 ngôn ngữ, nhãn khung; xóa khóa mồ côi; test so khóa/placeholder xanh; English theo văn phong U-007c ("recognized", "listening language").
3.3 **`walkthrough.yaml`** (hướng dẫn trong ứng dụng): cập nhật phần Hội thoại cho đúng giao diện mới nếu có nhắc "ngôn ngữ đọc/Đọc phụ đề bằng"; test hình dạng xanh.
3.4 Cài đặt "Hiện dòng gốc" (`show_source_line`) chỉ áp dụng Một chiều: nếu giao diện Cài đặt đang ngụ ý áp dụng cả Hội thoại thì **ghi vào báo cáo** (không tự đổi nhãn Cài đặt nếu phải đổi nghĩa; hỏi Orchestrator).

## Kiểm
`npm run check` **x3** xanh, mỗi lần lưu nhật ký thô `results/ui/u008_check_1.txt`, `_2.txt`, `_3.txt` (cuối mỗi tệp dòng tổng `Test Files / Tests`); `npm run build` xanh (nhật ký `results/ui/u008_build.txt`); quét URL ngoài và `localStorage` (không có); **phép cắn** mỗi bước 1-3 (cố ý phá, ít nhất một test đỏ, khôi phục), liệt kê trong báo cáo; `check_scope ... check` (chỉ `ui/**` và `results/ui/u008_*`). **Không** bắt buộc chạy engine thật; chủ dự án kiểm tay D-2 sau phiên. Mỗi tệp mã sửa có khối checkpoint (giao thức 07).

## Giao
`results/ui/u008_report.md`: kết luận một dòng; nguyên nhân thật của lỗi nút Bắt đầu (cũ → mới); danh sách tệp thêm/sửa/xóa (nêu mã đã xóa và bằng chứng không còn nơi gọi); lựa chọn thiết kế cho `SubtitleLineView`; bảng màu và tỉ lệ tương phản đo được; `npm run check` x3 (dòng tổng); phép cắn; `check_scope`; **chưa kiểm** (kể cả: chưa thử với engine thật, chưa nhìn bằng mắt ở chủ đề tối nếu không mở được trình duyệt). Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/` và tệp `results/` cũ. Không đổi hợp đồng, không thêm trường/điểm giao tiếp. Không `npm install` (dùng `npm ci`), không thêm thư viện, không `localStorage`. Không nới khẳng định của test hiện có. Không thêm nhánh riêng cho tình huống ứng dụng (cuộc họp...). Không sửa chế độ Một chiều.

## Dừng và báo khi
Cần trường/điểm giao tiếp ngoài hợp đồng; một khung không thể lấy bản dịch từ `translations` (dữ liệu thiếu); test hiện có của Space/đổi làn không thể giữ xanh mà không nới khẳng định.
