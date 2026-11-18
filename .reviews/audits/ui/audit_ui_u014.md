# Audit U-014 — khối cấu hình phiên thu gọn; việc ui nhỏ

Ngày: 18/11/2026. Người audit: Orchestrator. Làn `wave53`. Kết luận: **Pass** (chờ chủ dự án xem bằng mắt).

## Đã tự kiểm
- Phạm vi: chỉ `ui/**` và `results/ui/u014_*` (19 tệp sửa, thêm `kit/components/CompactBar/`, `use_config_peek.ts`, hai tệp test mới).
- `results/ui/u014_check_runs.log`: ba lần `Tests 1536 passed (1536)`.
- Không dùng `localStorage` (chỉ có trong chú thích nói "không dùng").
- Việc 8: `TurnCard.tsx` thêm một khoảng trắng thật `{' '}` giữa nhãn và chữ; cây phần tử không đổi.

## Quyết định của Orchestrator trong phiên (đã ghi trong báo cáo agent)
- 10 test cũ được sửa vì thiết kế đã duyệt đổi bố cục (8 + `main_u007a`) hoặc vì test đóng băng lỗi (`kit_components_u008` khẳng định `'ENHello.'`). Mỗi test giữ ý kiểm; câu trợ năng "Đang nghe: …" còn nguyên trong dòng thu gọn.
- Lệch nhỏ chấp nhận: dòng thu gọn dùng ô chọn micro ở trạng thái khóa thay vì chữ thường.

## Lời khai
- 17 test mới (14 thu gọn/bung/tải lại/focus, 3 việc 7 và 8); 3 phép cắn đều đỏ (1, 3, 12 test); `u007b_listen` 10/10; build xanh; việc 7 (nút Gói ngôn ngữ hiện cả khi Bắt đầu bị từ chối `ERR_PACK_MISSING`); việc 10 (`i1_decomposition.md`).

## Chưa kiểm
Xem bằng mắt với engine thật (cửa sổ hẹp, neo câu mới nhất, hiệu ứng, nút Gói ngôn ngữ): chủ dự án.
