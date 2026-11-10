# Kế hoạch triển khai v3 (chất lượng dịch vi↔en)

Bản 1.1 · 10/11/2026 · Orchestrator v3 (bản 1.0 cùng ngày; 1.1 sửa theo rà soát độc lập `.reviews/orchestrator_reports/review_v3_plan_20261110.md`, phản hồi `response_review_v3_plan_20261110.md` và quyết định của chủ dự án cùng ngày).

**Tệp này là nguồn duy nhất cho thứ tự đợt và trình tự khóa ngưỡng.** Phạm vi và tiêu chí: `.plans/v3_scope.md`; cách chấm: `.plans/v3/eval_protocol.md`; ngưỡng đã khóa: `.plans/v3/thresholds.md`; cách chạy đo: `.plans/v3/runbook_m1.md`; chi tiết giai đoạn trước bản thu: `.plans/v3/pre_recording_plan.md` (phụ lục, không định nghĩa lại thứ tự); tổng quan: `.plans/roadmap_v3.md`.

## 0. Nguyên tắc xếp đợt

- Hai làn chạy song song khi tập ghi không giao nhau và không làn nào cần kết quả của làn kia (`lanes.md`). Cùng một layer chỉ song song khi tách được thư mục **và** không cùng đụng tệp chung (Main, `configs/`, `requirements*.txt`); nếu không thì chạy một mình.
- Mọi thay đổi hợp đồng: Orchestrator soạn, **chủ dự án duyệt trước** khi chép vào `.contracts/`; commit hợp đồng cùng đợt code của nó để `master` không đỏ. Đổi ghim phiên bản hợp đồng ở test ui gộp vào **cùng đợt** với thay đổi hợp đồng (làn ui phụ nhỏ), không mở đợt riêng.
- Mỗi đợt: snapshot → các phiên → `check_scope check` → audit (Orchestrator chạy lại hoặc chủ dự án chạy lại trên Windows ×3) → `CAC:` từng làn → `OAC:` → push.
- Việc đo (chạy bench trên dữ liệu thật) là **việc của người vận hành theo phiếu chạy**, không phải phiên coding; Orchestrator viết phiếu và phân tích số.
- **Khóa trước, nhìn số biến thể sau:** không có số đo của bất kỳ biến thể cải tiến nào trước khi ngưỡng áp cho nó được khóa (mục 1b).

## 1. Bảng đợt

| Đợt | Làn | Nội dung | Phụ thuộc | Ước |
|---|---|---|---|---|
| ✅ 35 | U-010 ∥ S-011 | Chặng 0 | — | xong 09/11 |
| ✅ 36 | E-018 ∥ U-011 | `engine translate-text`; ghim 2.1.0 | hợp đồng 2.1.0 | xong 09/11 |
| ✅ 37 | B-008 ∥ E-019 | Workflow bench `run_text_eval` (`bench text-eval`); sửa F1 + test `glossary_enabled=false` | không | xong 10/11 |
| ✅ 38 | B-009 ∥ U-012 | Workflow bench `score_text_eval` (`bench text-score`, hợp đồng 2.2.0) + ghim ui 2.2.0 | B-008 | xong 10/11 |
| ✅ 39 | S-012 (một mình) | Mốc NLLB-200-distilled-600M (chỉ so sánh, CC-BY-NC), đúng khuôn `text-eval` | duyệt giấy phép 10/11 | xong 10/11 |
| Doc | Orchestrator | Gói sửa tài liệu sau rà soát (hợp đồng làm rõ chú thích `text_score_meta`, `v3_scope`, `eval_protocol`, tệp này, công cụ phiếu chấm) | rà soát 10/11 | 10/11 |
| D | chủ dự án | Kịch bản bộ phát triển **đã chốt 10/11** (36 câu nguồn vi do chủ dự án viết lại, đánh `||*`; không câu nguồn en; tham chiếu do AI). T0: băm SHA-256 (`v3_script_tool.py hash`) + dựng tệp lượt. Thu buổi tối, mỗi tối một chủ đề, **11-14/11**, theo `.plans/owner/v3_dev/recording_checklist.md` | kịch bản chốt | đến 14/11 |
| M1-text | người vận hành | **T1-T4 của phụ lục**: envit5 ×3 mỗi chiều (A), NLLB chạy lại trên bộ đã chốt và Google (C), chấm mù ~100 câu (D) có ~10% câu lặp ẩn; Orchestrator chấm độc lập cùng phiếu | gói Doc đã commit; T0 | 2-3 ngày, xen giữa các tối thu âm (không chạy cùng lúc thu) |
| K-text | Orchestrator + chủ dự án | Phân tích lỗi phía dịch; xếp hạng hướng H1/H2/H4; **Khóa A** (mục 1b) | M1-text | 0,5-1 ngày |
| 40 | S-013 (`scripts/survey`, một mình) | Đo ứng viên H2 đã duyệt giấy phép trên chữ đúng, đúng khuôn `text-eval`, 2 luồng | **Khóa A**; danh sách H2 duyệt | 0,5-1 ngày |
| 41 | theo K-text (H1 và/hoặc H4) | Biến thể phía dịch; mỗi biến thể đo trên chữ đúng, cổng Khóa A; ≤ 3 biến thể mỗi hướng | **Khóa A**; đề xuất hợp đồng duyệt | 1-2 ngày + audit |
| M1-audio | người vận hành | M1 mục B: `bench run` cả chuỗi trên âm thanh bộ phát triển (v2) | thu xong 14/11 | 1 ngày |
| K-audio | Orchestrator + chủ dự án | Phân bổ lỗi ASR / tách đoạn / dịch; quyết H3; **Khóa B** (mục 1b) | M1-audio | 0,5-1 ngày |
| 42+ | theo K-audio | H3 và đo cả chuỗi các biến thể đã qua cổng văn bản | **Khóa B** | ~2 tuần |
| T-set | chủ dự án | Bộ kiểm tra: 2 chủ đề khác hẳn bốn chủ đề phát triển, ~50 câu mỗi ngôn ngữ mỗi chủ đề (D7); viết + dịch xong **29/11**, thu **30/11-01/12** (buổi tối). Tệp kín ngoài kho; chỉ commit SHA-256 vào `.plans/v3/test_set_hashes.md`; Orchestrator không mở nội dung. Phiếu hướng dẫn viết (không câu mẫu) Orchestrator soạn trước **13/11** | vai trò C2/C3 theo hướng đã ghi (mục 1b) | đến 01/12 |
| S5 | người vận hành + hai người chấm | Bộ kiểm tra (một lần) + D-1a 40% (O-4), v2 và v3 cùng lúc, A/B mù; báo cáo cuối | 42+ xong; T-set đã thu | ~1 tuần |
| G | P-005 (một mình) | Đóng gói 3.0.0 (như P-004), smoke cài, chủ dự án nhìn | S5 đạt | 1-2 ngày |

