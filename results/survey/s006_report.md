# S-006 — Đối chiếu WER tiếng Anh của Parakeet trên LibriSpeech test-clean

> **Đây là phép chẩn đoán, không thay số của D-1a.** LibriSpeech là giọng bản ngữ đọc sách, khác tình huống dùng thật (nói tự nhiên, micro laptop, người Việt nói tiếng Anh). Phiên không chọn mô hình, không đổi ngưỡng 12%, không đổi cách chấm của bench.

Nguồn: OpenSLR SLR12 (https://www.openslr.org/12/), giấy phép CC BY 4.0; MD5 khớp `md5sum.txt` (`32fa31d27d2e1cad72775fee3f4849a9`). Bản chụp trang, `md5sum.txt` và thẻ mô hình ở `results/survey/s006_license/`.

## 1. Dạng rút gọn trên D-1a (không giải mã lại)

Parakeet, `ds-clean`, phần `selection`, 60 đoạn. Chẩn đoán mở rộng dạng rút gọn tiếng Anh áp cả hai phía sau chuẩn hóa S3 (danh sách ở mục 4). **Số chính thức vẫn là dòng đầu.**

| Cách chấm | Số từ tham chiếu | Số lỗi | WER gộp [95%] |
|---|---|---|---|
| Chính thức (S3) | 740 | 105 | 14,2% [10,2%; 18,4%] |
| Chẩn đoán (S3 + mở rộng dạng rút gọn) | 755 | 98 | 13,0% [9,1%; 17,2%] |

Hiệu (chẩn đoán − chính thức): -1,21 điểm [-2,46; -0,23], bootstrap ghép cặp theo đoạn (1000 vòng, seed 20261030), khoảng không chứa 0. 5 đoạn đổi số lỗi.

## 2. LibriSpeech test-clean

| Mô hình | Số câu | Số giờ | Số từ | WER gộp [95%] | WER chẩn đoán (dạng rút gọn) [95%] | Số công bố |
|---|---|---|---|---|---|---|
| `parakeet_tdt_0.6b_v2` int8 | 2620 | 5,40 | 52576 | 1,93% [1,8%; 2,1%] | 1,87% [1,7%; 2,0%] | 1,69% (thẻ mô hình: https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2/raw/ae9ad07059c7c739ffaf932226a8fe64ae2620b0/README.md) |

Khoảng tin cậy: bootstrap lấy mẫu lại câu, 1000 vòng, seed cố định. WER gộp = tổng lỗi / tổng từ. Số công bố là của bản gốc NVIDIA (độ chính xác đầy đủ, bộ giải mã và chuẩn hóa của họ); bản của ta là int8 qua sherpa-onnx, tham số S-002 (2 luồng, giải mã tham lam, cả câu, không VAD).

## 3. Kết luận theo quy tắc chốt trước

WER test-clean ≤ 3% và không quá 2 lần số công bố: cách giải mã và chuẩn hóa ổn; 14,2% trên D-1a chủ yếu do giọng và điều kiện thu.

WER đo 1,93%; ngưỡng 3%; hai lần số công bố 3,38%.

## 4. Giới hạn

- Một mô hình, một bộ thử công khai đọc sách; không nói được gì về hội thoại tự nhiên.
- Không đo tốc độ hay bộ nhớ (`decode_seconds` trong `s006_asr.jsonl` không phải số đo tốc độ: máy dùng chung với phiên khác).
- Danh sách mở rộng dạng rút gọn do phiên này chọn, chỉ để chẩn đoán; `'s` sở hữu để nguyên, `'d` mở rộng thành *would* (xấp xỉ, có thể là *had*). Danh sách: irregular: won't->will not, can't->can not, cannot->can not, shan't->shall not, let's->let us, gonna->going to, wanna->want to, gotta->got to; suffixes: n't->not, 'll->will, 're->are, 've->have, 'm->am, 'd->would; 's -> is after he, here, how, it, she, that, there, what, when, where, who, why; other 's untouched.
- Chênh lệch với số công bố còn do int8, chuẩn hóa (tham chiếu LibriSpeech viết hoa không dấu câu) và bộ giải mã.
