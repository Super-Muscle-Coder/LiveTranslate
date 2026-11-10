# B-009 — báo cáo (score_text_eval, `bench text-score`)

**Kết luận:** làm xong Việc 0-9 theo plan, hợp đồng 2.2.0. Toàn bộ `bench\tests`: **856 passed, 10 skipped** (`b009_full_pytest.txt`). Test mới + bị ảnh hưởng: **280 passed ×3** (`b009_new_1..3.txt`). E2E thật hai chiều xanh (`b009_e2e.txt`).

## Baseline (Việc 0)
`b009_baseline_pytest.txt`: 708 passed, 9 skipped, 1 failed (`test_the_contract_is_still_2_1_0`, đúng như dự kiến vì 2.2.0). Skipped 9 (không phải 10) vì lần này đặt `LT_COMET_DIR` nên test COMET thật chạy. Lưu ý trung thực: baseline chạy nền trong lúc tôi đã bắt đầu sửa `run_text_eval` và `main.py`; module nạp lúc gom test nên kết quả vẫn khớp kỳ vọng, nhưng không tách bạch tuyệt đối.
Sửa được phép: `CONTRACT_VERSION` của test B-008 → `2.2.0`; F2 (`SCORE_RUN_TOML = BENCH_DIR`) đã khôi phục. Sửa thêm một test ghim khác do thêm lệnh: `test_main_b003` (tập lệnh con thêm `text-score`, đổi tên thành "seven").

## Quy tắc đã cài và chỗ tôi tự chọn
- `run_text_eval` thêm `read_manifest` (router/service, `QUERY_KEYS`): 404 khi thiếu tệp, `ValueError` khi sai hình dạng (không 400, đúng hợp đồng).
- `score_text_eval` mới: kiểm đơn 400 → 404 (manifest, meta) → đọc 422 → chấm → ghi `text_score.json` (ghi tạm + `os.replace`, ghi đè được). Ghép theo `sentence_id`; meta chiều khác bị bỏ qua (cảnh báo stderr) nhưng vẫn kiểm hình dạng và trùng id.
- Tự chọn: (a) chrF++ chạy trên chữ đã NFC (score_run không chuẩn hóa; thang 0-100 như score_run, COMET [0,1]); (b) `comet_model` = `Unbabel/wmt22-comet-da@<commit>` đọc từ siêu dữ liệu tải, score_run không có tiền lệ ghi nhãn; (c) con COMET lỗi → RuntimeError lên Main (500), như score_run; (d) tập con không còn mẫu → percentile_pair toàn 0, `sample_count` 0.

## Tệp
Mới: `bench/workflows/score_text_eval/*`, `bench/tests/score_text_eval/*`, `tests/contract/test_b009_contract.py`, `tests/main/test_main_b009.py`, `tests/run_text_eval/test_te_read_manifest.py` (gồm ca chọn câu theo ngôn ngữ, F3), `tests/e2e/test_e2e_text_score.py`. Sửa: `bench/main.py`, `bench/pytest.ini`, `bench/README_dev.md`, `run_text_eval/{entities,services,routers}.py`, hai test ghim.

## Phép cắn (khôi phục từ bản sao, đã diff)
1. Bỏ lọc `owner_reference` ở `owner_rewritten` → đỏ. 2. Không bỏ câu index 0 → đỏ. 3. Ghép meta theo vị trí → đỏ. (Chạy `-x`, mỗi phép 1 failed.)

## E2E thật (bộ v3_dev, engine thật, COMET thật, CPU; `LT_E2E=1`)
| chiều | câu | chrF++ | COMET | thuật ngữ | ms median / p95 | không câu đầu median / p95 | eval s | score s |
|---|---|---|---|---|---|---|---|---|
| vi→en overall | 170 | 54.42 | 0.8452 | 13/26 | 94.0 / 172.0 | 94.0 / 172.0 (n=169) | 22.6 | 150.3 |
| en→vi overall | 174 | 52.16 | 0.8738 | 17/35 | 109.5 / 203.0 | 109.0 / 203.0 (n=173) | 21.9 | 80.3 |
`owner_rewritten`: null ở cả hai chiều (bộ hiện tại không có dòng `||*`). Mọi câu có tham chiếu đều có điểm trong thang; không câu thiếu điểm. Không diễn giải.

## Chưa kiểm
- Ca `owner_rewritten` khác null chỉ kiểm bằng test đơn vị, chưa trên dữ liệu thật.
- `check_scope.py --lanes-file .plans\lanes\wave38.toml check`: `ok: true`, B-009 28 tệp, không tệp ngoài làn/cấm.
- Chưa chạy lại baseline sau khi tách riêng khỏi việc sửa code.
