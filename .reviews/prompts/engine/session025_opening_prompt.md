# Prompt mở đầu — E-014b-G1 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, **sau khi** `git status --short` trống và đã chụp `snapshot` (lệnh ở đầu `.plans/lanes/wave28.toml`). Cần `LT_PACKS_DIR`, `LT_MODELS_DIR`, gói thật; máy yên, không chạy việc khác (kể cả pytest, `npm`, phiên Claude khác). Ước 3-4 giờ.

## 1. Vai trò và phạm vi
Bạn là coding agent engine. Làm đúng **`.plans/engine/session025_plan.md`** (Cổng G1). **Chỉ ghi** `engine/tests/g1/**` và `results/engine/g1_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9); plan; `.reviews/audits/engine/audit_engine_session021g.md`; `results/engine/e014a_g0_report.md`; hợp đồng 2.0.0 (luật nhiều làn, `POST /session`, `POST /session/lane`, `session_notice`, `display_item`).

## 2. Điều không làm
Không sửa mã sản phẩm; không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ packaging/ bench/ scripts/`; không `git add/commit/push`; không nới ngưỡng; **cấm `taskkill /IM`**; không tiến trình nền ngoài repo; không ghi chữ nhận dạng/bản dịch ra đĩa; không chạy hai phép đo cùng lúc. Tiêu chí hỏng thì DỪNG và báo.

## 3. Báo cáo
`results/engine/g1_report.md` + `g1.jsonl` theo mục "Giao". Tin cuối: kết luận một dòng, bảng tiêu chí (số đo / ngưỡng / đạt), p95 chuyển làn (b), đỉnh commit, thời gian dừng max, "chưa kiểm".
