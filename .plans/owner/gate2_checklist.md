# Phiếu Cổng chặng 2 — thử trên máy công ty (bản nháp 1, 31/10/2026)

Soạn: Orchestrator. Dùng sau khi P-001a xong và có file `LiveTranslate-portable-*.zip`. Căn cứ: roadmap Cổng chặng 2; tài liệu 03 Bảng 6.1 (W1-W4, 5, 6, 9); tài liệu 02 Bảng 7.2.
**Phần nào chưa làm được ghi thẳng là "chưa kiểm"; không ghi "đạt" cho thứ chưa đo.**

## 0. Chuẩn bị (ở nhà, trước khi mang đi)

1. Từ máy phát triển: file zip portable; thư mục các gói mô hình dạng zip (Silero VAD, Zipformer-vi, Parakeet, envit5); vài đoạn `.wav` thử (xem mục 3).
2. Cấp quyền chạy `.exe` cho thư mục thử trên máy công ty (loại trừ Defender/AVG nếu cần). **Không tắt** diệt virus của cả máy; chỉ loại trừ thư mục thử.
3. Quyền micro của Windows bật cho "ứng dụng desktop". Có sẵn một tai nghe/micro USB (không dùng micro phòng họp xa).
4. Máy rảnh ít nhất 90 phút, không ai dùng. Ghi lại: giờ bắt đầu, phòng yên hay ồn, cắm sạc hay pin.

## 1. Ghi cấu hình máy (làm đầu tiên, 5 phút)

Giải nén zip vào thư mục bất kỳ (nên thử một nơi có dấu cách). Chạy `import_packs.cmd`, rồi `run_web.cmd`. Mở màn hình "Kiểm tra máy" và chụp ảnh phần phần cứng. Ghi: CPU, số nhân/luồng, RAM và số thanh, ổ đĩa, Windows bản nào.
→ Dán cho Orchestrator. Đây là căn cứ để xác nhận máy có đúng "mức tối thiểu" (4 nhân, 8 GB, AVX2) hay không.

## 2. Đo máy (3 lần, mỗi lần ~90 giây)

Bấm "Đo lại máy" 3 lần, mỗi lần đợi ra kết quả, **không đụng chuột, không mở gì khác**, cmd để cạnh trình duyệt.
Ghi mỗi lần: mức máy, thời gian chốt câu, thời gian dịch, hệ số nhận dạng (chụp ảnh).
Đạt tham chiếu (Bảng 7.2, mức tối thiểu): chốt câu ≤ 1500 ms, dịch ≤ 500 ms. Nếu mức máy ra `below_minimum` hoặc `minimum` thì **đó là kết quả thật**, không phải lỗi; ghi nguyên.

## 3. Phiên thật với micro (đầu-cuối)

Đeo tai nghe/micro USB. Chọn micro đúng trong giao diện. Mỗi chiều 5 phút:
- vi→en: đọc 10 câu tiếng Việt (có thể lấy từ kịch bản D-1a).
- en→vi: đọc 10 câu tiếng Anh.
Ghi cảm nhận: chữ tạm hiện kịp chưa, phụ đề dịch trễ bao lâu (đếm "một, hai, ba"), có câu nào mất không. Chụp ảnh màn hình khi có phụ đề.
**Sau phiên, copy cả thư mục `data\logs` về nhà.** Ba đại lượng độ trễ tính từ nhật ký này (xem mục 7).

## 4. W1-W4 (tài liệu 03 Bảng 6.1)

| # | Việc | Cách làm | Kết quả (điền) |
|---|---|---|---|
| W1 | Khởi động web từ zip | Giải nén vào thư mục mới, chạy đúng `run_web.cmd`, không làm gì thêm | Trình duyệt tự mở? phụ đề hiện khi nói? lỗi thiếu thư viện? |
| W2 | Bảo vệ máy chủ cục bộ | Mở một trang web bất kỳ (ví dụ trang tin) trong cùng trình duyệt, mở Console (F12). Gõ `fetch("http://127.0.0.1:<CỔNG>/settings")` với `<CỔNG>` đọc từ dòng `listening:` ở cmd | Bị từ chối (lỗi mạng/401)? Không có thay đổi gì trên engine? |
| W3 | Tải lại trang, hai thẻ | Giữa phiên: F5; mở thẻ giao diện thứ hai; đóng thẻ đầu | Thẻ mới thấy phiên đang chạy? hai thẻ cùng nhận phụ đề? mất câu đã chốt? |
| W4 | Hai trình duyệt | Chạy phiên ngắn trên Edge, rồi trên Chrome | Hiển thị đúng? lỗi đỏ trong Console? |

## 5. Nếu còn thời gian (thuộc Cổng chặng 3, nhưng rẻ khi đã có máy)

- Tắt quyền micro của Windows cho ứng dụng desktop, vào phiên: giao diện có báo trong 3 giây và dẫn tới đúng trang cài đặt không? (Bảng 6.1 số 5)
- Rút micro USB giữa phiên rồi cắm lại: có báo rõ và tự thu lại? (số 6)
- Nhập một gói zip bị cắt cụt: bị từ chối? (số 9)

## 6. Bộ nhớ

Trong lúc chạy phiên (mục 3), mở Task Manager → Chi tiết, chụp dòng `engine.exe`: "Bộ nhớ (private working set)" ở: ngay sau khởi động; sau đo máy; giữa phiên; cuối phiên. Ngưỡng tham chiếu mức tối thiểu: ≤ 2 GB.

## 7. Việc còn thiếu (Orchestrator biết, bạn chưa cần làm)

**Công cụ tính độ trễ đã có (S-005, audit 31/10: Đạt).** Về nhà, chạy: `py -3.11 scripts\log_tools\latency_from_log.py <thư_mục_data\logs_mang_về>` (chi tiết ở `scripts\log_tools\README.md`). Hai điều cần nhớ ở máy thử: (1) mỗi phiên nói **ít nhất 20 câu chốt** (n < 20 thì p95 chỉ là giá trị lớn nhất, nhãn đạt / không đạt kém tin cậy); (2) nhật ký **không ghi chiều dịch**, nên bạn **ghi tay** chiều dịch và giờ bắt đầu của từng phiên vào giấy để ghép với kết quả. Bộ nhớ không nằm trong nhật ký, đo bằng Task Manager như mục trên.

## 8. Mang về

Ảnh chụp (mục 1, 2, 3, 6), thư mục `data\logs`, bảng W1-W4 đã điền, ghi chú môi trường (mục 0). Gửi Orchestrator; Orchestrator đọc nhật ký và ghi kết quả vào audit.
