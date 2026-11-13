# Kế hoạch triển khai v3 (chất lượng dịch vi↔en)

Bản 1.2 · 13/11/2026 (cập nhật trạng thái; bản 1.1 ngày 10/11) · Orchestrator v3 (bản 1.0 cùng ngày; 1.1 sửa theo rà soát độc lập `.reviews/orchestrator_reports/review_v3_plan_20261110.md`, phản hồi `response_review_v3_plan_20261110.md` và quyết định của chủ dự án cùng ngày).

**Tệp này là nguồn duy nhất cho thứ tự đợt và trình tự khóa ngưỡng.** Phạm vi và tiêu chí: `.plans/v3_scope.md`; cách chấm: `.plans/v3/eval_protocol.md`; ngưỡng đã khóa: `.plans/v3/thresholds.md`; cách chạy đo: `.plans/v3/runbook_m1.md`; chi tiết giai đoạn trước bản thu: `.plans/v3/pre_recording_plan.md` (phụ lục, không định nghĩa lại thứ tự); tổng quan: `.plans/roadmap_v3.md`.

## 0. Nguyên tắc xếp đợt

- Hai làn chạy song song khi tập ghi không giao nhau và không làn nào cần kết quả của làn kia (`lanes.md`). Cùng một layer chỉ song song khi tách được thư mục **và** không cùng đụng tệp chung (Main, `configs/`, `requirements*.txt`); nếu không thì chạy một mình.
- Mọi thay đổi hợp đồng: Orchestrator soạn, **chủ dự án duyệt trước** khi chép vào `.contracts/`; commit hợp đồng cùng đợt code của nó để `master` không đỏ. Đổi ghim phiên bản hợp đồng ở test ui gộp vào **cùng đợt** với thay đổi hợp đồng (làn ui phụ nhỏ), không mở đợt riêng.
- Mỗi đợt: snapshot → các phiên → `check_scope check` → audit (Orchestrator chạy lại hoặc chủ dự án chạy lại trên Windows ×3) → `CAC:` từng làn → `OAC:` → push.
- Việc đo (chạy bench trên dữ liệu thật) là **việc của người vận hành theo phiếu chạy**, không phải phiên coding; Orchestrator viết phiếu và phân tích số.
- **Khóa trước, nhìn số biến thể sau:** không có số đo của bất kỳ biến thể cải tiến nào trước khi ngưỡng áp cho nó được khóa (mục 1b).

## 1. Bảng đợt (trạng thái 13/11/2026)

| Đợt | Làn | Nội dung | Kết quả |
|---|---|---|---|
| ✅ 35 | U-010 ∥ S-011 | Chặng 0 | xong 09/11 |
| ✅ 36 | E-018 ∥ U-011 | `engine translate-text`; ghim 2.1.0 | xong 09/11 |
| ✅ 37 | B-008 ∥ E-019 | `bench text-eval`; test `glossary_enabled=false` | xong 10/11 |
| ✅ 38 | B-009 ∥ U-012 | `bench text-score` (hợp đồng 2.2.0) + ghim ui 2.2.0 | xong 10/11 |
| ✅ 39 | S-012 | Mốc NLLB-200-distilled-600M | xong 10/11 |
| ✅ D | chủ dự án | Kịch bản bộ phát triển chốt và băm 10/11; thu âm 4 chủ đề (`v3dev-t1..t4`, 25,91 phút) | xong 11/11 |
| ✅ M1-text | người vận hành | envit5 v2 ×3, NLLB beam 1/4, Google, phiếu chấm mù 1 (`m1_text_results_v2.md`, `m1_text_grading_v2.md`) | xong 11/11: Google > v2 > NLLB |
| ✅ K-text | Orchestrator + chủ dự án | **Khóa A** (A1-A8) + luật chọn lõi S1-S5; chủ dự án sửa A6/A7 (máy đo chuẩn là máy chủ dự án) | khóa 11/11 |
| ✅ 40 | S-013 | Sàng lọc lõi: MADLAD-400-3B, NLLB-1.3B (beam 1/4) | 11/11: không ứng viên nào qua S1 và S2 |
| ✅ 40b | S-015 | Tra soát độc lập logic S-013 (chỉ đọc + chạy lại) | 12/11: không phát hiện nào đổi kết quả |
| ✅ 41 | E-020 ∥ S-014 | Hậu xử lý `translate_text` ∥ thí nghiệm ngữ cảnh câu trước | 12/11: E-020 giữ; ngữ cảnh **bỏ** (COMET −0,03 đến −0,14) |
| ✅ S-016 | coding agent | Khôi phục mô hình moonshine base/tiny (dữ liệu thử của test engine, xóa nhầm khi dọn dẹp) | 12/11 |
| ✅ v3c | người vận hành | text-eval + text-score của envit5 + E-020 + glossary nhiều từ | 12/11: COMET +0,0033 vi→en, +0,0047 en→vi |
| ✅ Phiếu 2 | chủ dự án + Orchestrator | Chấm mù v2 / v3c / NLLB-600M b4, 100 câu mới (`blind_sheet_2/`) | 12/11: A2, A3, A5, A6 đạt; **A4 trượt** |
| ✅ Lõi | chủ dự án | Chốt envit5; dừng khảo sát lõi (`core_decision.md`, nghiên cứu ngoài `research/`) | 12/11 |
| ✅ M1-audio | người vận hành | `bench run` cả chuỗi engine v3 trên bốn bộ phát triển (`m1_audio_results.md`) | 12/11: lỗi chính ở nhận dạng tiếng Anh |
| ✅ K-audio | Orchestrator + chủ dự án | **Khóa B** (canh hỏng chuỗi; luật phát hành khi A4 trượt) | khóa 13/11 |
| ✅ T-set | chủ dự án | Bộ kiểm tra t5/t6 viết, kiểm, băm (`test_set_hashes.md`) | 13/11 (sớm hơn lịch 29/11) |
| T-rec | chủ dự án | Thu âm `v3test-t5`, `v3test-t6` (`.plans/owner/v3_test/recording_checklist.md`) | tối 13/11 |
| S5 | người vận hành + hai người chấm | Một lần: text-eval/text-score v2 và v3 trên bộ kiểm tra; phiếu mù (v2, v3, NLLB-600M b4); `bench run` v3 trên bản thu; Khóa A A2-A5 + Khóa B B1-B4 | sau T-rec |
| G | P-005 | Đóng gói 3.0.0, smoke cài, chủ dự án nhìn | sau S5 |

