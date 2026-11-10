# Kế hoạch triển khai v3 (chất lượng dịch vi↔en)

Bản 1.0 · 10/11/2026 · Orchestrator v3. Phạm vi và tiêu chí đã chốt: `.plans/v3_scope.md`; lộ trình: `.plans/roadmap_v3.md`; chấm điểm: `.plans/v3/eval_protocol.md`. Tệp này nói **làm gì, theo đợt nào, làn nào song song**.

## 0. Nguyên tắc xếp đợt

- Hai làn chạy song song khi tập ghi không giao nhau và không làn nào cần kết quả của làn kia (`lanes.md`). Cùng một layer chỉ song song khi tách được thư mục **và** không cùng đụng tệp chung (Main, `configs/`, `requirements*.txt`); nếu không thì chạy một mình.
- Mọi thay đổi hợp đồng: Orchestrator soạn, **chủ dự án duyệt trước** khi chép vào `.contracts/`; commit hợp đồng cùng đợt code của nó để `master` không đỏ.
- Mỗi đợt: snapshot → các phiên → `check_scope check` → audit (Orchestrator chạy lại hoặc chủ dự án chạy lại trên Windows ×3) → `CAC:` từng làn → `OAC:` → push.
- Việc đo (chạy bench trên dữ liệu thật) là **việc của người vận hành theo phiếu chạy**, không phải phiên coding; Orchestrator viết phiếu và phân tích số.

## 1. Bảng đợt

| Đợt | Làn | Nội dung | Phụ thuộc | Ước |
|---|---|---|---|---|
| ✅ 35 | U-010 ∥ S-011 | Chặng 0 | — | xong 09/11 |
| ✅ 36 | E-018 ∥ U-011 | `engine translate-text`; ghim 2.1.0 | hợp đồng 2.1.0 | xong 09/11 |
| **37** | **B-008 ∥ E-019** | B-008: workflow bench `run_text_eval` (`bench text-eval`). E-019: sửa F1 (test `output_path` tương đối có thư mục) + test `glossary_enabled=false` của `translate-text` | không | 1 ngày |
| D | (chủ dự án) | Sửa kịch bản bộ phát triển, `||*` ≥ ~30 câu/chiều, `dt.py check-script`, thu âm (~15/11), dựng bộ dữ liệu bằng `dt.py build-manifest` | kịch bản | đến ~16/11 |
| **38** | **B-009** (một mình) | Chấm điểm kết quả văn bản: COMET wmt22 + chrF++ cho `text_eval_manifest` (+ tập con `||*`, + bỏ/không bỏ câu đầu cho thời gian); cần **hợp đồng 2.2.0** (mở rộng `score_run` hoặc workflow chấm mới) | B-008; chủ dự án duyệt 2.2.0 | 1 ngày |
| **39** | **B-010** (một mình, bench) | Mốc so sánh NLLB-200 (chỉ trong bench, giấy phép chỉ để so sánh), chạy trên `eval_sentences.jsonl`, cùng khuôn kết quả để B-009 chấm được. Google Translate: **không viết code**, chủ dự án dán tay ~100 câu theo phiếu (mục 3) | B-009; kiểm giấy phép NLLB đã ghi | 1 ngày |
| M1 | (người vận hành) | **Đo baseline S1** theo phiếu: A văn bản (`bench text-eval` ×2 chiều), B cả chuỗi (`bench run` trên âm thanh bộ phát triển, có sẵn), C NLLB + Google; chấm tay ~100 câu mù (phiếu chấm do Orchestrator dựng) | 38, 39, D | 2-3 ngày |
| K | Orchestrator + chủ dự án | Phân bổ lỗi ASR/tách đoạn/dịch; **khóa ngưỡng C2, C3, tầng nâng cao**; chọn hướng cải tiến (ngữ cảnh / gói nâng cao / tách đoạn); nếu nhận dạng là nguyên nhân chính → chủ dự án quyết | M1 | 1-2 ngày |
| **40+** | theo K | Cải tiến S2-S4 (mục 2) | K | ~3 tuần |
| S5 | người vận hành + chủ dự án | Bộ kiểm tra (một lần) + D-1a 40% (O-4), v2 và v3 cùng lúc, A/B mù; báo cáo cuối | 40+ xong; bộ kiểm tra đã thu | ~1 tuần |
| G | P-005 (một mình) | Đóng gói 3.0.0 (như P-004), smoke cài, chủ dự án nhìn | S5 đạt | 1-2 ngày |

