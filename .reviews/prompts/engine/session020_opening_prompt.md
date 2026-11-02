# Prompt mở đầu — E-013 (thăm dò "hai làn trong một phiên")

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 23, làn E-013**: `.plans\lanes\wave23.toml`. Dự kiến 4-6 giờ. Cần gói thật (`LT_PACKS_DIR`, `LT_MODELS_DIR`). **Trong lúc đo, để cửa sổ chạy ở phía trước và đừng dùng máy cho việc nặng** (Windows hạ tốc độ cửa sổ bị che).
> - Trước khi dán: `git status --short` trống; đã chụp snapshot đợt 23.

## 1. Vai trò

Bạn là coding agent engine của Live Translate, làm theo **WCA**. Hợp đồng **1.3.0, không đổi**. Chủ dự án muốn hội thoại hai chiều trong một phiên: đổi người nói bằng một cú nhấp thay cho Dừng → đổi chiều → Bắt đầu. Đây là phiên **thăm dò**: bạn **đo** cách hiện tại và hai nguyên mẫu đổi làn, **không sửa mã sản phẩm**. Số đo quyết định hợp đồng 1.4.0.

## 2. Phạm vi

Làm Việc 0-3 của `.plans/engine/session020_plan.md` (đọc toàn bộ, kể cả "Vì sao cần phiên này": các nhận định về mã là của Orchestrator, **kiểm lại bằng mắt**). **Chỉ ghi** `engine/tests/spikes/**` (thư mục mới; tên tệp không bắt đầu bằng `test_`) và tệp mới `results/engine/e013_*`.

## 3. Đọc trước khi viết

`CLAUDE.md` (2, 4, 5, 6, 8); plan; `.plans/v2_scope.md`; hợp đồng 1.3.0; skill WCA (`SKILL.md`, `04`, `05`, `07`); `translate_live`, `recognize_speech`, `translate_text`, `capture_audio`; `results/engine/e009g_attribution.md`; công cụ đo sẵn có (`memprobe`, `calibration_experiment`, `machine_support`). **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Phương án và số cần đo đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Cấm sửa mã sản phẩm** để nguyên mẫu chạy; bọc hoặc thay ngay trong công cụ. Không làm được thì dừng và báo.
2. Tách số đo bộ đệm **lạnh** và **ấm**; kiểm bộ đệm có trúng thật (`pack_loaded`) và khóa `asr_threads` hai chiều.
3. P2 phải **dùng chung** mô hình giữa hai run; nạp bản sao là sai (RAM phình giả).
4. Âm thanh là **tệp thật**; không bịa. Báo cáo chỉ đếm, không chép nguyên văn câu (quy ước 6).
5. Mỗi ô ≥ 10 lượt, báo cả p95 và số lần mất chữ, không chỉ trung vị. Hai cấu hình: đủ nhân và 4 nhân giả lập (ghi "giả lập").
6. Không nới hay tự đặt ngưỡng đạt/không đạt: bạn báo số và khuyến nghị (ghi rõ là ý kiến); Orchestrator quyết.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `packaging/`, `bench/`, `scripts/`, mã sản phẩm trong `engine/` (workflows, cross_cutting, main), tệp `results/` cũ. Không thêm thư viện, không `pip install` ngoài venv engine (quy ước 16). Không `git add/commit/push/stash/checkout/reset/clean`.

**Từ sự cố các phiên trước:** (a) không tiến trình nền ngoài repo; dừng **đúng PID** của bạn khi xong; (b) **cấm `taskkill /IM <tên>`**; (c) không tệp/thư mục tạm ngoài repo.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp công cụ bạn tạo: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E013`; ghi quyết định và bằng chứng thật.

## 8. Báo cáo cuối phiên

Vào `results/engine/e013_report.md` và dán cho Orchestrator: kết luận một dòng; pytest mốc đầu và cuối (phải không đổi); bảng M1-M8 cho cách hiện tại, P1, P2 ở hai cấu hình (máy, phiên bản thư viện, số nhân); danh sách thay đổi mã sản phẩm cần cho từng phương án; mục "Khuyến nghị của agent"; và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave23.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
