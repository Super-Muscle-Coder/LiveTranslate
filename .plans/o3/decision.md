# O-3 — Chốt mô hình mặc định từng mức máy

Ngày: 31/10/2026. Người soạn: Orchestrator. Trạng thái: **chủ dự án duyệt 31/10 09:24, chọn Q1 = (a)**; Q2 (hoãn hợp đồng 1.2.1 vào U-006) và số đo bộ nhớ (Phần 4 việc 1) còn chờ.
Căn cứ: quy tắc 7.1 tài liệu 03; Bảng 2.1, 4.1, 4.2, 4.4, 4.9, 7.2 tài liệu 02; `results/survey/s002_report.md` (audit `audit_scripts_session007.md`: Đạt); S-001/S-001b (R1-R6, `audit_scripts_s001b.md` mục 5); E-009c, E-009e (đo máy trên máy phát triển).

## 1. Quyết định theo quy tắc 7.1

| Khâu | Mặc định giữ | Thay thế bị loại | Bước phân định | Số đo làm căn cứ | Tệp |
|---|---|---|---|---|---|
| Nhận dạng vi | Zipformer-vi int8 (20/04/2025) | PhoWhisper-small | 3 | WER 3,5% [2,1; 5,1] so với 5,7%; hiệu −2,18 điểm [−4,29; −0,21] | `s002_report.md` mục 2 |
| Nhận dạng en | Parakeet TDT 0.6B v2 int8 | Moonshine tiny/base en | 3 | WER 14,2% [10,2; 18,4] so với 35,9% / 34,3%; hiệu −21,8 / −20,1 điểm, khoảng không chứa 0 | `s002_report.md` mục 2 |
| Dịch vi-en, en-vi | envit5 int8 (CTranslate2) | OPUS-MT | 3 | COMET +0,052 [+0,034; +0,071] vi-en; +0,068 [+0,047; +0,093] en-vi | `s002_report.md` mục 3 |
| Mô hình dấu câu riêng | **Không thêm** | — | ngưỡng 3 điểm chrF++ (tài liệu 02 mục 4.5) | vi-en dạng (b) qua R10: −1,72 [0,44; 2,99], cả khoảng dưới 3. en-vi: Parakeet tự sinh dấu câu nên nguồn thực tế gần dạng (a); dạng (c) −5,25 không xảy ra trong sản phẩm | `s002_report.md` mục 4 |
| Chia luồng | R1-R6 (S-001b) như engine đang dùng | — | đã đo | Nhận dạng 1 luồng khi chạy cùng dịch; dịch ≤ min(3, CPU logic − 1); số luồng thật = min(cận trên Bảng 4.9, R1-R6) | `assess_machine/configs.toml` |

Bước 1 (giấy phép): giữ quyết định 22/10 (tài liệu 04 Phần 5 số 13): chấp nhận theo thẻ model card; rủi ro ghi sẵn, xác minh lại trước phát hành doanh nghiệp. Parakeet CC-BY-4.0: câu ghi nguồn bắt buộc phải có trong `THIRD_PARTY_NOTICES` và màn hình giấy phép.

Điều kiện chuyển ở Bảng 4.2 và 4.4: **không cái nào xảy ra** trên số đo hiện có. Zipformer-vi 3,5% < 15%. Thời gian dịch 0,09-0,11 s/câu < 0,8 s. Điều kiện tiếng Anh trên máy tối thiểu chưa đo được (Phần 2).

## 2. Bước 2 (ngưỡng tài nguyên, độ trễ theo mức máy): chưa kiểm trên máy thật

| Mức | Trạng thái | Việc để kiểm |
|---|---|---|
| Khuyến nghị | Đạt trên máy phát triển (i5-12450HX, 12 luồng): chốt câu en 820-1016 ms, dịch ~94 ms, `recommended` (E-009c, E-009e, 8/8 lượt thử tay 30/10) | — |
| Tối thiểu | **Chưa kiểm.** Chỉ có số giả lập (affinity 4 luồng trên CPU mạnh, E-009c), không đại diện máy 4 nhân thật | P-001a trên máy công ty, phát lại tệp |
| Dưới tối thiểu | Không cam kết (Bảng 2.1) | — |

**Bộ nhớ đỉnh (Bảng 7.2: tối thiểu ≤ 2 GB, khuyến nghị ≤ 3 GB): chưa từng đo trên engine thật.** S-001 đo từng mô hình trong tiến trình riêng: Zipformer 633 MB, Parakeet 1156 MB, envit5 512 MB. Engine giữ tối đa 2 mô hình nhận dạng trong bộ nhớ đệm (`recognize_speech/configs.toml` `model_cache_max = 2`), và phép đo máy nạp cả vi lẫn en. Vì vậy sau phép đo máy có thể cả ba mô hình cùng nằm trong bộ nhớ. Tổng các số đo riêng là 2,3 GB, vượt ngưỡng 2 GB của mức tối thiểu. Đây chỉ là ước lượng trên các số đo riêng, không phải số đo; cần đo bộ nhớ của tiến trình engine thật (Phần 4, việc 1). Nếu vượt, đường sửa là giảm `model_cache_max` hoặc trả mô hình sau phép đo máy. Đây là việc của engine, không phải đổi mô hình.

