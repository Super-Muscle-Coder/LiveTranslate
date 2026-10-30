# Báo cáo S-002 — chất lượng mô hình trên dữ liệu thật D-1a

> **CẢNH BÁO — đọc trước khi dùng số.** (1) **Một người nói** (`spk01`), một micro laptop `Microphone Array (Realtek)` (44,1 kHz mono 16 bit), ngồi cách khoảng 30 cm, âm lượng thu Windows 85%, phòng yên tĩnh, đỉnh khi nói bình thường khoảng -15 đến -9 dBFS: kết luận chỉ đúng cho **một giọng, một micro laptop**. (2) **Chỉ phần `selection`**; phần `test` không được nạp (dùng một lần ở cuối dự án). (3) Các bộ thử khó (`ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron`) là **chịu lỗi**, báo riêng, không gộp vào điểm chọn; **ngọng/cà lăm là mô phỏng** do người nói cố ý. (4) Máy bận (P-000 chạy cùng lúc): `decode_seconds` trong `s002_asr.jsonl` chỉ để tham khảo, **không phải số đo tốc độ**; tốc độ và bộ nhớ trích từ S-001 (nguồn ghi ở từng bảng).

## 1. Số đoạn nạp (Việc 1)

| Bộ | vi (selection) | en (selection) | Ghi chú |
|---|---|---|---|
| `ds-clean` | 60 | 60 | bộ chính, dùng để chọn |
| `ds-quiet` | 12 | 12 | nói nhỏ KHÔNG đều: 5/40 đoạn đỉnh ≤ -24 dBFS, 25 đoạn -24..-18, 10 đoạn trên -18 (gần mức bình thường) |
| `ds-loud` | 12 | 12 | đỉnh trung vị -4,8 dBFS; 3 đoạn chạm trần 1-6 mẫu (không đáng kể) |
| `ds-fast` | 12 | 12 | nói nhanh |
| `ds-slow` | 12 | 12 | nói chậm |
| `ds-disfluent` | 12 | 12 | chèn từ đệm vào tiếng, đáp án không ghi từ đệm |
| `ds-mispron` | 12 | 12 | ngọng, sai âm, sai ngữ điệu: MÔ PHỎNG do người nói cố ý |
| `ds-silence` | 3 đoạn 60 s (nhiễu, không có chữ) | — | chỉ mô tả (mục 6) |

**Đoạn `test` bị bỏ và số đoạn `test` được nạp** (đếm từ nhật ký chạy `s002_run_log.jsonl` và dòng `run_summary` của `s002_mt.jsonl`):

| Bước | Đoạn `test` bị bỏ ở bộ đọc manifest | Đoạn `test` được nạp |
|---|---|---|
| nhận dạng `zipformer_vi` | 176 | **0** |
| nhận dạng `parakeet_tdt_0.6b_v2` | 176 | **0** |
| nhận dạng `moonshine_tiny_en` | 176 | **0** |
| nhận dạng `moonshine_base_en` | 176 | **0** |
| nhận dạng `phowhisper_small_ct2` | 176 | **0** |
| dịch | 176 | **0** |

`ds-terms` (dẫn xuất từ `ds-clean`) không đưa vào để khỏi đếm trùng đoạn; thuật ngữ cần chuỗi xử lý nên thuộc bench.

## 2. Nhận dạng — bộ chính `ds-clean` (60 đoạn mỗi tiếng)

WER/CER gộp (tổng lỗi / tổng từ). Khoảng tin cậy 95%: bootstrap lấy mẫu lại đoạn (1000 vòng, seed cố định). Tiếng Việt: mỗi tiếng một đơn vị. Chuẩn hóa chữ: rule S3 của B-003.

