# Plan rà soát nhất quán v4 — wave 45 (5 làn đọc-chỉ: engine, bench, ui, scripts, packaging)

Mã: R-001..R-005 (R = rà soát) · Soạn: Orchestrator, 16/11/2026 · Bản 1.0 · Hợp đồng **2.2.0** (không đổi) · Làn: `.plans/lanes/wave45.toml` · Ước 2-4 giờ mỗi làn · Chạy **song song 5 phiên**.
**Điều kiện mở:** `git status --short` trống; snapshot wave45 (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave45.toml snapshot`).

## Vì sao có đợt này
Ba bộ tài liệu (hợp đồng, kế hoạch, tài liệu kỹ thuật) và mã đã lệch nhau qua hai bản lớn. Ví dụ: cả 20 workflow trong hợp đồng còn ghi `đang_chờ_triển_khai` dù đã triển khai và audit; Bảng 7.2 (tài liệu 02) chưa từng được đối chiếu với số đo tiếng Anh; CLAUDE.md nêu chưa đủ thư mục `scripts/`. Cần một bản kê **mọi chỗ lệch**, có bằng chứng, để Orchestrator sửa một lượt trước khi v4 đi tiếp.

## Ngoại lệ có chủ ý so với `.plans/lanes.md`
Quy tắc nói tối đa **hai** làn cùng lúc. Bốn điều kiện của mục 1 vẫn thỏa: (1) tập ghi riêng, không giao nhau; (2) không làn nào đọc kết quả dở của làn khác; (3) không cần máy yên; (4) không ai sửa tệp dùng chung vì **cả năm làn chỉ đọc mã**. Giới hạn hai làn nhằm bảo vệ lượt audit của người vận hành; ở đợt này audit gộp một lần. Chủ dự án đã duyệt năm làn (16/11). Đây là ngoại lệ cho đợt đọc-chỉ, không đổi quy tắc chung.

## Việc: chỉ đọc, đối chiếu, báo cáo. KHÔNG sửa gì
Mỗi làn đọc tài liệu rồi đối chiếu với **thư mục của layer mình**. Các tài liệu chung cả năm làn đọc: `CLAUDE.md`, `.contracts/data_schema.yaml`, `.contracts/api_contract.yaml`, `.plans/roadmap.md`, `roadmap_v2.md`, `roadmap_v3.md`, `roadmap_v4.md`, `.plans/v2_scope.md`, `v3_scope.md`, `v4_scope.md`, `.plans/lanes.md`, `.plans/ownership.md`, các phần liên quan của `.docs/LiveTranslate_01..04`, plan các phiên của layer trong `.plans/<layer>/`, skill `wca-implementation` (và `iwca-implementation` cho ui), `git log --oneline` của layer. **Được đọc** biên bản audit ở `.reviews/audits/<layer>/` chỉ để biết phiên nào đã đạt; biên bản là lời của Orchestrator, không phải bằng chứng về mã.

Thứ bậc nguồn (CLAUDE.md mục 3): hợp đồng > plan > CLAUDE.md và skill > `.docs` (nháp) > lời báo cáo. Khi tài liệu mâu thuẫn hợp đồng, hợp đồng đúng. Khi **mã** mâu thuẫn hợp đồng, **không phán ai đúng**: ghi cả hai bên và đánh dấu `cần quyết`.

### Danh sách kiểm (làm đủ, ghi số mục đã kiểm cho từng mục)
| # | Kiểm | So với |
|---|---|---|
| C1 | **Trạng thái từng workflow** trong hợp đồng (`status`, `lock_status`, mô tả) | mã có thật, `routers.py`, số test, phiên đã audit; từ vựng trạng thái hợp lệ lấy từ skill, không tự đặt |
| C2 | **Điểm giao tiếp:** địa chỉ, `form`, `called_by`, input, các nhãn kết quả và mã lỗi | `routers.py` / lệnh CLI / lời gọi của ui |
| C3 | **Kiểu dữ liệu:** tên trường, `|null`, trường thừa/thiếu | `entities.py`, bản tin thật |
| C4 | **`shared_values`** | `configs/shared_values.toml`, cấu hình, số ghi cứng trong mã |
| C5 | **Luật bắt buộc (Clause A)** áp cho layer | mã (bằng chứng bằng grep: không ghi chữ ra đĩa, bind 127.0.0.1, kiểm token/Host/Origin, không `localStorage`, không import `torch`...) |
| C6 | **Số và khẳng định trong tài liệu:** CLAUDE.md mục 1, 2, 4, 5, 6; `.docs` 01-04 (kể cả Bảng 6.1 giấy phép, Bảng 7.2 ngưỡng); phiên bản thư viện; cấu trúc thư mục | mã, `requirements*.txt`, cấu hình, số đo trong `results/` |
| C7 | **Lộ trình:** mã phiên, sản phẩm giao, dấu "xong", ngày, số test trong roadmap v1-v4, scope v2-v4, CLAUDE.md mục 7 | tệp thật, `git log`, `--collect-only` |
| C8 | **Mồ côi:** mã/điểm giao tiếp/kiểu/cấu hình không có trong hợp đồng; mục hợp đồng không có mã; cấu hình không ai đọc; `TODO`/`FIXME` liên quan hợp đồng | mã và hợp đồng |
| C9 | **Mâu thuẫn tài liệu với tài liệu** gặp trong lúc đọc (ví dụ hai tệp nêu hai số khác nhau cho cùng một ngưỡng) | tài liệu |

## Đầu ra (hai tệp, đúng đường dẫn, không tệp nào khác)
`results/consistency/r00N_findings.md` và `results/consistency/r00N_findings.csv`.
- **CSV** (UTF-8, tiêu đề cột cố định): `id,check,severity,verdict,doc_ref,doc_claim,code_ref,code_fact,proposed_fix,needs_decision`. `id` dạng `R1-001`; `check` C1-C9; `severity` **A** (làm phiên sau hiểu sai hoặc viết sai mã), **B** (số/trạng thái cũ), **C** (chính tả, định dạng); `verdict` một trong `LỆCH`, `THIẾU_TÀI_LIỆU`, `THIẾU_MÃ`, `MƠ_HỒ`, `CẦN_QUYẾT`; `doc_ref` và `code_ref` là `tệp:dòng`; `doc_claim`/`code_fact` trích ngắn (dưới 25 từ) hoặc nêu số; `needs_decision` là `Y` hoặc `N`.
- **MD:** (1) kết luận ba dòng; (2) **bảng độ phủ**: mỗi mục C1-C9 đã kiểm bao nhiêu, bao nhiêu khớp, bao nhiêu lệch (không có phát hiện **không** có nghĩa là đã kiểm, nên bảng này bắt buộc); (3) 10 phát hiện nặng nhất kèm **lệnh grep hoặc đọc dòng để Orchestrator tái tạo**; (4) câu hỏi cho Orchestrator; (5) **chưa kiểm** (đã bỏ qua gì, vì sao); (6) khối checkpoint giao thức 07.
- Ghi tệp **từng phần**: sau mỗi workflow hoặc mỗi thư mục con ghi nối vào CSV. Hết ngữ cảnh giữa chừng thì dừng, ghi danh sách mục **chưa làm** vào MD; không đoán cho xong.

## Giao cho từng làn
| Làn | Layer | Phạm vi đọc mã | Đếm test (không chạy test) |
|---|---|---|---|
| R-001 | engine | 13 workflow engine của hợp đồng: prepare_runtime, inspect_hardware, inspect_audio_input, assess_machine, manage_packs, manage_settings, manage_glossary, export_diagnostics, capture_audio, recognize_speech, translate_text, translate_live, publish_subtitles; `engine/main.py`, `engine/configs/` (kể cả `shared_values.toml`), `engine/cross_cutting/`, `engine/tests/`, `engine/requirements*.txt` | `engine\.venv\Scripts\python -m pytest engine\tests --collect-only -q` |
| R-002 | bench | 7 workflow bench của hợp đồng: validate_dataset, build_pack, run_replay, run_text_eval, score_text_eval, score_run, summarize_runs; `bench/main.py`, `bench/configs/`, `bench/README_dev.md`, `bench/orders/`, `bench/tests/` | `bench\.venv\Scripts\python -m pytest bench\tests --collect-only -q` |
| R-003 | ui | `ui/src/` (logic, kit, screens, configs, tests), `ui/package.json`, cấu hình Vite; đối chiếu với **mọi điểm giao tiếp `called_by: external`** trong `api_contract.yaml`, quy ước 12-14 của CLAUDE.md và skill `iwca-implementation` | đếm tĩnh số tệp test và số `it(`/`test(` bằng grep; không chạy `npm test` |
| R-004 | scripts | 9 thư mục con của `scripts/` (`asr_survey`, `baseline`, `context_survey`, `core_survey`, `dataset_tools`, `log_tools`, `soak`, `survey`, `survey_review`) và cấu trúc `results/` (chỉ đọc); đối chiếu với CLAUDE.md mục 4 (chỉ nêu `survey/` và `dataset_tools/`), các phiên S-xxx và B-xxx trong roadmap, tệp `results/*` mà tài liệu viện dẫn | đếm tĩnh số hàm `test_` bằng grep; không chạy pytest |
| R-005 | packaging | `packaging/` (spec PyInstaller, `build_*.py`, `installer/`, `portable_kit/`, `requirements-build.txt`); đối chiếu với CLAUDE.md mục 1, 5, 6 (onedir, không UPX, không `--onefile`, cài theo người dùng), tài liệu 02 mục 4.12 và 5, `.plans/packaging/p00*`, các số trong CLAUDE.md mục 7 (tên và kích thước bộ cài, SHA-256) so với tệp thật trong `E:\LiveTranslate_build\` (chỉ đọc, chỉ tính kích thước và SHA-256) | đếm tĩnh số hàm `test_` bằng grep; không chạy pytest |

## Không làm
Không sửa **bất kỳ** tệp nào ngoài hai tệp đầu ra của làn mình (kể cả `.contracts/`, `.docs/`, `.plans/`, CLAUDE.md, mã). Không chạy test (chỉ `--collect-only` hoặc grep như bảng), không `pip install`, không `npm install`, không tải gì, không gọi mạng. Không `git add/commit/push/stash/checkout/reset/clean`; không giết tiến trình theo tên. Không đọc thư mục ghi của làn khác. Không tự quyết ai đúng khi mã và hợp đồng khác nhau. Không dán nguyên văn đoạn dài của tài liệu.

## Dừng và báo khi
Hợp đồng không phân tích được (YAML lỗi); không tìm thấy thư mục layer; cần chạy một thứ ngoài danh sách cho phép để kiểm; hết ngữ cảnh (ghi phần chưa làm).

## Sau đợt
Orchestrator đọc cả năm báo cáo, **lấy mẫu kiểm lại** bằng lệnh tái tạo (báo cáo là lời khai), rà thêm chỗ mâu thuẫn chéo giữa các layer, rồi sửa hợp đồng (làm rõ, không đổi hình dạng), CLAUDE.md, roadmap, scope, `.docs` trong **một** lượt commit `OAC:`. Quyết định ngưỡng im lặng tiếng Anh và hợp đồng 3.0.0 làm **sau** lượt này.
