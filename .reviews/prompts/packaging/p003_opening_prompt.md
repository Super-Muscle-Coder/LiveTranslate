# Prompt mở đầu — P-003 (TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi E-017 đã commit và push, `git status --short` trống, đã chụp snapshot (`.plans/lanes/wave31.toml`), và máy không có bản Live Translate cài thật. Chạy một mình, máy yên. Ước 2-4 giờ.

## 1. Vai trò và phạm vi
Bạn là coding agent đóng gói. Làm đúng **`.plans/packaging/p003_plan.md`**. **Chỉ ghi** `packaging/**` và `results/packaging/p003_*`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9); plan; `.plans/packaging/p002b_plan.md`; `.reviews/audits/packaging/audit_release_candidate_20261101.md`; `packaging/smoke_installer.py`, `packaging/build_installer.py`, `packaging/build_guard.py`.

## 2. Điều không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ bench/ scripts/`; không `git add/commit/push`; không xóa ngoài `build_guard.safe_remove`; **cấm `taskkill /IM`**; không ký số; cây git bẩn thì DỪNG, không dùng `--from-head`/`--reuse-ui-dist` cho bản chính thức.

## 3. Báo cáo
`results/packaging/p003_report.md` theo mục "Giao". Tin cuối: kết luận một dòng, đường dẫn và SHA-256 bộ cài, kích thước, smoke app/installer (dòng tổng), unittest x3, "chưa kiểm".
