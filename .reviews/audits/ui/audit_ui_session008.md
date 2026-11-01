# Audit U-006c (ui session 008) — 01/11/2026

**Kết luận cuối (21:56): Đạt.** Các điều kiện C-1, C-2, C-3 đã đóng trong cùng phiên coding sau hai vòng vá (V1-V7). Bản đầu (20:45) là Đạt có điều kiện; mục 6 ghi lại diễn biến.

## 1. Tự chạy lại (chủ dự án chạy, Orchestrator đọc kết quả thô)
- `npm run check` ×3: 72 tệp / 1274 test, xanh cả ba (mốc đầu phiên 67 / 1177).
- `npm run build`: xanh; JS 396,87 kB, CSS 40,75 kB. Quét URL trong `dist`: chỉ namespace w3.org (MathML, xlink, svg, xml) và `react.dev/errors/`.
- `check_scope` wave20: `ok: true`, U-006c 61 tệp (báo cáo ghi 60; lệch do tệp báo cáo thêm sau, không ảnh hưởng), `outside_lanes`/`forbidden`/`ambiguous`/`orchestrator_zone` rỗng.

## 2. Kiểm bằng engine thật (trình duyệt, chế độ web, micro thật, chiều Anh → Việt)
- Nút Bắt đầu: `idle` → `starting` (vòng quay, khóa) → `listening` (ô vuông đỏ nhạt, tên "Dừng") → `idle` sau khi dừng. Đúng bảng trạng thái của plan (Việc 2).
- Phụ đề thật hiện đủ gốc + dịch; vùng `role="log"` chỉ chứa câu đã chốt; các dòng hiển thị `aria-hidden`. Dừng phiên: không còn chữ nào ngoài tên điều khiển (Micro mặc định…, Thử micro, chiều dịch, Bắt đầu, Phụ đề). Điều kiện C-1 của audit U-006b **đã đóng** (không còn "câu đã chốt").
- "Đang chạy: …" chỉ nằm trong vùng chữ-ẩn (`lt-visually-hidden`, 1×1 px).
- Bảng rỗng chỉ có biểu tượng; không còn câu hướng dẫn.
- Cài đặt: chữ hiển thị chỉ gồm tên và một dòng "Hỗ trợ"; nhóm màu chỉ biểu tượng; ở 900 px các thẻ xếp dọc đúng.
- Lớp phủ mất kết nối (dừng engine bằng Ctrl+C): hiện ngay, đúng bản rút gọn ("Ứng dụng đang gặp sự cố" / "Đang thử kết nối lại." / "Thử lại ngay"), phần nền `inert`; Tab đưa tiêu điểm vào nút trong hộp thoại.

## 3. Điều kiện
- **C-1.** Khung "Xem trước" ở cỡ chữ 100% bị cắt, chỉ thấy dòng đầu "Xin chào các bạn." và phải cuộn trong khung mới thấy bản dịch. Xem trước phải cho thấy **cả hai dòng** ở cỡ mặc định (cỡ lớn hơn thì cuộn được). Đã cuộn thay vì bẻ chữ là đúng, nhưng chiều cao khung quá thấp.
- **C-2.** Thông báo mức cảnh báo ngoài micro không còn hiện (`audio_dropped`, `mt_fallback_active`, `partials_paused_overload`, `low_quality_microphone`). Riêng **`low_quality_microphone`** có hành động cho người dùng (đổi micro) nên theo S2(c) của plan phải hiện một dòng ngắn có biểu tượng. Ba mã còn lại giữ ẩn được (hai mã chưa phát ở bản đầu; `audio_dropped` ghi nhận để rà soát). *Chủ dự án quyết cuối cùng; nếu quyết ẩn thì ghi lại và đóng điều kiện.*

## 4. Ghi nhận không chặn
- Bằng chứng phép cắn chỉ là số test đỏ (a-i đều ≥ 2), không có tên test, công cụ chạy ở ngoài kho. Chấp nhận có điều kiện; không đủ để Orchestrator tái hiện. Phiên sau nên đưa công cụ chạy phép cắn vào `results/` hoặc trích tên test.
- Lúc lớp phủ vừa hiện, `document.activeElement` là `BODY` chứ chưa phải nút (chưa loại trừ do cửa sổ chưa có tiêu điểm khi tôi kiểm); sau một lần Tab tiêu điểm vào đúng nút. Kiểm lại trên bản dựng thật.
- Mã chết cho đợt rà soát mã: `EmptyNote`, `levelText` của `ProbeView`, `Button` biến thể `iconOnly`, `AlertDialog.progressText`, `lostConnection.trying`, `StatusBadge`/`BoardStatus` (chỉ còn cửa sổ phụ đề).
- Hạn chế đã biết: "không có tiếng" chỉ đổi khi engine phát `mic_silent`/`mic_lost`. Thanh trong phiên là chỉ báo có tiếng nói, không phải mức to nhỏ (cần hợp đồng 1.3.0 + engine nếu muốn mức thật).

