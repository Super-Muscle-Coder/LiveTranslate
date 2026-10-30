# S-002 — chất lượng mô hình trên dữ liệu thật D-1a

Khảo sát phần 2 (chất lượng). Script độc lập với engine và bench: mô hình chạy trực tiếp qua thư viện, như S-001. **Chỉ phần `selection`; phần `test` không bao giờ được nạp** (`s002_common.load_clips` từ chối yêu cầu `test` và bỏ đoạn `test` trước khi dựng đường dẫn âm thanh). Dữ liệu chỉ đọc ở `E:\LiveTranslateData\datasets\`; âm thanh không ghi ra đĩa (đổi tần số trong bộ nhớ).

Kết luận chỉ đúng cho **một giọng, một micro laptop**. Ngọng/cà lăm ở `ds-mispron`, `ds-disfluent` là mô phỏng.

## Thứ tự lệnh (từ gốc `E:\LiveTranslate`)

```
scripts\survey\.venv\Scripts\python scripts\survey\s002_main.py --phase asr      # Việc 2, 675 dòng, chạy lại thì bỏ qua đoạn đã có
scripts\survey\.venv\Scripts\python scripts\survey\s002_main.py --phase norm     # đối chiếu chuẩn hóa với bench (phải 0 khác)
scripts\survey\.venv\Scripts\python scripts\survey\s002_main.py --phase mt       # Việc 3, ghi lại cả tệp s002_mt.jsonl
scripts\survey\.venv\Scripts\python scripts\survey\s002_main.py --phase report   # Việc 4, s002_report.md + s002_summary.json
scripts\survey\.venv\Scripts\python -m pytest scripts\survey\tests -q            # test
```

Đặt `PYTHONUTF8=1` nếu console là cp1258. Chạy từng mô hình: `s002_main.py --phase asr zipformer_vi`.

## Thời gian ước tính (máy phát triển, 2 luồng, máy bận bởi P-000)

| Bước | Thời gian |
|---|---|
| `asr` (5 mô hình × 132-135 đoạn) | khoảng 12 phút (PhoWhisper-small chậm nhất) |
| `norm` | vài giây |
| `mt` (708 bản dịch + COMET) | vài phút |
| `report` | khoảng 1 phút (bootstrap 1000 vòng) |

`decode_seconds` trong `s002_asr.jsonl` chỉ để tham khảo (máy bận): tốc độ và bộ nhớ lấy từ S-001.

## Đầu ra (`results/survey/`, tệp mới)

| Tệp | Nội dung |
|---|---|
| `s002_asr.jsonl` | một dòng mỗi đoạn × mô hình: `hypothesis`, `reference`, `ref_words`, `errors`, `ref_chars`, `char_errors`, `decode_seconds`, phiên bản thư viện; `ds-disfluent` thêm `errors_no_fillers`; `ds-silence` có `hyp_words`, `hyp_head` |
| `s002_mt.jsonl` | đoạn × mô hình × chiều × dạng nguồn (a/b/c): `hypothesis`, `chrf`, `comet`; dòng cuối `run_summary` (đoạn `test` bị bỏ / được nạp) |
| `s002_run_log.jsonl` | mỗi mô hình nhận dạng: số đoạn theo bộ, số đoạn `test` bị bỏ, `test_clips_loaded` |
| `s002_norm_check.json` | đối chiếu chuẩn hóa với bench |
| `s002_report.md`, `s002_summary.json` | báo cáo tiếng Việt và số liệu máy đọc |

## Quy ước

- Chuẩn hóa chữ = rule S3 của B-003 (NFC, thường, dấu thanh kiểu mới ở `oa/oe/uy`, số 0-999 999 đọc thành chữ, bỏ dấu câu trừ dấu nháy trong từ, gộp khoảng trắng). Bảng đọc số chép vào `s002_common.py`; `--phase norm` chạy hàm của bench trong tiến trình con `bench\.venv` (không import chéo).
- WER/CER gộp = tổng lỗi / tổng từ (CER không tính khoảng trắng). Bootstrap ghép cặp theo đoạn, 1000 vòng, seed `20261030`, khoảng tin cậy 95% = phân vị 2,5 và 97,5.
- `ds-disfluent`: báo hai WER, thứ hai bỏ từ đệm đứng riêng khỏi **bản nhận dạng** (danh sách `FILLERS` trong `s002_common.py`).
- `ds-silence`: chỉ đếm từ sinh ra, không có WER.
- Parakeet và Zipformer nạp với `model_type=""` (mặc định `'transducer'` làm Parakeet hủy tiến trình). Mọi mô hình greedy, 2 luồng, không giới hạn nhân.
- Dịch trên chữ **đúng** (cô lập lỗi nhận dạng). envit5 lấy từ gói `mt-envit5-1.0.0.zip` (giải nén vào thư mục tạm, sha256 kiểm theo `manifest.json`, tiền tố đọc từ `ct2_options.json`). OPUS-MT từ `E:\LiveTranslate_models\opus_mt_*_ct2_int8`.
- Dạng nguồn envit5: (a) chữ đúng; (b) bỏ dấu câu, thường, qua quy tắc R10 của engine; (c) bỏ dấu câu, thường. (b)/(c) chỉ trên `ds-clean`.

## COMET

`unbabel-comet` không cài được vào venv khảo sát (cần numpy 1.26, venv có numpy 2.4.6; xem `bench\README_dev.md`). `s002_mt.py` chạy `bench\comet\score_comet.py` bằng `bench\comet\.venv` làm tiến trình con (chỉ đọc bench, không sửa), mô hình ở `E:\LiveTranslate_models\comet` (đã tải từ B-004, không tải lại). CPU, offline.

## Thư viện thêm vào `requirements-survey.txt`

`sacrebleu 2.6.0` (kéo `portalocker`, `lxml`, `tabulate`), `pytest 9.2.0` (kéo `iniconfig`, `pluggy`). Cài theo quy ước 16: `py -3.11 -m pip --python scripts\survey\.venv\Scripts\python.exe install sacrebleu pytest`.

## Lưu ý đọc kết quả

- Sáu bộ thử khó dùng **cùng 24 câu** (đều nằm trong `ds-clean`), nên kết quả dịch của chúng giống hệt nhau; so sánh nhận dạng giữa các điều kiện thu là so sánh cùng tập câu.
- PhoWhisper giải mã cả đoạn không qua VAD; trên nhiễu 60 s nó sinh 36-39 từ (ds-silence). Chưa nói được gì về chuỗi xử lý có VAD.
