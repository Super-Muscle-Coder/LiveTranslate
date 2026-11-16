# R-004 — rà soát nhất quán layer scripts (chỉ đọc)

Ngày 16/11/2026 · Hợp đồng 2.2.0 · Phiên chỉ đọc; ghi duy nhất hai tệp này (`r004_findings.md`, `r004_findings.csv`, 21 phát hiện `R4-001..R4-021`). Không chạy test, không cài, không git.

## 1. Kết luận
1. **Mã scripts khớp hợp đồng và số kiểm thử đã khai:** 9 kiểu dữ liệu (56 trường), 4 điểm giao tiếp bench và 26 giá trị chép từ hợp đồng/Bảng 7.2 khớp; số test đếm tĩnh (bung `parametrize`) trùng báo cáo ở 7/8 bộ; không có upload, máy chủ, GPU hay dùng tập `test`.
2. **Lệch nằm ở tài liệu, không ở mã:** CLAUDE.md mục 4 chỉ nêu 2 trong 9 thư mục scripts và câu "mỗi thư mục một venv" sai; cả 20 workflow hợp đồng còn `đang_chờ_triển_khai`; roadmap v3/v4 và CLAUDE.md mục 7 chưa theo kịp (B-011, S-017, T-set, S5).
3. **Hai việc cần chủ dự án/Orchestrator quyết:** số đo B-005 (3 giờ) không có tệp truy vết trong `results/` (R4-007) và việc dở của B-005 không còn chủ (R4-008); chú thích `formats.id` còn "chờ duyệt" trong hợp đồng đã khóa (R4-019).

## 2. Bảng độ phủ
Đơn vị "mục" ghi ở cột cuối. "Lệch" tính theo mục, không theo phát hiện.

| Kiểm | Đã kiểm | Khớp | Lệch | Phát hiện | Đơn vị đã đếm |
|---|---|---|---|---|---|
| C1 | 22 | 2 | 20 | R4-003 | 20 dòng `status` workflow (4 bench liên quan trực tiếp) + 2 khẳng định "ngoài hợp đồng" ở khối checkpoint của log_tools, soak |
| C2 | 4 | 3 | 1 | R4-011 | lệnh bench scripts gọi/mô phỏng: `validate-dataset`, `run`, `text-score`, `text-eval` |
| C3 | 9 kiểu / 56 trường | 9 | 0 | — | dataset_manifest(4), dataset_clip(12), term_reference(2), replay_order(10), session_tuning(5), text_eval_sentence(5), text_eval_manifest(10), text_translation_result(4), text_translation_item(4); thêm khóa `session_start.detail` (9) và mẫu `decode_ms` |
| C4 | 26 | 26 | 0 | (R4-019 xếp C9) | 7 tên sự kiện log_tools, 5 của soak, 8 ngưỡng Bảng 7.2 (log_tools), 4 ngưỡng 3 giờ/CPU/RAM (soak), 2 dùng `formats.id` |
| C5 | 7 | 7 | 0 | — | grep: không POST/upload (7 tệp tải về chỉ GET/`snapshot_download`), không máy chủ/bind, không `cuda`/`gpu`, không `torch` ngoài survey, từ chối `v3test-*` và `split=test` (asr_core + 3 test), cổng phiếu đồng ý `require_consent` (dt.py:599), soak chỉ `selection` |
| C6 | 29 nhóm | 25 | 4 | R4-001, 002, 014 (+R4-021 xếp C9) | 9 mục CLAUDE.md (2, 4 x2, quy ước 2/8/9/16, cấm 5/8/12), 8 ghim thư viện scripts vs engine, 7 README (~100 tham chiếu tệp; 9 tên chung chung là tệp dữ liệu, không phải lỗi), 3 docstring/mẫu đường dẫn, 2 trích Bảng 7.2/03 |
| C7 | 26 | 18 | 8 | R4-004..R4-009 | 17 phiên scripts (S-001..S-017) với plan + commit + dấu "xong"; 8 bộ test (7 khớp số đã khai, test context 18 không có số để so); dòng trạng thái v4 |
| C8 | 268 | 261 | 7 | R4-015..R4-018 | 226 khóa TOML (2 không dùng), 9 thư mục (survey_review thiếu README/test), ~24 tệp survey (3 không được nhắc), 0 TODO/FIXME, 1 pyc mồ côi, 8 tệp test |
| C9 | 7 | 0 | 7 | R4-009, 010, 012, 013, 019, 020, 021 | mâu thuẫn tài liệu-tài liệu gặp khi đọc |

Số test đếm tĩnh (bung `parametrize` bằng ast, không chạy): asr_survey 25 (15 hàm), baseline 16 (12), core_survey 21 (17), context_survey 18 (18), dataset_tools 43 (40), log_tools 20 (20; audit S-005 ghi 18, B-006 thêm 2), soak 40 (26+14), survey 36 (4+9+12+11). **Tổng 219**; survey_review 0. Khớp: S-017 25, S-012 16, S-013 21, S-004 43, S-007 40, S-002+S-006 36.

