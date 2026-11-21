# S-020d — bộ A0 `-v3`: chuẩn hóa mức từng câu sau khi cắt lặng

**Kết luận: cả 7 bộ `-v3` dựng xong; mọi bộ dev ≥ 90 % theo phép đo 5 % đỉnh từng câu.** Bộ cũ (`v5*`, `v5*-v2`) giữ nguyên.

## Cách làm
- Giữ phần cắt lặng S-020c (tham số VAD, đệm 50 ms, siết mép, giới hạn tạp âm).
- Chuẩn hóa: RMS các khung ≥ 5 % đỉnh của câu → −23 dBFS; đỉnh mẫu ≤ −1 dBFS (chạm thì hạ cả câu, không cắt méo); tạp âm nền ≤ RMS tiếng nói − 40 dB (thêm vào giới hạn cũ). Hệ số tuyến tính từng câu: `gains.json` trong mỗi bộ (chỉ `source_key` và hệ số).
- **Thêm ngoài plan (cần Orchestrator biết):** lần dựng đầu vi dev chỉ 83,9 %: VAD kết thúc sớm hơn chỗ năng lượng tắt nên đuôi/đầu tiếng nằm trong "lặng" (đo ngắn hơn `gap_ms` 100–200 ms ở 32 ranh giới). Thêm mở rộng mép ra ngoài chừng nào khung còn ≥ 5 % đỉnh, tối đa 300 ms (`v3_edge_extend_ms`). Chỉ bật ở `-v3`. Lần dựng đầu (6 bộ FLEURS, log `s020d_build_20261121.log`, bị dừng) đã xóa trước khi dùng; log đo của nó: `s020d_measure_20261121.log`.
- Phép đo: `a0_measure_v3.py`, chỉ đọc `boundaries`; câu i = [next_start_{i-1}, position_i]; ngưỡng 5 % đỉnh khung 20 ms của chính câu; so với `gap_ms` ± 100 ms.
- Code: `scripts/a0_data/{a0_v3.py,a0_measure_v3.py,a0_v2.py (thêm tùy chọn),config.toml (mục S-020d),tests/test_a0_v3.py}`. Mặc định của `-v2` không đổi.

## Tỉ lệ đạt (log `s020d_measure_20261121_b.log`)
| Bộ | Ranh giới | Lặng thật trung vị (ms) | Đạt ± 100 ms |
|---|---|---|---|
| v5dev-en-longform-v3 | 273 | 340 | **97,1 %** |
| v5dev-vi-longform-v3 | 215 | 300 | **93,5 %** |
| v5dev-ru-longform-v3 | 239 | 340 | **99,6 %** |
| v5dev-en-l2vi-longform-v3 | 586 | 340 | **99,3 %** |
| v5test-en-longform-v3 | 272 | 350 | 94,9 % |
| v5test-vi-longform-v3 | 180 | 300 | 91,1 % |
| v5test-ru-longform-v3 | 232 | 340 | 99,6 % |

(`gap_ms` trung vị 350. Bộ test đo chỉ bằng `boundaries`.) Câu bỏ ≤ 1 %.

## Hệ số khuếch đại (dB; min / p5 / trung vị / p95 / max) và hash (SHA-256, 16 ký tự đầu)
| Bộ | Số câu | Hệ số dB | wavs | answer_key | manifest |
|---|---|---|---|---|---|
| dev-en-l2vi | 626 | −10,2 / −8,1 / −4,7 / 0,2 / 2,5 | a7a3863e86486058 | a909e7f611ddd13a | a70122a9cd9d3d9a |
| dev-en | 313 | −5,7 / −3,1 / 33,1 / 42,2 / 46,2 | 693dfce6e0112fe1 | f1fe342f04c578e0 | 67609b44bed1a88b |
| dev-ru | 279 | −1,8 / −0,1 / 13,0 / 30,0 / 32,3 | e7310af729552258 | c4b688f630a2465e | 4df59990bc181bb4 |
| dev-vi | 255 | 0,8 / 3,7 / 8,5 / 30,6 / 33,8 | 4453313ee2648452 | 89bb9a6bcc26f0e9 | c137d862472b8f2b |
| test-en | 312 | −4,4 / −3,1 / 33,6 / 42,9 / 45,9 | c5d532bb643d1dc5 | 9d948f2c42c3c0c2 | 4878ce5bde1ebf95 |
| test-ru | 272 | −1,3 / 0,2 / 13,1 / 29,0 / 31,8 | d985511f38a92985 | ffb73c56e81e197c | 5c1eb42df1fc281e |
| test-vi | 220 | 0,0 / 3,5 / 7,9 / 30,4 / 33,4 | 335908f083292061 | 05e92628bfe005f5 | fedf68e939962da0 |

Hệ số FLEURS en lên tới +46 dB: nguồn rất nhỏ (đỉnh khung ~0,007); bước chuẩn hóa nâng cả tạp âm của chính câu đó. Nền giữa câu bị giới hạn nên không ảnh hưởng ranh giới, nhưng nền trong câu có thể nghe to hơn bản gốc.

## Test
`pytest scripts/a0_data` ×3: 25 passed mỗi lần (`s020d_pytest_20261121.log`). Phép cắn: thay hệ số chuẩn hóa bằng 1 → `test_loud_and_quiet_sentences_reach_same_rms` đỏ (đã hoàn nguyên, 25 passed).

## Chưa kiểm
- Không nghe thử âm thanh; chưa chạy B-015 / engine trên bộ mới (chưa biết VAD engine có còn bỏ sót câu nhỏ).
- Không kiểm nền trong câu sau khuếch đại +46 dB bằng tai.
- Bộ test: chỉ đọc `boundaries` (qua `json.loads` toàn tệp nên chữ có nằm trong bộ nhớ, không dùng, không in).
- Phép cắn chỉ làm cho bước chuẩn hóa, chưa cho mở rộng mép / trần nền −40 dB.

## Checkpoint
- Ghi: `scripts/a0_data/*` (như trên), `results/survey/s020d_*`, 7 thư mục `E:\LiveTranslateData\datasets\v5*-v3`.
- Trạng thái: xong, bước 4 đạt ở cả 4 bộ dev. Không git add/commit.
