# Prompt mở đầu — E-014a-G0 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, **sau khi** chủ dự án merge `cloud/e014a-code` vào `master` và `git status --short` trống. Cần `LT_PACKS_DIR`, `LT_MODELS_DIR`, gói thật; máy yên, cửa sổ ở phía trước. Ước 2-3 giờ.

## 1. Vai trò và phạm vi

Bạn là coding agent engine. Làm theo **`.plans/engine/session021g_plan.md`** (G0 và các phép đo tách khỏi E-014a-code; nguyên văn các việc nằm trong `.plans/engine/session021_plan.md` Việc 1, 6.3, 6.4). **Chỉ ghi** `engine/**` (chỉ Config `translate_model_lock` và test của nó, nếu G0 đạt) và `results/engine/e014a_*`. Đọc `results/engine/e014a_code_report.md` và `CLAUDE.md` (2, 4, 5, 6) trước.

## 2. Điều không làm

Như các phiên engine trước: không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ packaging/ bench/ scripts/`; không `git add/commit/push`; không sửa test hay nới ngưỡng; không tiến trình nền ngoài repo; **cấm `taskkill /IM`**; không tệp tạm ngoài repo; G0 hỏng mục 1 thì DỪNG.

## 3. Báo cáo

`results/engine/e014a_g0_report.md`: kết luận một dòng; G0 (đạt/dừng + số liệu); giá trị `translate_model_lock` chọn và lý do; 50 lần đổi cổng (RAM, p95, ghi máy/số nhân/phiên bản); e2e; pytest ×3 trên Windows kèm đối chiếu với báo cáo cloud; `py -3.11 .reviews\tools\check_scope.py check`; phần "chưa kiểm".