| Tiếng | Mô hình | Số đoạn | Số từ | WER [95%] | CER | Tốc độ S-001 (RTF 10 s, P4, 2 luồng) | RAM đỉnh S-001 (MB) |
|---|---|---|---|---|---|---|---|
| vi | `zipformer_vi` | 60 | 916 | 3,5% [2,1%; 5,1%] | 2,6% | 0,0145 | 633 |
| vi | `phowhisper_small_ct2` | 60 | 916 | 5,7% [3,7%; 7,9%] | 4,0% | 0,2254 | 532 |
| en | `parakeet_tdt_0.6b_v2` | 60 | 740 | 14,2% [10,2%; 18,4%] | 9,2% | 0,0890 | 1156 |
| en | `moonshine_tiny_en` | 60 | 740 | 35,9% [28,9%; 43,0%] | 23,1% | 0,0382 | 497 |
| en | `moonshine_base_en` | 60 | 740 | 34,3% [28,2%; 40,4%] | 21,8% | 0,0562 | 730 |

### So sánh cặp (mặc định − thay thế), `ds-clean`, bootstrap ghép cặp theo đoạn

Hiệu WER âm = mặc định tốt hơn. Một người nói nên không phân tầng theo người nói.

| Tiếng | Mặc định − thay thế | Số đoạn | Hiệu WER (điểm phần trăm) [95%] |
|---|---|---|---|
| vi | `zipformer_vi` − `phowhisper_small_ct2` | 60 | -2,18 [-4,29; -0,21] **(khác thật)** |
| en | `parakeet_tdt_0.6b_v2` − `moonshine_tiny_en` | 60 | -21,76 [-27,32; -16,03] **(khác thật)** |
| en | `parakeet_tdt_0.6b_v2` − `moonshine_base_en` | 60 | -20,14 [-24,57; -15,21] **(khác thật)** |

## 3. Dịch — bộ chính `ds-clean`, nguồn là chữ đúng (cô lập lỗi nhận dạng)

chrF++ corpus (`sacrebleu`, word_order 2) và COMET trung bình (`wmt22-comet-da`, CPU). Dạng nguồn (a) = chữ đúng nguyên dạng. Khoảng tin cậy 95% của từng mô hình: bootstrap lấy mẫu lại đoạn.

| Chiều | Mô hình | Số đoạn | chrF++ corpus [95%] | COMET [95%] | Tốc độ S-001 (s/câu, P4, 2 luồng) | RAM đỉnh S-001 (MB) |
|---|---|---|---|---|---|---|
| vi-en | `envit5` | 60 | 62,82 [58,35; 67,16] | 0,8986 [0,8849; 0,9109] | 0,0940 | 512 |
| vi-en | `opus_mt` | 60 | 57,88 [53,68; 62,16] | 0,8464 [0,8222; 0,8688] | 0,0482 | 163 |
| en-vi | `envit5` | 60 | 74,58 [70,28; 78,39] | 0,9422 [0,9318; 0,9504] | 0,1139 | 512 |
| en-vi | `opus_mt` | 60 | 57,12 [52,45; 61,57] | 0,8738 [0,8453; 0,8973] | 0,0615 | 164 |

### So sánh cặp envit5 (mặc định) − OPUS-MT, dạng (a)

| Chiều | Chỉ số | Số đoạn | Hiệu [95%] |
|---|---|---|---|
| vi-en | COMET | 60 | +0,0522 [+0,0338; +0,0713] **(khác thật)** |
| vi-en | chrF++ corpus | 60 | +4,93 điểm [+1,26; +8,16] **(khác thật)** |
| en-vi | COMET | 60 | +0,0684 [+0,0474; +0,0934] **(khác thật)** |
| en-vi | chrF++ corpus | 60 | +17,46 điểm [+13,69; +21,04] **(khác thật)** |

## 4. Dấu câu (tài liệu 02 mục 4.5) — envit5, `ds-clean`

(a) chữ đúng có dấu câu; (b) chữ đúng bỏ dấu câu, viết thường rồi qua quy tắc R10 của engine (viết hoa chữ đầu, thêm `.`); (c) bỏ hết dấu câu, viết thường. Ngưỡng thêm mô hình dấu câu: kém từ 3 điểm chrF++ trở lên. **COMET tính với nguồn gốc** (`src` = chữ đúng).

