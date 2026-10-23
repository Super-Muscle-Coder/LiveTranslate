# Audit B-003 — `score_run`, `summarize_runs`, Việc 0b

Ngày: 23/10/2026. Người audit: Orchestrator. Plan: `.plans/bench/session003_plan.md` (bản 1.1). Đợt 3 (∥ E-006).

## 1. Kết luận: **Đạt**

Chấm điểm đúng với tính tay trên chuỗi thật `bench run` → `bench summarize` chạy engine E-006 thật. 19/20 đột biến bị bắt. Một lỗi tích hợp (F1) lộ ra khi nối với E-006; nguồn là plan B-002 của tôi, không phải agent; sửa ở Việc 0b phiên bench kế tiếp.

## 2. Phạm vi
Chỉ ghi `bench/`. Việc 0b (4 sửa từ audit B-002) đã làm: bộ chia của bộ lấy mẫu CPU theo nhân giả lập (`len(cpus)`), kiểm từ vựng ở `build_pack`, cảnh báo một người nói, sửa nhỏ còn lại. COMET chạy ở venv riêng `bench\comet\.venv` qua tiến trình con, `gpus=0`.

## 3. Bằng chứng tự chạy

### 3.1 Test
| | Agent (Windows) | Tôi (Linux 2 nhân) |
|---|---|---|
| `bench/tests` | 506 passed, 8 skipped ×3 | **503 passed, 11 skipped ×3** |

Tổng 514 bằng nhau; chênh 3 ca bỏ qua do môi trường (test riêng Windows, COMET cần mô hình 2,2 GB). Không ca nào đỏ.

### 3.2 Chuỗi thật (`/tmp/audit/chain.py`)
Bộ dữ liệu 3 đoạn tiếng Việt tự dựng từ `test_wavs` của nhà phát hành (không phải dữ liệu thử của dự án, chỉ để kiểm đường ống). Hai cấu hình × 2 lần: `base` và `limit1` (`cpu_core_limit = 1`).
- `bench run` mã thoát 0, `run_manifest` đủ trường, `limit1` ghi "giả lập 1 nhân (cpu_affinity [0])".
- `bench summarize` mã thoát 0, báo cáo `findings_20261023T125108.md`.
- **Tính tay khớp:** WER 7,7 % = 2/26 tiếng; CER 6,9 % = 6/87 ký tự (sau chuẩn hóa).
- CPU p95 `limit1` = 99,7 %: phần trăm của máy giả lập 1 nhân (Việc 0b-1 có tác dụng; trước sửa sẽ ra ~50 %).
- Đề xuất bước 4: chọn `base` vì `translation_ms` p95 nhanh hơn 101 ms ≥ `tie_ms`; WER hòa (khoảng tin cậy [0; 0]). Logic đúng.
- Bảng 7.2 bị vượt được liệt kê cho người quyết (dịch một câu p95 676 ms > 500 ms trên sandbox).

### 3.3 Đột biến (20 phép, `bite8`)
Bị bắt 19/20: WER trung bình câu (B1), p95 nội suy (B2), bootstrap không ghép cặp (B3), không giữ người nói (B4), dấu thanh (B5), `translation_ms` (B6), bộ chia CPU (B7), kiểm từ vựng (B8), cảnh báo một người nói (B9), khe gán đoạn (B10), chữ đầu tiên (B11), thuật ngữ casefold (B12), kiểm khoảng một phía (B13), `dataset_id` lệch (B14), chrF `word_order` (B15), `bootstrap_rounds` (B17), gộp lần lặp bằng trung vị (B18), nhấp nháy (B19), ký hiệu giữ chỗ (B20).
Sống: **B16** COMET chạy GPU (`gpus=1`) — không test nào khóa `gpus=0`.

## 4. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | **Cao** (tích hợp) | `run_manifest.engine_version` nuốt cả `session_start.detail` (`"0.1.0;app_version=…;partials=1"`). Plan B-002 R8 viết "lấy `engine_version` từ `session_start.detail`" mà không nói định dạng; E-006 định dạng `key=value;…`. **Lỗi plan của Orchestrator.** Số chấm không sai (khâu khác biệt đọc đúng các khóa `asr=`, `mt=`…), nhưng trường trong hợp đồng mang giá trị sai kiểu | Việc 0b phiên bench kế: cắt ở dấu `;` đầu, test bằng chuỗi `detail` thật của E-006 |
| F2 | Trung bình | B16: thiếu test khóa `gpus=0` (điều cấm 6, quy ước 8) | Việc 0b phiên bench kế |
| F3 | Thấp | Cảnh báo "0 người nói" khi mọi đoạn `speaker_id = none` | Việc 0b: in "không rõ người nói" |
| F4 | Thấp | Đọc số "100 000" (dấu cách ngăn nghìn) tách thành hai số | Ghi nhận; xử lý nếu kịch bản D-1a có số kiểu này |
| F5 | Thông tin | `run_score` không có chỗ báo số câu không gán được vào đoạn (chỉ cảnh báo stderr) | Backlog 1.2.0 |
| F6 | Thông tin | chrF++ hiện là trung bình điểm câu; điểm mức bộ cần thống kê n-gram trong `run_score` | Backlog 1.2.0; báo cáo đã ghi rõ "TB điểm câu" |
| F7 | Thông tin | Tệp mới có dòng CRLF | Để `.gitattributes` chuẩn hóa khi commit |

## 5. Chưa kiểm
Chấm COMET thật (mô hình 2,2 GB trên máy chủ dự án). Đề nghị chạy một lần: `set LT_COMET_DIR=<thư mục mô hình>` rồi `bench\.venv\Scripts\python -m pytest bench\tests -m comet -q`.
