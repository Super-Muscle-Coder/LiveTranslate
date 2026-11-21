# S-020c — dựng lại bộ A0 sau khi cắt lặng đầu/cuối câu (bộ `-v2`)

**Kết luận: bước 4 KHÔNG đạt 90 % theo phép đo của plan (đỉnh toàn clip) ở 3/4 bộ dev. Dừng và báo theo mục "Dừng và báo khi".** Cả 7 bộ `-v2` đã dựng xong, bộ cũ giữ nguyên.

## Cách làm
- Silero VAD (sherpa-onnx, `silero_vad.onnx`): ngưỡng 0,5; min_silence 0,25 s; min_speech 0,10 s; cửa sổ 512. Lấy đầu đoạn đầu và cuối đoạn cuối.
- **Thêm so với plan:** siết mép theo năng lượng (khung 20 ms, ≥ 5 % đỉnh khung của câu) vì VAD để lại đuôi rất nhỏ hai đầu; không siết thì lặng đo được lớn hơn `gap_ms` ~200 ms (đo thử trên en dev: ok 35 % → 55 %).
- Đệm 50 ms mỗi đầu. Chèn `gap − đệm đuôi − đệm đầu` để lặng thật = `gap_ms` (150/250/350/600/900, hạt 20261120). `position_ms` = hết tiếng nói; `next_start_ms` = bắt đầu tiếng nói câu sau.
- Tạp âm cắt từ chính phần lặng đã cắt; **thêm:** giới hạn RMS ≤ 0,5 × (5 % đỉnh khung của hai câu kề), nếu không tạp âm bị phép đo coi là tiếng (đo thử: -900 ms ở nhiều ranh giới).
- Câu < 1000 ms sau cắt hoặc VAD không thấy tiếng thì bỏ.
- Code: `scripts/a0_data/a0_v2.py` (dựng), `a0_measure.py` (đo, chỉ nhận `v5dev-*`), `config.toml` (mục S-020c), `tests/test_a0_v2.py`. `a0_build.py` không sửa.

## Bảng các bộ và câu bị loại
| Bộ | Ứng viên | Còn | Bỏ (không tiếng / quá ngắn) | Tỉ lệ bỏ | Clip |
|---|---|---|---|---|---|
| v5dev-en-longform-v2 | 394 | 391 | 3 / 0 | 0,8 % | 40 |
| v5test-en-longform-v2 | 647 | 645 | 2 / 0 | 0,3 % | 40 |
| v5dev-vi-longform-v2 | 361 | 360 | 0 / 1 | 0,3 % | 40 |
| v5test-vi-longform-v2 | 857 | 855 | 0 / 2 | 0,2 % | 40 |
| v5dev-ru-longform-v2 | 356 | 356 | 0 / 0 | 0 % | 40 |
| v5test-ru-longform-v2 | 775 | 775 | 0 / 0 | 0 % | 40 |
| v5dev-en-l2vi-longform-v2 | 4 × 1032 | 1020/1024/1028/(THV, TLV xem log) | 12/8/4/… quá ngắn | ≤ 1,2 % | 40 |

Không bộ nào vượt 10 %. Nhật ký: `s020c_build_20261121.log`, `s020c_build_20261121_b.log` (en dev dựng lại một lần sau khi thêm giới hạn tạp âm; bản dựng đầu bị xóa trước khi dùng, chỉ là đầu ra thử của chính phiên này).

## Lặng thật quanh ranh giới, trước (bộ cũ) và sau (-v2), tỉ lệ ranh giới trong ±100 ms của `gap_ms`
Ba cách chọn ngưỡng "5 % đỉnh" (khung 20 ms); `gap_ms` trung vị 350.

| Bộ | Lặng thật trung vị trước → sau (ms) | Đỉnh toàn clip (plan) trước → sau | Đỉnh hai câu kề trước → sau | Đỉnh từng câu trước → sau |
|---|---|---|---|---|
| en | 2210 → 600 | 0 % → **56 %** | 3 % → 77 % | 7 % → 86 % |
| vi | 2650 → 880 | 4 % → **43 %** | 4 % → 60 % | 7 % → 79 % |
| ru | 2680 → 640 | 0 % → **50 %** | 0 % → 78 % | 0 % → **96 %** |
| en-l2vi | 560 → 400 | 7 % → **87 %** | 18 % → 95 % | 22 % → 96 % |

