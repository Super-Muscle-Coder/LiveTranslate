# Audit U-009 — thanh điều hướng co giãn và ẩn được (08/11/2026)

**Kết luận: Đạt (mã và test tự động). Chờ chủ dự án nhìn bằng mắt.**

## Tự kiểm lại
- Nhật ký thô có thật: `results/ui/u009_check_1..3.txt` đều `90 files, 1494 tests passed` (trước phiên 89/1482, +12); `u009_build.txt` build xanh.
- Phạm vi: chỉ `ui/src/kit` (AppShell, SideNav, Icon, tokens, index), i18n vi/en, `MainLayout.tsx`, một tệp test mới, và `results/ui/u009_*`. Không đụng hợp đồng, engine, packaging. Không có `localStorage` (chỉ một dòng ghi chú nói "không dùng").
- **Test cũ không bị nới**: `kit_components_u006a/b.test.tsx` không có thay đổi nào trong diff. Nút ẩn/hiện được đưa ra ngoài thẻ `<nav>` để 5 test cũ đếm-nút-trong-nav giữ xanh, đúng tinh thần "sửa mã, không sửa test".
- Quyết định thiết kế khớp plan: co mượt 8-13,75rem, ngưỡng 40rem (đẩy / ngăn kéo), hai nút (đầu nav và nút nổi), trạng thái chỉ trong bộ nhớ trang.

## Lệch quy trình (ghi nhận, không chặn)
- Agent **không chụp `snapshot`** trước phiên (đã ghi trong tin cuối); `check_scope` chỉ đối chiếu theo `git status`. Chấp nhận vì cây sạch lúc mở và `git status` hiện đúng 15 tệp trong làn. Lần sau chủ dự án chụp snapshot trước khi mở phiên.
- Phép cắn chạy **trước** khi chuyển nút ra ngoài `<nav>`; không chạy lại. Đường mã được cắn không đổi, rủi ro thấp.

## Chưa kiểm (việc của chủ dự án, chế độ web)
Cảm giác hoạt ảnh; bề rộng thật 320-640 px; chủ đề sáng/tối của nút nổi và lớp phủ; `inert` với Tab và trình đọc màn hình thật (jsdom không tính `inert`); Space/1-9 trên trang Phiên thật khi nav ẩn/hiện.
