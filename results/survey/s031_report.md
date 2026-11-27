# S-031 phần A — README, K5, test ×3 (27/11/2026, đợt 96)

Phần B: `results/survey/s031_lane_switch.md`.

## Đã làm

| Việc | Kết quả |
|---|---|
| README | `scripts/survey/README_survey.md`: thêm mục "Chạy bộ test của `scripts/`" (venv `scripts\survey\.venv` cho mọi bộ trừ `dataset_tools`, venv riêng cho `dataset_tools`, vòng lặp lệnh của audit_wave94 mục 7, kỳ vọng 403) |
| K5 (chỉ báo cáo) | Quét 12 tệp cấu hình ở 11 thư mục con. Khóa không có chỗ đọc (tìm tên khóa trong mã không phải test, cùng thư mục): `a0_data/config.toml` `measure_min_ok`, `chk_licenses`; `context_survey/context_config.toml` `models_root`; `de_survey/config.toml` `size.zip_level`; `soak/configs.toml` `verdict.bytes_per_mb`. `keys.item` ở `baseline`/`core_survey` được đọc qua `CFG["keys"]` (không phải khóa thừa). Chiều ngược (mã đọc khóa không có trong tệp): các khóa tìm thấy đều là trường bản ghi dữ liệu, không phải cấu hình. Không sửa gì. Hạn chế: so khớp theo tên khóa, đọc động bằng chuỗi ghép sẽ lọt |
| K12 | 12 tệp TOML: không có BOM |

## Test ×3 sau lần sửa cuối

Mỗi lần 13 bộ: punct_survey 133, a0_data 33, log_tools 20, asr_survey 25, baseline 16, context_survey 18, core_survey 21, de_survey 7, l2arctic_t7 5, ru_survey 6, soak 40, survey 36, dataset_tools 43 = **403 passed**, 0 lỗi, cả ba lần. Log: `s031_final_run1.txt`, `s031_final_run2.txt`, `s031_final_run3.txt` (UTF-16 do PowerShell `Out-File`).

## Mtime (giờ VN)

Tệp sửa cuối: `lane_switch_review.py` 16:05:21, `README_survey.md` 16:06:47. Log: run1 bắt đầu 16:07:01, run3 xong 16:16:20. Mọi log mới hơn mọi tệp đã sửa trong `scripts/`.

## Chưa kiểm

K5 chỉ bằng tên khóa. `scripts/lane_switch_review/` chưa có test (script chỉ đọc, không nằm trong 403).

## Checkpoint

```
phiên: S-031 phần A; xong: README, K5 báo cáo, test x3 = 403
chưa kiểm: khóa cấu hình đọc động
không làm: không sửa khóa thừa, không git
```
