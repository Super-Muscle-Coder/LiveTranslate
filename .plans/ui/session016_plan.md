# Plan phiên 016 — ui, TRÊN MÁY (U-010: bảng phụ đề đúng khung hội thoại sau khi nạp lại trang; nhãn "Hiện câu gốc")

Mã: U-010 (chặng 0 của v3) · Soạn: Orchestrator, 09/11/2026 · Bản 1.0 · Hợp đồng 2.0.0, **không đổi** · Làn U-010 (`.plans/lanes/wave35.toml`) · Ước 2-3 giờ · Trên máy.
**Điều kiện mở:** `git status --short` trống; chụp `check_scope.py --lanes-file .plans\lanes\wave35.toml snapshot`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6), skill `iwca-implementation`, `.plans/ui/session015_plan.md` (mẫu báo cáo), `.plans/v3_scope.md` mục 5.

## Làn và phạm vi ghi
- **Làn:** U-010 · **Làn song song:** S-011 (scripts: chỉ thêm ghi chú đầu `scripts/survey/convert_ct2.py`; bạn **không đọc, không sửa**).
- **Được ghi:** `ui/**`, `results/ui/u010_*`. Mọi nơi khác chỉ đọc.
- Luật L1-L10 của `.plans/lanes.md` mục 2 áp dụng. Không `git add/commit/push`; không giết tiến trình theo mẫu tên.

## Nguồn gốc (tồn đọng v2, `CLAUDE.md` mục 7)
1. Nạp lại trang sau khi một phiên **hội thoại** đã kết thúc: bảng phụ đề hiện kiểu **Một chiều** thay vì khung hội thoại (thẻ theo lượt).
2. Nhãn Cài đặt "Hiện câu gốc" chỉ có tác dụng ở Một chiều, nhưng nhãn không nói vậy.

## Dữ kiện đã đọc trong mã (09/11) — đối chiếu lại trước khi sửa
- `ui/src/screens/pages/session/use_board_mode.ts`: gọi `showSubtitles.setConversation(languages)` **chỉ khi** `session.running` (dòng `if (!running) return`). Cờ `conversation` của bảng khởi đầu là `false` (`logic/workflows/show_subtitles/services.ts`, `let conversation = false`). Sau khi nạp lại trang, `connect_engine` đọc `GET /subtitles/transcript` và các dòng hiện lên, nhưng không ai báo cho bảng đây là hội thoại → bảng Một chiều.
- Engine: `GET /session/current` trả `current: null` khi phiên đã kết thúc (`engine/workflows/translate_live/services.py` xóa `_current`), nên trang không biết các làn của phiên đã kết thúc. `session_transcript` (data_schema 2.0.0 dòng 341) không có danh sách làn; mỗi bản tin có `lane_id` và ngôn ngữ.
- `user_settings.session_mode` và `conversation_languages` lưu **lựa chọn gần nhất ở trang Mở phiên** (data_schema dòng 302); `choose_session/services.ts` (quanh dòng 594) ghi chúng khi bắt đầu phiên. **Đối chiếu**: có thật được ghi lúc bắt đầu phiên hay chỉ lúc chỉnh trang không?
- `screens/shared/SubtitleBoard.tsx`: `conversation` → `BoardTurn` (luôn hiện cả câu gốc và bản dịch, bỏ qua "Hiện câu gốc"); Một chiều → `BoardLine` theo `showSourceLine`. `ReadLine` (nhật ký đọc) theo cùng quy tắc.
- Nhãn: `logic/shared/i18n/texts_en.ts` dòng `settings.show_source` = "Show the original sentence"; `texts_vi.ts` = "Hiện câu gốc".

## Việc cần làm, theo thứ tự
1. **Sửa 1 (nạp lại trang).** Quy tắc đề nghị: bảng là hội thoại khi **(a)** phiên đang chạy với ≥ 2 lựa chọn nghe (như hiện nay), hoặc **(b)** không có phiên đang chạy, bảng có ít nhất một dòng, cài đặt đã lưu có `session_mode === 'conversation'` và mọi ngôn ngữ nói trong các dòng của bảng đều nằm trong `conversation_languages`. Cài đặt đọc lỗi → bảng Một chiều như hiện nay (không giả định). Đặt logic ở `logic/` (workflow thích hợp, không viết trong màn hình), màn hình chỉ gọi. **Không** `localStorage`, **không** thêm trường cài đặt, **không** đổi hợp đồng. Bạn được đề xuất quy tắc đơn giản hơn nếu chứng minh được nó đúng cho các luồng thật; nêu quyết định và giới hạn trong báo cáo.
   - Giới hạn đã biết cần ghi: người dùng đổi chế độ ở trang Mở phiên **sau khi** phiên kết thúc rồi mới nạp lại trang thì bảng theo lựa chọn đã lưu mới. Nếu ngoài giới hạn này bạn thấy một luồng thật mà quy tắc đoán sai (ví dụ hội thoại chỉ có một ngôn ngữ từng nói), ghi vào báo cáo.
   - **Dừng và báo** nếu không thể làm đúng cho luồng chính (hội thoại kết thúc → nạp lại) mà không có thêm dữ liệu từ engine. Khi đó chỉ báo; Orchestrator sẽ đề xuất mở rộng hợp đồng (ví dụ `session_transcript` thêm `lanes`).
2. **Sửa 2 (nhãn).** Đổi chữ nhãn, **không đổi hành vi** của công tắc: en "Show the original sentence (one-way)"; vi "Hiện câu gốc (một chiều)". Giữ khóa `settings.show_source`. Cập nhật mọi test hay ảnh chụp có chữ cũ (không nới khẳng định, chỉ đổi chuỗi).
3. **Test** (jsdom): (i) hội thoại đã kết thúc + cài đặt `conversation` + dòng có ngôn ngữ trong danh sách → bảng thẻ sau khi "nạp lại" (dựng lại logic với transcript và phiên không chạy); (ii) Một chiều đã kết thúc + cài đặt `one_way` → bảng Một chiều; (iii) cài đặt không đọc được → Một chiều; (iv) ngôn ngữ của dòng ngoài `conversation_languages` → Một chiều; (v) phiên đang chạy hội thoại: như cũ (U-008); (vi) khóa i18n vi/en cân và nhãn mới đúng. Các test hiện có còn xanh, không nới.

## Kiểm
`npm run check` **x3**, nhật ký thô `results/ui/u010_check_1..3.txt`; `npm run build` → `results/ui/u010_build.txt`; quét `localStorage` (không); **phép cắn** mỗi nhóm hành vi (phá quy tắc (b) → ít nhất một test đỏ; đổi nhãn về cũ → test đỏ; khôi phục); `check_scope.py --lanes-file .plans\lanes\wave35.toml check`. Khối checkpoint ở mọi tệp mã sửa.

## Giao
`results/ui/u010_report.md`: kết luận một dòng; quy tắc cuối cùng và giới hạn; tệp thêm/sửa/xóa; `npm run check` x3 (dòng tổng); phép cắn; `check_scope`; **chưa kiểm** (nạp lại trang thật với engine thật: chủ dự án nhìn; chủ đề sáng/tối). Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/` và tệp `results/` cũ. Không đổi hợp đồng, không thêm trường cài đặt, không `localStorage`, không thư viện mới, không đổi bố cục hay thêm chữ ngoài nhãn đã nêu (giao diện tối giản, ít chữ). Không nới test.

## Dừng và báo khi
Không thể làm đúng luồng chính nếu không có dữ liệu mới từ engine; một test hiện có không giữ xanh được mà không nới khẳng định; thấy cần ghi ngoài `allow`.
