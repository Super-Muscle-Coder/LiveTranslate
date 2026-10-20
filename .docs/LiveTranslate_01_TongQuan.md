# Tài liệu Tổng quan: Live Translate

Phiên bản 1.1 · 20/10/2026 · Thay thế bản 1.0 (mở rộng phạm vi ứng dụng, ưu tiên chạy trên web trước khi đóng gói)

Đọc theo thứ tự: Tổng quan, Kỹ thuật, Quy trình, Phân rã workflow. Tài liệu này nói công cụ là gì và vì sao làm; lựa chọn công nghệ nằm trong tài liệu Kỹ thuật; cách kiểm chứng và lịch làm việc nằm trong tài liệu Quy trình.

---

## Phần 1. Vấn đề và ý tưởng

### 1.1. Vấn đề

Lời nói là dạng thông tin phổ biến nhất nhưng cũng khó tiếp cận nhất khi người nghe không hiểu ngôn ngữ của người nói, nghe không rõ, hoặc cần đọc lại. Tình huống này xuất hiện ở khắp nơi: lớp học và bài giảng, buổi thuyết trình và hội thảo, cuộc họp, cuộc gọi video, buổi phát trực tiếp, cuộc trò chuyện giữa hai người khác ngôn ngữ, người khiếm thính cần phụ đề cùng ngôn ngữ.

Các cách xử lý hiện có đều có giá: phiên dịch viên tốn kém và không phải lúc nào cũng có; dịch vụ phụ đề và dịch trên đám mây tính phí theo phút và phải gửi âm thanh lên máy chủ của bên thứ ba, điều nhiều người và nhiều tổ chức không chấp nhận được; các công cụ chạy trên máy thường đòi card đồ họa mạnh.

### 1.2. Ý tưởng

Một công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy tính của người dùng. Công cụ nghe lời nói, chuyển thành chữ, dịch sang ngôn ngữ người dùng chọn (hoặc giữ nguyên ngôn ngữ nếu chỉ cần phụ đề), và hiện phụ đề ngay khi người nói đang nói. Không gửi âm thanh hay chữ ra ngoài, không cần mạng khi chạy, không cần card đồ họa.

Công cụ được thiết kế như một **khối lõi dùng chung**, không gắn với một tình huống cụ thể: lõi xử lý giọng nói chạy như một dịch vụ cục bộ trên máy, còn giao diện hiển thị là trang web nói chuyện với dịch vụ đó. Nhờ vậy cùng một lõi phục vụ được nhiều cách hiển thị (cửa sổ phụ đề, màn hình thứ hai, lớp phủ trên phần mềm phát trực tiếp) và nhiều cặp ngôn ngữ (lắp thêm bằng gói ngôn ngữ).

---

## Phần 2. Mục tiêu

**Mục tiêu**

- Phụ đề và bản dịch theo kịp người nói, chạy chỉ bằng CPU trên máy tính phổ thông hiện nay.
- Ngôn ngữ là thành phần lắp thêm, gỡ ra được; bắt đầu với tiếng Việt và tiếng Anh.
- Một lõi xử lý dùng chung, giao diện tách rời; chạy được ngay trên trình duyệt trong quá trình phát triển, sau cùng đóng gói thành ứng dụng cài đặt không cần quyền quản trị, không cần mạng.
- Có số đo về chất lượng, tốc độ và độ ổn định trên máy thật, không chỉ trên máy phát triển.

**Câu hỏi cần trả lời**

| STT | Câu hỏi |
|---|---|
| 1 | Công cụ có chạy được ngay trên một máy khác (trước tiên qua trình duyệt, sau cùng bằng bộ cài) không? |
| 2 | Phụ đề có theo kịp người nói trên máy phổ thông không? |
| 3 | Lời nói có được chép lại và dịch đủ đúng, kể cả thuật ngữ chuyên ngành không? |
| 4 | Phụ đề có dễ đọc, ít nhấp nháy và không tự hiện khi không ai nói không? |
| 5 | Công cụ có chạy ổn định trong nhiều giờ liền không? |
| 6 | Thêm, gỡ một ngôn ngữ có dễ như thiết kế không? |

Giá trị cần đạt cho từng câu hỏi nằm ở tài liệu Kỹ thuật (Bảng 7.2); cách đo nằm ở tài liệu Quy trình.

---

## Phần 3. Cách làm

### 3.1. Sơ đồ tổng quát

