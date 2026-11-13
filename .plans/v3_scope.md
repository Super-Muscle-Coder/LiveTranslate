# Live Translate v3 — Phạm vi, tiêu chí và cách chấm

Ngày 09/11/2026 · Orchestrator v3 cùng chủ dự án · Bản 1.1 · Trạng thái: **đã chốt với chủ dự án ngày 09/11** (sau phiên hỏi đáp đầu); bản 1.1 (10/11) sửa D4, D8, mục 3 và 4.5 theo rà soát độc lập và quyết định của chủ dự án. Thứ tự đợt và trình tự khóa: `.plans/v3/implementation_plan.md` (nguồn duy nhất). Lộ trình và phiên: `.plans/roadmap_v3.md`.

## 1. Quyết định đã chốt

| # | Quyết định |
|---|---|
| D1 | v3 chỉ một trục: **chất lượng dịch** (vi↔en). Thêm ngôn ngữ/làn là v4. Mỗi phiên bản xây trên phần đã chắc của phiên bản trước. |
| D2 | "Chất lượng" gồm: đúng nghĩa, tự nhiên, hợp ngữ cảnh và mức trang trọng, thuật ngữ nhất quán, câu không bị cắt vụn/lệch. Thêm **thử nghiệm dịch theo ngữ cảnh** (câu trước ảnh hưởng câu sau; trước hết các câu trước trong cùng một làn, câu của người kia là biến thể thứ hai nếu còn thời gian). |
| D3 | Được nới cấu hình để chọn công nghệ thoải mái, theo nguyên tắc "nới nhưng trong tầm kiểm soát, không phá thứ gì" (mục 6). |
| D4 | Chủ dự án và Orchestrator **cùng chấm, độc lập**, trên cùng phiếu mù (sửa 10/11). **Điểm của chủ dự án là điểm tính vào cổng**; điểm của Orchestrator báo cáo riêng làm ý kiến thứ hai, dùng để soi chỗ hai bên lệch (≥ 2 điểm: ghi cả hai điểm kèm lý do). Mỗi phiếu trộn ~10% câu lặp ẩn để đo độ nhất quán của từng người chấm. Orchestrator không mở `key.json` trước khi chấm xong. Chỉ số tự động là trọng tài phụ, không thay thế. |
| D5 | Có **chặng 0** dọn nền nhỏ (≤ 3 việc), không tính vào tiêu chí hoàn thành. |
| D6 | ITM không tham gia thiết kế và đánh giá. Phản hồi của ITM (nếu có) ghi lại làm thông tin, không chặn việc giao bản. |
| D7 | **Bộ đánh giá theo chủ đề:** 4 chủ đề phát triển + 2 chủ đề kiểm tra, khoảng 50 câu mỗi ngôn ngữ mỗi chủ đề, một giọng (chủ dự án), thu liền mạch với ngắt nghỉ tự nhiên, cả hai chiều vi và en. Phần phát triển thu trước (dự kiến 15/11); phần kiểm tra do chủ dự án tự viết, thu sau và giữ kín; Orchestrator không xem nội dung phần kiểm tra trước lần đo cuối. |
| D8 | **Tham chiếu:** phần phát triển: câu nguồn do Orchestrator nháp, chủ dự án viết lại 36 câu nguồn tiếng Việt (`||*`); **mọi bản dịch tham chiếu do AI soạn** (không dùng envit5 hay OPUS-MT), chủ dự án chọn không viết lại tham chiếu (10/11). Phần kiểm tra do chủ dự án viết toàn bộ, kể cả tham chiếu. Rủi ro: tham chiếu do AI có thể hợp văn phong mô hình kiểu AI và đẩy điểm tự động lên; cách xử lý ở mục 4.5. |
| D9 | **Công cụ so sánh:** linh hoạt, nhiều công cụ để có nền đa dạng (kể cả dịch trực tuyến), với điều kiện: chỉ gửi **văn bản kịch bản do chủ dự án viết** (không âm thanh, không dữ liệu người dùng thật), plan ghi tường minh (điều cấm 12); chạy trong venv riêng của bench, không đưa vào engine; công cụ có giấy phép không cho dùng làm mặc định (ví dụ NLLB-200) chỉ để so sánh trong bench (điều cấm 5); Google Translate chỉ bằng API chính thức, hoặc chủ dự án tự dán khoảng 100 câu mẫu vào trang web rồi lưu kết quả (không dùng thư viện không chính thức); mọi kết quả ghi công cụ, phiên bản, ngày chạy. |
| D10 | **Hợp đồng:** Orchestrator được mở lại Điều khoản như v2, **mọi thay đổi báo chủ dự án trước khi commit**. Dự kiến cần: lệnh dịch văn bản cho bench (2.1.0, mở rộng); cách chọn gói dịch nâng cao (luật D14 của `manage_packs` luôn chọn gói `min_tier` thấp hơn nên gói nâng cao không bao giờ được chọn); làm rõ "dịch greedy" nếu thử beam. `read_language` giữ nguyên. |
| D11 | **Giao diện đóng băng ở chặng đầu.** Chỉ thử ở engine bằng đo. Nếu cắt câu tốt hơn đòi dịch lại hoặc sửa câu trước trên màn hình, xin quyết riêng sau khi có số. |
| D12 | **Mô hình mới:** mỗi mô hình qua kiểm giấy phép riêng (đọc kỹ mục dùng thương mại), chủ dự án duyệt từng cái; không còn "chấp nhận theo thẻ model card" tự động. Cách phân phối gói nâng cao (trong bộ cài hay tách) quyết khi đã chốt mô hình. |
| D13 | **Ranh giới nhận dạng và dịch:** S1 phân loại nguyên nhân lỗi từng câu (nhận dạng, cắt câu, mô hình dịch). Nếu nhận dạng là nguyên nhân chính, Orchestrator báo chủ dự án để quyết riêng, không tự mở rộng phạm vi. |

