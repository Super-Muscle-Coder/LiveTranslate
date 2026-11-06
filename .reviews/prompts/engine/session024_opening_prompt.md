# Prompt mở đầu — E-015 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, **sau khi** chủ dự án commit G0 và hợp đồng và `git status --short` trống. Cần `LT_PACKS_DIR`, `LT_MODELS_DIR`, gói thật; máy yên khi chạy pytest toàn bộ. Ước 2-4 giờ. Một phiên, không song song.

## 1. Vai trò và phạm vi
Bạn là coding agent engine. Làm đúng **`.plans/engine/session024_plan.md`** (Việc 1-6). **Chỉ ghi** `engine/**` và `results/engine/e015_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9); plan; `.reviews/audits/engine/audit_engine_session021g.md` mục 3; `results/engine/e014a_g0_report.md` mục pytest; hợp đồng 2.0.0 (`session_request.lanes`, `final_emitted.detail`).

## 2. Điều không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ packaging/ bench/ scripts/`; không `git add/commit/push`; không nới khẳng định hay ngưỡng; không đặt `PYTHONUTF8` để che lỗi mã hóa; **cấm `taskkill /IM`**; không tiến trình nền ngoài repo; không chạy hai pytest cùng lúc (tệp kết quả lẫn nhau, đã xảy ra ở G0).

## 3. Báo cáo
`results/engine/e015_report.md` theo mục "Giao" của plan. Tin cuối: kết luận một dòng, pytest ×3, nguyên nhân test chập chờn, phép cắn, "chưa kiểm".