Công cụ chia thành các bước, mỗi bước làm một việc. Âm thanh đi một chiều từ nguồn âm thanh tới màn hình. Mọi bước đều ghi nhật ký để đo.

```mermaid
flowchart LR
    A["Nguồn âm thanh<br/>(micro)"] --> B["Lọc tiếng nói<br/>(biết khi nào có người nói,<br/>khi nào dứt câu)"]
    B --> C["Chuyển thành chữ"]
    C --> D["Chốt kết quả<br/>(chữ nào đã ổn định)"]
    D --> E["Dịch<br/>(theo bộ thuật ngữ;<br/>bỏ qua nếu chỉ cần phụ đề)"]
    D --> F["Giao diện phụ đề<br/>(chữ gốc và bản dịch)"]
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
| Lõi xử lý (engine) | Thu âm, nhận dạng, dịch, quản lý gói ngôn ngữ, kiểm tra máy; chạy như một dịch vụ cục bộ chỉ mở cho chính máy | Không trực tiếp |
| Giao diện (ui) | Trang web hiển thị phụ đề, cài đặt, quản lý gói ngôn ngữ, kiểm tra máy. Mở bằng trình duyệt; ở bước cuối được đặt trong cửa sổ ứng dụng riêng | Có |
| Công cụ đo (bench) | Phát lại dữ liệu thử và tính điểm chất lượng, độ trễ; tạo gói ngôn ngữ | Không, chỉ dùng khi phát triển |

### 3.3. Hai cách chạy, theo thứ tự phát triển

| Thứ tự | Cách chạy | Dành cho |
|---|---|---|
| 1 (làm trước) | **Chế độ web**: chạy lõi xử lý, công cụ tự mở giao diện trong trình duyệt mặc định | Phát triển, đo, dùng thử; máy đã có Python hoặc bản chạy trực tiếp |
| 2 (làm sau cùng) | **Chế độ ứng dụng**: bộ cài Windows, giao diện nằm trong cửa sổ riêng của ứng dụng | Người dùng cuối không rành kỹ thuật |

Hai chế độ dùng chung cùng một lõi xử lý và cùng một giao diện; chế độ ứng dụng chỉ thêm phần vỏ (cửa sổ, hộp thoại hệ điều hành, bộ cài).

### 3.4. Phạm vi

**Bảng 3.1. Phạm vi của phiên bản này**

| Công cụ được thiết kế để | Công cụ chưa được thiết kế để |
|---|---|
| Chạy trên Windows 10 và Windows 11 | Chạy trên điện thoại, macOS, Linux (hướng mở rộng sau; lõi đã chọn công nghệ có sẵn cho các nền tảng này) |
| Chạy chỉ bằng CPU trên máy tính phổ thông | Tận dụng card đồ họa để chạy nhanh hơn |
| Nghe từ một micro, mỗi lượt một người nói | Thu âm thanh hệ thống (tiếng phát từ ứng dụng khác), nhiều micro, phân biệt ai đang nói |
| Dịch hai chiều Anh và Việt, hoặc chỉ hiện phụ đề cùng ngôn ngữ; người dùng chọn chiều | Tự nhận biết ngôn ngữ, người nói đổi ngôn ngữ giữa câu |
| Hiển thị phụ đề cho một hoặc nhiều màn hình trên cùng máy (nhiều thẻ trình duyệt, lớp phủ) | Phát phụ đề qua mạng cho máy khác |
| Thêm ngôn ngữ bằng gói ngôn ngữ | Ngôn ngữ thứ ba trong bản phát hành đầu |
| Phát hành miễn phí, không thương mại; cá nhân và tổ chức đều được dùng | Bán hoặc cung cấp như dịch vụ trực tuyến |

**Chưa cam kết chất lượng tuyệt đối.** Công cụ có thể sai, nhất là với tên riêng, con số và thuật ngữ hiếm. Nội dung quan trọng cần được kiểm tra lại.

### 3.5. Ví dụ ứng dụng

Các ví dụ dưới đây minh họa độ rộng của công cụ; không ví dụ nào là bài toán riêng mà thiết kế phải chiều theo.

| Tình huống | Cách dùng |
|---|---|
| Học tập: bài giảng, lớp học, khóa học bằng ngôn ngữ khác | Phụ đề dịch trên máy của người học, hoặc trên máy chiếu |
| Thuyết trình, hội thảo | Người nói bật công cụ, phụ đề dịch chiếu lên màn hình thứ hai |
| Cuộc họp, cuộc gọi | Phụ đề dịch của người nói tại chỗ |
| Trò chuyện trực tiếp giữa hai người khác ngôn ngữ | Đổi chiều dịch theo lượt nói |
| Hỗ trợ tiếp cận | Phụ đề cùng ngôn ngữ cho người khiếm thính hoặc nghe kém |
| Phát trực tiếp, quay video | Lớp phủ phụ đề trong phần mềm phát trực tiếp (trang phụ đề mở như một nguồn trình duyệt) |

### 3.6. Máy mục tiêu

Máy tính phổ thông mua mới trong 3 đến 4 năm gần đây ở Việt Nam, gồm máy văn phòng, máy học tập và laptop cá nhân, thường có CPU 4 đến 6 nhân, 8 đến 16 GB RAM, ổ SSD. Công cụ nhắm vào nhóm máy này:

| Mức | Cấu hình | Kỳ vọng |
|---|---|---|
| Tối thiểu | CPU 4 nhân, 8 GB RAM, ổ SSD, Windows 10 hoặc 11 | Chạy được, bản dịch hiện trong khoảng 3 giây sau khi người nói dứt câu |
| Khuyến nghị | CPU 6 nhân đời mới, 16 GB RAM | Chạy mượt hơn, bản dịch hiện trong khoảng 2 giây |

Máy yếu hơn mức tối thiểu (CPU 2 nhân, 4 GB RAM, ổ cứng HDD) không được hỗ trợ chính thức. Khi khởi động lần đầu, công cụ tự kiểm tra máy và chọn chế độ chạy phù hợp.

### 3.7. Công nghệ, nói ngắn gọn

Công nghệ được chọn theo năm nguyên tắc: còn được phát triển trong 1 đến 3 năm gần đây; chạy đủ nhanh trên CPU phổ thông; có bản cài sẵn cho Windows; đã có người dùng thực tế ngoài dự án; giấy phép cho phép cá nhân và tổ chức dùng miễn phí. Danh sách cụ thể, lý do và phương án thay thế nằm trong tài liệu Kỹ thuật.

---

## Phần 4. Các yếu tố ảnh hưởng đến kết quả

**Bảng 4.1. Yếu tố ảnh hưởng, chia theo mức kiểm soát**

| Mức kiểm soát | Yếu tố |
|---|---|
| Kiểm soát được | Lựa chọn mô hình và cấu hình; số nhân CPU dành cho từng bước; dữ liệu thử; số lần lặp lại mỗi phép đo |
| Khó kiểm soát | Cấu hình máy của người dùng; các ứng dụng khác đang chạy cùng lúc; loại micro và khoảng cách tới micro; tiếng ồn và tiếng vang của nơi nói; tốc độ nói, giọng vùng miền, thói quen chêm ngôn ngữ khác |
| Không kiểm soát được | Bản cập nhật của Windows, trình duyệt và thư viện bên thứ ba; chính sách bảo mật của máy (chặn cài phần mềm, tắt quyền micro, chặn mạng); tên riêng và thuật ngữ mới chưa có trong bộ thuật ngữ |
| Dễ bị bỏ qua | Máy chỉ có một thanh RAM chạy chậm hơn đáng kể dù CPU mạnh; phần mềm diệt virus có thể chặn chương trình chưa ký số; số đo trên máy phát triển mạnh không đại diện cho máy phổ thông; người vừa phát triển vừa tự đánh giá dễ đánh giá cao hơn thực tế |

---

## Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| Phụ đề tạm | Chữ hiện ra khi người nói chưa nói xong, có thể thay đổi |
| Phụ đề chốt | Chữ đã ổn định, không thay đổi nữa |
| Độ trễ | Thời gian từ lúc người nói dứt câu đến lúc phụ đề hiện ra |
| Gói ngôn ngữ | Bộ tệp mô hình của một ngôn ngữ hoặc một chiều dịch, lắp thêm hoặc gỡ ra khỏi công cụ mà không sửa code |
| Bộ thuật ngữ | Danh sách từ chuyên ngành kèm cách dịch đã định, để công cụ dịch đúng và thống nhất |
| Chế độ web | Lõi xử lý chạy trên máy, giao diện mở trong trình duyệt |
| Chế độ ứng dụng | Lõi xử lý và giao diện được đóng gói thành ứng dụng Windows có bộ cài |