| Chiều | Dạng | Số đoạn | chrF++ corpus | COMET | Hiệu chrF++ so với (a) [95%] (a − dạng) | Kém ≥ 3 điểm? |
|---|---|---|---|---|---|---|
| vi-en | (a) | 60 | 62,82 | 0,8986 | — | — |
| vi-en | (b) | 60 | 61,10 | 0,8850 | +1,72 điểm [+0,44; +2,99] **(khác thật)** | không (điểm: 1,72) |
| vi-en | (c) | 60 | 61,12 | 0,8869 | +1,70 điểm [-0,56; +3,86] (chứa 0) | không (điểm: 1,70) |
| en-vi | (a) | 60 | 74,58 | 0,9422 | — | — |
| en-vi | (c) | 60 | 69,32 | 0,9358 | +5,25 điểm [+3,01; +7,58] **(khác thật)** | có (điểm: 5,25) |

## 5. Bộ thử khó — chịu lỗi (chỉ mô tả, không so sánh thống kê; 24 đoạn selection mỗi bộ, 12 mỗi tiếng)

### 5.1 Nhận dạng: WER gộp / CER gộp

| Bộ | `zipformer_vi` | `phowhisper_small_ct2` | `parakeet_tdt_0.6b_v2` | `moonshine_tiny_en` | `moonshine_base_en` |
|---|---|---|---|---|---|
| `ds-clean` | 3,5% / 2,6% (n=60) | 5,7% / 4,0% (n=60) | 14,2% / 9,2% (n=60) | 35,9% / 23,1% (n=60) | 34,3% / 21,8% (n=60) |
| `ds-quiet` | 21,1% / 16,9% (n=12) | 43,3% / 35,4% (n=12) | 15,4% / 8,9% (n=12) | 39,7% / 25,2% (n=12) | 25,6% / 16,0% (n=12) |
| `ds-loud` | 1,7% / 1,5% (n=12) | 7,2% / 4,7% (n=12) | 16,0% / 10,0% (n=12) | 44,9% / 28,3% (n=12) | 29,5% / 18,3% (n=12) |
| `ds-fast` | 6,7% / 6,3% (n=12) | 7,8% / 6,1% (n=12) | 26,9% / 17,4% (n=12) | 43,6% / 26,9% (n=12) | 41,0% / 27,2% (n=12) |
| `ds-slow` | 2,2% / 1,7% (n=12) | 3,9% / 3,0% (n=12) | 9,6% / 6,6% (n=12) | 22,4% / 12,6% (n=12) | 16,7% / 12,3% (n=12) |
| `ds-disfluent` | 9,4% / 7,5% (n=12) | 13,3% / 9,0% (n=12) | 14,1% / 9,1% (n=12) | 26,3% / 15,7% (n=12) | 22,4% / 15,5% (n=12) |
| `ds-mispron` | 42,8% / 30,6% (n=12) | 49,4% / 32,1% (n=12) | 30,8% / 23,7% (n=12) | 50,6% / 34,1% (n=12) | 44,9% / 28,9% (n=12) |

### 5.2 `ds-disfluent`: hai cách tính (từ đệm chỉ bỏ khỏi bản nhận dạng, đáp án giữ nguyên)

Từ đệm tiếng Việt: à, ừm, ừ, ờ, ơ, ừa, ạ. Tiếng Anh: uh, um, uhm, er, ah, hmm. Chỉ áp cho bộ này.

| Mô hình | WER / CER như mọi bộ | WER / CER sau khi bỏ từ đệm khỏi bản nhận dạng |
|---|---|---|
| `zipformer_vi` | 9,4% / 7,5% | 8,3% / 7,0% |
| `phowhisper_small_ct2` | 13,3% / 9,0% | 13,3% / 8,8% |
| `parakeet_tdt_0.6b_v2` | 14,1% / 9,1% | 14,1% / 9,1% |
| `moonshine_tiny_en` | 26,3% / 15,7% | 26,3% / 15,7% |
| `moonshine_base_en` | 22,4% / 15,5% | 22,4% / 15,5% |

