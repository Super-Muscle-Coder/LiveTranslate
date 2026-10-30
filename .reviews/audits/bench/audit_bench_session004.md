# Audit phiên 004 — bench (B-004: `bench run-ui`, độ trễ tới lúc giao diện vẽ)

Orchestrator · 30/10/2026 · Plan: `.plans/bench/session004_plan.md` (+ bổ sung 27/10) · Đợt 8

**Kết luận: Đạt.** Số độ trễ theo mốc giao diện tôi tính độc lập trùng số của bench trên hai lần chạy thật (Edge/Windows của agent, Chromium/Linux của tôi).

## 1. Cách audit

Cùng cây audit đợt 8. Venv audit: venv của engine cộng `playwright 1.56.0` (bản có trình duyệt dựng sẵn trong sandbox; kho ghim 1.63.0). `bench run-ui` cần đổi đúng một dòng cấu hình trong **bản sao** audit: `browser_channel = "chromium"` (sandbox không có Edge). Test chéo với engine cần `engine/.venv`: tôi trỏ nó về venv audit. COMET không có trong sandbox: khi chạy `summarize`, điểm COMET thay bằng 0 **chỉ trong audit** (mọi số khác là mã bench thật).

## 2. Tự chạy lại

| Phép kiểm | Agent khai (Windows) | Orchestrator (Linux) |
|---|---|---|
| Cả bộ test ×3 | 609 passed, 9 skipped | **606 passed, 12 skipped** ×3 (39 s). Tổng 618 = 618 |
| `check_scope` | 31 tệp, chỉ `bench/**` | 31, ok |
| Phép cắn | 11/11 bắt buộc + 15 phụ | Bộ riêng 13 phép: **11 bắt, 2 sống** |

## 3. Phép cắn của Orchestrator

| # | Đổi | Kết quả |
|---|---|---|
| B01 | `render(seq)` lấy thời điểm của xác nhận đầu tiên có count ≥ seq thay cho nhỏ nhất | **sống** (N1) |
| B02 | Đổi dấu độ lệch đồng hồ | bắt |
| B03 | Luôn dùng lượt hỏi giờ đầu tiên | bắt |
| B04 | Nhận `ui_rendered` của phiên khác | bắt |
| B05 | `bisect_right` (lệch một bản tin) | bắt |
| B06 | Bỏ kiểm sai lệch đồng hồ quá dung sai | bắt |
| B07 | Bỏ ngưỡng bản tin không được xác nhận | bắt |
| B08 | Đếm `unassigned_segments` cả đoạn không có câu chốt | bắt |
| B09 | Cho trộn nguồn mốc trong một cấu hình | bắt |
| B10 | Mở trang không có `view=subtitles_only` | bắt |
| B11 | Chấp nhận hai `client_id` | bắt |
| B12 | Gộp hai nhật ký theo thứ tự tệp thay vì `wall_ms` | **sống** (N1) |
| B13 | Nới mẫu `decode_ms` | bắt |

## 4. Kiểm độc lập Bảng U

Tôi viết bộ tính riêng theo đúng chữ của plan (`t_ref`, `t_start`, `render(seq)` = nhỏ nhất trên các `ui_rendered` count ≥ seq, độ lệch của lượt hỏi giờ gần nhất trước đó), không dùng mã bench:

| Lần chạy | Nguồn | Chữ đầu / chốt câu / bản dịch (trung vị, ms) |
|---|---|---|
| Edge headless, Windows (agent, `ds-clean`, 10 đoạn vi→en) | bench | 384 / 759 / 1211 |
| | Orchestrator | 383,5 / 759,0 / 1211,0 |
| Chromium headless, Linux (Orchestrator, `ds-quiet`, 10 đoạn vi→en, mô hình thật) | bench | 386 / 713 / 1168 |
| | Orchestrator | 386,3 / 713,4 / 1168,1 |

Cùng một lần chạy, mốc giao diện chậm hơn mốc engine +25/+27/+31 ms (Windows) và +37/+38/+38 ms (Linux): dương, nhỏ, không bản tin nào âm quá dung sai.

Chạy thật `run-ui` trên Linux: exit 0, `ui_browser` = `chromium 141.0.7390.37 headless`, 5 tệp `engine-*.jsonl` được chép, 133 xác nhận cho 133 bản tin, `summarize` ghi nguồn mốc theo từng cấu hình và bảng giải mã / chờ VAD.

## 5. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ, lệch chữ chú thích | `unassigned_segments` đếm câu nằm ngoài `[start, end + 1000 ms]` (cùng cửa sổ gán khi chấm), chú thích hợp đồng ghi "ngoài mọi khoảng `clip_offsets`". Cách của agent đúng ý "không quy được về đoạn nào" và khớp với việc bỏ câu khỏi `clip_scores` | Chấp nhận; sửa chữ chú thích ở 1.2.1 |
| N1 | Nhẹ | B01, B12 sống: không test nào có thời điểm vẽ không tăng đều theo count (xảy ra khi độ lệch đồng hồ đổi giữa hai xác nhận), hay lượt hỏi giờ **giữa phiên** nằm ở nhật ký tiến trình. Giao diện hỏi giờ định kỳ, nên trường hợp sau có thật | Test thêm ở phiên bench kế tiếp (B-005) |
| N2 | Môi trường | Audit dùng Playwright 1.56/Chromium, kho ghim 1.63/Edge | Ghi nhận |

## 6. Chưa kiểm

COMET thật (như B-003); `cpu_core_limit` với Edge trên Windows (agent khai `pinned=9`).