Tổng ước tới S5: ~5-6 tuần, khớp mốc 31/12 với 1 tuần dự phòng.

## 1b. Trình tự khóa ngưỡng (chủ dự án duyệt 10/11)

Ngưỡng tách theo **nguồn số liệu**; mỗi lần khóa ghi ngày và băm SHA-256 tệp `.plans/v3/thresholds.md` vào audit/commit của lần khóa.

| Khóa | Khi nào | Gồm | Áp cho |
|---|---|---|---|
| **A** | Sau K-text, **trước** đợt 40 và 41 | Cổng nội bộ trên chữ đúng bộ phát triển (Nghĩa, Tự nhiên khi nói; các chỉ số khác chỉ báo cáo); biên "không kém về Nghĩa"; mức ý nghĩa và phép kiểm C3; ngưỡng thời gian dịch và RAM của tầng nâng cao; vai trò C2/C3 theo hướng (vi→en: C3 quyết định, C2 báo cáo; en→vi: C2 và C3 cùng quyết định) | Mọi biến thể phía dịch (H1, H2, H4) và S5 |
| **B** | Sau K-audio, **trước** mọi lần đo cả chuỗi của biến thể | C2/C3 phần cả chuỗi bộ phát triển, C5 (độ trễ phụ đề, ổn định, RAM) | Đo cả chuỗi các biến thể (đợt 42+) và S5 |

Cổng **cuối cùng** của v3 vẫn là C2/C3 trên bộ kiểm tra dùng một lần (S5), theo các ngưỡng đã khóa; ngưỡng bộ phát triển chỉ là cổng nội bộ để cho biến thể đi tiếp.

## 2. Các hướng cải tiến (chọn ở K-text / K-audio)

Mỗi hướng chỉ làm khi có bằng chứng từ M1; tối đa **3 biến thể mỗi hướng**, chỉ dùng cổng nhị phân đã khóa (chống quá khớp bộ phát triển). Không chọn biến thể chỉ vì COMET/chrF++ cao hơn: chênh lệch chỉ số tự động phải cùng chiều với chấm mù. Mọi bảng so ghi **cấu hình giải mã** của từng hệ (greedy / beam N).

| Hướng | Hợp đồng | Làn dự kiến | Song song được với |
|---|---|---|---|
| H1. **Ngữ cảnh câu trước trong cùng làn** (ưu tiên đầu theo D2) | 2.x: `text_translation_order` thêm tùy chọn ngữ cảnh; phiên thật: `translate_text` giữ câu trước theo làn (nội bộ hay trường mới — quyết khi soạn) | E (translate_text + translate_live) rồi B (biến thể trong text-eval) | H3 nếu H3 chỉ ở `recognize_speech` |
| H4. **Beam search cho envit5** (thêm 10/11) | Làm rõ "dịch greedy" (D10, P4); cấu hình gói hoặc phiên | E (+ B nếu cần biến thể trong text-eval) | H1 nếu khác tệp chung |
| H2. **Gói dịch nâng cao chỉ CPU** | Chỉ **thiết kế** ở Khóa A (dưới đây); hợp đồng/engine/ui chỉ khi đủ bốn cổng | B (build_pack) → E (manage_packs, manage_settings) → U (ô chọn, ngoại lệ D11) | H1 (xếp tuần tự nếu cả hai sửa Main) |
| H3. **Tách đoạn** (VAD `min_silence`, `max_segment_ms`, ghép câu ngắn) | chỉ cấu hình nếu không đổi hình dạng | E (recognize_speech) | H1 |