## 2. Việc cần làm

- **S1 — Đo nền v2** trên **phần phát triển** (không dùng phần kiểm tra, không dùng 40% của D-1a). Ba tầng: dịch trên chữ đúng (qua lệnh dịch văn bản của engine, đo đúng sản phẩm gồm tiền/hậu xử lý và thuật ngữ); đường đầy đủ lời nói→phụ đề; công cụ so sánh (D9). Phân loại nguyên nhân từng câu lỗi (D13). Kết thúc bằng **đóng băng ngưỡng** (mục 3).
- **S2 — Bộ đánh giá dịch.** Câu nguồn + bản dịch tham chiếu, theo chủ đề; đơn vị thu là **lượt nói** (một lần nói liền vài câu), thứ tự câu trong chủ đề được giữ để thử ngữ cảnh. Đánh giá trên **văn bản** (loại nhiễu nhận dạng) và trên **đường đầy đủ**.
- **S3 — Cải thiện dịch vi↔en.** Mô hình/cỡ mô hình, tiền-/hậu-xử lý, cách cắt câu, từ điển thuật ngữ (`glossary_enabled` đã có), thử nghiệm ngữ cảnh. Ít biến thể nhưng đo kỹ. Mỗi biến thể đo trên phần phát triển và chấm tay; biến thể giữ lại phải qua kiểm tra một lần (mục 4).
- **S4 — Không thụt lùi.** Hợp đồng chỉ đổi theo D10. Độ trễ phụ đề, ổn định, offline, quyền riêng tư (không ghi chữ ra đĩa), RAM không tệ hơn ngưỡng đã đặt.
- **S5 — Đo cuối và giao v3.** Chạy **một lần** phần kiểm tra mới (2 chủ đề) và phần kiểm tra 40% của D-1a (O-4), v2 và v3 cùng lúc, so ghép cặp; rồi dựng bộ cài, smoke.

**Ngoài phạm vi v3:** thêm ngôn ngữ/đổi `max_lanes` (v4); đám mây; tự nhận ngôn ngữ; ký số; di động/macOS/Linux; thu âm thanh hệ thống; sửa nhận dạng (trừ khi chủ dự án quyết theo D13).

## 3. Tiêu chí hoàn thành

Ngưỡng số **đặt sau S1 và trước khi thử cải tiến**, ghi vào tài liệu, không nới về sau. Cụ thể (10/11): Khóa A (phần văn bản) sau K-text, trước mọi biến thể phía dịch; Khóa B (phần cả chuỗi) sau K-audio, trước mọi lần đo cả chuỗi của biến thể (`implementation_plan.md` mục 1b; giá trị ở `.plans/v3/thresholds.md`). Cổng chỉ gồm **Nghĩa** và **Tự nhiên khi nói**; Hợp ngữ cảnh, Thuật ngữ, COMET, chrF++ chỉ báo cáo.

