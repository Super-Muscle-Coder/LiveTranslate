# Phiếu chạy M1 — đo baseline S1 (người vận hành, Windows)

Soạn 10/11/2026, Orchestrator v3. Bản 1.0; phần B (cả chuỗi âm thanh) điền chi tiết khi bộ âm thanh đã thu và dựng. **Điều kiện:** hợp đồng 2.2.0 đã commit, đợt 38 audit Đạt; kịch bản đã chốt; (cho mục C) S-012 audit Đạt và NLLB đã duyệt.

## Chuẩn bị chung (một lần)
- Máy **yên** khi đo thời gian: đóng trình duyệt nặng, phiên agent, diệt virus quét tự động nếu được. Cắm điện, chế độ hiệu năng cao. Ghi: CPU, số nhân, RAM (bench ghi `environment.json` tự động; thêm ghi chú tay nếu chạy giả lập giới hạn nhân, quy ước 8).
- Thư mục làm việc: `E:\LiveTranslate_work\` (ngoài kho): `script\` (tệp câu), `out\` (các lần chạy), `engine_data\` (dữ liệu engine, **thư mục riêng cho đo**, không dùng thư mục dữ liệu người dùng).
- Môi trường (cmd): `set "LT_PACKS_DIR=" && set "LT_MODELS_DIR=E:\LiveTranslate_models" && set "LT_COMET_DIR=E:\LiveTranslate_models\comet" && set "LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs"`
- Dựng tệp câu và meta từ kịch bản đã chốt (T0; kịch bản đã băm bằng `hash`, `build` từ chối nếu khác băm): `py -3.11 .reviews\tools\v3_script_tool.py build .plans\owner\v3_dev E:\LiveTranslate_work\script` → `eval_sentences.jsonl`, `score_meta.jsonl`, `topicN_turns.jsonl`. Phải in `hashes OK (4 files)`, `344 sentences`, không dòng `warning`.
- Lưu bản chép kịch bản đã dùng: cả thư mục `E:\LiveTranslate_work\script\` giữ nguyên đến hết S5 (tránh lệch giữa lần chạy v2 và v3).

## A. Dịch trên chữ đúng — mốc v2 (envit5), hai chiều × 3 lần
Mỗi lần: một tệp đơn JSON (đường dẫn dùng `/` hoặc `\\` trong JSON, không dùng `\` đơn). Lần đầu nhập bốn gói zip vào `engine_data`; các lần sau để `pack_archives` rỗng.
```json
{"label": "v2-vi-1", "sentences_path": "E:/LiveTranslate_work/script/eval_sentences.jsonl",
 "direction": {"source_lang": "vi", "target_lang": "en"}, "mt_threads": 2,
 "engine_data_root": "E:/LiveTranslate_work/engine_data",
 "pack_archives": ["E:/LiveTranslate_models/packs/vad-silero-1.0.0.zip", "E:/LiveTranslate_models/packs/asr-vi-zipformer-1.0.0.zip", "E:/LiveTranslate_models/packs/asr-en-parakeet-1.0.0.zip", "E:/LiveTranslate_models/packs/mt-envit5-1.0.0.zip"],
 "out_dir": "E:/LiveTranslate_work/out"}
