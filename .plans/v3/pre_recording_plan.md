# Phụ lục: việc làm được trước khi có bản thu (v3 S1)

> **Trạng thái 13/11/2026: lịch sử.** Các mạch T0-T11 đã xong hoặc thay bằng quyết định sau (H1, H2 không làm). Trạng thái hiện hành: `implementation_plan.md` bản 1.2.

Bản 1.1 · 10/11/2026 · Orchestrator v3. **Phụ lục chi tiết** của `.plans/v3/implementation_plan.md`; thứ tự đợt và trình tự khóa ngưỡng **chỉ** ở tệp đó (mục 1 và 1b). Cách chạy: `.plans/v3/runbook_m1.md`. Bản 1.1 bỏ phần tự định nghĩa thứ tự của bản 1.0 (mâu thuẫn `v3_scope` mục 3, rà soát độc lập 10/11).

## 0. Ý chính
- Bản thu chỉ cần cho **M1 mục B** (cả chuỗi âm thanh) và phần **phân bổ lỗi ASR / tách đoạn** của K. Mọi thứ khác của S1 đo trên **chữ đúng**, làm được ngay.
- Vì vậy K tách hai nửa: **K-text** (trước bản thu) và **K-audio** (sau bản thu), ứng với **Khóa A** và **Khóa B** (`implementation_plan.md` mục 1b).
- Số đo cũ của S-012 và đợt 38 làm trên bản nháp kịch bản trước khi chủ dự án sửa → **chạy lại tất cả trên kịch bản đã chốt** (một bản dựng duy nhất, giữ đến hết S5).
- Phát hiện khi soạn kế hoạch: máy phát triển hiệu chuẩn ở mức `minimum`, `mt_threads_max = 2` (`assess_machine/configs.toml`). M1 dùng **`mt_threads = 2`** (đã sửa trong runbook; bản cũ ghi 4). NLLB S-012 cũng chạy 2 luồng → so thời gian được.
- Ngưỡng dịch mức `minimum` là `translate_minimum_max_ms = 500` (Bảng 7.2). NLLB-600M đo 0,7-1,1 s/câu ở 2 luồng → **mô hình cỡ 600M không lọt mức `minimum`**. Tầng nâng cao (H2) cần ngưỡng riêng, khóa ở Khóa A; thiết kế H2 và bốn cổng ở `implementation_plan.md` mục 2. Không nới Bảng 7.2 cho tầng nền (điều cấm 11).

## 1. Các mạch việc