| # | Tiêu chí |
|---|---|
| C1 | Có số nền v2 trên phần phát triển (chỉ số tự động trên văn bản + chấm tay lấy mẫu khoảng 100 câu). |
| C2 | v3 − v2 vượt ngưỡng đặt trước trên **phần kiểm tra dùng một lần** (ngưỡng viết dạng hiệu). |
| C3 | Chấm mù A/B (v2 vs v3) trên hội thoại dài của phần kiểm tra, chấm hết: v3 được ưa hơn ở tỷ lệ đặt trước (tỷ lệ chốt cùng các ngưỡng khác sau S1). Chủ dự án và Orchestrator chấm độc lập rồi đối chiếu. |
| C4 | Kết luận rõ về dịch theo ngữ cảnh: dùng hoặc bỏ, kèm số đo. |
| C5 | Không thụt lùi: độ trễ phụ đề, ổn định (kiểu G0/G1), RAM, offline, không ghi chữ ra đĩa. |
| C6 | Bộ kiểm thử xanh trên Windows với gói thật; smoke cài đặt đạt. |

(Tiêu chí C7 "ITM xác nhận" của bản sơ bộ **bỏ** theo D6.)

## 4. Cách chấm chung

1. Chạy v2 và v3 trên cùng dữ liệu; xuất biên bản bằng "sao chép tất cả" của ứng dụng.
2. **Mù:** trộn thứ tự A/B, che nhãn phiên bản; chấm từng câu theo thang 1-5 cho bốn tiêu chí (đúng nghĩa, tự nhiên khi nói, hợp ngữ cảnh và mức trang trọng, thuật ngữ); chi tiết ở `.plans/v3/eval_protocol.md` mục 2 (duyệt 10/11).
3. Chấm độc lập rồi đối chiếu bất đồng (D4). Người xây dựng dễ chấm cao; Orchestrator cũng không trung lập, nên chỉ số tự động trên văn bản (COMET wmt22, chrF++) là đối trọng. Chỉ số chính: COMET, chrF++, chấm tay 1-5.
4. Một giọng chỉ cho kết luận chắc về giọng đó; đánh giá dịch trên văn bản bù phần này.
5. **Đã chốt 09/11 (chủ dự án duyệt hướng xử lý mâu thuẫn "chọn chỉ trên phần kiểm tra" vs "kiểm tra dùng một lần"):** "chọn biến thể chỉ dựa vào phần kiểm tra" xung đột với "phần kiểm tra dùng một lần". Cách xử lý đã duyệt: phần phát triển dùng để **loại biến thể kém rõ rệt và quyết định ứng viên**, nhưng tham chiếu của nó có thể lệch (D8). **Sửa 10/11 theo dữ liệu thật** (chủ dự án chỉ viết lại câu nguồn, không viết lại tham chiếu): (a) tập con `||*` (36 câu nguồn vi) chỉ kiểm **thiên lệch phong cách câu nguồn**, không kiểm thiên lệch tham chiếu, không có ở en→vi; (b) biện pháp chống thiên lệch tham chiếu thực sự: chấm tay mù là tín hiệu chính, COMET/chrF++ là phụ, **không chọn biến thể chỉ vì COMET/chrF++ cao hơn** (chênh lệch chỉ số phải cùng chiều chấm mù); (c) phần kiểm tra do chủ dự án viết toàn bộ, chạy một lần ở cuối để **xác nhận** (C2, C3), là bằng chứng duy nhất không do AI chi phối.

## 5. Chặng 0 — dọn nền (≤ 3 việc)