## 5. Chưa kiểm
Hoạt ảnh trong WebView2 và trên máy CPU yếu; thanh chỉ báo bằng mắt với giọng thật (tôi chỉ kiểm trạng thái và nội dung, không đo chuyển động); hộp thoại lưu tệp Windows; ngủ/thức với E-011; nhìn ở 1920; bản dựng `--release`.

## 6. Vòng vá và kiểm lại (cùng phiên coding, 21:00-21:56)
- **Vòng 1 (V1-V4).** `check` ×3 xanh (72 tệp / 1287), cây sạch (`git status`). Kiểm thật phát hiện: (a) V1 làm **mất nền theo chủ đề** của khung xem trước (chữ tối rgb(23,32,42) trên nền tối rgb(15,17,21) ở "Sáng", dòng dịch gần như vô hình); (b) V4 chưa vá được (`activeElement` còn là `BODY` sau 1 s). Test jsdom của agent không bắt được cả hai.
- **Vòng 2 (V5-V7).** Giữ nền chủ đề, chỉ bỏ chiều cao tối thiểu (prop `fit`); thêm `theme_contrast.test.ts` đọc màu thật từ token và CSS, bốn trạng thái, ≥ 4,5:1. Hộp thoại canh tiêu điểm suốt lúc mở (`focusout`, xin lại, bắt Tab). Câu micro kém rút còn một câu "Micro có vẻ chất lượng thấp. Thử micro có dây."
- **Tự chạy lại sau vòng 2:** `check` ×3: 73 tệp / 1300 test xanh; build xanh (JS 397,77 kB, CSS 41,10 kB); URL ngoài chỉ namespace w3.org + `react.dev/errors/`; `git status --short` chỉ có tệp của làn và hai tệp Orchestrator; `check_scope` wave20: ok, 71 tệp.
- **Kiểm bằng trình duyệt thật (engine web):** V5 đúng ở cả ba chủ đề (Sáng: chữ rgb(23,32,42) trên nền trắng; Tối và Theo hệ thống: chữ rgb(244,245,247) trên nền rgb(23,26,32)); xem trước hiện đủ hai dòng ở 100%. V6: sau Ctrl+C, không click trang, `activeElement` là nút "Thử lại ngay" (cửa sổ chưa có focus hệ điều hành, nhưng tiêu điểm trong trang đúng). Hộp thoại: một dòng "Đang thử kết nối lại.", nút, nền `inert`.
- Điều kiện **C-1 đóng**, **C-2 đóng** (hiện một dòng, kiểm bằng test và tên test đỏ; chưa nhìn bằng mắt vì cần micro kém thật), **C-3 (tiêu điểm) đóng**.

## 7. Còn mở sau audit
- Ghi nhận phương pháp: agent chạy nhầm `taskkill /IM node.exe` (giết mọi Node trên máy), để lại máy chủ `python -m http.server` cổng 5189 và thư mục `E:\LiveTranslate_tmp_u006c_data`; chủ dự án đã dọn. Lần sau: cấm tiến trình nền ngoài kho trừ khi plan cho phép; không `taskkill` theo tên.
- `results/ui/u006c_mutate_results.json`: dòng a-l **dựng lại từ bảng báo cáo** (ghi chú trong tệp), m-p là số chạy thật. Coi bảng trong `u006c_report.md` là bằng chứng chính; không dùng tệp JSON làm số đo.
- V2 (dòng micro kém) chưa nhìn bằng mắt; hoạt ảnh trong WebView2 và trên CPU yếu; thanh với giọng thật; hộp thoại lưu Windows; ngủ/thức; bản dựng `--release`: để kiểm tay trên bản dựng thật.
- Mã chết cho đợt rà soát mã: `EmptyNote`, `levelText` của `ProbeView`, `Button` biến thể `iconOnly`, `AlertDialog.progressText`, `lostConnection.trying`, `StatusBadge`/`BoardStatus`.
