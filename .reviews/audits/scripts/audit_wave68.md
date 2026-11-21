# Audit wave 68 (S-024 ‖ P-008), 21/11/2026

## P-008: PASS (đóng gói thử)
- sherpa-onnx và onnxruntime bản pip chạy cùng nhau trong bản dựng onedir: 3 bản dựng × 2 thứ tự import, cả 6 lần đều trùng kết quả chạy bằng Python.
- Hai `onnxruntime.dll` nằm ở hai thư mục riêng, không ghi đè nhau. Không cần hook. Không kéo theo torch hay huggingface_hub.
- Bản dựng thêm khoảng 55,7 MB. Bộ cài 5.0.0 ước khoảng 2,16–2,21 GB, dưới ngưỡng 2,5 GB.
- Rủi ro "hai DLL" của phương án A đã gỡ.
- Còn mở:
  - kiểm lại `flatbuffers` và `packaging` khi dựng với mã engine thật;
  - VC++ DLL đặt ở gốc `_internal` có xung đột với phép kiểm "VC++ thống nhất" của P-007 không;
  - chưa thử trên máy sạch, chưa thử trên máy yếu.

## S-024: PASS (mô phỏng). Kết quả **đổi cách hiểu về A2**
- **Chấp nhận** nguồn chữ S dựng lại từ các lần chữ tạm liên tiếp: bản chép hàm của engine được test khớp trên 300 cặp, và số nền với trần ngoại tuyến tái hiện đúng S-022.
- **F1 khi chạy trực tiếp chỉ khoảng 0,57–0,58** (nền 0,413, trần ngoại tuyến 0,785). **Precision thấp (0,42), recall cao (0,90).**
- **Nguyên nhân là quy tắc chốt khi lặng, không phải mô hình.** Từ đầu của đoạn sau luôn vào sổ muộn hơn 1,2 s sau chỗ hết tiếng nói. Vì vậy Y ≤ 1000 ms lần nào cũng hết hạn trước, và câu bị chốt ở **mọi** chỗ VAD cắt. Tiếng Việt vì thế vẫn vụn (F1 0,38).
- **Thử thêm ngoài lưới:** nâng Y lên 2000–5000 ms thì F1 tăng (S: 0,661 ở 2000 ms; F: 0,689 ở 5000 ms), nhưng câu có lặng phải đợi đúng Y. Cách này không dùng được.
- **Độ trễ khi nói liền:**
  - nguồn S: p50 1,95–3,6 s, p95 5,25–6,4 s;
  - nguồn F: p50 4,3–4,9 s, p95 9,4–10,9 s, bị chặn bởi `max_segment_ms` 9 s.
  - p95 **cao hơn trần 3,5 s** Orchestrator từng đề xuất.
- **Thời gian chạy mô hình: đã giải thích được chênh lệch.** Máy yên: p50 70 ms, p95 110 ms. Khi tiến trình chạy trên **lõi E** (i5-12450HX có 4 lõi P + 4 lõi E): p95 302–335 ms. Tải nền nặng: p95 khoảng 210 ms. Đây là **phát hiện cho sản phẩm**: trên CPU lai (hybrid), nếu Windows xếp engine vào lõi E thì mọi mô hình đều chậm khoảng 2,6×. Liên quan `cross_cutting/process_qos`.
- 3 làn song song: p95 khoảng 130 ms, dùng khoảng 2,9 lõi. Gọi mô hình khoảng 1 lần/s mỗi làn (nguồn S), tức khoảng 7 % một lõi.

## Hệ quả
Quy tắc lặng của E-025 phải sửa thành **lặng có mô hình xác nhận**: ở chỗ lặng, chỉ chốt khi mô hình đặt dấu kết câu ở cuối sổ; nếu không thì đợi thêm từ, có giới hạn trên. Mô phỏng lại rất rẻ (S-024b) **trước khi** khóa A2.

## S-024b: PASS, 22/11/2026
- Quy tắc "lặng có mô hình xác nhận" nâng precision lên. Kết quả tốt nhất với nguồn S: F1 gộp **0,72** (vi 0,667) ở K = 3, θ = 0,9, Y_max = 5000. Trần ngoại tuyến là 0,785.
- **Nguồn S tốt hơn F rõ rệt** về độ trễ khi nói liền (p50 khoảng 2–2,8 s, so với 4,3–4,9 s của F). Vì vậy **bỏ giai đoạn A.1 (nguồn F)**; A2 làm thẳng với nguồn chữ tạm ổn định.
- **Đuôi độ trễ khi nói liền vẫn còn: p95 khoảng 5,4–6,4 s** ở mọi cấu hình. Đuôi này do chữ tạm ổn định đến muộn, không phải do mô hình.
- **Lưu ý:**
  - độ trễ chưa tính thời gian chạy mô hình (+70–110 ms);
  - xác suất của mô hình chưa hiệu chỉnh;
  - dữ liệu là âm thanh dựng lại;
  - `max_segment_ms` chưa được hạ.
- Bản báo cáo đã sinh còn một chuỗi chữ cũ có cụm `v5test`. Agent đã sửa trong mã nhưng không sinh lại báo cáo. Không có dữ liệu `v5test` nào bị đọc. Chấp nhận.
