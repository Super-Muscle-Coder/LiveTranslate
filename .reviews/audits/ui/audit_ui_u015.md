# Audit U-015 — một cây phần tử, dòng thu gọn một hàng, vũ đạo Start/Stop

Ngày: 18/11/2026. Người audit: Orchestrator. Làn `wave54`. Kết luận: **Pass**, kèm hai việc tinh chỉnh nhỏ.

## Đã tự kiểm
- Phạm vi: chỉ `ui/**` và `results/ui/u015_*`; `use_config_peek.ts` và `u014_collapse.test.tsx` bị xóa đúng mục C.
- **Ảnh** (Orchestrator tự xem): hội thoại 1280×800 thu gọn: micro · thanh âm lượng · English 1 / Russian 2 / Vietnamese 3 · Stop **trên một hàng**, kích thước nút làn như khi chưa thu; một chiều: micro · thanh âm lượng · `VI → RU` · Stop; cửa sổ 800×700: Stop ở cuối hàng đầu, thanh âm lượng và nút làn xuống hàng nguyên khối. Vùng Phụ đề được thêm khoảng 130 px chiều dọc so với trạng thái đầy đủ.
- Không còn nút bung, không còn câu "Đang nghe".

## Lời khai
- `npm run check` ×3: 96 tệp, 1549 passed; build xanh; hai phép cắn đỏ.
- Đo khung hình trong Edge thật: 0 khung > 32 ms ở sáu chuyển động, dài nhất 20,6 ms (`u015_frames.json`).
- Thời lượng giữ đúng plan (không chỉnh ±20 %).
- Sự cố: `cp` ghi đè `SessionPage.tsx`, khôi phục từ `git show HEAD:` và áp lại; `check` đạt sau đó.

## Lệch / quyết định
- Không có `.webm` (Playwright cần ffmpeg, plan cấm cài): chấp nhận ba "phim" HTML phát lại khung; chủ dự án xem trực tiếp trên app.
- `prefers-reduced-motion` đổi ngay, không có lần mờ ≤ 100 ms: chấp nhận (plan cho phép tùy chọn).
- **Tinh chỉnh còn lại** (một phiên nhỏ, gộp với góp ý của chủ dự án): (1) giữ chỗ cố định cho dấu ◐ của nút làn đang nạp để hàng thu gọn không nhảy hai dòng rồi dồn lại ở 1280 px; (2) lúc Dừng, thanh âm lượng trượt ngang qua ô micro đang giãn trong ~100 ms: cho ô micro giãn sau khi FLIP xong hoặc cắt (`clip`) phần tràn.
- Ghi nhận ngoài phạm vi: vùng Phụ đề rỗng nền trắng trong chủ đề tối (có từ trước U-015) — chủ dự án xem có chủ ý không.

## Bổ sung 18/11 (góp ý thử tay lần hai)
- "Phình" khi Start ở Hội thoại: agent đo theo từng khung, xác nhận ở 1100×700 hàng thu gọn rớt hai dòng và vùng cuộn tràn 10 px trong ~110 ms; thêm nguyên nhân ô micro đang co đẩy nút làn. Sửa: dấu ◐ chiếm chỗ chữ số gợi ý phím (nút làn không đổi bề rộng), `scrollbar-gutter: stable`, cắt tràn khi đang chuyển. Đo lại: `clientWidth` không đổi, không thanh cuộn chớp, 0 khung > 32 ms (dài nhất 21 ms). Dồn bề ngang chỉ suy ra (Edge headless dùng thanh cuộn chồng).
- Thanh âm lượng giãn lấp chỗ trống; `clip-path` thay `scaleX` (lý do: vạch 4 px méo) — chấp nhận. Giá: khoảng cách hàng thu gọn md → sm, vạch co tới 2 px.
- Chồng lúc Dừng: hết (ô micro giãn trong dòng chảy).
- `check` ×3: 1556 passed; 7 test mới; một phép cắn đỏ.
- **Orchestrator xem ảnh**: Hội thoại 1280×800 một hàng gọn. Một chiều: thanh âm lượng giãn ~480 px với vạch cố định và **khoảng cách giữa vạch rất thưa** (trông như hàng chấm rời). `scrollbar-gutter: stable` để lại một dải trống ~15 px bên phải ngay cả khi không có thanh cuộn (lề phải rộng hơn lề trái). Hai điểm thẩm mỹ này để chủ dự án quyết.

## Bổ sung lần ba và bốn (18/11)
- Phình ngang khi Start: agent đo chỉ đích danh thanh âm lượng (vượt cạnh phải tới 179,9 px, tràn 140 px trong 2-5 khung) do bề rộng mới có ngay trong lúc FLIP. Sửa theo nguyên tắc chỉ `transform`/`opacity`/`grid-template-rows`; đo lại: `scrollWidth` ≤ `clientWidth` mọi khung, 0 phần tử vượt cạnh phải, 0 khung > 32 ms (dài nhất 28 ms). Lề nghỉ 40 | 40 px (bỏ `scrollbar-gutter` thường trực).
- Bỏ thanh âm lượng giãn. Hàng thu gọn hai cụm (mức B, chủ dự án chọn): trái micro · thanh âm lượng; phải cặp ngôn ngữ hoặc nút làn · chip `● hh:mm:ss` · Stop. Giờ bắt đầu dựng từ `session_id` (`formats.id`), không đổi hợp đồng; `SessionView.sessionId` thêm ở layer ui.
- Nút làn trong dòng thu gọn hiện mã viết hoa từ dữ liệu (`EN 1`, `RU 2`, `VI 3`), tên đầy đủ ở `aria-label` và `title`. **Orchestrator xem ảnh**: Hội thoại 1280×800 đúng một dòng, chip chạy (`00:00:01`).
- `check` ×3: 1571 passed; build xanh. Một lần `main_u007b` quá hạn 5 s khi máy bận (test chậm, việc D).
- Chưa kiểm: thanh cuộn cổ điển thật, `.webm`, máy tối thiểu.

## Bổ sung lần năm (18/11)
- Thanh cuộn xô trang khi Stop: gốc là chiều cao tối thiểu của vùng Phụ đề 24 rem (384 px); đo ở khung nhìn thấp như cửa sổ thật (1280×650: tràn 8 px ở trạng thái đầy đủ). Hạ xuống 12 rem qua token `--size-panel-min`; Phụ đề lấp phần còn lại, cuộn bên trong. Đo lại 6 cỡ (gồm zoom 110 % giả lập): không thanh cuộn dọc ở cả hai trạng thái, `clientWidth` không đổi, 0 tràn ngang, khung dài nhất 13,9 ms.
- Thanh âm lượng +30 % qua token (124 → 161 px, giữ 16 vạch). Để ba làn vẫn một hàng, đệm ngang nút làn lg → md (ngoài yêu cầu, chủ dự án xem). Một chiều ở 1100×700 nay xuống hai dòng (trước một).
- **Orchestrator xem ảnh**: Hội thoại 1280×800 một hàng, thanh âm lượng dài hơn rõ, nút làn gọn.
- `check` ×3: 1573 passed; build xanh.
