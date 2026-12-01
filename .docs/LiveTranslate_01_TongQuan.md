# Tài liệu Tổng quan: Live Translate

Bổ sung 13/11/2026: Phần 6 (v3); bổ sung 30/11/2026: Phần 7 (v4 và v5, bản 5.0.0). · Phiên bản 2.0 · 04/11/2026 · Thay thế bản 1.1. Bản 2.0 ghi lại sản phẩm sau khi giao 1.0.0 cho người dùng thật: một phiên có nhiều làn ngôn ngữ (hội thoại), giao diện có ngôn ngữ chọn được, và những điều đã gỡ hoặc đổi ở v1 (cửa sổ phụ đề riêng, màn hình kiểm tra máy). Thiết kế dưới đây đi từ kịch bản sử dụng, không đi từ kỹ thuật.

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
| Giao diện (ui) | Trang web hiển thị phụ đề, cài đặt, quản lý gói ngôn ngữ, kiểm tra máy (5.0.0: menu chỉ còn Mở phiên và Cài đặt, xem Phần 7). Mở bằng trình duyệt; ở bước cuối được đặt trong cửa sổ ứng dụng riêng | Có |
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
| Nghe từ một micro, mỗi lúc một người nói; đổi người nói bằng một thao tác (làn) | Thu âm thanh hệ thống (tiếng phát từ ứng dụng khác), nhiều micro cùng lúc, phân biệt ai đang nói, nhiều người nói cùng lúc |
| Một chiều (nghe A, dịch sang B) hoặc hội thoại nhiều ngôn ngữ trong một phiên; hoặc chỉ hiện phụ đề cùng ngôn ngữ. Thiết kế cho N ngôn ngữ; bản 2.0 kiểm thật với hai (Anh, Việt) | Tự nhận biết ngôn ngữ, người nói đổi ngôn ngữ giữa câu; kiểm thật với ba ngôn ngữ trở lên (chưa có gói) |
| Hiển thị phụ đề trên giao diện chính; engine vẫn cho nhiều giao diện cùng nhận (nhiều thẻ trình duyệt) | Cửa sổ phụ đề riêng (đã gỡ ở v1.0.0 vì không đáng một tính năng); phát phụ đề qua mạng cho máy khác |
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
| Trò chuyện trực tiếp giữa hai hoặc nhiều người khác ngôn ngữ | Chọn tập ngôn ngữ một lần; đổi người nói bằng phím Space (mỗi làn một ngôn ngữ nghe) |
| Hỗ trợ tiếp cận | Phụ đề cùng ngôn ngữ cho người khiếm thính hoặc nghe kém |
| Phát trực tiếp, quay video | Dùng giao diện chính làm nguồn hiển thị; lớp phủ riêng không còn trong phạm vi |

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

---

## Phần 5. Hội thoại nhiều ngôn ngữ (bản 2.0)

### 5.1. Vấn đề bản 1.0.0 để lộ

Người dùng thật (ITM) chỉ ra điều thiết kế ban đầu bỏ sót: hai người đối diện nói hai ngôn ngữ phải **Dừng → đổi chiều → Bắt đầu** mỗi lượt (ba thao tác, cộng thời gian nạp mô hình lần đầu đổi chiều). Gốc của lỗi: tài liệu 01 mục 3.5 đã ghi tình huống "trò chuyện hai người, đổi chiều theo lượt nói" nhưng không ai đếm số thao tác của tình huống đó. Từ bản 2.0, mỗi tình huống chính có **kịch bản sử dụng kèm số thao tác tối đa** (mục 5.4), và là tiêu chí nghiệm thu.

### 5.2. Ý tưởng: một phiên, nhiều làn

- Một **làn** là một ngôn ngữ nghe cùng các ngôn ngữ đích. Một phiên có 1 đến N làn (N là hằng số có tên; bản 2.0 đặt 2).
- **Chế độ một chiều** là phiên một làn. **Chế độ hội thoại**: người dùng chỉ chọn tập ngôn ngữ tham gia; ứng dụng tự sinh làn (mỗi ngôn ngữ là một làn nghe, đích là các ngôn ngữ còn lại). Ví dụ ba ngôn ngữ Việt, Anh, Nga: làn Việt dịch ra Anh và Nga, làn Anh ra Việt và Nga, làn Nga ra Việt và Anh.
- Một micro, **một làn nghe tại một thời điểm**. Đổi làn bằng một phím (Space xoay vòng; phím số chọn thẳng) và không dừng phiên. Làn bị tạm dừng **chốt nốt câu đang dở** rồi mới yên.
- Mô hình **dùng chung**, không nạp bản sao theo làn. Làn thứ hai nạp ở nền; làn chưa sẵn sàng bị khóa kèm hiệu ứng chờ.
- Dòng thời gian chung, sắp theo thời điểm câu bắt đầu; mỗi người xem chọn **ngôn ngữ đọc**; "Sao chép toàn bộ" ra biên bản hội thoại theo ngôn ngữ đã chọn.

### 5.3. Giới hạn đã biết của bản 2.0

Chỉ có hai gói ngôn ngữ (Anh, Việt) nên chỉ kiểm thật hai làn; ba làn trở lên chỉ kiểm bằng adapter giả. Gói dịch hiện tại chỉ có vi↔en: ngôn ngữ thứ ba phải dịch qua tiếng Anh (chậm và kém chính xác hơn). Chỉ đo một giọng. Gói ngôn ngữ không tự cập nhật; cập nhật bằng nhập tệp gói. Không dùng dịch vụ đám mây (cam kết cốt lõi; đánh đổi: bộ cài lớn, cần RAM).

