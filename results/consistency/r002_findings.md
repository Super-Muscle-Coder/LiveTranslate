# R-002 — Rà soát nhất quán layer bench (chỉ đọc)

Làn R-002 · wave 45 · 16/11/2026 · Hợp đồng 2.2.0 · 24 phát hiện (CSV: `results/consistency/r002_findings.csv`). Không sửa tệp nào ngoài hai tệp này; chỉ chạy `pytest --collect-only` (866 test).

## 1. Kết luận
1. Mã bench khớp hợp đồng ở ranh giới: 10/10 điểm giao tiếp đúng địa chỉ, form, `called_by`, nhãn; khóa của ~40 kiểu đúng tên và thứ tự; `shared_values.toml` trùng nguyên văn; không có điểm lệch giữa mã và hợp đồng cần `CẦN_QUYẾT` về hình dạng.
2. Chỗ lệch nằm ở tài liệu: cả 7 workflow bench còn `đang_chờ_triển_khai` (R2-001..007), CLAUDE.md mục 2 thiếu text-eval/text-score/translate-text (R2-011), roadmap_v3 cũ và không có B-010 (R2-012), README_dev/orders chưa có gói 1.1.0 (R2-010).
3. Ba điểm cần người quyết: ngưỡng WER tiếng Anh 12% (R2-008), nơi ghi `manifest_version` (R2-014), ràng buộc đường dẫn tuyệt đối và điều kiện bốn gói (R2-015, R2-017).

## 2. Bảng độ phủ
| Mục | Đã kiểm | Khớp | Lệch / mơ hồ | Ghi chú |
|---|---|---|---|---|
| C1 trạng thái workflow | 8 (7 `status` + `lock_status` Clause C) | 1 | 7 | Từ vựng `đang_chờ_triển_khai / đang_triển_khai / đã_hoàn_thiện` lấy từ skill `02-contract.md:192` |
| C2 điểm giao tiếp | 10 điểm bench (địa chỉ, form, called_by, input, nhãn) + bảng mã thoát `bench.toml` | 10 | 2 mơ hồ (R2-015, R2-017) | `called_by` nội bộ kiểm qua Main (`bench/main.py:312-313, 360`) |
| C3 kiểu dữ liệu | ~40 kiểu (so tên khóa và thứ tự với `*_KEYS` ở entities/routers và `configs.toml`) | ~40 | 0 | Chưa so từng `\|null` ở giá trị chạy thật; chỉ so khóa |
| C4 shared_values / số cấu hình | 7 khóa shared_values; 8 ngưỡng Bảng 7.2; 2 ngưỡng tốc độ đọc; `manifest_version` | 16 | 3 (R2-008, R2-014, R2-020) | Chưa grep toàn bộ số ghi cứng trong `.py` |
| C5 luật bắt buộc | 7 (không import torch/comet/jiwer ở Main; không socket/bind; đồng hồ đơn điệu; chữ ghi đĩa chỉ ở chế độ đo; token/ready-file ngoài thư mục lần chạy và xóa sau đọc; không localStorage; không git) | 7 | 0 | Bằng chứng: grep `import torch\|socket\|time.time` và `run_replay/services.py:245,284,352-357`. Bench không có máy chủ nên không có kiểm Host/Origin |
| C6 số và khẳng định trong tài liệu | ~26 (CLAUDE.md mục 1, 2, 4, 5, 6; `.docs` 02 Bảng 7.2, 03 mục 5.3, 5.4, 7.1, Bảng 3.2; README_dev; requirements) | ~17 | 9 | Chưa đối chiếu Bảng 6.1 giấy phép (thuộc nhiều layer) |
| C7 lộ trình | ~14 (B-001..B-011 so `git log`, roadmap v1-v4, CLAUDE.md mục 7, tên tệp plan) | ~10 | 4 (R2-012, R2-013, R2-024 và ghi chú) | Ngày audit và mã commit trong roadmap v1 chưa dò từng cái |
| C8 mồ côi | 292 khóa cấu hình tìm theo tên trong mã (0 khóa thừa; `cli_exit_codes` tra động); 10 điểm giao tiếp hợp đồng có mã; mã không có trong hợp đồng; TODO/FIXME | 291+ | 1 (R2-016) | Tìm theo tên là thô: khóa có thể được đọc mà không dùng |
| C9 tài liệu mâu thuẫn tài liệu | 6 cặp | 3 | 3 (R2-008, R2-009, R2-018) | |

