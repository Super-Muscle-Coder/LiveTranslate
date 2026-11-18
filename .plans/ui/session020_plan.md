# Plan phiên 020 — ui, TRÊN MÁY (U-014: thu gọn khối cấu hình phiên để phụ đề có thêm chiều dọc; các việc ui nhỏ còn tồn)

Mã: U-014 (v4, nhóm D) · Soạn: Orchestrator, 18/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (không đổi; không cần điểm giao tiếp mới) · Làn U-014 (`.plans/lanes/wave53.toml`) · Ước 3-5 giờ · Trên máy (Windows), không cần mạng.
**Điều kiện mở:** `git status --short` trống; snapshot wave53. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9 — bài học "đi từ kịch bản sử dụng và đếm thao tác"), skill `iwca-implementation`, `ui/src/screens/pages/session/` (mọi tệp, `walkthrough.yaml`), `ui/src/screens/layouts/main_layout/` (cách thanh nav thu gọn), trang Cài đặt (cách phần Nâng cao thu gọn), `ui/src/logic/shared/i18n/`, `ui/docs/i1_decomposition.md`, `results/consistency/r003_findings.csv` (R3-003, R3-004), kiểu `session_state`, `lane_info` trong `.contracts/data_schema.yaml`.

## Nguồn gốc
Chủ dự án thử tay v4 (18/11): vùng Phụ đề trên trang Mở phiên thiếu chiều dọc, chỉ thấy ít câu trước. Ba dòng phía trên (micro + thử micro + âm lượng + Bắt đầu; chế độ Một chiều/Hội thoại; chọn ngôn ngữ) giống hệt nhau ở hai chế độ, không nhảy khi đổi chế độ, nên gom được vào **một khối thu gọn**, cùng cách làm với thanh nav và phần Nâng cao. Chủ dự án duyệt thiết kế dưới đây cùng các bổ sung của Orchestrator.

## Thiết kế đã chốt (không tự đổi; chỗ nào không làm được thì dừng và báo)
1. **Khối cấu hình** chứa đúng ba dòng hiện có, không đổi thứ tự hay hành vi của chúng.
2. **Tự thu gọn khi phiên bắt đầu** (lời gọi bắt đầu thành công) và **tự bung khi phiên kết thúc vì bất kỳ lý do nào**: bấm Dừng, mất micro, nguồn kết thúc, lỗi engine, phiên dừng từ một giao diện khác. Khi kết thúc không do người dùng bấm Dừng, khối bung kèm thông báo lý do đang có.
3. **Dòng thu gọn**:
   - Một chiều: tên micro đang dùng · thanh âm lượng · cặp ngôn ngữ chỉ hiển thị (dạng của `language_summary`, ví dụ `VI → EN`) · nút Dừng phiên.
   - Hội thoại: tên micro · thanh âm lượng · **các nút làn** (bấm được, làn đang nghe nổi bật, Space và phím 1-9 vẫn chạy như cũ) · nút Dừng phiên.
4. **Nút bung tay** (mũi tên) trên dòng thu gọn: người dùng chủ động bung để xem cấu hình phiên đang chạy, **chỉ đọc** (mọi điều khiển ở trạng thái không đổi được, như hiện nay khi phiên chạy); bấm lại để thu. Không tự bung/thu theo thao tác khác ngoài mục 2.
5. **Tải lại trang giữa phiên**: trạng thái lấy từ `session_state` của engine; khối hiện thu gọn ngay, không chớp bung rồi thu. Không lưu trạng thái thu gọn bằng `localStorage` (quy ước 12).
6. **Chi tiết**: hiệu ứng ngắn (≤ 200 ms), tắt khi `prefers-reduced-motion`; vùng Phụ đề chiếm phần chiều dọc được giải phóng và giữ câu mới nhất ở đáy (không nhảy khi khối co/giãn); sau Bắt đầu, focus chuyển tới nút Dừng; cửa sổ hẹp thì phần tử của dòng thu gọn xuống hàng nguyên khối (không tràn); có `aria-expanded` và nhãn đọc được cho nút bung; chữ mới có ở cả `texts_vi` và bản tiếng Anh.

## Việc nhỏ ui còn tồn (cùng phiên)
7. **Nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên không bao giờ hiện** (tồn từ v2): tìm điều kiện hiển thị, sửa để hiện khi thiếu gói cho lựa chọn hiện tại; nếu trang Gói đang ẩn khỏi menu (theo thiết kế) thì nút mở được trang đó trực tiếp hoặc ghi rõ lý do không làm (báo, không tự quyết).
8. **Nhãn dính chữ** "EN" + "I'd" (chủ dự án thấy ở v3): tìm chỗ ghép nhãn ngôn ngữ với chữ phụ đề; thiếu khoảng cách hay phân tách thì sửa; không tái hiện được thì ghi.
9. **Test Space `u007b_listen`** từng đỏ một lần trên Windows: chạy riêng tệp đó 10 lần; đỏ lần nào thì tìm nguyên nhân (thời gian, focus) và làm test ổn định mà không nới kiểm tra; không đỏ thì ghi số lần.
10. **`ui/docs/i1_decomposition.md`**: gỡ workflow và trang đã bỏ (`manage_glossary_ui`, trang glossary, trang machine_check; R3-003/R3-004), ghi ngày và lý do; khớp mã hiện tại.

## Kiểm
- Test mới (vitest, Testing Library): thu gọn sau khi bắt đầu thành công (không thu khi bắt đầu lỗi); bung khi kết thúc ở từng lý do của mục 2; dòng thu gọn đúng phần tử ở hai chế độ; nút làn trong dòng thu gọn đổi làn và phản ánh làn đang nghe; Space vẫn vòng các làn khi thu gọn; nút bung tay mở chế độ chỉ đọc và thu lại; tải lại giữa phiên vào thẳng trạng thái thu gọn; focus về nút Dừng; `aria-expanded` đúng; nút Gói ngôn ngữ hiện khi thiếu gói.
- Phép cắn (mỗi phép làm ít nhất một test đỏ, rồi khôi phục): không bung khi mất micro; dòng thu gọn hội thoại thiếu nút làn; trạng thái thu gọn đọc từ biến cục bộ thay vì `session_state` (test tải lại phải đỏ).
- `npm run check` ×3 (dán dòng tổng; 1518 + số test mới, 0 failed), `npm run build`; nhật ký `results/ui/u014_*`.
- Cập nhật `walkthrough.yaml` của trang Mở phiên nếu nó mô tả bố cục.
- **Đếm thao tác** (bài học dự án): ghi số thao tác từ mở trang tới khi nói được, và từ đang nói tới khi xem lại cấu hình, trước và sau.

## Giao
`results/ui/u014_report.md`: kết luận một dòng; mô tả bố cục trước/sau (văn bản, có thể kèm ảnh chụp nếu chạy được trình duyệt cục bộ); bảng việc 1-10 và kết quả; test mới, phép cắn, dòng tổng ×3, build; đếm thao tác; **chưa kiểm** (xem bằng mắt với engine thật là việc của chủ dự án). Checkpoint theo iWCA.

## Không làm
Không sửa engine, bench, hợp đồng; không thêm điểm giao tiếp; không ghi cứng ngôn ngữ; không đổi hành vi ba dòng ngoài việc gom và thu gọn; không thiết kế lại trang khác; không `npm install`; không `git add/commit/push`.

## Dừng và báo khi
Bố cục hiện tại không tách được ba dòng khỏi vùng Phụ đề mà không viết lại trang; cần dữ liệu engine chưa có để biết lý do kết thúc phiên; việc 7 cần quyết định thiết kế (trang Gói ẩn).
