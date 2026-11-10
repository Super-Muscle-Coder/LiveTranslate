# Phản hồi rà soát kế hoạch v3 (`review_v3_plan_20261110.md`)

10/11/2026 · Orchestrator v3 · Gửi chủ dự án và người rà. Đã kiểm từng nhận định với tệp gốc. **Chưa sửa tệp nào**; chờ hai bên thống nhất.

## Tóm tắt
Đồng ý 7 mục (1, 2, 3, 4, 6, 7, 10), đồng ý một phần 2 mục (5, 8), đồng ý có bổ sung 1 mục (9). Mục 2 là lỗi của tôi: `pre_recording_plan.md` mâu thuẫn `v3_scope` mục 3; tôi nhận. Thêm 6 rủi ro mới (mục E), trong đó E1 (tầng nâng cao xung đột với ngưỡng mức máy) đủ nặng để chặn H2 nếu không quyết sớm.

## Trả lời từng mục

### 1. Ý nghĩa `||*` — Đồng ý
- **Lý do:** đã kiểm. `data_schema.yaml` dòng 395-396: "owner_reference true = bản dịch tham chiếu do chủ dự án tự viết lại". `.plans/owner/v3_dev/README.md` dòng 23-24: hướng dẫn viết lại bản dịch, "vì nó không do mô hình soạn". `eval_protocol.md` dòng 34 và `roadmap_v3.md` dòng 31 dựa vào tập này để chống thiên lệch tham chiếu. Dữ liệu thật (runbook, mục Provenance) ngược lại: chỉ câu nguồn do người viết. Tôi tự ghi đúng provenance nhưng không sửa các tệp gốc: lệch đúng như người rà nói.
- **Đề xuất (hướng b, giữ năm bước của người rà), thêm:**
  - Hợp đồng: chỉ sửa chú thích dòng 395-396, không đổi hình dạng, **không nâng số phiên bản** (tiền lệ làm rõ 05/11, 06/11 của v2); ghi một dòng changelog "làm rõ chú thích, không đổi số". Báo chủ dự án trước khi commit. Không cần phiên coding (bench không đọc chú thích).
  - `v3_scope` D8 (dòng 16) ghi "phần phát triển do Orchestrator nháp, chủ dự án sửa": sửa thành đúng thực tế (câu nguồn 36 câu chủ dự án viết lại; tham chiếu do AI).
  - Công cụ của tôi `v3_blind_sheet.py decode` in nhãn "owner subset": đổi thành "owner-source subset" cho khớp.
  - `CLAUDE.md` mục 7 đang ghi "số đo đầu tiên… vi→en 54,4…": ghi rõ là **trên bản nháp kịch bản, tạm**, để không ai lấy làm số nền.

### 2. Thời điểm khóa ngưỡng — Đồng ý (lỗi của tôi)
- **Lý do:** `v3_scope` mục 3 "sau S1 và trước khi thử cải tiến"; `implementation_plan` dòng 23 khóa ở K trước 40+; `pre_recording_plan` mục 0/2 cho đợt 40/41 chạy trước khi khóa. Ba tệp ba ý.
- **Đề xuất:** nhận cách tách theo nguồn số liệu của người rà, cụ thể hóa:
  - **Khóa A (sau K-text, trước đợt 40/41):** cổng văn bản trên chữ đúng bộ phát triển để **cho một biến thể đi tiếp** (H1, H2), và ngưỡng thời gian dịch của tầng nâng cao (xem E1). Ghi ngày khóa, băm tệp ngưỡng.
  - **Khóa B (sau K-audio, trước mọi lần đo cả chuỗi của biến thể):** C2/C3 cả chuỗi, C5.
  - Cổng **cuối cùng** của v3 vẫn là C2/C3 trên bộ kiểm tra (S5) như `v3_scope`; ngưỡng bộ phát triển chỉ là cổng nội bộ, ghi rõ để không lẫn.
  - Khai báo: tôi đã nhìn số NLLB trước khi đề xuất ngưỡng tầng nâng cao. NLLB là hệ so sánh (CC-BY-NC, không thể là ứng viên), nên không phải "số của biến thể"; ghi vào tệp ngưỡng để minh bạch.
  - Đợt 40 (S-013, đo ứng viên H2) dời ra **sau Khóa A**. Danh sách ứng viên (T6, chỉ giấy phép và cỡ) vẫn làm trước được vì chưa có số đo.

