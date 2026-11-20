# Audit đợt 37 (v3 S1): B-008 (bench `text-eval`) và E-019 (engine, chỉ test)

10/11/2026, Orchestrator v3. Trạng thái: **ĐẠT** (10/11, sau khi chạy lại trên Windows, mục 4). Chưa commit `CAC:`.

## 1. Đã tự kiểm
| Mục | Kết quả |
|---|---|
| `check_scope` wave37 (chạy lại bởi Orchestrator) | `ok: true`; B-008 29 tệp, E-019 7 tệp; không ngoài làn, không cấm |
| E-019 | Chỉ `engine/tests/**` và `results/engine/e019_*`; không đụng mã sản phẩm. Ca F1 mới (tương đối + thư mục có thật) và tệp test glossary; phép cắn `isabs` → `if False:` làm đúng 1 ca F1 đỏ (1 failed, 48 passed), khôi phục. Đúng điều F1 yêu cầu |
| B-008 test cũ | Chỉ `test_command_table_...` đổi từ năm lệnh sang sáu (thêm `text-eval`); không nới gì |
| B-008 mã | `run_text_eval` đủ năm lớp; EngineRunner riêng (không import `run_replay`, quy ước 3); `main.py` thêm lệnh theo đúng khuôn `run`; không thư viện mới, không mạng |
| Nhật ký agent | baseline 617 passed + 9 skipped; nhóm mới ×3: 199 passed; toàn bộ **708 passed, 10 skipped**; e2e thật vi→en 170 câu, en→vi 174 câu (tổng 344 = số câu của kịch bản, khớp `eval_sentences.jsonl`) |

## 2. Phát hiện
- **F2 (nhẹ, sửa sau):** `bench/main.py` dòng 88 mất một dấu cách ở dòng cũ: `SCORE_RUN_TOML =BENCH_DIR`. Hành vi không đổi, nhưng là sửa ngoài ý muốn. Sửa ở phiên bench kế tiếp (B-009).
- **F3 (rút lại sau phép cắn của Orchestrator):** phép cắn bỏ lọc ngôn ngữ làm 27 test đỏ, gồm cả `test_only_sentences_of_the_source_language_are_translated_in_file_order` và `test_a_sentence_of_another_language_is_not_checked_against_the_target`; việc lọc có test riêng. Ghi chú nhẹ: các test này đỏ qua lỗi `E_TARGET_MISMATCH` chứ không qua so sánh danh sách câu. Agent tự nêu hai test yếu khác (hợp đồng; hai lần chạy cùng `label` trong một giây), theo dõi.
- **Lỗi của Orchestrator:** prompt B-008 ghi `LT_PACKS_DIR`, nhưng bench dùng `LT_PACK_ARCHIVES_DIR` (thư mục zip); baseline lần 1 đỏ 6 test vì vậy. Agent phát hiện và giữ bằng chứng. Prompt kế tiếp của bench sẽ dùng biến đúng.

## 3. Lựa chọn của agent, chấp nhận
Thư mục cha của `engine_data_root`/`out_dir` không có → 400; `run_id` = `<label>-r0-<stamp>`; data root của engine là chính `engine_data_root`; `environment.json` là tệp phụ ngoài hợp đồng (ghi theo quy ước 8). Số thời gian trong e2e không dùng làm số đo (hai phiên song song).

## 4. Việc chạy lại (người vận hành, Windows, máy yên)
1. bench: `bench\.venv\Scripts\python -m pytest bench\tests -q` ×1 (kỳ vọng 708 passed, 10 skipped) và nhóm `tests\run_text_eval tests\contract\test_b008_contract.py tests\main` ×3.
2. engine: `engine\tests\translate_live\test_text_translation.py` + `test_text_translation_glossary.py` + `tests\main\test_main_translate_text.py` ×3 (kỳ vọng 73 passed).
3. Phép cắn của Orchestrator (sao lưu/khôi phục, không `git checkout`): trong `bench/workflows/run_text_eval/services.py` hàm `_select`, đổi điều kiện lọc ngôn ngữ nguồn thành luôn đúng; kỳ vọng ít nhất một test đỏ trong `tests\run_text_eval`.

## 5. Kết quả chạy lại trên Windows (10/11, máy yên, gói thật)
| Phép | Kết quả |
|---|---|
| bench toàn bộ (`LT_PACKS_DIR` trống, `LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs`) | **708 passed, 10 skipped** (74 s), khớp agent |
| bench nhóm `run_text_eval` + `test_b008_contract` + `main` ×3 | 133 passed ×3 |
| engine nhóm E-019 ×3 | 73 passed ×3, khớp agent |
| phép cắn Orchestrator (bỏ lọc ngôn ngữ nguồn trong `_select`) | **27 failed, 45 passed**; khôi phục từ bản sao, `git diff --stat` trống |

Kết luận: **ĐẠT**. Việc chuyển tiếp: F2 (một dấu cách `bench/main.py`) sửa ở B-009; prompt bench ghi đúng `LT_PACK_ARCHIVES_DIR`.
