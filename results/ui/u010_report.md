# U-010 — báo cáo

**Kết luận:** xong trong phạm vi ui, không cần dữ liệu mới từ engine; bảng phụ đề nạp lại trang theo lựa chọn đã lưu, nhãn đổi chữ. Chưa kiểm với engine thật.

## Đối chiếu dữ kiện của plan
Đúng với mã thật: `use_board_mode.ts` chỉ gọi khi `running`; `conversation = false` khởi đầu; `choose_session/services.ts` dòng 591-598 **có** ghi `sessionMode` và `conversationLanguages` trong `start()` (lúc bắt đầu phiên, không chỉ lúc chỉnh trang). Không có chỗ lệch.

## Quy tắc cuối cùng
Khi không có phiên chạy, cài đặt đã đọc xong (ok hoặc lỗi) và bảng có ≥ 1 dòng, màn hình gọi `showSubtitles.restoreConversation(savedMode, savedLanguages)` (savedMode = null khi cài đặt đọc lỗi). Bảng là hội thoại khi: savedMode = `conversation`, có ít nhất một ngôn ngữ nói trên bảng, và **mọi** ngôn ngữ nói đều nằm trong `conversation_languages`. Ngược lại: Một chiều. Logic ở `show_subtitles/services.ts` (dùng chung `applyConversation` với `setConversation`); hook màn hình chỉ gọi.

**Giới hạn:** lựa chọn lưu là lần gần nhất ở trang Mở phiên. Đổi chế độ ở đó sau khi phiên kết thúc rồi nạp lại → bảng theo lựa chọn mới. Hội thoại mà ngôn ngữ nói đều nằm trong danh sách lưu nhưng chỉ một ngôn ngữ từng nói vẫn ra thẻ (danh sách lưu chứa nó). Không thấy luồng thật nào khác bị đoán sai.

## Tệp
Sửa: `show_subtitles/services.ts`, `routers.ts`, `screens/pages/session/use_board_mode.ts`, `SessionPage.tsx`, `session/tests/support.tsx` (thêm fake `restoreConversation`), `texts_vi.ts`, `texts_en.ts`, `settings/tests/page.test.tsx` (chỉ đổi chuỗi nhãn), `settings/walkthrough.yaml` (đổi chuỗi nhãn).
Thêm: `show_subtitles/tests/restore_u010.test.ts` (7), `session/tests/u010_reload.test.tsx` (5), `shared/tests/label_u010.test.ts` (1). Không xóa tệp. Nhãn: vi "Hiện câu gốc (một chiều)", en "Show the original sentence (one-way)", khóa giữ nguyên, hành vi công tắc không đổi.

## Kiểm
- `npm run check` x3: mỗi lần exit 0, **93 tệp, 1508 passed** (trước đó 1495; +13). Nhật ký: `u010_check_1..3.txt`. `npm run build` exit 0: `u010_build.txt`.
- `localStorage`: tôi không thêm; các chỗ nhắc còn lại là mã cũ.
- Phép cắn (đã khôi phục sau mỗi phép): bỏ điều kiện "mọi ngôn ngữ trong danh sách" → test (iv) đỏ; bỏ điều kiện `conversation` → (ii) đỏ; nhãn vi về cũ → 3 test đỏ; hook không gọi `restoreConversation` → 3 test đỏ.
- `check_scope.py --lanes-file .plans/lanes/wave35.toml check`: `ok: true`, U-010 16 tệp, ngoài làn 0.

## Chưa kiểm
Nạp lại trang thật với engine thật (chủ dự án nhìn); chủ đề sáng/tối; bản English của nhãn mới trên màn hình.
