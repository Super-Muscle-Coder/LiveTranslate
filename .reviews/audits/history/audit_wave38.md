# Audit đợt 38 (v3 S1): B-009 (bench `text-score`) và U-012 (ui, ghim phiên bản 2.2.0)

10/11/2026, Orchestrator v3. Trạng thái: **ĐẠT** (10/11, sau khi chạy lại trên Windows, mục 5). Chưa commit `CAC:`.

## 1. Đã tự kiểm
| Mục | Kết quả |
|---|---|
| `check_scope` wave38 (Orchestrator chạy lại) | `ok: true`; B-009 29 tệp, U-012 7 tệp; không ngoài làn, không cấm |
| B-009 mã | `score_text_eval` đủ năm lớp; lấy manifest qua `read_text_eval_manifest` do Main trao (không import `run_text_eval`, quy ước 3); ghép theo `sentence_id`; chrF++ và COMET đúng khuôn `score_run`; `read_manifest` thêm vào `run_text_eval` đúng hợp đồng 2.2.0; F2 đã sửa; Main thêm `text-score` |
| Test cũ bị sửa | `CONTRACT_VERSION` của B-008 (plan cho phép) và `test_main_b003` (bảng lệnh sáu → bảy, thêm `text-score`; plan không nêu, nhưng cùng loại với lần B-008; chấp nhận) |
| Ca F3 | Có ba ca chọn câu theo ngôn ngữ trong `test_te_read_manifest.py`, độc lập với kiểm đích |
| Nhật ký agent | baseline 708 passed + 9 skipped + 1 đỏ đúng dự kiến (ghim 2.1.0); nhóm mới ×3: 280 passed; toàn bộ 856 passed + 10 skipped; ba phép cắn đều đỏ |
| U-012 | Đúng ba tệp ghim đổi sang 2.2.0; không nơi nào khác ghim 2.1.0; build xanh |

## 2. Phát hiện
- **F4 (U-012 chưa xong):** agent dừng đúng luật. `npm run check` ×3 đỏ 1 test (`main_u007b`, "the second language is locked until its lane_ready notice", quá 5000 ms) trong lúc bench COMET chạy song song. Cùng tệp xanh 8/8 hai lần khi chạy riêng. Tiền lệ đã ghi ở mục 7 `CLAUDE.md` ("test Space `u007b_listen` từng đỏ 1 lần"). Chưa có phép cắn và chưa có báo cáo `u012_report.md`. Cần chạy lại khi máy yên; phép cắn Orchestrator tự làm (mục 4).
- **F5 (nhẹ, báo cáo B-009):** báo cáo ghi "28 tệp", `check_scope` đếm 29 (bản cuối). Không ảnh hưởng.
- **F6 (nhận xét về số đo, không phải lỗi):** thuật ngữ đúng 13/26 (vi→en) và 17/35 (en→vi), tức khoảng một nửa; sẽ là điểm đầu tiên của S1 cần xem. `owner_rewritten` null vì kịch bản thô chưa có `||*`; nhánh khác null mới có test đơn vị.
- **Lưu ý baseline:** baseline B-009 chạy nền lúc agent đã sửa code; kết quả vẫn khớp, nhưng không tách bạch tuyệt đối. Bù bằng chạy lại toàn bộ của Orchestrator.

## 3. Lựa chọn của agent, chấp nhận
chrF++ chạy trên chữ NFC (thang 0-100, COMET [0,1], như `score_run`); `comet_model` = `Unbabel/wmt22-comet-da@<commit>`; con COMET lỗi lên Main thành 500 như `score_run`; tập con rỗng → `percentile_pair` toàn 0 và `sample_count` 0.

## 4. Việc chạy lại (người vận hành, Windows, máy yên: đóng phiên agent)
bench toàn bộ ×1 (kỳ vọng 856 passed, 10 skipped), nhóm mới ×3 (280 passed), phép cắn đảo đối số chrF++; ui `npm run check` ×3 (kỳ vọng 93 tệp, 1508 passed, 0 failed), build, phép cắn ghim 2.1.0.

## 5. Kết quả chạy lại trên Windows (10/11, máy yên, gói thật)
| Phép | Kết quả |
|---|---|
| bench toàn bộ (`LT_COMET_DIR` đặt) | **856 passed, 10 skipped** (143 s), khớp agent |
| bench nhóm rộng của Orchestrator (`score_text_eval`+`run_text_eval`+`contract`+`main`) ×3 | 345 passed ×3 (nhóm khác nhóm 280 của agent; không so được con số, cả ba xanh) |
| phép cắn Orchestrator (đảo đối số chrF++) | 3 test giá trị tính tay đỏ (`chrf_plus_plus_has_the_hand_computed_values`, `overall_is_the_mean...`, `owner_rewritten_covers_only...`), 101 passed; mã khôi phục (kiểm bằng đọc tệp: chuỗi đúng có mặt, chuỗi đảo không còn) |
| ui `npm run check` ×3 | **93 tệp, 1508 passed, 0 failed** ×3 (khoảng 19 s mỗi lần), build xanh |
| phép cắn ui (ghim `frames_conformance` về 2.1.0) | đỏ đúng 1 test ("is written against the approved 2.2.0"); khôi phục, `git diff --stat` còn đúng 2 dòng thay đổi của U-012 |

Kết luận: F4 là nhạy tải máy (đỏ khi bench COMET chạy song song, xanh ba lần khi yên), không phải lỗi mã; ghi nhận chung với tiền lệ ở `CLAUDE.md` mục 7. U-012 không có `u012_report.md` vì agent dừng sớm; biên bản này thay cho báo cáo. **ĐẠT.** Việc chuyển tiếp: thuật ngữ đúng chỉ khoảng một nửa (F6) là đầu vào S1; nhánh `owner_rewritten` khác null chưa chạy trên dữ liệu thật (chờ `||*` của chủ dự án); các phiên song song có COMET/engine nên chạy lệch giờ với phiên ui.
