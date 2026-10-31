# S-006 — đối chiếu WER tiếng Anh của Parakeet trên LibriSpeech test-clean

Chẩn đoán, không thay số D-1a. Nguồn dữ liệu duy nhất: OpenSLR SLR12 (CC BY 4.0). Dữ liệu tải về nằm ngoài kho: `E:\LiveTranslateData\public\librispeech\`.

## Thứ tự lệnh (từ gốc `E:\LiveTranslate`, đặt `PYTHONUTF8=1`)

```
scripts\survey\.venv\Scripts\python scripts\survey\s006_fetch.py          # Việc 1: tải, kiểm MD5, giải nén, s006_data.json, s006_license/
scripts\survey\.venv\Scripts\python scripts\survey\s006_contractions.py   # Việc 2: dạng rút gọn trên D-1a, s006_contractions.json
scripts\survey\.venv\Scripts\python scripts\survey\s006_librispeech.py    # Việc 3: in dòng cổng, chờ gõ `chạy`; --approved bỏ qua chờ; --limit N thử nhanh
scripts\survey\.venv\Scripts\python scripts\survey\s006_report.py         # Việc 4: s006_report.md, s006_summary.json
scripts\survey\.venv\Scripts\python -m pytest scripts\survey\tests\test_s006_basics.py -q
```

Việc 3 chạy lại thì bỏ qua câu đã có trong `s006_asr.jsonl`. Giải mã dùng đúng cấu hình S-002 (`s002_asr.build`, 2 luồng, tham lam, cả câu, không VAD).

## Đầu ra (`results/survey/`, tệp mới)

| Tệp | Nội dung |
|---|---|
| `s006_data.json` | URL, MD5, số câu, số giờ, số công bố của nhà phát hành |
| `s006_license/` | bản chụp trang SLR12, `md5sum.txt`, thẻ mô hình Parakeet, `meta.json` |
| `s006_contractions.json` | bảng Việc 2 |
| `s006_asr.jsonl` | một dòng mỗi câu: chữ tham chiếu, giả thuyết, số lỗi chính thức và chẩn đoán |
| `s006_run_log.jsonl`, `s006_summary.json`, `s006_report.md` | nhật ký, số máy đọc, báo cáo |

`decode_seconds` không phải số đo tốc độ (máy dùng chung với phiên khác). Số chẩn đoán dạng rút gọn không được trộn vào số chính thức.
