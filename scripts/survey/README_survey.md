# Khảo sát mô hình S-001 (scripts/survey)

Script đo riêng, **không thuộc layer nào, không vào bộ cài**. Kết quả nằm ở `results/survey/`. Mô hình nằm ở `E:\LiveTranslate_models\` (ngoài kho).

## Dựng venv (Python 3.11, luôn gọi `py -3.11`)

```
py -3.11 -m venv scripts\survey\.venv
scripts\survey\.venv\Scripts\python -m pip install -r scripts\survey\requirements-survey.txt
```

`torch` (bản CPU, từ `https://download.pytorch.org/whl/cpu`) chỉ để chuyển đổi mô hình và kiểm log-mel; các tiến trình đo **không** import nó (mọi dòng kết quả có `torch_imported`).

Máy này có Avast/AVG Web Shield chặn TLS bằng chứng chỉ riêng. Trước khi dùng pip/urllib/huggingface_hub:

```
py -3.11 scripts\survey\make_ca_bundle.py E:\LiveTranslate_models\_ca_bundle.pem
set SSL_CERT_FILE=E:\LiveTranslate_models\_ca_bundle.pem
set PIP_CERT=%SSL_CERT_FILE%
set REQUESTS_CA_BUNDLE=%SSL_CERT_FILE%
```

Cách này giữ nguyên việc xác minh chứng chỉ (dùng kho tin cậy của Windows); không tắt diệt virus, không dùng `--trusted-host`.

## Chạy bộ test của `scripts/`

Venv `scripts\survey\.venv` chạy mọi bộ test của `scripts/` **trừ `dataset_tools`**; `dataset_tools` dùng venv riêng `scripts\dataset_tools\.venv`. Vòng lặp (PowerShell, từ `E:\LiveTranslate`; kỳ vọng tổng 403):

```
foreach ($d in 'punct_survey','a0_data','log_tools','asr_survey','baseline','context_survey','core_survey','de_survey','l2arctic_t7','ru_survey','soak','survey') { "== $d"; scripts\survey\.venv\Scripts\python -m pytest scripts\$d\tests -q -p no:cacheprovider | Select-Object -Last 1 }
scripts\dataset_tools\.venv\Scripts\python -m pytest scripts\dataset_tools\tests -q -p no:cacheprovider | Select-Object -Last 1
```

## Thứ tự chạy

| Bước | Lệnh | Đầu ra |
|---|---|---|
| 1 | `survey_main.py env` (= `env_report.py`, dùng `cpu_topology.py`) | `s001_env.jsonl` |
| 2 | `fetch_github.py`, `fetch_hf.py`, `convert_ct2.py`, `convert_envit5.py`, `verify_logmel.py` | `s001_models.jsonl`, `s001_logmel_check.json` |
| 3 | `fetch_licenses.py` | `licenses/<thành_phần>/<ngày>/`, viết tay `s001_license_check.md` |
| 4 | `bench_asr.py all` | `s001_asr_speed.jsonl` |
| 5 | `bench_mt.py all` | `s001_mt_speed.jsonl` |
| 6 | `bench_concurrent.py all` | `s001_concurrent.jsonl` |
| 7 | `make_report.py` (bảng tổng hợp từ JSONL) rồi viết `s001_report.md` | `s001_report_tables.md`, `s001_report.md` |

`survey_main.py` chỉ điều phối (gọi tuần tự các bước 1, 4, 5, 6, 7) và giữ khối checkpoint. Kiểm hash mô hình: `verify_models.py`.

## Quy ước đo

- Mỗi cấu hình chạy ở tiến trình riêng; bỏ 1 lượt làm nóng, đo 10 lượt; báo trung vị và p95.
- Ba bộ nhân giả lập bằng `psutil.cpu_affinity` (**không** mô phỏng cache hay băng thông): `E4` = nhân logic 8-11 (4 nhân E), `P4` = 0,2,4,6 (4 nhân P, một luồng mỗi nhân), `full` = 0-11. Chỉ số đo được từ `GetSystemCpuSetInformation` (`cpu_topology.py`).
- Trước mỗi cấu hình đo tải nền 10 s (`baseline_cpu_pct`; > 15% thì chờ, tối đa 120 s rồi gắn `noisy_baseline`). Nghỉ 30 s giữa cấu hình, 60 s sau mô hình lớn.
- "Nạp lạnh" = lần nạp đầu trong tiến trình mới; cache tệp của hệ điều hành **không** xóa được nếu không có quyền admin.
- Âm thanh chỉ lấy từ `test_wavs/` của gói nhà phát hành (`audio_source: vendor_test_wavs`); câu dịch do agent viết (`text_source: agent_written_speed_only`). Không dùng để kết luận chất lượng.
