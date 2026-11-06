# Prompt mở đầu — E-016 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, **sau khi** `git status --short` trống và đã chụp `snapshot` (lệnh ở đầu `.plans/lanes/wave29.toml`). Cần `LT_PACKS_DIR`, `LT_MODELS_DIR`, gói thật; máy yên khi đo và khi chạy pytest. Ước 3-5 giờ.

## 1. Vai trò và phạm vi
Bạn là coding agent engine. Làm đúng **`.plans/engine/session026_plan.md`** (mất câu khi đóng cổng sát cuối tiếng nói, rồi chạy lại G1). **Chỉ ghi** `engine/**` và `results/engine/e016_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9); plan; `results/engine/g1_report.md`; `engine/workflows/recognize_speech/services.py` (`_Run`); hợp đồng 2.0.0 (luật nhiều làn).

## 2. Điều không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ packaging/ bench/ scripts/`; không `git add/commit/push`; không nới ngưỡng hay test; không ghi đè `results/engine/g1.jsonl`; **cấm `taskkill /IM`**; không tiến trình nền ngoài repo; không chạy hai phép đo/pytest cùng lúc; không ghi chữ nhận dạng/bản dịch ra đĩa. Giả thuyết trong plan chưa chứng minh: kiểm bằng số đo trước khi sửa.

## 3. Báo cáo
`results/engine/e016_report.md` theo mục "Giao". Tin cuối: kết luận một dòng, cửa sổ mất trước/sau, nguyên nhân, G1 chạy lại (bảng tiêu chí), pytest ×3, phép cắn, "chưa kiểm".
