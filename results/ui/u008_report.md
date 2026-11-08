# U-008 — Báo cáo (ui, trên máy, 08/11/2026)

**Kết luận:** ĐẠT về mã và test tự động (`npm run check` x3 xanh, build xanh, check_scope sạch); **chưa nhìn bằng mắt, chưa thử với engine thật**.

## Nguyên nhân thật của lỗi nút Bắt đầu
- Cũ: logic đúng (`startable` false khi < 2 ngôn ngữ, nút có `disabled`; test u007a đã khẳng định). Lỗi là **RecordButton không có kiểu cho trạng thái khóa** (`.idle` luôn xanh, con trỏ pointer), nên nút khóa trông như bấm được.
- Tái hiện trước khi sửa: `ui/src/tests/u008_start_locked.test.tsx` đỏ 2/3.
- Mới: `.idle:disabled` (xám, chữ mờ, `not-allowed`), hover không sáng khi khóa; thêm `HintLine` "Chọn ít nhất 2 ngôn ngữ" nối nút bằng `aria-describedby`.

## Tệp
- **Thêm:** kit `DropdownChecklist`, `TurnCard`, `SubtitleLine/Chunked.tsx` (tách ra, dùng chung); `session/language_summary.ts`, `use_board_mode.ts`; test `u008_*`, `kit_components_u008`, `u008_board`, `u008_start`.
- **Sửa:** RecordButton (+`describedBy`), HintLine (+`id`), Panel (+`toolbar`), SubtitleLine (bỏ `pending`), tokens (6 màu ngôn ngữ x 4 phạm vi chủ đề), `show_subtitles` (entities/services/routers/configs), `choose_session`, SessionPage, SubtitleBoard, i18n vi+en, walkthrough (thêm S15), các test cũ chuyển công tắc → hộp kiểm (không nới khẳng định).
- **Xóa:** `use_read_language.ts`, `ReadLanguageChoice`, `u007b_read.test.tsx`, `readLanguageView`/`ReadLanguageView` (choose_session) và test của nó, `setReadLanguage`/`readLanguage`/`pending` (show_subtitles), khóa `session.read.label`, `subtitles.pending`.
- **Bằng chứng không còn nơi gọi:** Grep `readLanguage|ReadLanguage` ngoài `manage_settings_ui` không còn kết quả. **Giữ** `manage_settings_ui.setReadLanguage` và trường `read_language` (đúng hợp đồng, vòng khứ hồi); hàm này hiện **không còn chỗ gọi trong UI** — hỏi Orchestrator có xóa không.

## Lựa chọn thiết kế `SubtitleLineView`
Thêm `spokenLabel` và `translationRows[{lang,label,tag,text,order}]` (bỏ `pending`), giữ `translation/translationLang` cho Một chiều; `SubtitleBoardView.conversation`. Màn hình gọi `showSubtitles.setConversation(sessionLanguages)` (hook `use_board_mode`) khi phiên chạy: ≥ 2 ngôn ngữ = thẻ, ngược lại = bảng v1. Cờ giữ nguyên sau khi phiên kết thúc. `order` = vị trí ngôn ngữ trong danh sách của phiên (thứ tự làn) → màu ổn định.

## Bảng màu và tương phản (tính từ token, nền thẻ `--color-surface-raised`)
Tối: #7bb0ff 7,88 · #5fd39a 9,35 · #ffb074 9,72 · #e0a3ff 9,01 · #ff9fbd 9,08 · #e8d86a 12,0.
Sáng: #0b4f9c 8,04 · #1b5e20 7,87 · #8a4b00 6,80 · #7b2fa0 7,62 · #a3174f 7,52 · #5c5300 7,80. Test `u008_language_colors.test.ts` kiểm ≥ 4,5 trên thẻ và nền bảng ở 4 phạm vi chủ đề; câu gốc dùng `--color-text`.

## `npm run check` x3 (log thô `results/ui/u008_check_{1,2,3}.txt`, build `u008_build.txt`)
Mỗi lần: `Test Files 89 passed (89)`, `Tests 1482 passed (1482)` (trước phiên 1435). Build: built in 2,04 s.

## Phép cắn (đều đỏ, đã khôi phục)
B1: bỏ CSS khóa (đỏ trước khi sửa) · hint không hiện (3 đỏ) · Start không mô tả (1) · Start không khóa dưới 2 (3) · Esc không đóng (1) · bỏ overscroll contain (1) · B2: bảng không biết hội thoại (7) · bỏ toolbar (16) · mất khe màu (3) · bỏ sắp xếp hàng (2) · hook luôn gửi [] (3) · đổi dấu → trong sao chép (3) · B3: thiếu khóa en (2) · khóa mồ côi (3) · walkthrough sai format (1).

## Ghi chú theo plan
- 3.4: cài đặt "Hiện câu gốc" chỉ áp dụng Một chiều; thẻ hội thoại luôn hiện cả gốc và dịch. Nhãn Cài đặt **không đổi** — hỏi Orchestrator.
- Dropdown: kit cấm `document`, nên đóng khi ra ngoài bằng `onBlur` (root `tabIndex=-1`) thay vì nghe click toàn trang.
- Chưa có mục Hội thoại trong walkthrough cũ (không nhắc "ngôn ngữ đọc"); tôi thêm S15 cho lần kiểm D-2 lại.

## Quét
Không URL ngoài hay `localStorage` trong tệp mới/sửa (không-test). `check_scope`: `ok: true`, 46 tệp, chỉ `ui/**` và `results/ui/u008_*`.

## Chưa kiểm
Chưa chạy với engine thật; chưa nhìn bằng mắt ở chủ đề tối/sáng (màu mới chỉ qua tính tương phản); thanh cuộn nội bộ của dropdown chỉ kiểm qua CSS, jsdom không đo bố cục; nạp lại trang **sau khi** phiên hội thoại kết thúc sẽ hiện bảng Một chiều (không còn thông tin phiên để biết là hội thoại); test jsdom không mô phỏng được click lên ô khóa. Không `git add/commit/push`.
