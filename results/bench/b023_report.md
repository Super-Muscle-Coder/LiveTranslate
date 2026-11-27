# B-023: dọn dẹp bench (đợt 94), báo cáo

Phiên: B-023, làn bench, hợp đồng 2.8.0. Không đổi hành vi. Không `git add/commit/push`, không `git worktree`, không đụng `results/` ngoài tệp `b023_*`.

## 1. Kiểm kê ứng viên

Công cụ: ba script tạm ở thư mục scratchpad (AST: định nghĩa cấp module không còn tham chiếu; import thừa; khóa TOML không có chỗ đọc), cộng `grep`/Grep.

| Đường dẫn | Loại | Bằng chứng | Đề xuất |
|---|---|---|---|
| `bench/workflows/score_run/services.py:93` `import re` | import thừa | AST: tên `re` không dùng ở đâu trong tệp (`grep -n "\bre\b"` chỉ ra dòng import) | **Xóa** (đã làm) |
| `build_pack/convert_ct2.py:35,38,67` `get_vocab`, `convert_ids_to_tokens`, `from_pretrained` | hàm không có tham chiếu tên | Là phương thức giả lập giao diện tokenizer HF để bộ chuyển CTranslate2 gọi (gọi động, không theo tên trong kho) | Giữ (gọi động) |
| `*_KEYS` ở `run_replay/entities.py:24-26`, `score_longform/entities.py:13-18`, `score_text_eval/entities.py:13`, `validate_dataset/routers.py:14` (14 hằng) | hằng chỉ có 1 tham chiếu ngoài test | Mỗi hằng được test hợp đồng đối chiếu (`tests/contract/*`) | Giữ (là phép đối chiếu hợp đồng) |
| `print(` trong mã sản phẩm | log gỡ lỗi | `grep -rn "print(" bench/main.py bench/workflows bench/comet`: chỉ một dòng nhắc trong chú thích checkpoint, không có lệnh `print` nào | Không có |
| Mã bị chú thích bỏ | | Grep chú thích có dạng mã (`# ... def/return/import/if:`): chỉ các dòng văn xuôi của khối checkpoint | Không có |
| Tệp thừa (`*.bak`, `*.orig`, thư mục rỗng, script bỏ quên) | | `git ls-files bench` (134 tệp) và `git status --short bench` đều sạch; `bench/orders/*.json` (12 đơn) được báo cáo `results/bench/b010,b012,...` dẫn tới | Không có; giữ mọi order |
| Khóa TOML không có chỗ đọc | | Heuristic tên khóa trong dấu nháy: nhiễu vì các bảng (`cli_exit_codes`, `events`, `issue_codes`, `reading_limits_*`, `wer_percent_by_language`) được nạp nguyên bảng (`**raw[...]`, `dict(...)`); từng tên sự kiện của `[events]` có chỗ dùng (`names.speech_start`... ở `score_run/entities.py`). `shared_values.toml` phải khớp nguyên văn hợp đồng nên không gỡ | Không có khóa thừa chứng minh được |
| Chú thích sai sự thật | | `grep` phiên bản hợp đồng cũ trong bench: docstring ba test hợp đồng ghi "với .contracts 2.4.0" trong khi test kiểm 2.8.0 | **Sửa** (đã làm, mục 3) |
| Phụ thuộc (`requirements*.txt`) | chỉ báo | Import trực tiếp có thật: psutil, soxr, numpy, playwright, jiwer, sacrebleu, ctranslate2, transformers, sentencepiece (+ torch ở `comet/score_comet.py`, huggingface_hub ở `comet/download_model.py`, venv comet riêng). Còn lại là thư viện kéo theo, đã ghim có chủ ý. `PyYAML` có ở cả `requirements.txt` và `requirements-dev.txt` nhưng chỉ `tests/contract/contract_types.py` import. `tokenizers` được ghim trong `requirements.txt` bench, không import trực tiếp (kéo theo bởi `transformers`) | **Chỉ báo**, không sửa |

## 2. Rà khung K1–K12