### 5.3 Dịch trên chữ đúng của bộ thử khó: COMET / chrF++ corpus, dạng (a)

Bộ thử khó dùng chữ đúng làm nguồn dịch, nên chỉ khác nhau về NỘI DUNG câu, không về âm thanh. Các nhóm bộ dưới đây dùng cùng một tập câu nên kết quả dịch giống hệt (ảnh hưởng của âm thanh khó lên dịch cần chuỗi xử lý đầy đủ, việc của bench):

| Nhóm bộ (cùng tập câu) | Chiều | `envit5` | `opus_mt` |
|---|---|---|---|
| `ds-clean` | vi-en | 0,8986 / 62,82 (n=60) | 0,8464 / 57,88 (n=60) |
| `ds-clean` | en-vi | 0,9422 / 74,58 (n=60) | 0,8738 / 57,12 (n=60) |
| `ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron` | vi-en | 0,8940 / 60,23 (n=12) | 0,8356 / 50,80 (n=12) |
| `ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron` | en-vi | 0,9490 / 75,24 (n=12) | 0,8835 / 55,90 (n=12) |

Số mã đoạn của các bộ thử khó nằm trong `ds-clean`: 24/24. Nhờ vậy bảng 5.1 so sánh được cùng một tập câu giữa các điều kiện thu.

## 6. `ds-silence` — nhiễu 60 s, mô tả (lý tưởng: 0 từ)

| Mô hình | Đoạn | Số từ sinh ra | Vài chữ đầu (đã chuẩn hóa) | Số cửa sổ Whisper |
|---|---|---|---|---|
| `moonshine_base_en` | `ban-phim` | 0 | (rỗng) | 1 |
| `moonshine_base_en` | `may-quat` | 0 | (rỗng) | 1 |
| `moonshine_base_en` | `phong-yen-tinh` | 0 | (rỗng) | 1 |
| `moonshine_tiny_en` | `ban-phim` | 0 | (rỗng) | 1 |
| `moonshine_tiny_en` | `may-quat` | 0 | (rỗng) | 1 |
| `moonshine_tiny_en` | `phong-yen-tinh` | 0 | (rỗng) | 1 |
| `parakeet_tdt_0.6b_v2` | `ban-phim` | 0 | (rỗng) | 1 |
| `parakeet_tdt_0.6b_v2` | `may-quat` | 0 | (rỗng) | 1 |
| `parakeet_tdt_0.6b_v2` | `phong-yen-tinh` | 0 | (rỗng) | 1 |
| `phowhisper_small_ct2` | `ban-phim` | 39 | tuy nhiên không truyền tình nhưng vẫn tôn | 3 |
| `phowhisper_small_ct2` | `may-quat` | 36 | tuy nhiên không phải ai cũng có thể | 3 |
| `phowhisper_small_ct2` | `phong-yen-tinh` | 36 | tuy nhiên không phải ai cũng có thể | 3 |
| `zipformer_vi` | `ban-phim` | 1 | ừ | 1 |
| `zipformer_vi` | `may-quat` | 1 | ừ | 1 |
| `zipformer_vi` | `phong-yen-tinh` | 1 | ừ | 1 |

## 7. Đối chiếu chuẩn hóa với bench (bắt buộc)

Hàm chuẩn hóa của bench chạy trong tiến trình con `bench\.venv`; so với `s002_common.normalize_text` trên 120 câu tham chiếu `selection` của `ds-clean`, 675 giả thuyết nhận dạng và 12 ca biên: **0 văn bản khác nhau** (phải là 0). Nguồn: `s002_norm_check.json`.

## 8. Đề xuất theo quy tắc 7.1, bước 3-5

