# Khảo sát S-001b (scripts/survey, tệp `s001b_*`)

Phần 1/3 (phiên 002): công cụ đo thời gian CPU, kiểm tùy chọn tắt chờ bận, quét số luồng nhận dạng. Dùng lại mã S-001 bằng `import`; không sửa tệp S-001. Venv: `scripts\survey\.venv` (không cài gói mới).

## Thứ tự chạy

| Bước | Lệnh | Đầu ra |
|---|---|---|
| 1 | `s001b_main.py --phase spin` (= `s001b_spin_check.py`, chỉ đọc) | `results/survey/s001b_spin_api_check.json` |
| 2 | `s001b_main.py --phase asr [zipformer_vi \| parakeet_tdt_0.6b_v2]` (chạy lại được, bỏ qua cấu hình đã `status: ok`) | `results/survey/s001b_asr_threads.jsonl`, tiến độ ở `_s001b_run.log` |

Máy phải yên khi chạy bước 2 (Zipformer 27 cấu hình ≈ 45 phút, Parakeet 10 cấu hình ≈ 40 phút). Phase `mt`, `conc`, `report` do phiên 003, 004 thêm.

Phần 2/3 (phiên 003):

| Bước | Lệnh | Đầu ra |
|---|---|---|
| 3 | `s001b_main.py --phase os` (3 phút, máy dùng được) | `results/survey/s001b_os_threads.json` |
| 4 | `s001b_main.py --phase mt` (33 cấu hình ≈ 75 phút, máy yên; chạy lại được) | `s001b_mt_threads.jsonl`, `s001b_best_variant.json` |

`s001b_mt_threads.py` đặt `OMP_WAIT_POLICY`/`KMP_BLOCKTIME` qua `env` của tiến trình con; `best_variant` = biến thể có p95 thấp nhất ở 2 luồng.

Phần 3/3 (phiên 004):

| Bước | Lệnh | Đầu ra |
|---|---|---|
| 5 | `s001b_main.py --phase conc` (24 cấu hình ≈ 47 phút, máy yên; chạy lại được) | `s001b_concurrent_threads.jsonl` |
| 5b | `s001b_main.py --phase conc_repeat` (tùy chọn, 6 lượt ≈ 10 phút) | thêm dòng `run_tag` rep2/rep3 |
| 6 | `s001b_main.py --phase report` | `s001b_report_tables.md`; `s001b_report.md` viết tay |

## Tệp

- `s001b_common.py`: năm bộ nhân (`P2`, `P2HT`, `P4`, `P4HT`, `E4`, suy ra từ `cpu_topology`), ngưỡng tải nền 10%, `cpu_times_snapshot`/`cpu_stats` (`cpu_over_wall` = CPU user+system của tiến trình / thời gian đồng hồ đơn điệu, chỉ trên các lượt đo), `run_child_env` (tiến trình con có `env` riêng), bỏ qua cấu hình đã ghi.
- `s001b_spin_check.py`: tham số/chuỗi `spin` của sherpa-onnx và ONNX Runtime, runtime OpenMP của CTranslate2 (`ct2_env_variants_applicable` là đầu vào của phiên 003).
- `s001b_asr_threads.py`: quét `num_threads` theo bộ nhân, đoạn 10 s.
- Mỗi dòng JSONL: trường chung S-001 + `logical_cpus_available`, `physical_cores_in_set`, `spin_disabled`, `cpu_seconds_total`, `wall_seconds_total`, `cpu_over_wall`, `rss_peak_mb`.

Số luồng lớn hơn số nhân của bộ là cố ý (mô phỏng quá tải). Âm thanh chỉ là `test_wavs` của nhà phát hành, không dùng để kết luận chất lượng.