### 3. Lịch bộ kiểm tra — Đồng ý
- **Lý do:** `implementation_plan` dòng S5 chỉ ghi "bộ kiểm tra đã thu"; D7 (dòng 15) cần 2 chủ đề × ~50 câu × 2 ngôn ngữ ≈ 200 câu, cộng tham chiếu, cộng thu âm. Không có hạn.
- **Đề xuất:** thêm dòng "T-set" vào bảng đợt: viết + dịch xong **~24/11**, thu xong **~01/12** (trước đợt cải tiến cuối, giữa S3); đầu ra kín ngoài kho, chỉ commit SHA-256 từng tệp vào `.plans/v3/test_set_hashes.md`; Orchestrator không mở nội dung (như `handover_check_answers.md`). Phiếu hướng dẫn viết: độ dài lượt, mật độ thuật ngữ, khuôn tệp giống bộ phát triển, **không có câu mẫu**. Công cụ `v3_script_tool.py check` dùng được mà tôi không cần đọc nội dung (chủ dự án chạy, dán chỉ dòng đếm câu).
- **Ước sức:** ~4-6 giờ viết/dịch + ~1 giờ thu. Nếu quá tải: giảm còn ~40 câu mỗi ngôn ngữ mỗi chủ đề (vẫn trong "khoảng 50" của D7?), cần chủ dự án quyết; tôi nghiêng giữ 50.

### 4. Tham chiếu tiếng Anh của bộ kiểm tra — Đồng ý
- **Đề xuất:** giữ nguyên của người rà: vi→en C3 quyết định, C2 chỉ báo cáo; en→vi C2 và C3 cùng quyết định. Ghi trước khi viết bộ kiểm tra (gộp vào Khóa A văn bản). Không đổi D8.

### 5. Quá nhiều điều kiện ngưỡng — Đồng ý một phần
- **Đồng ý:** cổng chỉ **Nghĩa** và **Tự nhiên khi nói**; phần còn lại báo cáo; chọn phép kiểm trước khi có số; điều kiện "không kém về Nghĩa".
- **Chỉnh:**
  - **Cỡ mẫu:** mỗi hướng ~100 câu bộ kiểm tra. Nếu ~40% ngang, còn ~60 câu; sign test một phía p < 0,05 cần ≥ 38/60 thắng (~63%). Chỉ cải tiến rõ rệt mới đạt. Tôi đề xuất **gộp hai hướng cho C3 Tự nhiên** (~120 câu không ngang, cần ~71/120 ≈ 59%) và báo cáo từng hướng riêng; Nghĩa xét từng hướng như điều kiện không kém.
  - **"Không kém về Nghĩa"** cần định lượng: số câu v3 thua về Nghĩa không vượt số câu thắng quá một biên chọn trước (ví dụ thua − thắng ≤ 5% số câu). Đề xuất con số khi Khóa A, sau khi thấy độ phân tán ở chấm nền.
  - **"Hai người chấm bất đồng":** thực tế chỉ có **một** người chấm (chủ dự án); Orchestrator là AI và đã soạn tham chiếu, không nên là người chấm thứ hai. Thay bằng **kiểm độ nhất quán**: trộn ~10% câu lặp lại ẩn vào phiếu; báo tỉ lệ chấm lệch ≥ 2 điểm. Công cụ `v3_blind_sheet.py` cần thêm tùy chọn này (việc của tôi).
  - Hiệu C2 tính theo cặp câu: đồng ý.

### 6. Tài liệu lỗi thời, nguồn sự thật bị chia — Đồng ý
- **Lý do:** đã kiểm: `roadmap_v3` bản 0.1 còn "S-012 cho dataset_tools", "chờ xác nhận 4.5"; `eval_protocol` dòng 34 "chờ xác nhận"; `implementation_plan` dòng D "≥ ~30 câu/chiều".
- **Đề xuất:** `implementation_plan.md` là nguồn duy nhất cho thứ tự và trình tự khóa; `roadmap_v3` rút còn tổng quan một trang và trỏ sang; `pre_recording_plan` thành phụ lục chi tiết của giai đoạn, xóa phần tự định nghĩa thứ tự (sửa nội dung, không xóa tệp). Mọi dòng "chờ" đã giải quyết ghi ngày và kết quả.