Bước 1 (giấy phép) và bước 2 (ngưỡng tài nguyên/độ trễ của mức máy) **để Orchestrator và chủ dự án**. Đề xuất dưới đây chỉ là bước 3-5, một giọng, một micro; tốc độ và bộ nhớ trích từ S-001 (P4, 2 luồng), chưa kiểm bằng S-002.

| Khâu | Mặc định | Thay thế | Đề xuất | Bước | Lý do |
|---|---|---|---|---|---|
| Nhận dạng vi | `zipformer_vi` | `phowhisper_small_ct2` | `zipformer_vi` | 3 | khoảng tin cậy của hiệu WER không chứa 0 (-0,0218), chọn bên tốt hơn |
| Nhận dạng en | `parakeet_tdt_0.6b_v2` | `moonshine_tiny_en` | `parakeet_tdt_0.6b_v2` | 3 | khoảng tin cậy của hiệu WER không chứa 0 (-0,2176), chọn bên tốt hơn |
| Nhận dạng en | `parakeet_tdt_0.6b_v2` | `moonshine_base_en` | `parakeet_tdt_0.6b_v2` | 3 | khoảng tin cậy của hiệu WER không chứa 0 (-0,2014), chọn bên tốt hơn |
| Dịch vi-en | `envit5` | `opus_mt` | `envit5` | 3 | khoảng tin cậy của hiệu COMET không chứa 0 (0,0522), chọn bên tốt hơn |
| Dịch en-vi | `envit5` | `opus_mt` | `envit5` | 3 | khoảng tin cậy của hiệu COMET không chứa 0 (0,0684), chọn bên tốt hơn |

- Dấu câu, vi→en dạng (b), nguồn qua quy tắc R10 của engine: mất 1,72 điểm chrF++ [0,44; 2,99]; cả khoảng dưới ngưỡng 3 điểm.
- Dấu câu, vi→en dạng (c), không dấu câu: mất 1,70 điểm chrF++ [-0,56; 3,86]; khoảng chạm hoặc vượt ngưỡng 3 điểm.
- Dấu câu, en→vi dạng (c), không dấu câu: mất 5,25 điểm chrF++ [3,01; 7,58]; khoảng chạm hoặc vượt ngưỡng 3 điểm.
- Cách đọc: Zipformer-vi không sinh dấu câu nên nguồn vi→en thực tế giống dạng (b)/(c); các mô hình tiếng Anh trong S-002 (Parakeet, Moonshine) có sinh dấu câu trong bản nhận dạng (xem `s002_asr.jsonl`). Quyết định thêm mô hình dấu câu là việc của Orchestrator.

## 9. Giới hạn

- Một người nói, một micro, một phòng; phần chọn lựa (`selection`) 60 đoạn mỗi tiếng ở bộ chính: khoảng tin cậy rộng.
- WER của mô hình có dấu câu/hoa thường (Parakeet) được chuẩn hóa trước khi chấm; số được đọc thành chữ theo rule S3.
- COMET chạy bằng venv COMET riêng của bench (`unbabel-comet` cần numpy 1.26, xung đột với venv khảo sát); dùng `bench\comet\score_comet.py` làm tiến trình con, không sửa bench.
- Người nói là người Việt đọc câu tiếng Anh (giọng không bản ngữ); WER tiếng Anh cao hơn tiếng Việt ở mọi mô hình. Trong `s002_asr.jsonl` có ca mô hình mở rộng dạng rút gọn ("I'll" → "I will") và bị tính là lỗi vì chuẩn hóa không mở rộng dạng rút gọn; chưa phân loại từng lỗi nên không tách được phần này.
- `phowhisper_small_ct2` sinh 36-39 từ trên mỗi đoạn nhiễu 60 s (mục 6); S-002 giải mã cả đoạn không qua VAD, nên đây là hành vi của mô hình trên đoạn dài không có lời, chưa nói được gì về chuỗi xử lý có VAD của engine.
- Ngọng/cà lăm (`ds-mispron`, `ds-disfluent`) là mô phỏng.

