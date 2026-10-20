# Tài liệu Tổng quan: Live Translate

Phiên bản 1.0 · Mốc dữ liệu 19/10/2026 · Thay thế toàn bộ bản 0.2

Đọc theo thứ tự: Tổng quan, Kỹ thuật, Quy trình. Tài liệu này nói công cụ là gì và vì sao làm; lựa chọn công nghệ nằm trong tài liệu Kỹ thuật; cách kiểm chứng và lịch làm việc nằm trong tài liệu Quy trình.

---

## Phần 1. Vấn đề và ý tưởng

### 1.1. Vấn đề

Trong các cuộc họp có người nói tiếng Việt và người nói tiếng Anh, rào cản ngôn ngữ làm chậm công việc. Hai cách xử lý thường gặp là thuê phiên dịch hoặc mua công cụ dịch thương mại. Cả hai đều tốn kém, và công cụ thương mại thường gửi âm thanh cuộc họp lên máy chủ của bên thứ ba.

### 1.2. Ý tưởng

Tự xây một công cụ dịch phụ đề trực tiếp, dùng nội bộ, không bán. Công cụ nghe người đang nói qua micro, chuyển lời nói thành chữ, dịch sang ngôn ngữ còn lại và hiện hai dòng phụ đề trên màn hình. Mọi xử lý diễn ra ngay trên máy tính, không gửi âm thanh hay chữ ra ngoài.

Điểm khác với bản thiết kế trước: công cụ không chỉ chạy trên một máy mạnh của người phát triển. Nó được đóng gói thành bộ cài, cài lên các máy văn phòng thông thường không có card đồ họa rời, và vẫn chạy ổn định.

---

## Phần 2. Mục tiêu

**Mục tiêu**

- Một bộ cài Windows mà nhân viên văn phòng tự cài được, không cần quyền quản trị, không cần mạng.
- Chạy được trên máy văn phòng phổ biến hiện nay, chỉ dùng CPU.
- Phụ đề theo kịp người nói và đủ đúng để theo dõi cuộc họp.
- Ngôn ngữ là thành phần lắp thêm, gỡ ra được; bắt đầu với tiếng Việt và tiếng Anh.
- Có số đo về chất lượng, tốc độ và độ ổn định trên máy thật, không chỉ trên máy phát triển.

**Câu hỏi cần trả lời**

| STT | Câu hỏi |
|---|---|
| 1 | Công cụ có cài được lên máy văn phòng khác và chạy ngay không? |
| 2 | Phụ đề có theo kịp người nói trên máy văn phòng không? |
| 3 | Lời nói có được chép lại và dịch đủ đúng, kể cả thuật ngữ chuyên ngành không? |
| 4 | Phụ đề có dễ đọc, ít nhấp nháy và không tự hiện khi không ai nói không? |
| 5 | Công cụ có chạy ổn định suốt một buổi họp dài không? |
| 6 | Thêm, gỡ một ngôn ngữ có dễ như thiết kế không? |

Giá trị cần đạt cho từng câu hỏi nằm ở tài liệu Kỹ thuật (Bảng 7.2); cách đo nằm ở tài liệu Quy trình.

---

## Phần 3. Cách làm

### 3.1. Sơ đồ tổng quát

Công cụ chia thành các bước, mỗi bước làm một việc. Âm thanh đi một chiều từ micro tới màn hình. Mọi bước đều ghi nhật ký để đo.

```mermaid
flowchart LR
    A["Micro"] --> B["Lọc tiếng nói<br/>(biết khi nào có người nói,<br/>khi nào dứt câu)"]
    B --> C["Chuyển thành chữ"]
    C --> D["Chốt kết quả<br/>(chữ nào đã ổn định)"]
    D --> E["Dịch<br/>(theo bộ thuật ngữ)"]
    D --> F["Cửa sổ phụ đề<br/>(chữ gốc và bản dịch)"]
    E --> F
    G["Gói ngôn ngữ"] -.-> C
    G -.-> E
    B -.-> L["Nhật ký"]
    C -.-> L
    E -.-> L
    F -.-> L
```

Đường liền là luồng dữ liệu. Đường đứt là nạp mô hình từ gói ngôn ngữ và ghi nhật ký.

### 3.2. Ba phần của hệ thống

| Phần | Làm gì | Người dùng có thấy không |
|---|---|---|
| Lõi xử lý | Thu âm, nhận dạng, dịch, quản lý gói ngôn ngữ, kiểm tra máy | Không, chạy ngầm trong ứng dụng |
| Giao diện | Cửa sổ phụ đề, cài đặt, quản lý gói ngôn ngữ | Có |
| Công cụ đo | Phát lại dữ liệu thử và tính điểm chất lượng, độ trễ | Không, chỉ dùng khi phát triển, không có trong bộ cài |