Tổng ước tới S5: ~5-6 tuần, khớp mốc 31/12 với 1 tuần dự phòng.

## 2. Các hướng cải tiến (đợt 40+, chọn sau K)

Mỗi hướng là một nhóm đợt; chỉ làm hướng có bằng chứng từ M1.

| Hướng | Hợp đồng | Làn dự kiến | Song song được với |
|---|---|---|---|
| H1. **Ngữ cảnh câu trước trong cùng làn** (ưu tiên đầu theo D-quyết định chủ dự án) | 2.x: `text_translation_order` thêm tùy chọn ngữ cảnh; phiên thật: `translate_text` giữ câu trước theo làn (nội bộ hay trường mới — quyết khi soạn) | E (translate_text + translate_live) rồi B (thêm biến thể vào text-eval) | H3 nếu H3 chỉ ở `recognize_speech` |
| H2. **Gói dịch nâng cao chỉ CPU** | P3 hướng (a): `user_settings.quality_tier`; `manage_packs` chọn theo nó | B (build_pack cho mô hình mới) → E (manage_packs, manage_settings) | H1 (khác workflow engine, nhưng cùng Main → xếp tuần tự nếu cả hai sửa Main) |
| H3. **Tách đoạn** (VAD `min_silence`, `max_segment_ms`, ghép câu ngắn) | chỉ cấu hình nếu không đổi hình dạng | E (recognize_speech) | H1 |

Mỗi hướng kết thúc bằng một lần đo lại trên **tập con `||*` + chấm mù** (không đụng bộ kiểm tra). Mỗi mô hình mới: kiểm giấy phép riêng, chủ dự án duyệt trước khi tải.

Không làm ở v3: ui mới (đóng băng; ngoại lệ duy nhất có thể là một ô chọn `quality_tier` nếu H2 đạt và chủ dự án quyết), thêm ngôn ngữ, GPU, N ≥ 3 làn.

## 3. Phiếu và công cụ Orchestrator sẽ soạn (không phải code sản phẩm)

- Phiếu chạy M1 (`.plans/v3/runbook_m1.md`): lệnh đúng, máy yên, ghi CPU/RAM/phiên bản (quy ước 8), lặp ×3 cho số thời gian.
- Phiếu Google (`.plans/v3/google_paste.md`): ~100 câu chọn bằng hạt giống cố định từ `eval_sentences.jsonl`, chủ dự án dán vào trang web, ghi ngày và phiên bản trang; chỉ chữ chủ dự án viết.
- Công cụ dựng phiếu chấm mù (`.reviews/tools/v3_blind_sheet.py`): trộn thứ tự hệ, ẩn nhãn, xuất bảng chấm 1-5 bốn tiêu chí (nghĩa, tự nhiên, hợp ngữ cảnh/trang trọng, thuật ngữ) + cột phân bổ lỗi; giải mã sau khi chấm xong.

## 4. Rủi ro và cách giữ

| Rủi ro | Giữ |
|---|---|
| Tham chiếu bộ phát triển do LLM soạn làm điểm cao giả | Xếp hạng trên tập `||*` + chấm mù; bộ kiểm tra chỉ xác nhận |
| Máy phát triển chỉ được xếp mức `minimum` → gói nâng cao (H2) có thể không chạy được trên chính máy này | Đọc ngưỡng mức máy trước khi chọn mô hình H2; nếu cần, thử bằng chọn mức tay, ghi rõ là giả lập |
| Test hiệu chuẩn nhạy tải máy | Mọi lần chạy toàn bộ: máy yên; đỏ lại khi máy yên → mở phiên sửa |
| Thu âm trễ | Đợt 37-39 không cần âm thanh; M1-A (văn bản) chạy được ngay khi kịch bản chốt |
| Hướng cải tiến cần đổi hợp đồng phiên thật (H1) | Soạn đề xuất sớm ngay sau K, duyệt trước khi mở đợt |