```
- `mt_threads`: **2** (= `mt_threads_max` mức `minimum`, mức hiệu chuẩn của máy phát triển; S-012 NLLB cũng 2 luồng).
- Chạy: `bench\.venv\Scripts\python bench\main.py text-eval --input E:\LiveTranslate_work\order_v2_vi_1.json`
- Đổi `label` thành `v2-vi-2`, `v2-vi-3`, rồi `v2-en-1..3` (đổi `direction` thành `en`→`vi`, `pack_archives` rỗng).
- Mỗi thư mục lần chạy (`out\v2-vi-1-r0-<giờ>\`) chấm bằng: `bench\.venv\Scripts\python bench\main.py text-score --input <order>.json` với `{"run_dir": "<thư mục lần chạy>", "meta_path": "E:/LiveTranslate_work/script/score_meta.jsonl"}`. **Chấm cả sáu lần** (điểm giống nhau giữa các lần vì giải mã tất định; thời gian thì khác).
- Báo cáo: điểm lấy từ lần 1 (chrF++, COMET, thuật ngữ, `owner_rewritten`); thời gian lấy **trung vị của ba lần** (`translate_ms` median/p95 không câu đầu). Nếu điểm khác nhau giữa các lần: dừng, báo Orchestrator (giải mã không tất định là một phát hiện).

## B. Cả chuỗi (âm thanh → chữ → dịch)
`bench run` trên bộ âm thanh phát triển (đã thu và dựng bằng `dt.py build-manifest`). Lệnh và đơn: theo `bench/README_dev.md` mục `run`; Orchestrator điền ở đây khi bộ âm thanh xong (chủ đề, `dataset_dir`, số lần lặp). Đầu ra là mốc ASR + tách đoạn + dịch; hiệu giữa A và B cho biết phần lỗi do nhận dạng/tách đoạn (đầu vào phân bổ lỗi ở mục K).

## C. Mốc ngoài họ mô hình
- **NLLB**: **chạy lại** trên `E:\LiveTranslate_work\script\eval_sentences.jsonl` đã chốt (số S-012 đo trên bản nháp kịch bản, là số tạm), beam 1 và beam 4, hai chiều, `--threads 2`, ra `E:\LiveTranslate_work\out`; chấm bằng `text-score`. Lệnh cụ thể Orchestrator đưa khi chạy.
- Mọi bảng so ghi **cấu hình giải mã** từng hệ: envit5 qua engine (greedy, 2 luồng), NLLB (beam 1 / beam 4, 2 luồng), Google (không rõ, trang web, ghi ngày).
- **Google** (tay): theo `.plans/v3/google_paste.md`; ra `google.tsv` và `google_note.txt`. Google **không** chấm tự động (không có thư mục lần chạy); chỉ vào chấm tay mù (mục D).

## D. Chấm tay mù (~100 câu; chủ dự án, rồi Orchestrator độc lập nếu cần đối chiếu)
1. Dựng phiếu (hệ: v2 lần 1 hai chiều; NLLB beam 4 hai chiều; Google; thay `<...>` bằng thư mục lần chạy thật):
   `py -3.11 .reviews\tools\v3_blind_sheet.py sheet --pick E:\LiveTranslate_work\script\pick.json --eval E:\LiveTranslate_work\script\eval_sentences.jsonl --out-dir E:\LiveTranslate_work\grade --sys v2=<out\v2-vi-1-...> --sys v2=<out\v2-en-1-...> --sys nllb=<out\nllb600-b4-...vi> --sys nllb=<...en> --tsv google=E:\LiveTranslate_work\script\google.tsv`
   Phiếu tự trộn ~10% câu lặp ẩn (mã `R...`; mặc định `--repeat-percent 10`), chấm như mọi câu khác.
2. Chép `grade\sheet.csv` thành `grade\sheet_owner.csv` (chủ dự án chấm) và đưa một bản cho Orchestrator (`sheet_orch.csv`, chấm độc lập, D4). Mở bằng Excel (UTF-8), chấm 1-5 bốn cột (`nghia`, `tu_nhien`, `ngu_canh`, `thuat_ngu`; `thuat_ngu` để trống nếu câu không có thuật ngữ); thang ở `.plans/v3/eval_protocol.md` mục 2. **Không mở `key.json`, không mở `reference.csv`** cho đến khi xong. Lưu thành `grade\sheet_graded.csv` (CSV UTF-8).
3. Sau khi chấm xong mới mở `reference.csv` để ghi chú nếu cần.
4. Giải mã: `py -3.11 .reviews\tools\v3_blind_sheet.py decode --key E:\LiveTranslate_work\grade\key.json --grades E:\LiveTranslate_work\grade\sheet_graded.csv --baseline v2 --meta E:\LiveTranslate_work\script\score_meta.jsonl --out E:\LiveTranslate_work\grade\summary.md`
5. Mỗi câu chấm kèm nhận xét lỗi (`ghi_chu`): mất ý, sai thuật ngữ, gượng, sai xưng hô. Với bản dịch v2 tệ: ghi rõ lỗi do **dịch** (nguồn đã đúng vì tầng A dùng chữ đúng); phân bổ ASR/tách đoạn chỉ ở tầng B.

## D bổ sung (10/11)
- Cột `doan_he` (tùy chọn): nếu đoán được câu đến từ hệ nào thì ghi (ví dụ `v2`); để trống nếu không đoán. Dùng để biết phiếu có thật sự mù.
- Giải mã điểm chủ dự án (điểm tính vào cổng): `decode --grades ...\sheet_owner_graded.csv`; nhãn tập con là **owner-source** (câu nguồn do chủ dự án viết; tham chiếu vẫn do AI).
- Đối chiếu hai người chấm: `py -3.11 .reviews\tools\v3_blind_sheet.py compare --key E:\LiveTranslate_work\grade\key.json --grades E:\LiveTranslate_work\grade\sheet_owner_graded.csv --second E:\LiveTranslate_work\grade\sheet_orch_graded.csv --out E:\LiveTranslate_work\grade\compare.md`.

## Nộp lại cho Orchestrator
Dán: các dòng `overall` và `owner_rewritten` của `text-score` (v2 lần 1, NLLB), `summary.md`, thời gian trung vị ba lần, `google_note.txt`, máy và số nhân. Orchestrator tự chạy lại một lần trên máy yên (CLAUDE.md mục 3 điều 5) trước khi dùng làm số nền.

## Provenance of the dev set (recorded 10/11/2026)
- Vietnamese source sentences: first drafted by the Orchestrator; 36 vi-source sentences (topics 1-2, marked `||*`) were rewritten by the owner in his own words. Topics 3-4 unchanged from the draft. No en-source sentence is owner-written (en-source `||*` = 0) unless added later.
- Every reference translation (including those after `||*`) was produced by AI, not by the owner or a human translator. Reference-based scores (chrF++, COMET) therefore measure similarity to an AI reference; the blind human rubric (D) is the primary quality signal, and chrF++/COMET are secondary.
- The `owner_rewritten` subset is a check on drafting-style bias in the Vietnamese source only; it does not cover reference bias and has no en→vi counterpart.
- Owner decision 10/11: no en-source rewrites (topics 3-4 kept as drafted). Known limitation: the en→vi direction has no owner-written subset; en→vi comparisons are between systems only, not a drafting-bias check.
