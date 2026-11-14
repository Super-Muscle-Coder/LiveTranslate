# Phiếu chạy S5 — đo cuối v3 trên bộ kiểm tra (dùng một lần)

Soạn 13/11/2026, Orchestrator v3. Luật: `thresholds.md` (Khóa A A2-A5, Khóa B B1-B4). Bộ kiểm tra chỉ chạy **một lần** theo phiếu này; không thử trước, không chạy lại để "đẹp hơn". Lỗi kỹ thuật (lệnh hỏng, máy treo) thì báo Orchestrator trước khi chạy lại.

Hệ đo:
- **v2** = engine ở commit `9a569b8` (trước E-020; giữa `9a569b8` và E-020 không có thay đổi engine/bench nào khác), `engine_data` (không glossary).
- **v3** = engine hiện tại (envit5 + E-020), `engine_data_v3` (glossary nhiều từ, giữ nguyên từ bộ phát triển).
- **NLLB-600M beam 4**: chỉ để trộn phiếu mù (không quyết).

Mọi lệnh chạy trong cmd. Máy yên cho bước 3 và 6 (thời gian). Mỗi khối một lệnh.

## 0. Sau buổi thu (tối 13/11)
```
cd /d E:\LiveTranslate
set DT=scripts\dataset_tools\.venv\Scripts\python scripts\dataset_tools\dt.py
set DATA=E:\LiveTranslateData
%DT% build-manifest --data-root %DATA% --dataset-id v3test-t5 --kind scripted_speech
%DT% build-manifest --data-root %DATA% --dataset-id v3test-t6 --kind scripted_speech
```
Dán cho Orchestrator chỉ dòng tóm tắt (số đoạn, tổng thời lượng), không câu chữ.

## 1. Biến môi trường (mỗi cửa sổ mới)
```
set "LT_PACKS_DIR=" && set "LT_MODELS_DIR=E:\LiveTranslate_models" && set "LT_COMET_DIR=E:\LiveTranslate_models\comet" && set "LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs"
```

## 2. Dựng cây v2 (một lần)
```
git -C E:\LiveTranslate worktree add E:\LT_v2 9a569b8
mklink /J E:\LT_v2\engine\.venv E:\LiveTranslate\engine\.venv
mklink /J E:\LT_v2\bench\.venv E:\LiveTranslate\bench\.venv
mklink /J E:\LT_v2\bench\comet\.venv E:\LiveTranslate\bench\comet\.venv
```
Kiểm v2 tái lập đúng bộ phát triển (Orchestrator so với lần đo v2 ngày 11/11, phải trùng 170/170):
```
cd /d E:\LT_v2
bench\.venv\Scripts\python bench\main.py text-eval --input E:\LiveTranslate\.plans\v3\s5_orders\text_s5v2check_vi.json
```
Báo Orchestrator; chỉ đi tiếp khi trùng.

## 3. Phần chữ (máy yên)
Trong `E:\LT_v2`:
```
bench\.venv\Scripts\python bench\main.py text-eval --input E:\LiveTranslate\.plans\v3\s5_orders\text_s5v2_vi.json
bench\.venv\Scripts\python bench\main.py text-eval --input E:\LiveTranslate\.plans\v3\s5_orders\text_s5v2_en.json
```
Trong `E:\LiveTranslate`:
```
bench\.venv\Scripts\python bench\main.py text-eval --input .plans\v3\s5_orders\text_s5v3_vi.json
bench\.venv\Scripts\python bench\main.py text-eval --input .plans\v3\s5_orders\text_s5v3_en.json
scripts\survey\.venv\Scripts\python scripts\baseline\nllb_baseline.py --model-dir E:\LiveTranslate_models\nllb_200_distilled_600m_ct2_int8 --tokenizer-dir E:\LiveTranslate_models\nllb_200_distilled_1.3b_hf --sentences E:\LiveTranslate_work\script_test_build\eval_sentences.jsonl --direction vi:en --label nllb600s5-b4-vi --out-dir E:\LiveTranslate_work\out_s5 --threads 2 --beam-size 4
scripts\survey\.venv\Scripts\python scripts\baseline\nllb_baseline.py --model-dir E:\LiveTranslate_models\nllb_200_distilled_600m_ct2_int8 --tokenizer-dir E:\LiveTranslate_models\nllb_200_distilled_1.3b_hf --sentences E:\LiveTranslate_work\script_test_build\eval_sentences.jsonl --direction en:vi --label nllb600s5-b4-en --out-dir E:\LiveTranslate_work\out_s5 --threads 2 --beam-size 4
```
(Thư mục HF 600M đã bị xóa; bốn tệp tokenizer của `nllb_200_distilled_1.3b_hf` trùng byte với bốn tệp tokenizer 600M ghi ở `results/survey/s012_models.jsonl` — Orchestrator kiểm SHA-256 ngày 14/11 — nên dùng làm `--tokenizer-dir`. Venv: `scripts\survey`, không phải `scripts\baseline`.)
Chấm điểm tự động (in ra các lệnh `text-score`; chạy các dòng có `s5v2-`, `s5v3-`, `nllb600s5-`; **không** chạy dòng `s5v2check`):
```
py -3.11 .plans\v3\m1_text_orders\make_score_orders.py E:\LiveTranslate_work\out_s5 E:\LiveTranslate_work\script_test_build\score_meta.jsonl .plans\v3\s5_orders
```

## 4. Phiếu chấm mù 3
Orchestrator đưa lệnh `pick` + `sheet` sau bước 3 (toàn bộ câu: `--n 160`, ba hệ, ~10 % lặp ẩn, ước ~500 dòng, ~9 khối), cùng quy tắc chấm của phiếu 2 (Tự nhiên che nguồn trước, rồi Nghĩa; Ngữ cảnh để trống). Chủ dự án chấm trước; Orchestrator chấm sau khi chủ dự án báo xong; rồi giải mã.

## 5. Phần âm thanh — tạo đơn
```
py -3.11 .plans\v3\s5_orders\make_s5_audio_orders.py
```
In ra các lệnh `bench run`: `[gate]` = `v3test-t5/t6` (Khóa B B1-B3, 4 lần lặp); `[report]` = phần kiểm tra 40 % của D-1a (chỉ báo cáo B4, 2 lần lặp).

## 6. Phần âm thanh — chạy (máy yên)
Chạy lần lượt từng lệnh đã in, trong `E:\LiveTranslate`. Ước: bộ kiểm tra ~12-15 phút âm thanh × 4 lần ≈ 1 giờ; D-1a 40 % ~12 phút × 2 ≈ 30 phút. Xong thì báo Orchestrator; Orchestrator soạn đơn `summarize` (bỏ lần lặp 0).

## 7. Dọn sau S5
**Gỡ ba liên kết trước** (`rmdir` trên junction chỉ xóa liên kết, không đụng venv thật). Nếu gỡ worktree khi liên kết còn, công cụ xóa có thể đi xuyên liên kết và xóa venv thật.
```
rmdir E:\LT_v2\engine\.venv
rmdir E:\LT_v2\bench\.venv
rmdir E:\LT_v2\bench\comet\.venv
git -C E:\LiveTranslate worktree remove E:\LT_v2
```
