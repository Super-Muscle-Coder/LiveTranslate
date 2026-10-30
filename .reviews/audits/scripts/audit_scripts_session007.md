# Audit phiên 007 — scripts (S-002: chọn mô hình theo độ chính xác trên D-1a)

Orchestrator · 30/10/2026 · Plan: `.plans/scripts/session007_plan.md` (+ bổ sung 30/10) · Đợt 9

**Kết luận: Đạt.** Số chính tôi tính lại độc lập trùng số agent. Kết luận "mô hình mặc định thắng" đúng, nhưng chỉ cho **một giọng, một micro**, và độ chính xác tiếng Anh tuyệt đối thấp vì giọng người nói (F1).

## 1. Cách audit

Làm trên số đo thô chép từ máy chủ dự án (`results/survey/s002_*`). Tôi viết bộ tính riêng (chuẩn hóa NFC + chữ thường + bỏ dấu câu, khoảng cách sửa từ, bootstrap ghép cặp theo đoạn), không dùng mã của agent. **Không chạy lại mô hình** (PhoWhisper, Moonshine, COMET): không có trong sandbox. Bộ test 25 ×3 và phép cắn là lời khai.

## 2. Tự kiểm lại

| Phép kiểm | Agent | Orchestrator |
|---|---|---|
| Số dòng nhận dạng | 675 | 675 = 5 mô hình × 135 (60 `ds-clean` + 6 bộ khó × 12 + 3 `ds-silence`) |
| Đoạn `test` bị nạp | 0 | 0 (`split`: 660 `selection`, 15 `none` của `ds-silence`) |
| WER `ds-clean` | Zipformer 3,49 / PhoWhisper 5,68 / Parakeet 14,19 / Moonshine tiny 35,95 / base 34,32 % | Đếm lỗi của agent: trùng. Chuẩn hóa riêng của tôi (không đổi số thành chữ): 3,49 / 5,90 / 15,10 / 36,60 / 34,83 % — cùng thứ tự, lệch do chuẩn hóa số |
| Khoảng tin cậy Zipformer − PhoWhisper | [−4,29; −0,21] | [−4,24; −0,33] |
| Parakeet − Moonshine tiny / base | −21,8 / −20,1 điểm | [−27,6; −16,2] / [−24,9; −15,3]: khác thật |
| COMET trung bình, dạng a | envit5 0,899 / 0,942; OPUS 0,846 / 0,874 | trùng (từ điểm từng đoạn) |
| Hiệu COMET envit5 − OPUS | vi→en +0,052, en→vi +0,068 | +0,052 [+0,034; +0,072], +0,068 [+0,048; +0,093] |
| Token, âm thanh ngoài kho | — | không có |

## 3. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | **Quan trọng** | WER tiếng Anh của Parakeet 14 % (thường 2-6 % trên câu đọc rõ). Xem lỗi: "night market" → "Nymarket", "cooler" → "colour", "plants" → "Bland", "Natural selection" → "Lateral sessions". Đây là lỗi phát âm của người nói (không phải người bản ngữ), không phải lỗi mô hình. Thứ hạng mô hình vẫn đúng; nhưng **chất lượng tiếng Anh tuyệt đối không đo được** bằng dữ liệu này | Ghi vào O-3. D-1b phải có ít nhất một người nói tiếng Anh rõ hơn trước khi kết luận chất lượng en |
| F2 | Vừa | Hiệu Zipformer − PhoWhisper có cận trên −0,21 điểm, sát 0, trên một người nói. "Khác thật" mong manh; tốc độ (S-001) và giấy phép mới là lý do mạnh để giữ Zipformer | Ghi nhận |
| F3 | Vừa | Bộ thử khó chỉ n = 12 đoạn mỗi tiếng mỗi bộ (24 câu `selection` của 40): chỉ là dấu hiệu | Ghi nhận; báo cáo đã ghi "chịu lỗi" |
| F4 | Vừa | En→vi bỏ hết dấu câu mất 5,25 điểm chrF++, vượt ngưỡng 3. Chuỗi mặc định an toàn vì Parakeet sinh dấu câu; nếu đổi mô hình en không có dấu câu thì phải có bước thêm dấu | Ghi vào O-3 như ràng buộc |
| F5 | Nhẹ, chấp nhận | COMET chạy bằng venv COMET của bench làm tiến trình con (numpy xung đột), chỉ đọc, cùng mô hình | Chấp nhận; lệch plan có ghi |
| F6 | Nhẹ | PhoWhisper sinh 36-39 từ trên mỗi đoạn nhiễu 60 s (Zipformer 1 từ): phù hợp kiến thức về Whisper; chỉ đo giải mã không qua VAD | Ghi nhận |
| F7 | Nhẹ | Agent nói chưa thấy dòng `CỔNG YÊN LẶNG: XONG`: dòng này in trong phiên E-009c, chủ dự án đã mở đúng thứ tự | Không lỗi |

## 4. Chưa kiểm

Chạy lại mô hình, COMET thật, 25 test ×3, phép cắn, chrF++ (chưa tính lại).
