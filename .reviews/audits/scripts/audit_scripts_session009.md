# Audit S-006 — đối chiếu WER tiếng Anh của Parakeet trên LibriSpeech test-clean

Orchestrator · 31/10/2026 · Plan: `.plans/scripts/session009_plan.md` · Đợt 13 (làn S-006)

**Kết luận: Đạt.** Dữ liệu đúng nguồn, MD5 khớp, số công bố lấy từ thẻ mô hình chính thức ghim commit, và WER 1,93% được Orchestrator tái lập **chính xác** bằng bộ chuẩn hóa và phép đếm viết riêng. Theo quy tắc chốt trước (≤ 3% và ≤ 2 × 1,69% = 3,38%), cách giải mã và chuẩn hóa S-002 không có lỗi hệ thống. Cách đọc kết luận có một giới hạn quan trọng (mục 4).

## 1. Cách audit

- **Phạm vi ghi (kiểm tay, `git status --short --untracked-files=all`):** phần của làn gồm `scripts/survey/{s006_common, s006_contractions, s006_fetch, s006_librispeech, s006_report}.py`, `scripts/survey/README_s006.md`, `scripts/survey/tests/test_s006_basics.py`, `results/survey/s006_{asr.jsonl, contractions.json, data.json, report.md, run_log.jsonl, summary.json}`, `results/survey/s006_license/*` (4 tệp). Đều trong vùng của `wave13.toml`. Không sửa tệp S-002 hay `requirements-survey.txt`.
- **Nguồn và giấy phép:** `s006_data.json` ghi URL OpenSLR SLR12, MD5 `32fa31d2…49a9` trùng dòng `test-clean.tar.gz` trong bản chụp `md5sum.txt`. Thẻ mô hình lấy từ `huggingface.co/nvidia/parakeet-tdt-0.6b-v2/raw/ae9ad07…/README.md` (repo NVIDIA, ghim commit); bản chụp có `LibriSpeech (clean)` `value: 1.69` và bảng `LS test-clean 1.69`. Đúng điều cấm 8.
- **Dữ liệu (tự chạy trên máy, đọc `trans.txt` gốc):** 2620 tệp tham chiếu, 2620 dòng kết quả, 2620 mã câu khác nhau, không thiếu, không thừa; tham chiếu trong `s006_asr.jsonl` trùng **từng câu** với `trans.txt`; 52 576 từ tham chiếu; 5,4035 giờ; một mô hình (`parakeet_tdt_0.6b_v2`), 2 luồng, 16 kHz, sherpa-onnx 1.13.8. Cùng số luồng và thư viện với các dòng Parakeet của S-002.
- **Tái lập WER (độc lập):** viết chuẩn hóa riêng (chữ thường, bỏ dấu câu, giữ nháy trong từ) và khoảng cách Levenshtein riêng, chạy trên `reference`/`hypothesis` thô: **1015 lỗi / 52 576 từ = 1,9305%**, trùng tổng của agent, và **0 câu** lệch số lỗi. Bootstrap của Orchestrator (2000 vòng, seed khác): [1,78; 2,09], khớp [1,77; 2,08] của agent.
- **D-1a:** `s006_contractions.json` cho 105/740 = 14,19%, trùng S-002 (`s002_report.md`).
- **Test (Linux, venv riêng numpy + soundfile + soxr + pytest):** `test_s006_basics.py` ×3 → 11 passed mỗi lần.
- **Phép cắn của Orchestrator (5):** (M1) mở rộng dạng rút gọn chỉ một phía → đỏ; (M2) số chính thức dùng bản mở rộng → đỏ; (M3) bỏ ghi nhớ câu đã giải mã (tiếp tục khi ngắt) → đỏ; (M4) `'s` luôn thành *is* → đỏ; (M5) MD5 luôn khớp → đỏ 2. Tệp đã khôi phục.

## 2. Đối chiếu plan

| Tiêu chí | Kết quả |
|---|---|
| Việc 1: tải đúng nguồn, MD5, bản chụp giấy phép | Đạt |
| Việc 2: tái lập 14,2%, số chẩn đoán kèm hiệu ghép cặp | Đạt (14,2% → 13,0%, hiệu −1,21 [−2,46; −0,23]) |
| Việc 3: giải mã đúng cấu hình S-002, tiếp tục khi ngắt, chờ lệnh `chạy` | Đạt (hai lượt trong `s006_run_log.jsonl`: 3 câu thử, rồi 2617 câu) |
| Quy tắc chốt trước | WER 1,93% ≤ 3% và ≤ 3,38% → "cách giải mã/chuẩn hóa ổn" |
| Không đo tốc độ, bộ nhớ; không đổi ngưỡng, bench, S3 | Đạt (`decode_seconds` có nhãn "NOT a speed measurement") |
| Test ×3, `check_scope` | Đạt (agent: `ok: true`; Orchestrator: kiểm tay) |

## 3. Phát hiện

- **N1** — Danh sách dạng rút gọn do agent chọn (`'d` → *would*, `cannot` → *can not*). Đã ghi rõ là chẩn đoán; không ảnh hưởng số chính thức.
- **N2** — Chênh 0,24 điểm so với số công bố (1,93 so với 1,69) hợp lý cho bản int8 qua sherpa-onnx, giải mã tham lam, chuẩn hóa khác.

## 4. Giới hạn của kết luận (quan trọng cho O-3)

1. Phép này **loại trừ** lỗi hệ thống ở cách giải mã/chuẩn hóa. Nó **không tách** được giọng người nói khỏi điều kiện thu (micro laptop, phòng) hay khỏi nội dung câu (kịch bản D-1a là câu nói thường, LibriSpeech là sách). Câu "14,2% chủ yếu do giọng và điều kiện thu" nên đọc là "do dữ liệu D-1a (giọng, điều kiện thu, nội dung), không do chuỗi chấm của ta".
2. Dạng rút gọn chỉ giải thích khoảng 1,2 điểm; số chẩn đoán 13,0% vẫn trên 12%.
3. Khoảng tin cậy của D-1a [10,2; 18,4] **chứa 12%**: với 60 đoạn của một người nói, chưa khẳng định chắc được là vượt ngưỡng. Ghi "chưa đạt" theo O-3 vẫn đúng (ước lượng điểm trên ngưỡng), nhưng cần nói kèm khoảng này.

## 5. Chưa kiểm

Hội thoại tự nhiên tiếng Anh; người nói khác; `test-other` (không chạy, đúng plan).
