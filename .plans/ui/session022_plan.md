# Plan phiên 022 — ui (U-016: test `main_u007b` chậm)

Mã: U-016 (v4, nhóm D) · Soạn: Orchestrator, 18/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (không đổi) · Làn U-016 (`.plans/lanes/wave55.toml`), song song D-3 (engine) · Ước 1 giờ · Trên máy (Windows).
**Điều kiện mở:** `git status --short` trống; snapshot wave55. Đọc trước: `CLAUDE.md`, skill `iwca-implementation`, `ui/src/tests/main_u007b.test.tsx`, `results/ui/u015_report.md` (mục nói về lần quá hạn 5 s).

## Nguồn gốc
U-015: `main_u007b` mất ~1,7 s khi chạy riêng nhưng 5,4 s khi máy bận, một lần vượt giới hạn 5 s của vitest. Test chậm làm `npm run check` chập chờn.

## Phạm vi ghi
`ui/src/tests/main_u007b.test.tsx` (và tệp hỗ trợ test nếu có, liệt kê), `results/ui/u016_*`. Không mã sản phẩm.

## Việc
1. Đo: chạy riêng tệp 10 lần, ghi thời gian từng test; tìm phần chậm (chờ thật bằng thời gian, dựng app đầy đủ, tải chữ).
2. Làm nhanh **mà không bỏ khẳng định nào**: đồng hồ giả (`vi.useFakeTimers`) thay chờ thật; dùng chung phần dựng nếu an toàn; tách test quá dài. Không chỉ tăng `timeout` (chỉ cho phép thêm nếu sau khi tối ưu vẫn cần, ghi lý do).
3. Kiểm: tệp chạy riêng 10 lần, ghi thời gian trước/sau; `npm run check` ×3 (dòng tổng, 0 failed).

## Giao
`results/ui/u016_report.md`: kết luận một dòng; thời gian trước/sau; thay đổi; khẳng định giữ nguyên (đối chiếu số `expect` trước/sau); dòng tổng ×3; **chưa kiểm**.

## Không làm
Không sửa mã sản phẩm, không bỏ khẳng định, không `npm install`, không `git add/commit/push`, không `git worktree`. Không đọc/sửa `engine/` (làn D-3).