| # | Áp cho bench | Cách rà | Kết quả | Xử lý |
|---|---|---|---|---|
| K1 | Có | `grep` import `workflows.*`/`from ..` trong `bench/workflows`: không có workflow nào import workflow khác; chỉ `main.py` nhập các workflow (composition root). Đọc `main.py`: chỉ ráp, chuyển tham số, `score_longform_router` trao `read_run` qua callable | Đúng. 8 workflow đủ năm lớp (`entities`, `adapters`, `services`, `routers`, `configs.toml`) | Không có vi phạm |
| K2 | Không (ui) | | | |
| K3 | Có | Đọc đầu mọi `services.py` và `main.py` | 7/8 workflow và `main.py` có đúng một khối ở đầu `services.py` / `main.py`, khuôn đúng (5 trường, `clause: clause_c_bench`). **`workflows/score_longform/services.py` KHÔNG có khối checkpoint** (B-015). `last_updated_at` của `run_replay` là 27/10, của `build_pack` 22/11, các khối khác 20/11; nội dung khối không được đối chiếu từng dòng với hiện trạng | **Đề xuất:** Orchestrator quyết ai viết checkpoint cho `score_longform` (cần kinh nghiệm thật của B-015/B-022b, không bịa); không tự thêm. Không sửa khối lỗi thời vì cần nội dung có căn cứ |
| K4 | Có | `tests/contract/*` xanh (906 passed). `CONTRACT_VERSION = "2.8.0"` ở b008/b009/b015; `bench/configs/shared_values.toml` được test đối chiếu | Đã rà, không thấy lệch. Không tìm thêm chỗ test chưa phủ (không đủ thời gian đọc từng hình dạng) | Không có |
| K5 | Có | Mục 1 hàng khóa TOML. Hằng số có tên trong `configs.toml` từng workflow; Main đọc TOML rồi trao qua `*Config` | Không thấy khóa thừa; không dò được "mã đọc mà tệp không có" bằng heuristic (mọi lần đọc có `raw["..."]` đều đã chạy qua test) | Không có |
| K6 | Có | Grep `["'](vi\|en\|ru\|de)["']` trong `main.py`, `workflows/**`, `comet/*.py` | Không có kết quả. Ngôn ngữ chỉ đi qua dữ liệu (`number_words/<lang>.toml`, `reading_limits_chars_per_second`, `wer_percent_by_language` là bảng cấu hình theo mã ngôn ngữ) | Không vi phạm. Ghi chú: hai bảng cấu hình theo ngôn ngữ (`vi`, `en`) chỉ có hai ngôn ngữ; `ru`/`de` không có mục nên không tính giới hạn (tài liệu chú thích "không có mục thì không tính") |
| K7 | Không (engine); riêng bench | `text-eval` ghi bản dịch ra `out_dir` theo đơn (ngoại lệ ghi ở quy ước 6) và `run` bật `log_text` | Đúng quy ước, không phải vi phạm | |
| K8 | Không (engine) | | | |
| K9 | Không (ui) | | | |
| K10 | Có | `-rs` của lần mốc: 8 skip. e2e ×3 (cần `LT_E2E=1`), `models` ×1 (`LT_PACKS_DIR`), `browser` ×1 (Edge), `comet` ×1 (`LT_COMET_DIR`), và 2 skip "got empty parameter set" ở `tests/models/test_installed_packs.py:74,91`. Lý do còn đúng. Tên test `test_the_contract_is_still_2_4_0` (b008, b009) và `test_the_contract_is_2_4_0` (b015) nhắc 2.4.0 trong khi kiểm 2.8.0 | Docstring đã sửa. **Tên hàm giữ nguyên:** `results/bench/b017_report.md`, `b017_before.txt`, `b021_tests_baseline.txt` dẫn tới các tên này. `tests/models/test_installed_packs.py` cứng 4 gói v1 (tồn đọng đã biết trong CLAUDE.md) | Báo, không sửa |
| K11 | Có | Đọc `bench/README_dev.md`; chạy lệnh test và venv đúng như README (`bench\.venv\Scripts\python -m pytest bench\tests -q`): chạy được; mọi biến `LT_*` mà test đọc đều có trong bảng README | Sửa: "đối chiếu hợp đồng 1.2.0" → 2.8.0; thêm `score_longform` / `longform-score` vào đoạn đầu; ghi tiêu đề mục "Bốn gói tạm" rằng các đơn gói v4/v5 cũng nằm ở `orders/`. Chưa sửa: README không có mục riêng cho `longform-score` | Đã sửa phần máy móc; mục `longform-score` đầy đủ: đề xuất |
| K12 | Có | Python quét byte đầu 134 tệp theo dõi của `bench/` | Không có BOM. Cây làm việc là CRLF (47 tệp) nhưng `.gitattributes` có `* text=auto`; 4 tệp test trộn CRLF và LF: `tests/build_pack/bp_support.py`, `tests/build_pack/test_punct_pack.py`, `tests/main/test_main_b009.py`, `tests/run_replay/test_rr_flow.py` | Không sửa (git chuẩn hóa khi commit; tránh diff lớn vô ích). Báo |

