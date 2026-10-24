# Audit B-003b — sửa sau audit B-003 (`engine_version`, COMET chỉ CPU, cảnh báo người nói)

Ngày: 24/10/2026. Người audit: Orchestrator. Plan: `.plans/bench/session003b_plan.md`. Chạy ∥ E-007a (E-007a chưa mở lúc audit).

## 1. Kết luận: **Đạt**
Ba phát hiện F1-F3 của audit B-003 đóng. Mã nhỏ, đúng chỗ, mỗi sửa có test và test bị đột biến bắt. Chuỗi thật `bench run` → `engine replay` (engine E-006 thật) ghi `engine_version = "0.1.0"` thay cho cả chuỗi `detail`.

## 2. Phạm vi
Agent đổi 10 tệp, đều trong `allow` của làn B-003b (`bench/workflows/run_replay`, `bench/workflows/summarize_runs`, `bench/tests`): 9 sửa, 1 tạo mới (`test_sr_comet_cpu.py`). Không động tới `engine/`, `bench/comet/`, hợp đồng. Hai tệp `.vs\…vsidx` mà `check_scope.py` báo "ngoài mọi làn" là chỉ mục Visual Studio, đã nằm trong `.gitignore` (`.vs/`); công cụ không đọc `.gitignore` nên báo. Orchestrator thêm `**/.vs/**` vào `ignore` của `lanes.toml` và `wave3b.toml`.

## 3. Bằng chứng tự chạy (sandbox Linux 2 nhân)
- `bench/tests`: **509 passed, 11 skipped ×3** (agent Windows: 512 + 8; cùng tổng 520, chênh ca bỏ qua do môi trường như audit B-003). Trước phiên 503 + 11: thêm đúng 6 test (4 ca tham số `engine_version`, 1 COMET CPU, 1 người nói).
- Đột biến (7 phép, mã khôi phục sau mỗi phép): bỏ cắt ở dấu `;` (M1), sai dấu phân cách (M4), `gpus=1` (M2), bỏ nhánh "không rõ người nói" (M3), trả cả tiền tố khi giá trị rỗng (M5), lấy phần tử cuối (M6) — **6/7 bị bắt**. Sống: M7 (bỏ `part.strip()`): tương đương vì giá trị đã được `strip()` lần hai và `detail` thật không có khoảng trắng trước khóa; chấp nhận.
- **Chuỗi thật** (bộ 3 đoạn tiếng Việt từ `test_wavs` của nhà phát hành, 2 cấu hình × 2 lần, engine E-006 thật, **không phải số đo**): cả bốn `run_manifest.engine_version` = `0.1.0`; `cpu_core_limit` đúng (`null` / `1`); báo cáo `findings_20261024T014624.md` có dòng "Số người nói trong bộ dữ liệu: không rõ người nói (bộ dữ liệu không ghi người nói)"; WER 7,7 %, CER 6,9 % như lần audit B-003 (tính tay 2/26 và 6/87). Mốc độ trễ hơi khác lần trước (nhiễu máy 2 nhân): đề xuất đổi từ bước 4 sang bước 5 vì chênh `translation_ms` p95 19,3 ms < `tie_ms` 20 ms — đúng quy tắc, không phải lỗi.

## 4. Rà mã
- `_engine_version`: tách theo `engine_version_separator` (giá trị có tên trong `configs.toml` và `entities.py`), lấy phần tử đầu có tiền tố `engine_version=`; rỗng → `unknown` kèm cảnh báo như cũ. Kiểu `run_manifest` không đổi; `summarize_runs` vẫn xác định khâu khác biệt từ `session_start.detail`, không từ `engine_version`.
- Test dùng chuỗi `detail` **chép từ định dạng thật** của E-006 (không tự bịa định dạng mới), có ca khóa không đứng đầu và ca giá trị rỗng.
- COMET: `bench/comet/` nằm ngoài `allow` nên agent không tách hàm; test thay `torch`/`comet` bằng đối tượng giả và gọi `score_comet.main` thật, khẳng định `gpus == 0` và `batch_size`. Chấp nhận (đột biến M2 bắt được).
- Cảnh báo người nói: nhánh `not speakers` đứng riêng, câu chữ nằm trong Configs; ba trường hợp 0/1/2 người nói đều có test.

## 5. Phát hiện
| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Thông tin | Test e2e (`LT_E2E=1`, dòng `";" not in engine_version`) agent chưa chạy | Orchestrator thay bằng chuỗi thật ở mục 3 (cùng khẳng định); chủ dự án chạy khi có gói trên máy |
| F2 | Thấp | `check_scope.py` không đọc `.gitignore` nên báo tệp `.vs/` | Sửa `ignore` ở `lanes.toml`/`wave3b.toml` (Orchestrator) |
| F3 | Thông tin | Khối checkpoint `summarize_runs` agent báo "chưa cập nhật" ở bản nháp đầu rồi cập nhật ở bản cuối | Đã cập nhật (`#003b`); đối chiếu mã: có |

## 6. Chưa kiểm
`LT_E2E` của bench trên Windows với bốn gói thật; chấm COMET thật (như audit B-003).
