# B-012 — gói `asr-en-parakeet` 2.0.0 (Parakeet Unified EN 0.6B int8)

Ngày 16/11/2026 · bench, trên máy · không sửa mã/hợp đồng · không commit.

**Kết luận một dòng:** dựng và nhập thành công gói `asr-en-parakeet` 2.0.0 (giấy phép NVIDIA Open Model License, hai nguồn khớp nhau); thử khói qua engine WER 27,8 % trên `v3dev-t1` (S-017 E1: 24,6 %, lệch +3,2 điểm, trong ±5), chưa phải phép đo kết luận.

## 1. Nguồn (bước 1)
- Tarball `sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming.tar.bz2` (501 350 460 B): SHA-256 `99f63605b3a85a54c250c0869670a687b7d6598a47bf2421515e1f839a76e150` — **khớp** `s017_models.jsonl`.
- Bốn tệp có mặt (thư mục đã giải nén):

| Tệp | SHA-256 |
|---|---|
| `encoder.int8.onnx` (654 040 552 B) | `6716910b7a0833997fec7a410494c995d70124001a0e9b66d6370d6aced577e0` |
| `decoder.int8.onnx` (7 257 753 B) | `a5e223392c90e75f8144cdb5eb95af7625db389e39edef2bd1a9c872b3298fe6` |
| `joiner.int8.onnx` (1 735 860 B) | `869f43f7d24595c55581ad3bf249a935fb8a71389fbdaa7504b9f46f93140f8a` |
| `tokens.txt` (8 952 B) | `dc0b4584ab2e4ddbf888425c076c61b736e7356a015250db7d307e6f1a8188ff` |

(Hash tệp lấy từ thư mục giải nén sẵn của S-017; không giải nén lại từ tarball.)

## 2. Giấy phép (bước 2)
- Thẻ HF `https://huggingface.co/nvidia/parakeet-unified-en-0.6b`: `license: other`, `license_name: nvidia-open-model-license`, trỏ tới URL NVIDIA bên dưới; mục "Governing Terms" cùng nội dung. `upstream_revision` = `fe53cd885760c96b6a5f51a0bfd362cb4584a98b` (API HF, `lastModified` 2026-06-09).
- Văn bản: `https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/` (NVIDIA Open Model License Agreement, bản 24/10/2025), lấy 16/11/2026. Lưu ở `results/survey/licenses/parakeet-unified-en-0.6b/2026-11-16/`: `nvidia-open-model-license.txt` (SHA-256 `63524eb85aae2de2858b5bfe7c0be5d6c484c6a79b01a12c98bbf1732e4d575f`), `raw.html`, `source.txt`.
- `explainability.md` và `safety.md` đi kèm sherpa ghi cùng giấy phép, cùng URL: **không mâu thuẫn**.
- Lưu ý: văn bản là bản trích văn bản từ HTML (bỏ thẻ, script, phần đầu/chân trang web); không đổi lời lẽ.

## 3. Đơn dựng (bước 3)
`bench/orders/asr-en-parakeet-2.0.0.json` (17 trường, theo mẫu 1.0.0; `pack_id` `asr-en-parakeet`, `version` 2.0.0, `needs_punctuation` false). Ba zip chép nguyên từ `packs_v3\` sang `E:\LiveTranslate_models\packs_v4\`.

## 4. Dựng và nhập (bước 4)
- Gói: `E:\LiveTranslate_models\packs_v4\asr-en-parakeet-2.0.0.zip`, **663 044 500 B**, SHA-256 `3ca83895311d99d71b651dfc52043b480b48ebde68bc3431ea05feff869ffbe3` (`b012_build.json`).
- Nhập bằng `engine --mode cli --data-root E:\LiveTranslate_work\engine_data_b012 import-pack --archive_path ...`: **thành công**, `files_verified` 5, `replaced_version` null. Ba gói còn lại cũng nhập được (2, 5, 8 tệp). `manifest.json` gói 2.0.0: đúng **15 khóa** của `pack_manifest`, `manifest_version` 1 (`b012_import.log`).
- (Hai lần gọi đầu lỗi do tôi dùng sai tham số: `--input` thay vì `--archive_path`, và đường dẫn bash; không liên quan gói.)

## 5. Thử khói qua engine (bước 5)
`bench run`: `v3dev-t1`, 10 clip tiếng Anh `selection` (`t1-02` … `t1-20`, spk01), en→vi, `repeat_count` 1, `tuning` như B-011 (asr 1 luồng, mt 2 luồng, partial bật 500-1500 ms), ngưỡng im lặng mặc định 450 ms, bốn gói ở `packs_v4\`. 49 câu chốt/52 đoạn, `chunks_dropped` 0. Nguồn: `b012_summary/findings_20261116T071458.md`.

| Chỉ số | Giá trị |
|---|---|
| WER / CER | 27,8 % / 16,5 % (S-017 E1: 24,6 % WER; lệch +3,2 điểm, trong ±5) |
| `finalize_ms` (chốt câu gốc) trung vị / p95 | 1015 / 1547 ms (n=52) |
| Giải mã trung vị / p95 | 461 / 875 ms |
| RAM đỉnh | 1684,3 MB (gồm VAD + MT) |
| CPU p95 | 9,5 % |
| chrF++ / COMET (en→vi, chuỗi hai chặng) | 41,0 / 0,582 |

Ba câu chốt đầu (log engine): `Tensely.` · `14 out of 19 is solid progress.` · `Before we go into deployment issue.` → mô hình tự có chữ hoa và dấu câu (khớp `needs_punctuation` false). Câu 1 chỉ ra "Tensely." cho đoạn mở đầu: nhận dạng sai, đáng xem trong phép đo thật.

## Chưa kiểm
- Không chạy lại phép đo kết luận: 1 giọng, 10 clip, 1 lần lặp; không so cùng phương pháp với gói 1.0.0 (S-017 dùng số khác phương pháp). Số tốc độ chỉ để phát hiện hỏng.
- Báo cáo `summarize` gắn cờ vượt Bảng 7.2 (chốt p95 1547 > 1500; chữ đầu p95 1062 > 1000 khuyến nghị; WER en 27,8 > 12): đây là tín hiệu của máy/phương pháp thử khói, không diễn giải ở đây.
- Chưa kiểm máy "yên" một cách định lượng (CPU nền không đo riêng).
- Chưa kiểm cài gói qua bộ cài / `packaging`; chưa kiểm `needs_punctuation` trên bộ lớn; hash bốn tệp lấy từ thư mục giải nén, không từ tarball mới giải nén.
- Chưa chạy test pytest (không sửa mã).
- Văn bản giấy phép là bản trích từ HTML, chưa so từng chữ với bản gốc.

## Tệp
`bench/orders/asr-en-parakeet-2.0.0.json`; `results/bench/b012_*` (`b012_make_orders.py`, `b012_order.json`, `b012_build.json`, `b012_build_stderr.log`, `b012_import.log`, `b012_run.json`, `b012_run_stderr.log`, `b012_summary_order.json`, `b012_summary/`); `results/survey/licenses/parakeet-unified-en-0.6b/2026-11-16/`. Ngoài kho: `E:\LiveTranslate_models\packs_v4\`, `E:\LiveTranslate_work\engine_data_b012`, `engine_data_b012_run`, `out_b012`.

## Checkpoint (giao thức 07)
B-012 | bench | trạng thái: gói 2.0.0 dựng + nhập đạt, thử khói trong ngưỡng ±5 điểm; không sửa mã/hợp đồng; không commit | còn: Orchestrator audit, chủ dự án commit `CAC:`.
