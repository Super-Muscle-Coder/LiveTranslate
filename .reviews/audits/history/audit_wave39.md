# Audit đợt 39 (v3 S1): S-012 (scripts/baseline, mốc NLLB-200-distilled-600M)

10/11/2026, Orchestrator v3. Trạng thái: **ĐẠT** (10/11, sau chạy lại trên Windows, mục 5). Chưa commit `CAC:`.

## 1. Đã tự kiểm
| Mục | Kết quả |
|---|---|
| `check_scope` wave39 | `ok: true`; S-012 8 tệp (`scripts/baseline/{baseline_config.toml,nllb_baseline.py,prepare_nllb.py,tests/…}` + 4 tệp `results/survey/s012_*`); không ngoài làn, không cấm; không đụng `bench/`, `scripts/survey/` |
| Trọng số ngoài git | `git ls-files` không có `.bin`/`.safetensors`; trọng số và bản CT2 ở `E:\LiveTranslate_models\`, thư mục lần chạy ở `…\s012_runs\` |
| Giấy phép và nguồn | một kho `facebook/nllb-200-distilled-600M`, commit đầy đủ ghim `f8d333a0…`, thẻ `cc-by-nc-4.0` đọc từ thẻ, ghi công đúng câu đã định |
| Thư mục lần chạy | Orchestrator đọc trực tiếp bốn thư mục: manifest đúng mười khóa theo thứ tự, `engine_version` `…@f8d333a0`, số `items` = số `sentence_ids`, 0 bản dịch rỗng, `owner_rewritten` null (kịch bản chưa có `||*`) |
| Số trong báo cáo | tính lại từ `text_score.json`: trung bình `sentence_scores` khớp `overall` (chrF++, COMET, thuật ngữ) cả bốn lần; khớp bảng báo cáo |
| Khuôn | bench `text-score` chấp nhận cả bốn thư mục (mã thoát 0) không sửa bench: đạt mục đích "đúng khuôn text-eval" |

## 2. Phát hiện
- **F7 (nhẹ):** ba phép cắn đều bị bắt bởi cùng một test (`…in_file_order`) vì chạy `-x`; chưa chứng minh test riêng cho "câu khởi động nguội không lọt vào kết quả" (`…warm_up_sentence…`) có cắn. Orchestrator tự làm phép cắn khác ở mục 4.
- **F8 (nhẹ):** `main.py`-kiểu số luồng: plan không nêu `--threads`, agent chọn 2; thời gian NLLB (0,7–1,1 s/câu) chỉ để ghi, không so được với envit5 của engine nếu số luồng khác. Trong báo cáo S1, số thời gian NLLB ghi kèm "2 luồng" và không dùng để kết luận tốc độ.
- **F9 (cosmetic):** báo cáo ghi "7 tệp", `check_scope` đếm 8.
- **Chưa kiểm (agent tự nêu, chấp nhận):** chưa thử rút mạng thật (đã đặt `HF_HUB_OFFLINE=1`); test so khuôn đọc định nghĩa khóa của bench như văn bản, không đọc mẫu do `bench text-eval` sinh. Cả hai được bù: bench `text-score` thật đã đọc cả bốn thư mục thành công.
- **Ghi nhận (không phải lỗi):** một lần chạy đầu bị bỏ vì dời thư mục làm đường dẫn manifest sai; đã chạy lại tại chỗ. Số trong bảng là của lần chạy lại.

## 3. Số đo so sánh sơ bộ (bộ phát triển hiện hành, một giọng, chữ đúng; chưa phải số nền S1 chính thức)
| Hệ | Chiều | chrF++ | COMET | Thuật ngữ |
|---|---|---|---|---|
| envit5 (v2, B-009 e2e) | vi→en | 54,4 | 0,845 | 13/26 |
| NLLB-600M beam 1 | vi→en | 52,7 | 0,820 | 11/26 |
| NLLB-600M beam 4 | vi→en | 53,7 | 0,824 | 11/26 |
| envit5 (v2) | en→vi | 52,2 | 0,874 | 17/35 |
| NLLB-600M beam 1 | en→vi | 49,1 | 0,854 | 12/35 |
| NLLB-600M beam 4 | en→vi | 50,6 | 0,869 | 15/35 |
Trên chữ đúng, NLLB-600M không vượt v2; beam 4 gần v2 ở en→vi. Cần số nền chính thức (kịch bản chốt) và chấm tay mù trước khi kết luận gì. Kịch bản v3_dev không đổi giữa hai lần đo (`git status` không có thay đổi ở `.plans/owner`).

## 4. Việc chạy lại (người vận hành, Windows)
Test `scripts\baseline\tests` ×3 bằng python của venv khảo sát; phép cắn bỏ lời gọi khởi động nguội; chạy lại một lần vi→en beam 1 vào thư mục mới và so từng câu với lần đã chấm (giải mã tham lam phải tất định).

## 5. Kết quả chạy lại trên Windows (10/11)
| Phép | Kết quả |
|---|---|
| `scripts\baseline\tests` x3 (venv khảo sát) | 16 passed, 0,16-0,18 s, cả ba lần |
| Phép cắn: thay dòng 80 (`translator.translate(CFG["warmup_text"], …)`) bằng `pass` | 1 failed, 15 passed; test đỏ là `test_the_warm_up_sentence_is_translated_first_and_never_recorded` (`'xin chào' == 'Hello.'`); khôi phục từ bản sao: 16 passed; `git status` chỉ `?? scripts/baseline/` |
| Tính tất định: chạy lại vi→en beam 1 (`nllb600-det`, ra `E:\LiveTranslate_models\s012_det\`) từ `sentences.jsonl` của lần đã chấm | 170/170 câu, `diff 0` |
F7 khép: test khởi động nguội cắn thật. F8, F9 giữ ở mức ghi nhận. Kết luận **ĐẠT**.
