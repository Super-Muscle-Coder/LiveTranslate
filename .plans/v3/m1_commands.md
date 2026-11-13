# Lệnh M1-text cho người vận hành (T1–T3)

> **Trạng thái 13/11/2026: đã chạy xong (11/11).** Kết quả: `m1_text_results_v2.md`.

10/11/2026, Orchestrator v3. Mỗi khối là **một dòng cmd** (không nối `&`/`&&` sau `else`). Chi tiết giải thích ở `runbook_m1.md` (mục A, C, D) và `google_paste.md`; tệp này chỉ gom lệnh theo thứ tự. **Không chạy khi đang thu âm** (số thời gian cần máy yên).

Chạy khi: cây git sạch, tệp kịch bản không bị sửa, máy yên, cắm điện.

## T0. Dựng tệp câu (một lần; phải in `hashes OK (4 files)`, `344 sentences`, không `warning`)

```
cd /d E:\LiveTranslate
```
```
py -3.11 .reviews\tools\v3_script_tool.py build .plans\owner\v3_dev E:\LiveTranslate_work\script
```
```
set "LT_PACKS_DIR=" && set "LT_MODELS_DIR=E:\LiveTranslate_models" && set "LT_COMET_DIR=E:\LiveTranslate_models\comet" && set "LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs"
```

## T1. envit5 (mốc v2), 2 chiều × 3 lần

Tạo 6 tệp đơn `E:\LiveTranslate_work\order_v2_vi_1.json` ... `order_v2_en_3.json` theo mẫu JSON ở `runbook_m1.md` mục A (đổi `label`, `direction`; chỉ `v2-vi-1` có `pack_archives` đủ bốn gói, năm tệp còn lại để `[]`). Mỗi lần chạy:

```
bench\.venv\Scripts\python bench\main.py text-eval --input E:\LiveTranslate_work\order_v2_vi_1.json
```

Lặp cho `vi_2`, `vi_3`, `en_1`, `en_2`, `en_3`. Chấm từng thư mục lần chạy: tạo tệp đơn chấm `E:\LiveTranslate_work\score_v2_vi_1.json` với `{"run_dir": "<thư mục lần chạy>", "meta_path": "E:/LiveTranslate_work/script/score_meta.jsonl"}` rồi:

```
bench\.venv\Scripts\python bench\main.py text-score --input E:\LiveTranslate_work\score_v2_vi_1.json
```

Dán cho tôi: dòng `overall` và `owner_rewritten` (lần 1 mỗi chiều), `translate_ms` median và p95 của cả ba lần, máy và số nhân. Nếu điểm khác nhau giữa các lần: dừng và báo.

## T2. NLLB chạy lại trên kịch bản đã chốt (beam 1 và beam 4, 2 chiều, 2 luồng)

Thay `<NLLB_DIR>` bằng thư mục CT2 đã dựng ở S-012 (kiểm bằng `dir E:\LiveTranslate_models`); nếu không nhớ, báo tôi, đừng đoán.

```
scripts\baseline\.venv\Scripts\python scripts\baseline\nllb_baseline.py --model-dir <NLLB_DIR> --sentences E:\LiveTranslate_work\script\eval_sentences.jsonl --direction vi:en --label nllb600-b1-vi --out-dir E:\LiveTranslate_work\out --threads 2 --beam-size 1
```
Lặp ba lần nữa với `--direction en:vi --label nllb600-b1-en`, rồi `--beam-size 4` với `nllb600-b4-vi` và `nllb600-b4-en`. Chấm từng thư mục bằng `text-score` như T1.

Nếu đường dẫn venv của `scripts\baseline` khác (không có `.venv` ở đó), báo tôi; đừng cài thêm thư viện.

## T3. Google (tay) và mẫu chấm

Làm theo `google_paste.md` (bước 1–5): `pick` ra `pick.json`, `gp_vi.txt`, `gp_en.txt`; dán vào Google trong cửa sổ riêng tư; `join` ra `google.tsv`; ghi `google_note.txt` (ngày, trình duyệt). **Chỉ dán câu nguồn, không dán tham chiếu.**

## Sau T1–T3

Tôi dựng phiếu chấm mù (`v3_blind_sheet.py sheet`, runbook mục D) và đưa lệnh. Chủ dự án chấm Nghĩa và Tự nhiên khi nói; phần chấm này **trước** K-text và Khóa A.