### 7. So NLLB beam với envit5 — Đồng ý
- **Đề xuất:** mọi bảng so ghi cấu hình giải mã từng hệ. Thêm **H4 "beam search cho envit5"** vào danh sách hướng cải tiến của K-text: rẻ (không mô hình mới, không giấy phép mới), nhưng cần làm rõ hợp đồng (P4) và tốn thời gian dịch, nên phải qua ngưỡng thời gian tầng nền. Có thể là cải tiến tốt nhất trên mỗi đồng công.

### 8. Ghim phiên bản hợp đồng ở test ui — Đồng ý một phần
- **Không đồng ý** cho test đọc phiên bản từ tệp: mất đúng điều test ghim muốn bắt (ui chưa được rà theo hợp đồng mới). Chi phí thật là một phiên nhỏ, chạy song song được.
- **Đề xuất:** giữ ghim; mỗi lần nâng hợp đồng, gộp việc ghim ui vào **cùng đợt** như một làn phụ nhỏ (như U-011, U-012), không mở đợt riêng.

### 9. `quality_tier` khi ui đóng băng — Đồng ý, bổ sung
- Phải quyết trước đợt H2 phía engine (không cần trước S-013). Liên quan trực tiếp E1: nếu mô hình nâng cao chậm hơn envit5, **không mức máy nào hiện có tự chọn nó được** (`recommended` còn chặt hơn: 300 ms), nên chọn tự động theo mức máy không khả thi; cần người dùng chủ động bật → một ô chọn ui (ngoại lệ đã dự trù ở `implementation_plan` dòng 42). Trình chủ dự án cùng Khóa A.

### 10. Lịch quanh 15/11 — Đồng ý
- Thứ tự: T0-T2 chạy nền ngay khi chủ dự án có 1-2 giờ (máy yên); T3 (Google) 30 phút bất kỳ; chấm mù (T4) chia 3 buổi ~1 giờ; thu âm bộ phát triển cuối tuần; không chồng T1/T2 với thu âm.

## E. Rủi ro người rà chưa nêu
1. **Tầng nâng cao xung đột ngưỡng mức máy (nặng, chặn H2).** `assess_machine/configs.toml`: `translate_minimum_max_ms = 500`, `translate_recommended_max_ms = 300` (Bảng 7.2, không được nới). Mô hình lớn hơn envit5 gần như chắc chậm hơn. Cần quyết: tầng nâng cao là lựa chọn người dùng có cảnh báo trễ, với ngưỡng thời gian riêng (đo trên câu, không đo lại mức máy), hay bỏ H2. Quyết ở Khóa A.
2. **Người chấm nhận ra v2.** Chủ dự án đã dùng v2 nhiều; văn phong envit5 có thể nhận ra dù ẩn nhãn → chấm mù không thật mù. Giảm: trộn NLLB và Google (đã có), báo cáo tỉ lệ đoán nhãn nếu chủ dự án tự ghi "đoán là hệ nào" ở một cột tùy chọn.
3. **Quá khớp bộ phát triển.** 344 câu dùng qua mọi đợt H1-H4; chọn biến thể nhiều lần trên cùng bộ dễ khớp nhiễu. Giảm: chỉ dùng cổng nhị phân đã khóa, số biến thể thử mỗi hướng giới hạn (≤ 3), bộ kiểm tra là trọng tài cuối.
4. **Kịch bản đổi sau khi thu.** Âm thanh phải khớp đúng chữ; nếu ai sửa `topic*.md` sau khi thu, tham chiếu lệch âm thanh. Giảm: băm SHA-256 bốn tệp lúc T0, ghi vào runbook; `build` so băm trước khi dựng.
5. **Một giọng, một máy.** Đã biết từ v2 ("chỉ kiểm một giọng"); mọi kết luận v3 mang hạn chế này. Ghi trong báo cáo cuối, không mở rộng phạm vi.
6. **Độ phụ thuộc chủ dự án ở đường găng.** Thu âm dev, chấm mù, viết + thu bộ kiểm tra, duyệt mô hình, duyệt hợp đồng đều là chủ dự án; trễ một việc trễ cả lịch. Giảm: lịch ở mục 3 và 10; Orchestrator chuẩn bị sẵn mọi phiếu để mỗi việc của chủ dự án ≤ 1 giờ một buổi.

## Đề nghị bước tiếp
Nếu hai bên thống nhất: tôi làm một gói sửa tài liệu duy nhất (mục 1, 2, 3, 4, 6 + E1/E4 vào tệp đúng chỗ), báo chủ dự án dòng sửa chú thích hợp đồng trước khi commit; xong mới đưa lệnh T0. M1 không chạy trước khi gói này commit.