## 3. Mười phát hiện nặng nhất (lệnh tái tạo)
1. **R2-001..007 (B)** Bảy workflow bench vẫn `đang_chờ_triển_khai`. `grep -n "status:" .contracts/data_schema.yaml` (dòng 906-1014 và chú thích dòng 22); mã: `ls bench/workflows/*/routers.py`; số test: `bench\.venv\Scripts\python -m pytest bench\tests --collect-only -q`.
2. **R2-008 (B, cần quyết)** Ngưỡng WER en 12%: `bench/workflows/summarize_runs/configs.toml:45-47` và `.docs/LiveTranslate_02_KyThuat.md:486`; đo thật `.docs/LiveTranslate_02_KyThuat.md:591` (18-28%); Parakeet 4,1% ở dòng 184.
3. **R2-009 (B)** Bước 1 của quy tắc 7.1 còn "doanh nghiệp": `sed -n 227,236p .docs/LiveTranslate_03_QuyTrinh.md` so `CLAUDE.md:135`.
4. **R2-010 (B)** `ls bench/orders` (chỉ bản 1.0.0, `mt-envit5.json:34` glossary null); đơn 1.1.0 ở `results/bench/b010_order_mt-envit5-1.1.0.json`; `bench/README_dev.md:84-95`.
5. **R2-011 (B)** `CLAUDE.md:25` và `:30`; `grep -n 'CLI_COMMANDS\[' bench/main.py` (7 lệnh); `.contracts/api_contract.yaml:533-536`.
6. **R2-012 (B)** `sed -n 12,20p .plans/roadmap_v3.md`; `git log --oneline | grep B-010`; `grep -rn B-010 .plans/roadmap_v3.md .plans/v3/implementation_plan.md` (rỗng).
7. **R2-013 (B)** `bench\.venv\Scripts\python -m pytest bench\tests --collect-only -q | tail -1` (866); `grep -c "def test_" scripts/log_tools/tests/*.py` (20); `CLAUDE.md:152`.
8. **R2-014 (B, cần quyết)** `grep -n manifest_version bench/workflows/build_pack/configs.toml engine/workflows/manage_packs/configs.toml`; không có trong `shared_values` (`.contracts/data_schema.yaml:508-565`).
9. **R2-015 (B, cần quyết)** `bench/workflows/run_text_eval/routers.py:86-96`, `bench/workflows/score_text_eval/routers.py:52-55` so `run_replay/routers.py:102-104`.
10. **R2-017 (B, cần quyết)** `bench/README_dev.md:245` so `.contracts/api_contract.yaml:533-545`; phía engine chưa đọc (thuộc R-001).

## 4. Câu hỏi cho Orchestrator
1. Giá trị `status` nào cho workflow đã audit đạt: `đã_hoàn_thiện`, hay giữ `đang_triển_khai` vì còn việc v4 (B-012, B-013)?
2. Ngưỡng WER en trong Bảng 7.2 chỉ áp cho giọng bản ngữ hay cho người dùng thật? Bench đang báo vượt ngưỡng 12% với mọi lần đo tiếng Anh hiện có.
3. `environment.json` của text-eval (R2-016) giữ hay bỏ? Có nên thêm cho `run_replay` cho đồng bộ (quy ước 8)?
4. Có thêm đơn `mt-envit5` 1.1.0 vào `bench/orders/` (làn bench ghi) hay giữ ở `results/bench/`?

## 5. Chưa kiểm
- Phía engine của `engine translate-text`/`replay-web` (R2-017): thuộc R-001, không đọc thư mục engine ngoài `grep` hai cấu hình.
- Nội dung từng test (chỉ đếm theo `--collect-only` và đối chiếu `*_KEYS`); không chạy test, COMET, trình duyệt.
- Bảng 6.1 (giấy phép) của `.docs` 02 và mục 4.12/5 (đóng gói): thuộc làn khác.
- `requirements.txt`: không xác minh tên gói lạ (`httpcore2`, `httpx2`) và ngày phát hành ghi trong chú thích, vì không gọi mạng.
- Ngày audit, hash commit trong roadmap v1-v2 ngoài các mã B-001..B-011; thư mục `.reviews/audits/bench/` không mở.
- Số ghi cứng trong `.py` (C4): chưa grep hết; chỉ cấu hình TOML và các `*_KEYS`.
- Chưa đọc đầy đủ `services.py` của score_run/summarize_runs để kiểm công thức (p95 thứ hạng gần nhất, bootstrap) với README; chỉ đọc cấu hình và mô tả.

## 6. Khối checkpoint (giao thức 07)
```
===WCA-CHECKPOINT-START===
workflow: consistency_review
clause: clause_c_bench
component: report
last_updated_by: coding-agent@2026-11-16#R-002
EXPERIENCES: []
UNSOLVED_PROBLEMS:
  - R2-008, R2-014, R2-015, R2-017 cần Orchestrator quyết định
EVIDENCE:
  - claim: bench có 866 test thu được; 10/10 điểm giao tiếp khớp hợp đồng 2.2.0
    how: bench\.venv\Scripts\python -m pytest bench\tests --collect-only -q ; đọc routers.py và api_contract.yaml:660-785
    result: 866 tests collected; 0 điểm giao tiếp lệch
NOTES: Chỉ đọc; chỉ ghi r002_findings.md và r002_findings.csv. Chưa kiểm: xem mục 5.
===WCA-CHECKPOINT-END===
```