## 3. Mười phát hiện nặng nhất (kèm lệnh tái tạo)
1. **R4-003 (A, C1)** — 20/20 workflow `đang_chờ_triển_khai`.
   `grep -n "^    status:" .contracts/data_schema.yaml` (20 dòng, 577..1014); từ vựng: `grep -n "đang_triển_khai" .claude/skills/wca-implementation/02-contract.md`.
2. **R4-007 (B, C7)** — số đo B-005 không có tệp.
   `git ls-files | grep -i b005` (chỉ audit); `ls results/soak` (chỉ `s007_dryrun.md`); đối chiếu `.plans/roadmap.md:111` và `scripts/soak/README.md:49`.
3. **R4-019 (B, C9, cần quyết)** — `sed -n 177,181p .contracts/data_schema.yaml` ("Đề xuất ... chờ duyệt") trong khi dòng 4 ghi `approved`; dùng ở `scripts/dataset_tools/dt.py:122`.
4. **R4-001 (B, C6)** — `sed -n 83p CLAUDE.md` so với `git ls-files scripts | awk -F/ '{print $2}' | sort -u` (9 thư mục).
5. **R4-002 (B, C6)** — `git status --short --ignored scripts | grep .venv` (chỉ 2 venv); `sed -n 3p scripts/log_tools/README.md`; `grep -n SURVEY_PY\|BENCH_PY scripts/core_survey/run_matrix.py`.
6. **R4-004 (B, C7)** — `sed -n 36p .plans/roadmap_v4.md`; `git log --oneline -3 -- results/bench/b011_report.md`.
7. **R4-005 (B, C7)** — `sed -n 18,19p .plans/roadmap_v3.md` so với `sed -n 150,153p CLAUDE.md`.
8. **R4-006 (B, C7)** — `grep -n "S-017\|B-011" CLAUDE.md` (không kết quả).
9. **R4-008 (B, C7)** — `sed -n 111p .plans/roadmap.md`; `grep -n "nhiễu\|hai thanh" .plans/roadmap_v[234].md CLAUDE.md` (không kết quả).
10. **R4-012 (C, C9)** — `grep -n "asr_survey\|core_survey\|baseline\|survey_review" .plans/ownership.md` (không kết quả); `.plans/lanes/wave43.toml:18`.

Không có phát hiện nào ở dạng "mã mâu thuẫn hợp đồng": scripts không sinh dữ liệu ranh giới nào khác với hợp đồng.

## 4. Câu hỏi cho Orchestrator
1. B-005: bằng chứng 3 giờ nằm ở `E:\LiveTranslateData\soak\` ngoài kho. Chép bản tóm tắt vào `results/soak/` hay ghi "ngoài kho kèm băm"? (R4-007)
2. Bài thử nhiễu và hai thanh RAM của B-005: bỏ, hay chuyển sang mục C của v4? (R4-008)
3. Quy tắc id `[a-z0-9._-]{1,64}` đã duyệt? (R4-019)
4. Trạng thái workflow chuyển `đã_hoàn_thiện` hàng loạt hay theo từng audit? (R4-003)
5. Mã "R-001" trùng với bản rà soát 1.0.0 (`results/review/r001_report.md`): giữ hay đổi tiền tố? (R4-020)
6. soak/configs.toml vẫn dùng mức `minimum` giả lập 4 nhân (đúng với Bảng 7.2, 02:576) trong khi CLAUDE.md mục 1 nói 4-6 nhân không còn ràng buộc: giữ làm mốc sản phẩm?

## 5. Chưa kiểm
- Số đo trong `results/survey/*` (80 tệp): **không tính lại**, chỉ kiểm tệp tồn tại và tham chiếu; số trong báo cáo S-0xx không đối chiếu.
- Test của context_survey (18): không có số đã khai để so (báo cáo s014 không ghi).
- So bảng ngưỡng log_tools/soak với `bench/workflows/summarize_runs/configs.toml`: đó là thư mục làn khác.
- Quy ước 8 (ghi phiên bản/CPU/RAM vào nhật ký) cho S-002, S-006: hai phiên đo chất lượng, không phải tốc độ; không phán.
- `.docs` 01, 02 ngoài Bảng 7.2 và `.docs` 04: chỉ grep từ khóa scripts (không có tham chiếu trực tiếp).
- Giấy phép/nguồn tải từng mô hình S-012..S-017: chỉ kiểm có kho + commit + băm trong cấu hình/báo cáo, không mở từng tệp giấy phép (E1 chưa lưu văn bản, đã ghi ở roadmap_v4:14).
- Dữ liệu ngoài kho (`E:\LiveTranslateData`, `E:\LiveTranslate_models`): không truy cập.
- Không chạy pytest; số đếm là tĩnh.

## 6. Checkpoint (giao thức 07)
```
# ===WCA-CHECKPOINT-START===
# workflow: review_r004 (scripts, chỉ đọc)
# last_updated_by: coding-agent@2026-11-16#R-004
# EXPERIENCES: đếm test tĩnh phải bung parametrize (ast); grep tên tệp trong README cho nhiều dương tính giả với tên dữ liệu chung.
# STATUS: C1-C9 đã làm; 21 phát hiện; chưa tính lại số đo trong results/survey.
# EVIDENCE: [results/consistency/r004_findings.csv 21 dòng x 10 cột; đếm test 219; không tệp nào khác được ghi]
# ===WCA-CHECKPOINT-END===
```