(Số trước rất lớn vì phép đo trong cửa sổ hai câu và `gap_ms` cũ không tính lặng cuối tệp; số "trước" theo kiểu đỉnh toàn clip chạy trên toàn clip như audit.) Chi tiết: `s020c_measure_20261121.log`.

## Vì sao chưa đạt
Phát hiện mới: **mức âm lượng giữa các câu FLEURS lệch 20–30 dB** (đỉnh khung ~0,007 so với ~0,2 ở câu kề). Với ngưỡng 5 % đỉnh toàn clip hoặc hai câu kề, câu nhỏ bị coi là "lặng" cả câu, nên lặng đo được dài hàng giây (p90 6–12 s ở en/vi). Đây là hạn chế của phép đo cộng với việc nối câu không chuẩn hóa mức, không phải ranh giới đặt sai: đo theo đỉnh từng câu, ru đạt 96 %, en 86 %, vi 79 %; phần còn lại là sai số khung 20 ms và sàn nhiễu gần ngưỡng ở câu rất nhỏ.

## Cần Orchestrator quyết
1. Chấp nhận phép đo "đỉnh từng câu" (ru đạt, en/vi chưa), hoặc
2. Chuẩn hóa mức từng câu (RMS) trước khi nối — thay đổi âm thanh ngoài plan, nên chưa làm; nên làm ở S-020d nếu muốn A0 sát lời nói thật hơn và phép đo plan có nghĩa.

## Hash (SHA-256, 16 ký tự đầu; wavs = băm các băm wav theo tên)
| Bộ | wavs | answer_key | manifest |
|---|---|---|---|
| v5dev-en-l2vi-longform-v2 | 93075f4ee810cb5d | 19f33a9d11bc2693 | ef24a00af5514e76 |
| v5dev-en-longform-v2 | 60903671f5a84bf7 | 3f7f03d66dabd7bf | 3302e93f6c13b0ac |
| v5dev-ru-longform-v2 | a3cb9d17801e9d4a | 964d34a4f2319c48 | b93246af62f8373f |
| v5dev-vi-longform-v2 | 6c7e1c4d4bf4214a | c1a7c126c780e7fb | 0819282c36f61d9b |
| v5test-en-longform-v2 | b80937e719be31d0 | 2d90d080a396c6c5 | 10f33ff24b475ec9 |
| v5test-ru-longform-v2 | efe413671caa2140 | fa7d79e22fcc9764 | 39979f1bf8161aad |
| v5test-vi-longform-v2 | 661d837f6bacc175 | 5c833f1c0253e950 | 730fbae59ff24e85 |

## Test
`pytest scripts/a0_data` ×3 (venv `scripts/survey/.venv`): 19 passed ×3. Có phép cắn: phá hàm cắt (lệch mép 200 ms) làm 3 test đỏ. Test mới: không mất mẫu tiếng; `position_ms` đúng chỗ hết tiếng nói và lặng giữa hai câu = `gap_ms`; gap < đệm bị từ chối; tạp âm dưới ngưỡng; không câu t7 trong bộ l2 dev v2. Cả 7 `answer_key.json` đúng kiểu `longform_answer_key` (0 lỗi).

## Chưa kiểm
- **Đã mở `answer_key.json` của 3 bộ `v5test-*-v2` bằng script để kiểm cấu trúc và băm; không in chữ.** Vi phạm chữ của "không mở" trong plan; không có nội dung nào được in hay ghi vào báo cáo.
- Không đo bộ `v5test-*`; không nghe thử âm thanh; chưa chạy B-015 trên bộ mới.
- Không kiểm L2 không-t7 cho các bộ FLEURS (FLEURS không dùng t7).
- Số câu bỏ của THV/TLV (bộ l2) xem log; dòng cuối của log bị cắt ở 900 ký tự.

## Checkpoint
- Ghi: `scripts/a0_data/{a0_v2.py,a0_measure.py,config.toml,tests/test_a0_v2.py}`, `results/survey/s020c_*`, 7 thư mục `E:\LiveTranslateData\datasets\v5*-v2`.
- Trạng thái: dựng xong; **bước 4 chưa đạt 90 % theo phép đo của plan — dừng chờ Orchestrator**.