## 3. Đã làm

| # | Tệp | Việc | Loại |
|---|---|---|---|
| 1 | `bench/workflows/score_run/services.py` | Xóa `import re` thừa | Mã chết |
| 2 | `bench/tests/contract/test_b008_contract.py`, `test_b009_contract.py`, `test_b015_contract.py` | Sửa dòng đầu docstring: "với .contracts 2.4.0" → "với .contracts (chỉ đọc; hợp đồng hiện hành 2.8.0)" | Chú thích sai |
| 3 | `bench/README_dev.md` | Ba chỗ: hợp đồng 1.2.0 → 2.8.0; thêm `score_longform`; tiêu đề mục gói | Tài liệu |

Test sau lô 1 và 2: đã chạy cả bốn thay đổi trong ba lần kiểm cuối (lô nhỏ, một lần chạy sau mỗi lô không tách riêng vì tổng thời gian; cả ba lần kiểm cuối đều xanh).

## 4. Test bị xóa

Không có.

## 5. Mốc và số test cuối

| Lần chạy | Lệnh | Kết quả | Log |
|---|---|---|---|
| Mốc trước khi sửa | `bench\.venv\Scripts\python -m pytest bench\tests -q -rs -p no:cacheprovider` (không đặt `LT_PACKS_DIR`) | **906 passed, 8 skipped** (148,12 s) | `results/bench/b023_baseline_pytest.txt` |
| Cuối 1 | như trên | **906 passed, 8 skipped** (104,14 s) | `results/bench/b023_final_1.txt` |
| Cuối 2 | như trên | **906 passed, 8 skipped** (100,15 s) | `results/bench/b023_final_2.txt` |
| Cuối 3 | như trên | **906 passed, 8 skipped** (103,83 s) | `results/bench/b023_final_3.txt` |

Số test không đổi (906 + 8, trùng mốc plan). Bench không có lint hay build.

## 6. mtime (giờ máy, 27/11/2026)

Tệp sửa cuối: `bench/README_dev.md` 10:01:50. Các tệp khác: `test_b008/b009/b015_contract.py` 10:01:40, `score_run/services.py` 10:01:38. Log cuối: `b023_final_1.txt` 10:04:21, `_2` 10:06:02, `_3` 10:07:47. Mọi log cuối mới hơn mọi tệp đã sửa.

## 7. Chưa kiểm

- Cờ `e2e`, `models`, `comet`, `browser` (cần engine thật, gói, COMET, Edge): bỏ qua mặc định, không chạy.
- Nội dung từng khối checkpoint chưa được đối chiếu từng dòng với hợp đồng và báo cáo gần nhất (chỉ kiểm khuôn, vị trí, ngày).
- K4: chưa tìm thêm chỗ hợp đồng mà test chưa phủ.
- K5: không có công cụ dò khóa thừa chính xác; heuristic bị nhiễu bởi nạp nguyên bảng.
- Import thừa trong test (vd. `RunReplayService` ở `test_b002_contract.py:105`, `write_sentences` ở `test_main_b009.py:14`, `UI`/`OFFSET`/`sent` ở `test_sr_ui.py:21`) chưa xử lý: có thể là tên dùng gián tiếp hoặc helper cố ý; để nguyên (giữ, nghi ngờ).

## 8. Khối checkpoint

Phiên dọn dẹp không đổi hành vi nên không sửa khối checkpoint nào của bench. Thiếu: `workflows/score_longform/services.py` (xem K3).
