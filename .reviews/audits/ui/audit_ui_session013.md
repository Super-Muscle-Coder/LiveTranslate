# Audit U-007c (trên máy) — Orchestrator, 07/11/2026

Kết luận: **Đạt.** Bốn việc làm đúng plan; phạm vi sạch (16 tệp mã/test trong `ui/**`, 4 tệp `results/ui/u007c_*`; `check_scope` ok, 19 tệp).

## Đã đối chiếu (đọc toàn bộ diff mã sản phẩm; chưa tự chạy lại vì phiên chạy trên máy chủ dự án)
1. Nút "Mở trang Gói ngôn ngữ": `goTo(PAGE_KEYS.settings, PAGE_SECTIONS.settingsAdvanced)`; `app_root` mang `requestedSection` (kể cả qua hộp thoại rời trang chưa lưu), `Disclosure` nhận `defaultOpen`, Cài đặt mở sẵn Nâng cao khi được yêu cầu; vào từ menu thì vẫn đóng. Điều kiện hiện nút đổi từ `isEnabled(packs)` sang `isEnabled(settings)` (hợp lý vì trang Gói đã tắt). Test đi từ trang Mở phiên tới Cài đặt, đúng `GET /packs`, và test ngược (có gói thì không hiện).
2. Test Space: nguyên nhân gốc thuyết phục — `PageKeys` gắn nghe phím trong `useEffect` (thụ động) nên phím bắn ngay khi nút lên màn hình có thể tới trước listener; sửa ở MÃ bằng `useLayoutEffect` (hai chỗ), không đổi khẳng định. Tái hiện 9/1680 (0,5%) trước, 0/3360 sau: đủ mạnh về thống kê (kỳ vọng ~18 nếu không sửa). Đây là lỗi thật có thể làm mất một lần nhấn Space ngay sau khi vào trang; người dùng thật hiếm gặp.
3. English: 12 chuỗi theo đúng bảng plan; "recognised" → "recognized" kể cả chuỗi cũ; `texts_vi.ts` không đổi.
4. Số nhiều: cú pháp `{n|một|nhiều}` trong `fillParams`, chỉ English dùng (4 chuỗi), test 0/1/2; cách ít thay đổi nhất, chấp nhận.

## Điều kiện
Chủ dự án chạy `npm run check` một lần và `npm run build` trên Windows trước khi commit (nhật ký thô của 3 lần agent chạy không nằm trong `results/`; cùng khuyết điểm như E-016, nhắc agent lần sau lưu nhật ký). Mục tiêu: 85 tệp, 1449 test.

## Chưa kiểm
Luồng Phiên → Cài đặt → Nâng cao chỉ chạy trên jsdom với engine giả (không cuộn tới mục Nâng cao khi mở); trình duyệt thật/engine thật; chủ dự án đọc lại 12 chuỗi English đã chỉnh.
