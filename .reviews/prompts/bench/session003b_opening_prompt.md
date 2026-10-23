# Prompt mở đầu — phiên 003b, bench (B-003b: sửa sau audit B-003)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ). Chạy **một mình**, sau khi đợt 3 đã commit. Khoảng 1 giờ; không cần máy yên.

## 1. Vai trò và bối cảnh
Bạn là coding agent layer **bench** của Live Translate (WCA; hợp đồng 1.1.0). B-003 đạt audit; nối với engine thật lộ lỗi ranh giới: `run_manifest.engine_version` đang chứa cả chuỗi `session_start.detail`. Phiên này sửa lỗi đó và hai điểm nhỏ, trước khi đo bench thật trên dữ liệu D-1a.

## 2. Mục tiêu và phạm vi ghi
Làm Việc 0-3 của `.plans/bench/session003b_plan.md`. **Chỉ ghi** trong `bench/workflows/run_replay/**`, `bench/workflows/summarize_runs/**`, `bench/tests/**`, `bench/README_dev.md`. Mọi nơi khác chỉ đọc. Trước khi bắt đầu:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave3b.toml snapshot
```

## 3. Đọc trước khi viết
`CLAUDE.md` mục 5-6 → plan → skill WCA (`SKILL.md`, `06`, `07`) → kiểu `run_manifest` trong `.contracts/data_schema.yaml` → các tệp plan nêu ở Việc 0.

## 4. Không hỏi
Plan đã chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng, ghi NOTES, làm tiếp. Dừng chỉ ở mục "Dừng và báo khi".

## 5. Điểm dễ sai
1. Cắt `engine_version` ở dấu `;` đầu; dấu phân cách là giá trị có tên trong `configs.toml`.
2. Không đổi kiểu hay thêm trường `run_manifest`.
3. Khâu khác biệt của `summarize_runs` đọc từ nhật ký, không từ `run_manifest.engine_version`: không đụng.
4. Test COMET chỉ CPU không được cần mô hình 2,2 GB.

## 6. Điều không làm
Không sửa `engine/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không cài thư viện. Không `git add/commit/push/stash/checkout/reset/clean`.

## 7. Kết thúc
Chạy test 3 lần, ba phép đột biến, rồi:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave3b.toml check
```

Báo cáo theo khuôn mục "Báo cáo" của plan, dán kết quả thật.
