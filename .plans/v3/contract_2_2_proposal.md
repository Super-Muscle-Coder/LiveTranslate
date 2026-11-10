# Đề xuất hợp đồng 2.2.0 (chấm điểm văn bản; chủ dự án duyệt 10/11, đã chép vào `.contracts/`)

10/11/2026, Orchestrator v3. Theo thỏa thuận: báo chủ dự án trước, chỉ sửa `.contracts/` sau khi duyệt. Toàn bộ là **mở rộng, không phá vỡ** (2.1.0 → 2.2.0): không đổi kiểu hay điểm giao tiếp đang có.

## Vấn đề
`bench text-eval` (2.1.0) chỉ dịch và ghi `text_eval_manifest`, chưa chấm. S1 cần điểm trên **chữ đúng**: chrF++ và COMET so với bản dịch tham chiếu, điểm riêng trên tập con câu do chủ dự án tự viết lại (`||*`), tỷ lệ thuật ngữ đúng, và thời gian dịch có/không câu đầu (câu đầu có thể chứa chi phí khởi động nguội, không có bước làm nóng). `score_run` hiện có chấm theo đoạn âm thanh (`run_manifest`, `clip_score`), không dùng được cho tệp câu văn bản; mở rộng nó sẽ trộn hai kiểu lần chạy. Cách làm giống đợt P1: một workflow mới, cô lập (quy ước 3).

## Thay đổi (data_schema)
Thêm sáu kiểu, đặt sau nhóm `text_eval_*`:

| Kiểu | Hình dạng |
|---|---|
| `text_eval_query` | `{ run_dir: string }` |
| `text_score_meta` | `{ sentence_id: string, owner_reference: boolean, terms: list[term_reference] }` (một dòng JSONL mỗi câu; tệp `score_meta.jsonl` do `v3_script_tool.py build` sinh) |
| `text_score_order` | `{ run_dir: string, meta_path: string }` |
| `text_sentence_score` | `{ sentence_id: string, owner_reference: boolean, chrf_plus_plus: number\|null, comet: number\|null, translate_ms: integer, terms_total: integer, terms_correct: integer }` (null khi câu không có bản dịch tham chiếu) |
| `text_score_stats` | `{ sentences: integer, chrf_plus_plus_mean: number\|null, comet_mean: number\|null, terms_total: integer, terms_correct: integer, translate_ms: percentile_pair, translate_ms_without_first: percentile_pair }` |
| `text_score` | `{ run_id: string, label: string, direction: direction, comet_model: string, sentence_scores: list[text_sentence_score], overall: text_score_stats, owner_rewritten: text_score_stats\|null }` (`owner_rewritten` null khi không câu nào mang `||*`) |

Chú thích đi kèm: điểm mức bộ là trung bình điểm câu (như `clip_score`); câu thuật ngữ chỉ gồm thuật ngữ có dạng nguồn xuất hiện trong câu (do công cụ sinh tệp lọc); `translate_ms_without_first` bỏ câu đầu theo thứ tự `index`.

## Thay đổi (api_contract)
- Workflow mới `score_text_eval` `[Clause C]`: `score_cli` (cli, `bench text-score`, `called_by: [external]`, input `text_score_order`, output 200 `text_score`; 400 `ERR_VALIDATION`, 404 `ERR_NOT_FOUND`, 422 `ERR_DATASET_INVALID`). Ghi kết quả vào `<run_dir>/text_score.json` (thư mục lần chạy của bench) và in một dòng JSON.
- `run_text_eval`: thêm `read_manifest` (in_process, `read_text_eval_manifest`, `called_by: [score_text_eval]`, input `text_eval_query`, output 200 `text_eval_manifest`, 404 `ERR_NOT_FOUND`), giống `run_replay.read_run`.
- Không mã lỗi mới, không đổi `shared_values`. Số liệu sau khi chép: **20 workflow, 65 điểm giao tiếp, 124 kiểu**; `check_contract.py` phải 0 lỗi.

## Hệ quả cần biết trước
- **Ghim phiên bản:** ba test của ui ghim `2.1.0` (`frames_conformance`, `contract_support`, `connect_engine/contract_conformance`) sẽ đỏ; bench có `CONTRACT_VERSION = "2.1.0"` trong `test_b008_contract.py`. Đợt 38 gồm một phiên ui nhỏ (U-012, đổi ghim, như U-011) song song với B-009. Engine và packaging không ghim giá trị.
- **Chưa có gì đổi hành vi sản phẩm:** engine, ui, bộ cài không đổi.
- **COMET:** chạy trong venv riêng `bench\comet\.venv` qua tiến trình con, mô hình `E:\LiveTranslate_models\comet`, chỉ CPU, như `score_run` (đã có, không thư viện mới).

## Cần chủ dự án quyết
Duyệt hoặc từ chối: (1) workflow mới `score_text_eval` + `read_manifest`; (2) sáu kiểu ở trên; (3) U-012 (đổi ghim ui). Nếu duyệt, tôi chép vào `.contracts/`, chạy `check_contract.py`, báo kết quả trước khi bạn commit `OAC:` riêng cho hợp đồng.