## 3. Hai mục cần chủ dự án quyết định

**Q1 — WER tiếng Anh 14,2% vượt ngưỡng 12% của Bảng 7.2.** Không mô hình tiếng Anh nào đã đo đạt ngưỡng (tốt nhất là Parakeet; Moonshine 34-36%). Dữ liệu là một người Việt đọc câu tiếng Anh, giọng không bản ngữ; một phần lỗi là dạng rút gọn ("I'll" → "I will") bị tính sai vì chuẩn hóa không mở rộng dạng rút gọn. Orchestrator **không** nới ngưỡng (điều cấm 11). Các lựa chọn:

- (a) **Đề xuất.** Giữ ngưỡng 12%. Ghi tiêu chí là **chưa đạt** trên dữ liệu hiện có. Thêm một phép đối chiếu phụ trên bộ thử công khai có giọng bản ngữ (ví dụ LibriSpeech test-clean), qua một plan nêu rõ nguồn và giấy phép, để tách lỗi do mô hình với lỗi do giọng. Tài liệu phát hành ghi: tiếng Anh giọng không bản ngữ có tỷ lệ lỗi cao hơn.
- (b) Giữ ngưỡng, không đo thêm; ghi tiêu chí chưa đạt và chấp nhận rủi ro.
- (c) Sửa chuẩn hóa để mở rộng dạng rút gọn, rồi chấm lại. Đây là sửa cách chấm cho đúng, không phải nới ngưỡng, nhưng phải áp cho mọi mô hình và qua plan bench.

(a) và (c) có thể làm cùng nhau.

**Q2 — Kết luận chỉ đúng cho một giọng, một micro** (chủ dự án quyết 31/10: bỏ D-1b người nói thứ hai). Đề xuất: ghi giới hạn này vào báo cáo O-4 và tài liệu phát hành. Bù một phần bằng cách thu cùng giọng trong nhiều điều kiện (micro khác, xa 1 m, phòng ồn); việc đó không chặn công việc khác.

## 4. Việc kèm theo

1. **Đo bộ nhớ engine thật (làm được ngay, chủ dự án, 5 phút):** chạy engine `--mode web`, đo máy một lần, rồi đọc bộ nhớ của tiến trình engine. Kết quả quyết định có phải vá `model_cache_max` trong đợt 12 hay không.
2. P-001a: đo bước 2 cho mức tối thiểu trên máy công ty (độ trễ p95, bộ nhớ đỉnh, điều kiện tiếng Anh nhẹ ở Bảng 4.2).
3. Cổng 0b: **đạt có điều kiện** khi chủ dự án duyệt tệp này. Điều kiện: Phần 2 cho mức tối thiểu và Q1.
4. Tài liệu 02: thêm ghi chú "Chốt O-3 (31/10)" dưới Bảng 4.1; thêm Bảng 4.10 (R1-R6) sau Bảng 4.9. Bảng 4.2 giữ nguyên.
5. Tài liệu 04 Phần 5: thêm dòng số 14.

## 5. Quyết định của chủ dự án (31/10/2026 09:24)

- Q1: chọn **(a)**: giữ ngưỡng 12%, ghi tiêu chí WER tiếng Anh là **chưa đạt** trên dữ liệu hiện có, thêm phép đối chiếu phụ trên bộ thử công khai giọng bản ngữ qua một plan nêu rõ nguồn và giấy phép (điều cấm 8). Lý do chủ dự án: giọng không bản ngữ làm tỷ lệ lỗi cao hơn; ghi thẳng "chưa đạt" thì có người chịu trách nhiệm cho con số, còn nới ngưỡng thì không. (c) (mở rộng dạng rút gọn trong bộ chuẩn hóa) chưa quyết, để Orchestrator đề xuất riêng cho bench.
- Q2: **đồng ý hoãn** hợp đồng 1.2.1 (mục 22-24 backlog, chỉ sửa chú thích) vào U-006 (31/10 09:33). Lý do: nâng phiên bản làm đỏ test ui (ghim `1.2.0`) trong khi ui đóng băng; B-005 có thể cần thay đổi hình dạng hợp đồng nên gộp một lần (1.2.1 hoặc 1.3.0). Biện pháp: định nghĩa hai loại `asr_rtf` ghi ở roadmap (dòng B-005) và backlog, nên chú thích sai trong hợp đồng không lan sang phiên sau.
