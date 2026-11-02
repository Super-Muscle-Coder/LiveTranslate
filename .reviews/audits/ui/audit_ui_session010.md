# Audit phiên 010 — ui (U-006e: gỡ cửa sổ phụ đề lớn, đo máy ngầm, đọc lại và sao chép cả phiên)

Orchestrator · 02/11/2026 · Đối chiếu `.plans/ui/session010_plan.md` bản 2.0, `results/ui/u006e_report.md`, hợp đồng 1.3.0.

**Kết luận: Đạt.** Một lỗi ổn định của chính bộ test được phát hiện lúc audit (mục 2) và đã sửa trong phiên; không còn điều kiện mở.

## 1. Tự chạy lại

| Việc | Báo cáo | Kết quả tôi nhận |
|---|---|---|
| `npm run check` | 74 tệp, 1289 test ×3 | chủ dự án chạy 13:16: **1289 passed** (lần 1); lần 2 (13:17) **2 đỏ**, xem mục 2; sau sửa: front 13:21 và bị che 13:27 đều **74 tệp, 1289 passed** |
| Mốc đầu | 1327, 8 đỏ có chủ đích | khớp (các test ghim hợp đồng 1.2.0, đổi thành 1.3.0) |
| `npm run build` | xanh | chủ dự án chạy (`ui/dist` mới 13:32, `index-BgLyJFws.js` khác bản `bd4bcd5`); kích thước `dist` báo 433 → 421 KB |
| `check_scope` | ok, U-006e 81 tệp | chủ dự án chạy lại trước commit (mục 5) |

## 2. Phát hiện lúc audit: test phụ thuộc cửa sổ nào ở phía trước

Chủ dự án chạy `npm run check` hai lần liền; lần hai chuyển sang Edge (cmd bị che) thì **2 test quá giờ 5000 ms** và đỏ. Chẩn đoán: Windows hạ tốc độ CPU tiến trình trong cửa sổ bị che (cùng cơ chế E-009d/e), không phải lỗi sản phẩm.

| Test (3000 dòng trong jsdom) | Ở phía trước | Bị che |
|---|---|---|
| `subtitle_board`: "five tentative updates…" | 3575 ms | 12693 ms |
| `u006e`: "(g) 3000 lines are all in the panel…" | 3987 ms | 8697 ms |

Agent thêm hằng số có tên `HEAVY_TEST_TIMEOUT_MS = 60_000` (`ui/src/tests/heavy_test_timeout.ts`), gắn đúng hai test; câu khẳng định, số 3000 dòng và `testTimeout` toàn cục **không đổi** (đúng điều cấm 11: đổi giới hạn thời gian theo khối lượng, không nới điều khẳng định). Sau sửa cả hai trạng thái đều xanh, hai test dùng ≤ 21% giới hạn khi bị che. Các test khác của phiên đều dưới 1 s.

## 3. Đối chiếu mã (đọc `git diff` và tìm chuỗi)

- **Gỡ cửa sổ phụ đề:** không còn nút, `WindowNotice`, `WindowOpener`, trang `subtitles_only`, nhánh `view=subtitles_only`; tìm chuỗi trong `src` chỉ còn nhãn Cài đặt "Màu cửa sổ phụ đề" (N-3). Khóa lạ ở fragment bị bỏ qua, có test (phép cắn f).
- **Đo máy ngầm:** không còn trang `machine_check`, `setTier`, `adviceTexts`; `check_machine_ui` thu gọn. Bắt đầu lúc đang đo → chờ, tự bắt đầu khi xong; đổi micro/chiều dịch hoặc bấm lại → hủy; đo hỏng → thử lại một lần lúc Bắt đầu rồi mới hiện thẻ "Thiếu tệp của ứng dụng. Hãy cài lại Live Translate.".
- **Đọc lại cả phiên:** `connect_engine.openSocket` gọi `getTranscript` **trước** khi mở luồng, mở với đúng `last_seq` của bản chụp; nếu kết nối bị thay trong lúc chờ thì bỏ kết quả; nạp lỗi thì mở luồng như cũ. Trần 20000 dòng. "Xóa phụ đề" nhớ theo `session_id` trong `sessionStorage` (quy ước 12 giữ nguyên).
- **Sao chép:** `createClipboard` dùng `navigator.clipboard`, dự phòng `execCommand`; sửa `eslint.config.js` chỉ để cho phép `navigator` ở đúng `scaffold_ui/adapters.ts` (N-5, chấp nhận).
- **Hiệu năng (trình duyệt thật, 3000 câu, chữ tạm 5/giây × 30 s):** khung > 100 ms từ 28 xuống 0; p99 136 → 66,6 ms.
- **Phép cắn:** (a)–(l) và 7 phép bổ sung, 19/19 bị bắt.

## 4. Quan sát thật (chủ dự án, engine thật + giao diện thật, 13:41)

Phần đo máy và nút mở cửa sổ phụ đề **biến mất khỏi giao diện**; F5 giữ đủ phụ đề; Dừng giữ nội dung; Sao chép, Xóa phụ đề, phiên mới đều đúng. "Rất ổn, đúng ý tôi muốn."

## 5. Nhận xét và tồn đọng

| # | Nội dung | Mức | Xử lý |
|---|---|---|---|
| N-1 | Lúc chờ đo máy, nút hiện chữ "Dừng" (chữ sẵn có của trạng thái `starting`) | thấp | chấp nhận; sửa nếu thử tay thấy khó hiểu |
| N-2 | Chưa thử trên 20000 dòng; chưa thử sao chép trong WebView2 | thấp | chưa kiểm, thử trên bản đóng gói |
| N-3 | Cài đặt còn nhãn "Màu cửa sổ phụ đề" dù không còn cửa sổ riêng | thấp | đổi thành "Màu khung phụ đề" ở lần dọn câu chữ sau |
| N-4 | `GuideBlock` và test xóa (mã chết sau khi gỡ) | — | đúng; ghi trong bảng cũ → mới của báo cáo |
| N-5 | Bộ test có hai test chạy 3-4 s ở phía trước | thấp | giới hạn 60 s; nếu máy CI chậm hơn nữa, hạ khối lượng trước khi tăng giới hạn |
| N-6 | `check_scope` chưa tự chạy (máy tôi không có Python 3.11) | — | chủ dự án chạy trước khi commit |

## 6. Chưa kiểm

Bản đóng gói (sao chép trong WebView2, đo máy lần đầu sau cài, Bắt đầu sớm lúc đo); chữ 150%; Edge thật. Chủ dự án thử trên bản dựng mới.

## 7. Việc kế

Commit `CAC:` (engine, ui, results) rồi `OAC:` (audit, roadmap, CLAUDE.md); dựng `--release`, smoke, thử tay; nếu đạt thì phát hành 1.0.0.
