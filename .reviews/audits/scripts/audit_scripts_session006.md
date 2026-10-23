# Audit phiên 006 — scripts (S-004: chia phần theo câu, bộ thử khó cho một người nói)

Orchestrator · 23/10/2026 · Plan: `.plans/scripts/session006_plan.md` · Mã audit: nhánh `claude/dataset-tools-session-006-7ftabi`, commit `47e3e31` (6 tệp trong `scripts/dataset_tools/`).

## 1. Kết luận: **Đạt**

Điều kiện còn treo từ S-003 (micro thu được tiếng khi nói, đỉnh ≥ −30 dBFS) **không thuộc phiên này** và vẫn chặn việc thu thật.

## 2. Phạm vi và cách phiên được chạy

- Agent chạy trong **container đám mây** (Linux, Python 3.13) thay vì Windows Terminal cục bộ như prompt yêu cầu; mã không có trên máy chủ dự án. Chủ dự án cho phép ngoại lệ một lần: commit `CAC:` và push **nhánh phụ**, không đụng `master`. Từ đây là quy ước 17 trong CLAUDE.md.
- Phạm vi: commit chỉ gồm 6 tệp trong `scripts/dataset_tools/` (`dt.py`, `config.toml`, `README.md`, `tests/test_dt.py`, `tests/conftest.py`, `examples/script_stress_example.jsonl`). Không đụng `.contracts/`, `.plans/`, `engine/`. `requirements.txt` không đổi (đúng: không thêm thư viện).

## 3. Tự chạy lại (không dựa vào báo cáo)

| Việc | Kết quả |
|---|---|
| `pytest scripts/dataset_tools/tests -q` trên **Python 3.11.17** (venv sạch từ `requirements.txt`), 3 lần | `43 passed` ×3 (khớp báo cáo: 27 cũ + 16 mới; agent chạy 3.13, nên đây là bằng chứng mới trên đúng phiên bản dự án) |
| `check-script` trên `d001_script.jsonl` | `ok: true`, 200 câu, 50 thuật ngữ, 0 vấn đề |
| `split-sentences --seed 20261022` | 120 selection / 80 test; mỗi ngôn ngữ 60/40; mỗi thể loại 30/20; chạy lại hai lần ra cùng tệp (`cmp`); seed 7 ra tệp khác |
| **Tính lại độc lập** từ `split.csv` bằng đoạn mã riêng | Khớp từng tầng (ngôn ngữ × thể loại × có thuật ngữ): ví dụ vi/lecture/có thuật ngữ 5 selection + 3 test; phủ đủ 200 câu, không trùng |
| `pick-stress --per-language 20 --seed 20261022` | 40 câu: 20 vi + 20 en, mỗi (ngôn ngữ, thể loại) đúng 5, mỗi ngôn ngữ 12 selection / 8 test, 8 câu thuật ngữ mỗi ngôn ngữ; một người nói `spk01`; tập con của kịch bản |
| Độ ổn định khi sửa kịch bản | Xóa `vi-040` khỏi kịch bản: chỉ **1** câu khác (`vi-031`) đổi phần |
| `assign` một người nói | 200 câu, 200 mã khác nhau |

## 4. Phép cắn (cố ý làm sai `dt.py` rồi chạy 43 test)

14 phép: 11 bị bắt (thiếu câu trong tệp chia mặc định `selection`; nhãn `condition` không vào tệp kèm; giá trị `split` sai; `pick-stress` bỏ qua phần; bỏ kiểm thuật ngữ tối thiểu; bỏ `seed`; bỏ kiểm bội số thể loại; sai cận tầng nhỏ; bỏ ưu tiên câu thuật ngữ; bỏ cảnh báo `--split-file` với kind không chia). 3 không bị bắt:

| Phép | Đánh giá |
|---|---|
| Làm tròn phần test bằng sàn thay vì làm tròn gần nhất | **Có hậu quả:** trên kịch bản thật cho tệp khác, nhưng không test nào khóa cách làm tròn. Việc **S-005 (F-a)**: thêm test ghim đầu ra trên một tầng cỡ lẻ |
| Bỏ kiểm trùng mã trong `split.csv` | Nhẹ. **F-b** |
| Bỏ riêng một trong hai chỗ kiểm loại trừ `--split-file`/`--test-speakers` | Không phải lỗ hổng: có hai chỗ kiểm lặp nhau, bỏ cả hai thì test bắt được |

## 5. Đọc mã

- `split_sentences`: xếp tầng theo băm sha256(seed:mục đích:mã câu), số câu test của tầng = mục tiêu tích lũy làm tròn trừ số đã giao; tầng 1 câu vào selection; đúng như plan. Chia theo **câu**, không phụ thuộc thứ tự dòng.
- `build_manifest`: `split` theo `sentence_id`; câu thiếu trong tệp chia là lỗi (không mặc định); `silence_noise`/`calibration` bỏ qua `--split-file` kèm cảnh báo; manifest vẫn đúng tập khóa hợp đồng (test so với `data_schema.yaml`); `condition` chỉ ở tệp kèm.
- Hành vi cũ giữ nguyên: 27 test cũ qua, `--test-speakers` không đổi.

## 6. Việc chuyển phiên sau / lưu ý cho chủ dự án

- **F-a, F-b** (mục 4): gom vào lần sửa công cụ kế tiếp, không chặn thu.
- README mục 8 có lệnh `--clip-ids vi-017-spk01,en-042-spk01` cho hiệu chuẩn: **đó chỉ là ví dụ**. Chọn đoạn thật sau khi thu: dài 8-12 giây, thuộc phần `selection`, đọc rõ (kế hoạch D-1 mục 5). Công cụ không tự chọn.
- Chưa chạy thật micro (cloud không có micro): đường thu `record` vẫn chỉ được kiểm bằng thiết bị giả (như S-003). Điều kiện micro của S-003 còn nguyên.
- Mã vào cây cục bộ bằng cách Orchestrator ghi đúng 6 tệp đã audit từ nhánh vào `E:\LiveTranslate\scripts\dataset_tools\` (khớp từng byte với commit `47e3e31`); chủ dự án chạy lại pytest 3 lần bằng venv Windows rồi commit `CAC:`. Nhánh phụ có thể xóa trên GitHub sau đó.
