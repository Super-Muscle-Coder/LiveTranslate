# Audit phiên 013 — engine (E-009d: hạ tốc độ khi cửa sổ bị che)

Orchestrator · 30/10/2026 · Plan: `.plans/engine/session013_plan.md` · Đợt 10

**Kết luận: Đạt (dừng đúng plan).** Pha A không tái hiện được lỗi; agent dừng ở đúng điểm "Dừng và báo", không sửa engine, không tự thêm điều kiện. Lỗi của sản phẩm **chưa đóng**.

## 1. Tự kiểm lại

Từ `results/engine/e009d_runs.jsonl` (30 dòng, cắm sạc, 17:51-18:35):

| Điều kiện | Mức (5 lần) | Trung vị `decode_ms` en từng lần (ms) |
|---|---|---|
| W-V | 5 rec | 297-313 |
| W-O | 5 rec | 297-328 |
| W-M | 5 rec | 312-313 |
| C-V | 5 rec | 297-328 |
| C-O | 3 rec, 2 min | 312-343 |
| N | 5 rec | 297-328 |

Trùng số agent. Hai lần `minimum` ở C-O có `decode` bình thường: nhiễu gần ngưỡng (F3 của E-009c). Không lần nào gần 1000-1780 ms của phép thử tay.

## 2. Phát hiện

| # | Mức | Nội dung |
|---|---|---|
| F1 | **Quan trọng, đổi cách đọc E-009c** | `python.exe` của venv trên Windows là bộ chuyển tiếp, chạy thông dịch viên thật làm tiến trình con (`engine_pids`: hai PID cha-con). Công cụ E-009c đặt `no_throttling`, `high_priority`, `affinity4` lên **bộ chuyển tiếp**, không lên engine. Vậy 5 điều kiện của E-009c thực chất đều là mặc định, và hai lần `below_minimum` của điều kiện "high_priority" là **chậm xảy ra không có cửa sổ nào bị che**. Đây là bằng chứng cho H-D (đợt chậm theo thời điểm) |
| F2 | Quan trọng | Phép thử tay của chủ dự án lẫn hai biến: bố trí cửa sổ **và thời điểm** (chậm 15:37, 15:40, 16:03; nhanh 15:55-16:00; giáp ngưỡng 16:05). Một giờ đo tối nay không có đợt chậm nào. Chưa tách được "che cửa sổ" khỏi "đợt chậm theo thời điểm" |
| F3 | Vừa | Khác biệt còn lại giữa công cụ và phép thử tay: ở trước là **Edge phóng to đang hiện trang giao diện** (và lệnh đo gửi từ trang), không phải cửa sổ đen nhàn rỗi. Chưa thử |
| F4 | Vừa | `GetProcessInformation(ProcessPowerThrottling)` chỉ trả thiết lập đặt tường minh; `StateMask = 0` không chứng minh Windows không tự điều tiết |
| F5 | Tốt | Vỏ khởi động áp biện pháp **bên trong** tiến trình thật; tệp tạm chỉ chứa dòng `listening:` và bị xóa ngay; dọn sạch đã kiểm |

## 3. Việc kế tiếp

- Phép thử tay xen kẽ của chủ dự án (Orchestrator đọc nhật ký): tách "Edge phóng to ở trước" khỏi "thời điểm", và tách "trang giao diện đang vẽ" khỏi "ứng dụng nào ở trước".
- Tùy kết quả: bổ sung plan E-009d (Pha A' với Edge thật) hoặc chuyển trọng tâm sang H-D (đo dài, rải nhiều giờ, ghi trạng thái máy).
- Biện pháp M1 vẫn có thể áp **phòng ngừa** (rẻ, không hại), nhưng không được coi là đã sửa khi chưa có phép đo chứng minh.

## 4. Chưa kiểm

Bộ test engine (không có thay đổi mã engine ngoài ba công cụ trong `tests/`), phép cắn (không áp dụng).

## 5. Cập nhật 30/10 20:10 — phép thử tay của chủ dự án

Theo nhật ký `engine-20261030T120136Z-13960.jsonl` (Orchestrator tự đọc, trung vị `decode_ms` đoạn en theo ba lượt; mức máy):
- 19:06 Edge che: 1562 / 1516 / 1281, `below_minimum`. 19:18 cạnh nhau: 281 / 328 / 281, `recommended`. 19:29 Edge che + thẻ trống: 344 / 344 / 328, `recommended` (ngoại lệ). 19:41 Notepad che: 1813 / 1735 / 1641, `below_minimum`. 19:47 Edge che: 1407 / 1406 / 1375, `below_minimum`. 19:49 cạnh nhau: 296 / 328 / 297, `recommended`. Lặp lại lần 3 hai lần (19:54, 19:56): 1156-1469 và 1360-1406, cả hai `below_minimum`.
- **Cmd bị che chậm 6/7 lần; cạnh nhau nhanh 5/5**; Edge hay Notepad ở trước không khác nhau. Giả thuyết "đợt chậm theo thời điểm" yếu đi (lần 5 chậm, lần 6 cách 2 phút nhanh). F2, F3 đóng theo hướng "che cửa sổ"; công cụ của agent không tái hiện vì không ai thao tác máy lúc đo (Windows chỉ hạ tiến trình khi có ứng dụng khác thật sự được dùng ở trước; giả thuyết, chưa kiểm).
- **Biện pháp M1 chữa được** trong phép thử tay: sau `apply_m1.py` (Orchestrator viết, `.plans/owner/apply_m1.py`; đọc lại `ControlMask=1 StateMask=0` trên PID cha 10716 và PID con 13960), cmd bị che: 20:02, 20:04, 20:06 đều `recommended`, `decode` 297-313 ms (nhật ký), chốt câu 837-883 ms.
- Giữ kết luận mục đầu: **Đạt**, dừng đúng plan. Lỗi sản phẩm chưa đóng; sửa ở E-009e (`session014_plan.md`).