### 5.4. Kịch bản sử dụng và số thao tác tối đa

| Kịch bản | Thao tác tối đa | Tiêu chí |
|---|---|---|
| Bắt đầu nghe một chiều | Mở app → chọn nghe/đích → Bắt đầu | 3 |
| Bắt đầu hội thoại hai ngôn ngữ | Mở app → chọn hai ngôn ngữ → Bắt đầu | 3 (một lần chọn) |
| Đổi người nói | Một phím (Space) | 1 |
| Đọc lại cả phiên | Cuộn | 0 thao tác thêm |
| Sao chép biên bản | Một nút | 1 |
| Đổi ngôn ngữ giao diện | Cài đặt → chọn | 2 |
| Cập nhật gói ngôn ngữ | Cài đặt → Nâng cao → chọn tệp | 3 |

## Phần 6. Bản 3 — chất lượng dịch (bổ sung 13/11/2026)

- **Mục tiêu v3:** một trục duy nhất là chất lượng dịch vi↔en (phạm vi: `.plans/history/v3/v3_scope.md`). Thêm ngôn ngữ để v4.
- **Máy mục tiêu đổi (11/11, chủ dự án):** dự án là nghiên cứu, học tập, phi thương mại; máy đo chuẩn là máy của chủ dự án (Windows, i5-12450HX 8 nhân / 12 luồng, 32 GB, chỉ CPU, không cần mạng). Mục 3.6 (máy phổ thông 4-6 nhân) giữ để truy vết, **không còn là ràng buộc**.
- **Điều v3 thay đổi trong sản phẩm:** chỉ phía dịch. Lõi vẫn là envit5 (đã so với MADLAD-400-3B, NLLB-200 600M/1.3B và tra cứu tài liệu ngoài; không mô hình nào chạy CPU vừa nhanh vừa tốt hơn). Thêm hậu xử lý câu dịch (ghép dấu tiếng Anh, viết hoa đầu câu, dịch lại câu bị giữ nguyên) và khuyến nghị bộ thuật ngữ nhiều từ.
- **Điều v3 đo được:** trên chữ đúng, v3 không kém v2 và sửa đúng lỗi thuật ngữ, dấu câu; chưa đạt mức "tốt hơn rõ rệt" theo ngưỡng đã khóa trên bộ phát triển. Trên cả chuỗi lời nói, chất lượng mất chủ yếu ở nhận dạng tiếng Anh (một người Việt đọc): hướng cho v4.
- **Đã thử và bỏ:** dịch có ngữ cảnh câu trước (làm bản dịch kém đi với envit5).

## Phần 7. Bản 4 và bản 5: thêm ngôn ngữ, câu phụ đề trọn vẹn (bổ sung 30/11/2026)

Nguồn chi tiết: `.plans/roadmap_v4.md`, `.plans/roadmap_v5.md`, `.plans/v5/release_notes_5_0_0.md`, `.plans/v5/debt_5_0_final.md`.

- **Bản 4 (4.0.1, 19/11/2026):**
  - Thêm **tiếng Nga**: nhận dạng tiếng Nga; dịch en↔ru, vi↔ru qua tiếng Anh.
  - Một phiên có **tối đa 3 làn**.
  - Có mức chốt câu khuyến nghị cho tiếng Anh giọng Việt.
  - Giao diện được làm lại.
- **Bản 5 (5.0.0, giao ngày 30/11/2026):**
  - **Tiếng Đức** (nhận dạng; dịch trực tiếp en↔de cả hai chiều, de↔vi và de↔ru qua tiếng Anh), nâng tổng số lên 4 ngôn ngữ: Việt, Anh, Nga, Đức.
  - **Ghép câu theo nghĩa, có dấu câu**, bật mặc định: phụ đề hiện thành câu trọn, có dấu, thay vì chỉ ngắt ở chỗ lặng.
  - Giao diện **Sáng / Tối / Theo Windows**, có logo của sản phẩm.
  - Ở chế độ hội thoại, nếu đổi làn chậm khoảng 0,6 s sau khi người kia đã bắt đầu nói thì vẫn giữ được phần đầu câu.
  - Menu giao diện chỉ có hai trang: **Mở phiên** và **Cài đặt**. Kiểm tra máy chạy ngầm khi mở ứng dụng, không có màn hình. Trang Gói ngôn ngữ, Chẩn đoán và Kết nối có mã nhưng ẩn.
  - Bộ thuật ngữ vẫn chạy bên trong engine (bộ mặc định của gói, áp ở từng chặng dịch), nhưng người dùng không có chỗ để sửa.
- **Kịch bản sử dụng không đổi** so với Phần 5: mở phiên, chọn ngôn ngữ, bấm đổi làn khi đổi người nói. Thay đổi ở v4–v5 nằm trong chất lượng câu phụ đề và số ngôn ngữ; số thao tác giữ nguyên.
- **Giới hạn đã biết của 5.0.0:**
  - nói liền tiếng Anh thì chốt câu chậm;
  - nhận dạng tiếng Anh giọng Việt còn lỗi;
  - tiếng Đức mới kiểm với giọng nam;
  - đổi làn giữa câu thì làn cũ có thể hiện vài chữ sai;
  - bộ cài chưa ký số, nặng khoảng 2,2 GB.

  Danh sách đủ ở release notes.
- **Máy mục tiêu:** vẫn như Phần 6. Máy đo chuẩn là máy của chủ dự án. Hiệu năng trên máy tối thiểu (4–6 nhân, 8 GB) **chưa đo**. Ngày 30/11, chủ dự án quyết chỉ đo khi người dùng (ITM, các máy Lễ tân) phản hồi máy chạy không ổn.