**H2 — thiết kế chốt ở Khóa A, chưa viết mã (chủ dự án quyết 10/11):** mặc định luôn là gói nền, không bao giờ tự bật gói nâng cao; trường `quality_tier` trong cài đặt; công tắc ở Cài đặt → Nâng cao, kèm cảnh báo độ trễ đo trên chính máy người dùng; gói nâng cao phân phối riêng qua nhập tệp gói, không vào bộ cài. **Chỉ xây** (hợp đồng, engine, ô chọn ui) khi một ứng viên qua đủ bốn cổng: (1) giấy phép chủ dự án duyệt; (2) chấm mù hơn envit5 rõ rệt theo Khóa A; (3) thời gian dịch qua ngưỡng riêng của tầng nâng cao trên máy 8 nhân, 16 GB; (4) RAM còn dư. Lý do không tự chọn theo mức máy: `translate_recommended_max_ms = 300`, `translate_minimum_max_ms = 500` (Bảng 7.2, không nới), mô hình lớn hơn sẽ không lọt mức nào. Không ứng viên nào qua trong v3 → ghi thiết kế thành tài liệu chuẩn bị cho v4 (thêm ngôn ngữ nhiều khả năng cần mô hình lớn), không viết mã.

Mỗi hướng kết thúc bằng đo lại trên bộ phát triển + chấm mù (không đụng bộ kiểm tra). Mỗi mô hình mới: kiểm giấy phép riêng, chủ dự án duyệt trước khi tải.

Không làm ở v3: ui mới (đóng băng; ngoại lệ duy nhất có thể là ô chọn `quality_tier` nếu H2 qua đủ cổng), thêm ngôn ngữ, GPU, N ≥ 3 làn.

## 3. Phiếu và công cụ Orchestrator soạn (không phải code sản phẩm)

- Phiếu chạy M1 (`.plans/v3/runbook_m1.md`), phiếu Google (`.plans/v3/google_paste.md`), phiếu thu âm (`.plans/owner/v3_dev/recording_checklist.md`), phiếu viết bộ kiểm tra (trước 13/11, không câu mẫu).
- `.reviews/tools/v3_script_tool.py`: `check`, `hash` (đóng băng kịch bản), `build` (từ chối nếu kịch bản khác băm).
- `.reviews/tools/v3_blind_sheet.py`: phiếu chấm mù bốn tiêu chí, ~10% câu lặp ẩn (độ nhất quán), cột tùy chọn `doan_he` (đoán hệ), `decode` (trung bình, tập con owner-source, thắng/hòa/thua, nhất quán, bảng đoán), `compare` (hai người chấm).

## 4. Rủi ro và cách giữ

| Rủi ro | Giữ |
|---|---|
| Tham chiếu bộ phát triển do AI soạn (kể cả câu `||*`) làm điểm tự động cao giả cho văn phong gần AI | Chấm mù là tín hiệu chính; COMET/chrF++ phụ, phải cùng chiều chấm mù; bộ kiểm tra do chủ dự án viết là trọng tài cuối |
| Tập `owner_rewritten` chỉ kiểm phong cách câu nguồn vi, không có ở en→vi | Ghi rõ ở mọi báo cáo (`eval_protocol` mục 3) |
| Người chấm nhận ra văn phong v2 | Trộn NLLB và Google; cột `doan_he`; báo cáo bảng đoán |
| Quá khớp bộ phát triển | ≤ 3 biến thể mỗi hướng, cổng nhị phân đã khóa |
| Kịch bản đổi sau khi thu (âm thanh lệch chữ) | Băm ở T0; `build` so băm; phiếu thu cấm phím `e` |
| Tầng nâng cao không lọt ngưỡng mức máy | Thiết kế H2 chỉ bật tay; bốn cổng; không đủ thì để v4 |
| Chủ dự án ở đường găng (thu âm, chấm, bộ kiểm tra, duyệt) | Lịch cố định ở bảng đợt; mỗi việc của chủ dự án ≤ ~1 giờ một buổi; phiếu soạn sẵn |
| Test hiệu chuẩn nhạy tải máy | Mọi lần chạy toàn bộ: máy yên; không chạy hai việc nặng CPU cùng lúc |
| Một giọng, một máy | Ghi hạn chế ở báo cáo cuối; không mở rộng phạm vi |
