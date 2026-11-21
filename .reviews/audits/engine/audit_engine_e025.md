# Audit E-025 (thiết kế A2, chỉ thiết kế), 21/11/2026

**Kết luận: PASS.** Không sửa mã sản phẩm. Hai venv tạm nằm ngoài kho (`E:\LiveTranslate_work\e025_ort_venv*`), xóa được.

## Điểm mạnh
- Vẽ lại luồng thật, mỗi điểm đều có dẫn chứng tệp:dòng.
- Tìm được ràng buộc quyết định: `segment_id` do `recognize_speech` cấp, không có điểm giao tiếp nào để nơi khác xin số. Đây là lý do chọn phương án A.
- Đo thật kích thước onnxruntime và tokenizers (+67,4 MB). Kiểm được xung đột `onnxruntime.dll` hai bản trong một tiến trình (chạy được, nhưng chưa kiểm trong gói PyInstaller).
- Khớp FLEURS↔FLORES 100 % theo chữ trên bộ dev.
- Phát hiện ngoài plan, có giá trị:
  - dấu "." cuối đoạn của ASR là do `normalize_text` thêm vào, không phải do mô hình đặt;
  - ui kiểm `pack_kind` và `engine_type` rất chặt, nên phải có phiên ui **trước** khi bộ cài mang gói `punct`.

## Những gì Orchestrator phải nêu với chủ dự án (agent đã ghi, nhưng chưa nhấn đủ)

1. **Đánh đổi độ trễ lớn.** Với lời nói liền, câu chỉ chốt sau từ cuối khoảng **2,7–4,5 s** khi dùng nguồn chữ tạm ổn định (A.2). Nếu nguồn chỉ là câu chốt ASR (A.1) thì tới **9 s + K/v**. Khi có lặng thì gần như hôm nay (+0,1–0,25 s). Bản dịch đợi câu chốt, nên cũng trễ theo. Khóa A2 phải có trần độ trễ do chủ dự án chọn.
2. **A.1 một mình không sửa được chỗ cắt 8 s** khi nói liền: nó chỉ đặt ranh giới đúng chỗ nhưng chốt muộn. A.1 hữu ích cho tiếng Việt (gộp các mảnh bị cắt vụn) và để đo F1. Muốn phụ đề kịp thời thì cần A.2, hoặc hạ `max_segment_ms` (có rủi ro ASR mất ngữ cảnh). Cả hai đều phải đưa vào lưới đo.
3. **Thời gian chạy mô hình đo lại p95 204–241 ms ở cửa sổ 64 từ, gần gấp đôi số S-022 (107 ms).** Chưa giải thích được. Khóa A1 (P5 ≤ 150 ms) đã đạt với số S-022, nên cần làm rõ trước khi khóa A2: số luồng, tùy chọn phiên chạy, tải nền. Nếu số thật là khoảng 220 ms thì A1-P5 **trượt**.
4. **Hợp đồng 2.6.0 thêm trường `punct_pack` vào `recognition_begin` và `pack_route`**, là các kiểu nội bộ engine đang có sẵn. Thêm trường vào kiểu đã có là đổi hình dạng. Theo quy ước 4 (bên nhận từ chối trường thừa), thay đổi này chỉ an toàn khi bên gửi và bên nhận cùng nằm trong engine và cập nhật cùng lúc. Phải ghi rõ trong changelog là "đổi có phối hợp trong một layer". Chủ dự án duyệt.
5. **Thứ tự rủi ro:** việc có thể làm hỏng cả phương án (hai `onnxruntime.dll` trong gói PyInstaller) nên được kiểm **đầu tiên** bằng một phiên đóng gói thử nhỏ. Không để đến cuối.