### 3.3. Phạm vi

**Bảng 3.1. Phạm vi của phiên bản này**

| Công cụ được thiết kế để | Công cụ chưa được thiết kế để |
|---|---|
| Chạy trên Windows 10 và Windows 11 | Chạy trên điện thoại, macOS, Linux (hướng mở rộng sau) |
| Chạy chỉ bằng CPU trên máy văn phòng | Tận dụng card đồ họa để chạy nhanh hơn |
| Nghe từ một micro, mỗi lượt một người nói | Nghe âm thanh từ Zoom, Teams; nhiều micro; phân biệt ai đang nói |
| Dịch hai chiều Anh và Việt, người dùng chọn chiều | Tự nhận biết ngôn ngữ, người nói đổi ngôn ngữ giữa câu |
| Thêm ngôn ngữ bằng gói ngôn ngữ | Ngôn ngữ thứ ba trong bản phát hành đầu |
| Dùng nội bộ, không bán | Bán hoặc cung cấp như dịch vụ |

**Chưa cam kết chất lượng tuyệt đối.** Công cụ có thể sai, nhất là với tên riêng, con số và thuật ngữ hiếm. Nội dung quan trọng cần được người tham gia kiểm tra lại.

### 3.4. Máy mục tiêu

Máy văn phòng mua mới trong 3 đến 4 năm gần đây ở Việt Nam thường có CPU 4 đến 6 nhân, 8 đến 16 GB RAM, ổ SSD. Công cụ nhắm vào nhóm máy này:

| Mức | Cấu hình | Kỳ vọng |
|---|---|---|
| Tối thiểu | CPU 4 nhân, 8 GB RAM, ổ SSD, Windows 10 hoặc 11 | Chạy được, bản dịch hiện trong khoảng 3 giây sau khi người nói dứt câu |
| Khuyến nghị | CPU 6 nhân đời mới, 16 GB RAM | Chạy mượt hơn, bản dịch hiện trong khoảng 2 giây |

Máy yếu hơn mức tối thiểu (CPU 2 nhân, 4 GB RAM, ổ cứng HDD) không được hỗ trợ chính thức. Khi khởi động lần đầu, công cụ tự kiểm tra máy và chọn chế độ chạy phù hợp.

### 3.5. Công nghệ, nói ngắn gọn

Công nghệ được chọn theo năm nguyên tắc: còn được phát triển trong 1 đến 3 năm gần đây; chạy đủ nhanh trên CPU văn phòng; có bản cài sẵn cho Windows; đã có người dùng thực tế ngoài dự án; giấy phép cho phép dùng miễn phí trong doanh nghiệp. Danh sách cụ thể, lý do và phương án thay thế nằm trong tài liệu Kỹ thuật.

---

## Phần 4. Các yếu tố ảnh hưởng đến kết quả

**Bảng 4.1. Yếu tố ảnh hưởng, chia theo mức kiểm soát**

| Mức kiểm soát | Yếu tố |
|---|---|
| Kiểm soát được | Lựa chọn mô hình và cấu hình; số nhân CPU dành cho từng bước; dữ liệu thử; số lần lặp lại mỗi phép đo |
| Khó kiểm soát | Cấu hình máy của người dùng; các ứng dụng khác đang chạy cùng lúc; loại micro và khoảng cách tới micro; tiếng ồn trong phòng; tốc độ nói, giọng vùng miền, thói quen chêm tiếng Anh |
| Không kiểm soát được | Bản cập nhật của Windows và thư viện bên thứ ba; chính sách bảo mật của từng doanh nghiệp (chặn cài phần mềm, tắt quyền micro, chặn mạng); tên riêng và thuật ngữ mới chưa có trong bộ thuật ngữ |
| Dễ bị bỏ qua | Máy chỉ có một thanh RAM chạy chậm hơn đáng kể dù CPU mạnh; phần mềm diệt virus có thể chặn chương trình chưa ký số; số đo trên máy phát triển mạnh không đại diện cho máy văn phòng; người vừa phát triển vừa tự đánh giá dễ đánh giá cao hơn thực tế |

---

## Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Phụ đề tạm | Chữ hiện ra khi người nói chưa nói xong, có thể thay đổi |
| Phụ đề chốt | Chữ đã ổn định, không thay đổi nữa |
| Độ trễ | Thời gian từ lúc người nói dứt câu đến lúc phụ đề hiện ra |
| Gói ngôn ngữ | Bộ tệp mô hình của một ngôn ngữ hoặc một chiều dịch, lắp thêm hoặc gỡ ra khỏi công cụ mà không sửa code |
| Bộ thuật ngữ | Danh sách từ chuyên ngành kèm cách dịch đã định, để công cụ dịch đúng và thống nhất |