Đợt 42+ (H3 tách đoạn, đo cả chuỗi biến thể) **không mở**: v3 chỉ thay phía dịch (Khóa B). D-1a 40 % (O-4): xem mục "Việc còn mở" cuối tệp.

## 1b. Trình tự khóa ngưỡng (chủ dự án duyệt 10/11)

Ngưỡng tách theo **nguồn số liệu**; mỗi lần khóa ghi ngày và băm SHA-256 tệp `.plans/v3/thresholds.md` vào audit/commit của lần khóa.

| Khóa | Khi nào | Gồm | Áp cho |
|---|---|---|---|
| **A** | Sau K-text, **trước** đợt 40 và 41 | Cổng nội bộ trên chữ đúng bộ phát triển (Nghĩa, Tự nhiên khi nói; các chỉ số khác chỉ báo cáo); biên "không kém về Nghĩa"; mức ý nghĩa và phép kiểm C3; ngưỡng thời gian dịch và RAM của tầng nâng cao; vai trò C2/C3 theo hướng (vi→en: C3 quyết định, C2 báo cáo; en→vi: C2 và C3 cùng quyết định) | Mọi biến thể phía dịch (H1, H2, H4) và S5 |
| **B** | Sau K-audio, **trước** mọi lần đo cả chuỗi của biến thể | C2/C3 phần cả chuỗi bộ phát triển, C5 (độ trễ phụ đề, ổn định, RAM) | Đo cả chuỗi các biến thể (đợt 42+) và S5 |

Cổng **cuối cùng** của v3 vẫn là C2/C3 trên bộ kiểm tra dùng một lần (S5), theo các ngưỡng đã khóa; ngưỡng bộ phát triển chỉ là cổng nội bộ để cho biến thể đi tiếp.

## 2. Các hướng cải tiến — kết quả

| Hướng | Kết quả |
|---|---|
| H1. Ngữ cảnh câu trước | **Bỏ** (S-014, 12/11): tiền tố bắt buộc làm envit5 dịch kém hẳn và ra câu rỗng; E-021 không mở; đề xuất hợp đồng 2.3.0 (`contract_2_3_proposal.md`) không dùng. |
| H4. Beam cho envit5 | Không mở như biến thể riêng; E-020 chỉ dùng beam 4 khi dịch lại câu chưa dịch. |
| H2. Gói nâng cao | **Không xây**: không ứng viên nào qua S1-S2 (S-013); nghiên cứu ngoài không thấy mô hình CPU nào hơn envit5 trong ngân sách 1 s / 8 GB. Thiết kế bật tay ở bản 1.1 của tệp này (lịch sử git) làm tài liệu cho v4. |
| H3. Tách đoạn | Không mở trong v3 (Khóa B: v3 chỉ thay phía dịch). M1-audio cho thấy chất lượng mất chủ yếu ở nhận dạng tiếng Anh: ghi hướng v4 (D13). |
| Thêm (12/11) | E-020 hậu xử lý + glossary nhiều từ (dữ liệu người dùng): giữ, là thay đổi duy nhất của v3 so với v2. |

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

## 5. Việc còn mở (13/11)

- **D-1a 40 % (O-4):** `v3_scope` S5 ghi chạy cả phần kiểm tra 40 % của D-1a; Khóa B chỉ nêu `v3test-t5/t6`. Chủ dự án quyết trước S5: thêm D-1a 40 % vào S5 như số báo cáo (không quyết), hoặc bỏ.
- **D13:** lỗi chính ở nhận dạng tiếng Anh; theo D13 việc sửa nhận dạng cần chủ dự án quyết riêng. Đề xuất của Orchestrator: không mở trong v3, ghi hướng v4.