1. Nạp lại trang sau khi hội thoại kết thúc đang hiện bảng kiểu Một chiều → hiện đúng khung hội thoại (ui).
2. Nhãn Cài đặt "Hiện câu gốc" chỉ áp dụng Một chiều → làm rõ nhãn hoặc áp dụng đúng (ui).
3. Hai tệp `convert_ct2.py` (`scripts/survey/`, `bench/workflows/build_pack/`): **không phải hai bản lệch của một chương trình** mà là hai công cụ cùng tên (khảo sát S-001: chạy bộ chuyển đổi dòng lệnh với danh sách mô hình ghi cứng; bench: bộ chuyển đổi dùng shim SentencePiece, là đường dựng gói thật). Việc 3 chỉ là **gỡ nhầm lẫn**: bản của bench là bản gốc; ghi chú đầu tệp khảo sát (không đổi hành vi). Tổng quát hóa bộ chuyển đổi cho mô hình dịch mới (nếu cần) làm ở S3 khi đã chọn mô hình, không phải ở chặng 0.
- Câu ngắn dịch giống nguồn ("Bye, yeah") và câu "giảm" ở im 1500 ms **không** nằm chặng 0: chuyển vào S1 như chủ đề chất lượng.

## 6. Cấu hình máy — nguyên tắc đã chốt

- **Tầng nền (bắt buộc, như v2):** 4-6 nhân, 8-16 GB RAM, chỉ CPU, offline. v3 phải chạy được ở tầng này; mặc định không đổi; ngưỡng Bảng 7.2 giữ nguyên.
- **Tầng nâng cao (tùy chọn):** gói dịch lớn hơn, người dùng tự chọn; chỉ CPU; gợi ý khởi điểm ≥ 8 nhân, 16 GB (con số chốt **sau S1**). Có hàng ngưỡng **riêng**, chốt sau S1 và trước khi thử, ghi rõ là ngưỡng mới, không phải nới ngưỡng cũ (Bảng 7.2 đặt thời gian dịch một câu p95 ≤ 0,5 s; mô hình lớn có thể vượt). Là dữ liệu gói (quy ước 5), không nhánh mã riêng.
- **GPU:** ngoài phạm vi v3 (điều cấm 6 giữ nguyên).
- **Cổng cho mỗi mô hình lớn:** giấy phép riêng (D12, điều cấm 5 và 8); độ trễ phụ đề không tệ hơn ngưỡng đặt trước; RAM đỉnh còn dư trên máy 16 GB; chất lượng tăng vượt ngưỡng. Không thắng rõ thì không nới.
- `CLAUDE.md` mục 1 chỉ bổ sung tầng nâng cao khi chốt số; không gỡ điều cấm.
- Mô hình lớn làm bộ cài phình: quyết cách phân phối khi chốt mô hình.

## 7. Giả thuyết cần đo (chưa phải kết luận)

Cảm giác "dịch chay từng từ" của ITM có thể đến từ việc câu bị cắt theo khoảng lặng (VAD chốt sau 450 ms im; cắt cưỡng bức 9 s), mỗi đoạn dịch độc lập, thiếu ngữ cảnh, và lỗi nhận dạng, hơn là từ mô hình dịch: trên câu đơn lẻ chữ đúng, envit5 đạt COMET 0,90 (vi-en) và 0,94 (en-vi) ở S-002. S1 phải tách ba nguyên nhân này trước khi chọn hướng cải tiến.

## 8. Trạng thái các quyết định (13/11/2026)

Không sửa các mục trên (bản ghi quyết định); trạng thái hiện hành:
- **D2 / C4 (ngữ cảnh):** đã thử (S-014), bỏ, có số đo (`results/survey/s014_*`).
- **D3, mục 6 (cấu hình máy):** sửa 11/11 bởi chủ dự án: dự án nghiên cứu phi thương mại, máy đo chuẩn là máy chủ dự án (i5-12450HX, 32 GB); máy phổ thông 4-6 nhân không còn là ràng buộc (`CLAUDE.md` mục 1, `thresholds.md` A6/A7). Tầng nâng cao: không có ứng viên (`v3/core_decision.md`).
- **D12:** điều cấm 5 bỏ 11/11 (ghi giấy phép và nguồn thay cho cấm); bản chuyển đổi bên thứ ba được dùng khi plan nêu kho, commit, băm.
- **D13:** M1-audio (12/11) cho thấy nhận dạng tiếng Anh là nguyên nhân chính; chủ dự án quyết 13/11: không sửa trong v3, để v4.
- **Mục 3 (ngưỡng):** Khóa A 11/11, Khóa B 13/11 (`v3/thresholds.md`).
- **S5:** bộ kiểm tra t5/t6 (băm 13/11). Phần D-1a 40 % (O-4): chủ dự án quyết 13/11 đưa vào S5 chỉ để báo cáo, không quyết cổng.
