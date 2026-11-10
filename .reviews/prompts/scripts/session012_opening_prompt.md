# Prompt mở đầu — S-012 (TRÊN MÁY, một mình)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, **sau khi chủ dự án đã duyệt giấy phép NLLB** (`.plans/v3/nllb_license_note.md`), `git status --short` trống và đã chụp snapshot (`.plans/lanes/wave39.toml`). Máy cần mạng cho bước tải (một lần) và chỗ trống khoảng 5 GB ở `E:\`. Ước 4-5 giờ. Khi chạy COMET/e2e: máy yên.

Bạn là coding agent scripts. Chủ dự án **đã duyệt** dùng `facebook/nllb-200-distilled-600M` chỉ để so sánh trong phép đo (CC-BY-NC-4.0, không đưa vào bản phát hành). Làm đúng **`.plans/scripts/session012_plan.md`**. **Chỉ ghi** `scripts/baseline/**` và `results/survey/s012_*` (trọng số nằm ngoài kho ở `E:\LiveTranslate_models\`).

Quy tắc: hợp đồng 2.2.0 không đổi, bạn không sửa nó; chỉ tải đúng một kho đã nêu, ghim commit; không `pip install`, không thư viện mới (thiếu thì dừng và báo); không đụng `bench/` hay `scripts/survey/` ngoài việc đọc và chạy `bench text-score` như plan nêu; không gọi dịch vụ dịch trực tuyến; không nới test; không `git add/commit/push`. Báo "xong" chỉ khi đã tự chạy lệnh kiểm và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm". Gặp điều kiện "Dừng và báo" thì dừng.
