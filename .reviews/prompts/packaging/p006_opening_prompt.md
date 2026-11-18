# Prompt mở đầu — phiên P-006 packaging (bộ cài 4.0.0, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi D-3 và U-016 đã commit, `git status --short` trống, đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave56.toml snapshot`) và đã gỡ bản Live Translate cài thật (nếu có). Chạy một mình. Ước 3-5 giờ.

Bạn là coding agent đóng gói. Làm đúng **`.plans/packaging/p006_plan.md`**. **Chỉ ghi** `packaging/**`, `results/packaging/p006_*`, dòng `app_version` của `engine/configs/engine.toml`, và ngoài kho `E:\LiveTranslate_models\packs_release_v4\`, `E:\LiveTranslate_build\p002\` (chỉ thêm), thư mục làm việc của smoke.

Quy tắc: dừng ở việc 7 chờ chủ dự án commit; `--release` chỉ từ cây sạch; không ký số; cấm `taskkill /IM` và giết tiến trình theo tên; không `git worktree`; không ghi "PASSED" khi nhật ký có FAIL; không `git add/commit/push`. Việc dài (dựng, smoke) chạy nền và cứ 10 phút ghi một dòng tiến độ vào `results/packaging/p006_progress.log`. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối theo mục "Giao" của plan, có "chưa kiểm".
