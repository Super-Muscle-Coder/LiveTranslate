# S-020 — A0 dữ liệu: bộ phát triển và bộ kiểm tra lời nói dài, nói liền

**Nhãn bắt buộc:** FLEURS = **dữ liệu dựng từ âm thanh thật, nối khác người nói cùng giới tính (built from real audio, spliced across different same-gender speakers)**. L2-ARCTIC = dữ liệu dựng từ âm thanh thật, nối câu của cùng một người nói.

**Kết luận:** xong. 7 bộ dựng đủ (mỗi bộ 40 đoạn), `validate-dataset` 0 vấn đề trên cả 7, test 4 passed ×3, 3 phép cắn đều bắt được. Chữ của bộ test không mở và không in; chỉ ghi băm.

## Cách dựng
- Hạt `20261120`; mỗi (ngôn ngữ, phần) có bộ sinh số riêng `Random("hạt|ngôn ngữ|phần")`. Mỗi đoạn chỉ dùng câu của **một giới tính** (FLEURS, luân phiên theo giới tính có trong phần đó) hoặc **một người nói** (L2); không dùng lại câu giữa các đoạn, không lặp id câu trong một đoạn. Đoạn dài 32–90 s.
- Khoảng lặng giữa hai câu chọn theo hạt từ {150, 250, 350, 600, 900} ms. Tạp âm là cửa sổ 150 ms lặng nhất cắt từ chính câu trước (lát xuôi/ngược, vuốt 10 ms) nếu RMS < 0,02; không thì tạp âm trắng rất nhỏ (cột "lặng từ bản ghi / tổng hợp").
- Đầu ra WAV PCM 16 bit mono 16 kHz (L2 đổi từ 44,1 kHz bằng soxr).
- Đáp án nằm cạnh manifest ở `answer_key.json`: mỗi câu có `start_ms`, `end_ms`, `gap_before_ms`, id câu gốc, chữ tham chiếu; mỗi ranh giới có `position_ms`, `gap_ms`, `next_start_ms`. `reference_text` trong manifest là các câu nối bằng dấu cách, giữ dấu câu của `raw_transcription` FLEURS. Manifest chứa được đáp án, không thêm trường nào, không phải dừng.
- `kind` = `natural_speech` (bench chấm được chữ). `split`: dev = `selection`, test = `test`. `speaker_id` FLEURS = `fleurs-male` / `fleurs-female` (nhóm giới tính, không phải một người).
- Vị trí: `E:\LiveTranslateData\datasets\v5{dev,test}-{vi,en,ru}-longform\` và `v5dev-en-l2vi-longform\`.

## Các bộ

| bộ | đoạn | câu | nhóm nói | thời lượng (s) | min–max đoạn (s) | khoảng lặng ms (150/250/350/600/900) | lặng từ bản ghi / tổng hợp | sha256 manifest | sha256 answer_key |
|---|---|---|---|---|---|---|---|---|---|
| v5dev-vi-longform | 40 | 220 | {'MALE': 40} | 2729 | 33–90 | 31/30/33/36/50 | 180/0 | `4621e4429f78d8e40ba9dbe281c9ec4ca6296b458d2b3f231d8b4712bf3804d9` | `86913d971680da771f0a387389ae09272f0739711a6fbfc8d15218a39c1cb649` |
| v5test-vi-longform | 40 | 212 | {'MALE': 40} | 2737 | 35–90 | 41/38/25/29/39 | 172/0 | `ac18f1bb188d110150fe0e98b8e0668ed6f97f1d6ece286089d5076424e52014` | `4920f0a5b32f4456b8848cbb38346d8404425c91d499eb31c5807f3c6d7ab711` |
| v5dev-en-longform | 40 | 254 | {'FEMALE': 20, 'MALE': 20} | 2589 | 35–90 | 48/34/46/40/46 | 196/18 | `1ea2936f709956fdb62fbeba15bbb14a0dc399b107e2086a74c3eb8b248146ea` | `f6a990e65f91e2b8d095a0d73c30478195f7b8b1d6f4229ad875a7cb91d3c191` |
| v5test-en-longform | 40 | 253 | {'FEMALE': 20, 'MALE': 20} | 2651 | 42–90 | 43/47/41/37/45 | 196/17 | `ddc110450a47db79417658a0b23e5d76de8eb231b8b7fc5e364d1e83840c5913` | `e41571e9f205610f1442f977dd1ceda419f4a4b39a4b395b11fd49975bff34ff` |
| v5dev-ru-longform | 40 | 222 | {'FEMALE': 20, 'MALE': 20} | 2489 | 36–90 | 37/39/27/41/38 | 69/113 | `fb8306d7e0ea1a5c3a8d69df4cc10b83e679e131c9f98bdc623d889fc3301d60` | `1bb31c415ab6614cafce74a85f4981395a3560059f9da9a5fa4c1a4c15de2b1f` |
| v5test-ru-longform | 40 | 212 | {'FEMALE': 20, 'MALE': 20} | 2555 | 32–90 | 34/32/42/32/32 | 58/114 | `e32431def56471172cd230a3d3fa841484b66571195794c1d4db3d9e14cd4e88` | `5dcd3dc7960748805229a9c072c80b0f9c6f0eb5f632f5f25e122a344b194464` |
| v5dev-en-l2vi-longform | 40 | 594 | {'HQTV': 10, 'PNV': 10, 'THV': 10, 'TLV': 10} | 2505 | 34–90 | 109/98/122/115/110 | 516/38 | `30dc931182360f30eba0d56aba0adb2331fe164e158cb98032e1ddcc157313c4` | `c61ea3d7d0477ecd4b867be1ae4e4d120a4ae18a9a70ad424e7e6fa33a884baf` |

trùng câu dev∩test (vi, theo chữ chuẩn hóa): 0
trùng câu dev∩test (en, theo chữ chuẩn hóa): 0
trùng câu dev∩test (ru, theo chữ chuẩn hóa): 0

## Nguồn và giấy phép
- FLEURS (`google/fleurs`, CC-BY-4.0): tải 20/11, riêng ru test dùng lại bản 17/11. SHA-256 từng tar.gz và tsv ở `results/survey/licenses/a0_fleurs/2026-11-20/source.txt`.
- L2-ARCTIC v5.0 (CC BY-NC 4.0): dùng lại bản giải nén, chỉ câu ngoài t7 (1032 câu còn lại mỗi người). Giấy phép ở `results/survey/licenses/a0_l2arctic/2026-11-20/`.

## Chỗ thiếu và lưu ý
- **FLEURS không có mã người nói** (chỉ có `gender`), nên mỗi đoạn là nhiều người khác nhau cùng giới. **Không kiểm được trùng người nói giữa dev và test.** Không trùng câu giữa dev và test (0 ở vi, en, ru, theo chữ chuẩn hóa).
- **vi: cả `validation` lẫn `test` của FLEURS chỉ có nhãn MALE** (361 và 857 câu), nên bộ vi không có giọng nữ. "Nhóm nói" = 1 chỉ do nhãn, không phải số người.
- **en giọng Việt: chỉ có dev** (4 người, mỗi người 10 đoạn). Cả 4 người đã nằm trong t7 test nên không có người nói mới để làm test. Chữ L2 dev được đọc để dựng manifest (dev, được phép); không đọc `PROMPTS`.
- Ranh giới là chỗ nối nhân tạo, nhịp nghỉ chọn theo hạt, không phải nhịp nói tự nhiên. Số đo trên bộ này là số nền để so trước/sau A1, A2, không đại diện lời nói tự nhiên.

## Chưa kiểm
- Chưa nghe âm thanh dựng; chưa kiểm tiếng lách cách ở chỗ nối ngoài phép vuốt 10 ms.
- Chưa chạy bench/engine trên các bộ (việc của B-015).
- Chưa đối chiếu ký tự đặc biệt trong `reference_text` (dấu « » của ru) với bộ chuẩn hóa của bench.
- Loại t7 chỉ đối chiếu theo `clip_id` (id L2 = người nói + tên tệp); 1032 ứng viên mỗi người = 1132 − 100 khớp số t7.

## Lệnh đã chạy
- `scripts\survey\.venv\Scripts\python -m pytest scripts\a0_data\tests -q` → `4 passed` ×3. Ba phép cắn (bỏ hạt, lệch ranh giới 3 ms, không loại t7) đều làm 1 test đỏ.
- `scripts\a0_data\a0_build.py` (nhật ký `s020_build_20261120.log`), `a0_stats.py` (`s020_stats_20261120.md`).
- `bench\.venv\Scripts\python bench\main.py validate-dataset --input <json>` ×7 (`s020_validate_20261120.log`): cả 7 `ok:true`, 0 vấn đề.

## Khối checkpoint (giao thức 07)
```
# ===WCA-CHECKPOINT-START===
# workflow: a0_data
# clause: none
# component: a0_build
# last_updated_by: coding-agent@2026-11-20#S-020
# EXPERIENCES:
#   - FLEURS không có mã người nói: nối cùng giới tính (Orchestrator chốt 20/11); vi chỉ có MALE ở cả dev và test.
#   - Không in chữ của bộ test; chỉ số đếm và băm.
# UNSOLVED_PROBLEMS:
#   - Không kiểm được trùng người nói dev/test FLEURS; en giọng Việt không có test.
# EVIDENCE:
#   - pytest scripts/a0_data/tests -q: 4 passed x3, 3 phép cắn bị bắt; validate-dataset 7/7 ok.
# NOTES:
#   - Chưa nghe âm thanh; chưa chạy bench trên bộ mới.
# ===WCA-CHECKPOINT-END===
```
