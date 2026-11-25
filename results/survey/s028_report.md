# S-028 — bộ kiểm an toàn ghép câu tiếng Đức `v5chk-de-longform-v3`

**Kết luận: dựng xong, đạt phép đo S-020d (98,6 %, trong khoảng 93,5–99,6 % của các bộ dev v3).** Không mở bộ test A2; không tải dữ liệu. Bộ này chỉ để kiểm an toàn khi bật ghép câu cho de, không dùng chỉnh tham số.

## Cách làm
- `scripts/a0_data/a0_chk.py` gọi lại `a0_v2.build_fleurs_v2` với cấu hình `a0_v3.v3_config` (đúng tham số S-020d: Silero VAD, đệm 50 ms, siết và mở rộng mép 300 ms, RMS −23 dBFS, đỉnh −1 dBFS, nền −40 dB, hạt 20261120, 40 clip 30–90 s, nối cùng giới tính). Đổi duy nhất ở `a0_v2`: thêm tham số tùy chọn `dataset_id`, `extra_out` (mặc định không đổi).
- `config.toml`: thêm de (`chk = true`) vào `fleurs_langs` cùng mục `chk_*`; ba hàm `main` bỏ qua mục `chk` nên vòng dev/test cũ không đổi. `a0_measure_v3.py` nhận thêm tiền tố `v5chk`.
- **Lệch so với yêu cầu, cần Orchestrator biết:** câu FLORES eng/vie **không nằm trong `answer_key.json`** mà ở tệp phụ `flores_targets.json` cùng thư mục. Lý do: `longform_utterance` trong hợp đồng không có trường cho chúng, và quy ước 4 cấm trường thừa; `answer_key.json` giữ đúng hình dạng các bộ `-v3`. Tệp phụ khóa theo `clip_id` và `index` câu.

## Thống kê bộ
| Mục | Giá trị |
|---|---|
| Câu nguồn FLEURS de test | 862, giữ 862 (bỏ 0) |
| Clip | 40, dài 31,1 – 88,0 s, trung vị 65,1 s, tổng 2544,6 s |
| Câu trong clip / ranh giới | 256 / 216 |
| Giới tính | 40 MALE, 0 FEMALE: phần test de_de chỉ có giọng nam (862/862), nên "nối cùng giới tính" chỉ là nam |
| Nguồn nền | own_silence 216 |
| Hệ số khuếch đại (dB; min/p5/trung vị/p95/max) | −4,5 / −3,2 / 5,7 / 17,1 / 18,8 |

## Phép đo S-020d (`s028_measure_20261125.log`)
Ngưỡng 5 % đỉnh khung 20 ms của từng câu, so `gap_ms` ± 100 ms, chỉ đọc `boundaries`.
| Bộ | Ranh giới | gap trung vị | Lặng thật trung vị | p90 | Đạt |
|---|---|---|---|---|---|
| v5chk-de-longform-v3 | 216 | 350 ms | 340 ms | 880 ms | **98,6 %** |

## Khớp FLORES
256/256 câu (100 %) khớp văn bản (NFC, chữ thường, bỏ dấu câu) với `deu_Latn` dev + devtest (2009 dòng); eng_Latn và vie_Latn lấy cùng dòng. Cả 862 câu FLEURS de test đều khớp.

## Dùng lại phần test của FLEURS-de
Phần test này đã dùng ở S-021 để chọn mô hình ASR tiếng Đức. Tham số ghép câu chưa từng chỉnh trên de, nên dùng lại cho phép kiểm an toàn là chấp nhận được; kết quả không dùng để chỉnh tham số. Ghi cùng ý trong `README`/manifest: nhãn bộ là của FLEURS (dữ liệu dựng từ âm thanh thật, nối khác người nói cùng giới tính).

## Giấy phép
FLEURS CC-BY-4.0 (google/fleurs, `de_de`); FLORES-200 CC-BY-SA-4.0.

## Hash (SHA-256, 16 ký tự đầu) và mtime
Thư mục `E:\LiveTranslateData\datasets\v5chk-de-longform-v3\` (không vào kho), mọi tệp mtime 25/11/2026 15:48.
| Tệp | Hash |
|---|---|
| wavs (40, nối theo tên) | 3e767e1a0a226cf9 |
| answer_key.json | 05c170e3cdc14650 |
| dataset_manifest.json | 5cc1c66864446667 |
| flores_targets.json | 76d5fcd35305f970 |
| gains.json | 4549b57022b6cc1a |

## Test
`pytest scripts/a0_data` ×3 sau lần sửa cuối: 33 passed mỗi lần (`s028_pytest_20261125_{1,2,3}.log`); thêm `tests/test_a0_chk.py` (8 test: mục de, vòng dev/test không chứa de, khớp FLORES đủ mọi câu, dừng khi có câu không khớp, khớp bộ đã dựng). Phép cắn: test "dừng khi có câu không khớp" tự cắn (câu thiếu → `SystemExit`); chưa cắn thủ công khác.

## Chưa kiểm
- Không nghe thử; chưa chạy engine/ghép câu trên bộ (việc của S-029).
- Chưa cắn riêng cho thay đổi `dataset_id`/`extra_out` ở `a0_v2` ngoài việc 25 test cũ vẫn qua.
- Chỉ giọng nam: kết quả de không đại diện giọng nữ.

## Checkpoint
- Ghi: `scripts/a0_data/{a0_chk.py, a0_v2.py, a0_v3.py, a0_build.py, a0_measure_v3.py, config.toml, tests/test_a0_chk.py}`, `results/survey/s028_*`, `E:\LiveTranslateData\datasets\v5chk-de-longform-v3\`.
- Trạng thái: xong, phép đo đạt. Không git add/commit.