| # | Việc | Ai | Cần gì trước | Ra gì | Ước |
|---|---|---|---|---|---|
| T0 | Băm kịch bản (`v3_script_tool.py hash`, ghi `.plans/owner/v3_dev/SHA256SUMS.txt`, commit) rồi dựng bộ chữ (`build` → `E:\LiveTranslate_work\script\`; `build` từ chối nếu kịch bản khác băm) | chủ dự án (một lệnh) | commit kịch bản | `eval_sentences.jsonl`, `score_meta.jsonl`, `pick.json` | 5 phút |
| T1 | M1-A: envit5 (v2) ×3 mỗi chiều + `text-score` | chủ dự án chạy, máy yên | T0 | 6 thư mục lần chạy, số nền chính thức chữ đúng | ~1 giờ máy |
| T2 | M1-C NLLB: chạy lại S-012 trên bộ đã chốt (beam 1 và 4, hai chiều) + `text-score` | chủ dự án chạy | T0 | 4 thư mục lần chạy mới (cũ giữ, không xóa) | ~40 phút máy |
| T3 | M1-C Google: chọn 100 câu, 50 mỗi chiều (`v3_blind_sheet.py pick --google-out`), dán tay, `join` | chủ dự án | T0 | `google.tsv`, `google_note.txt` | ~30 phút |
| T4 | M1-D chấm mù bốn tiêu chí (v2, NLLB beam 4, Google), `ghi_chu` loại lỗi, cột tùy chọn `doan_he`; ~10% câu lặp ẩn; Orchestrator chấm độc lập cùng phiếu (ý kiến thứ hai, D4) | chủ dự án + Orchestrator | T1-T3 | `sheet_graded.csv`, `summary.md` | 2-3 giờ, chia buổi được |
| T5 | **K-text**: tổng hợp T1-T4 → loại lỗi phía dịch (mất ý, sai thuật ngữ, gượng, sai xưng hô, lỗi do thiếu ngữ cảnh câu trước); kiểm tính tất định envit5 ×3; đề xuất ngưỡng tầng nâng cao; xếp H1/H2 | Orchestrator, chủ dự án duyệt | T4 | `.plans/v3/k_text.md` | 0,5 ngày |
| T6 | **Khảo sát ứng viên H2** (giấy phép + cỡ + định dạng CT2 được): danh sách ngắn để chủ dự án duyệt từng mô hình trước khi tải | Orchestrator (tra cứu), chủ dự án duyệt | không | `.plans/v3/h2_candidates.md` | 0,5 ngày, song song T1-T4 |
| T7 | **Đợt 40 = S-013** (sau Khóa A) (`scripts/survey`, một mình): đo ứng viên H2 đã duyệt trên chữ đúng, đúng khuôn `text-eval` (như S-012), 2 luồng; không đổi engine | coding agent | T6 duyệt; T0 | thư mục lần chạy + `results/survey/s013_*` | 0,5-1 ngày |
| T8 | **Đề xuất hợp đồng H1** (ngữ cảnh câu trước trong cùng làn): soạn nháp 2.3.0, chủ dự án duyệt | Orchestrator | không (soạn), T5 (quyết mở) | `.plans/v3/contract_2_3_proposal.md` | 0,5 ngày |
| T9 | **Đợt 41 = H1/H4** (sau Khóa A): E-0xx (engine `translate_text` + `translate_live` giữ câu trước) ∥ B-010 (biến thể ngữ cảnh trong `text-eval`), đo lại trên chữ đúng | coding agents | T8 duyệt, T5 xác nhận có lỗi ngữ cảnh | code + test + số đo | 1-2 ngày + audit |
| T10 | Chuẩn bị M1-B: điền runbook mục B (lệnh `dt.py build-manifest`, `bench run`, số lần lặp), phiếu thu âm (một giọng, máy yên, micro, khoảng lặng giữa lượt) | Orchestrator | không | runbook B + `.plans/owner/v3_dev/recording_checklist.md` | 1-2 giờ |
| T11 | Việc tồn đọng không cần âm thanh: cập nhật `.docs/LiveTranslate_03_QuyTrinh.md` cho v2/v3; ghi chú hạn chế bộ phát triển (tham chiếu do AI) vào `eval_protocol.md` | Orchestrator | không | tài liệu | 1-2 giờ |

## 2. Thứ tự

Xem `implementation_plan.md` mục 1 và 1b (nguồn duy nhất). Tóm tắt không ràng buộc: T6, T8, T10, T11 làm ngay; T0 trước buổi thu đầu; T1-T3 xen giữa các tối thu (không chạy cùng lúc thu âm); T4 → T5 (K-text, Khóa A) → T7, T9.

## 3. Giữ đúng luật
- Chỉ đo trên **bộ phát triển**; bộ kiểm tra không đụng đến S5.
- Mỗi mô hình mới (T6/T7): kiểm giấy phép riêng, chủ dự án duyệt trước khi tải; mô hình giấy phép không cho doanh nghiệp chỉ để so sánh (như NLLB).
- H1 không có nhánh xử lý theo tình huống (điều cấm 13): ngữ cảnh là "câu trước cùng làn", áp dụng chung.
- Thay đổi hợp đồng: Orchestrator soạn, chủ dự án duyệt trước khi chép vào `.contracts/`.
- Không chạy hai việc nặng CPU cùng lúc (bài học `main_u007b` đợt 38).

## 4. Rủi ro
| Rủi ro | Cách giữ |
|---|---|
| Làm H1 trước K-audio, sau đó thấy lỗi chính nằm ở ASR | H1 nhỏ, đo được trên chữ đúng, lợi ích không phụ thuộc ASR; K-audio vẫn quyết thứ tự phần còn lại |
| Không ứng viên H2 nào vừa giấy phép vừa chạy được trên CPU phổ thông | Ghi kết quả âm tính; v3 đi bằng H1 + H3; báo chủ dự án sớm |
| Chủ dự án quá tải (thu âm + chấm mù) | Chấm mù chia buổi; T1-T3 chủ yếu là máy chạy |
