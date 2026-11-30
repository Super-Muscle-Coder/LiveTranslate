# Tài liệu Quy trình triển khai: Live Translate

Bổ sung 13/11/2026: Phần 10 (quy trình v3); bổ sung 30/11/2026: Phần 11 (quy trình v4–v5); sửa 16/11/2026 bước 1 quy tắc 7.1 (giấy phép) theo rà soát wave 45; Phần 2-3 (lịch 11 tuần, máy phổ thông) là của v1, giữ để truy vết. · Phiên bản 1.1 · 20/10/2026 · Thay thế bản 1.0 (mở rộng phạm vi ứng dụng; chế độ web trước, đóng gói sau cùng)

Tài liệu này mô tả cách đi từ tài liệu Kỹ thuật tới một công cụ chạy được trên máy tính phổ thông, trước ở chế độ web, sau cùng bằng bộ cài: làm theo thứ tự nào, thử trên máy nào, đo bằng dữ liệu nào, đo ra sao, khi nào được đi tiếp và khi nào được phát hành. Các lựa chọn công nghệ và ngưỡng chốt nằm trong tài liệu Kỹ thuật; tài liệu này chỉ nói cách kiểm chứng chúng.

---

## Phần 1. Mục tiêu cần chứng minh

Sản phẩm được coi là đạt khi trả lời "có" cho sáu câu hỏi dưới đây, bằng số đo trên máy thử, không phải trên máy phát triển.

**Bảng 1.1. Câu hỏi và cách trả lời**

| STT | Câu hỏi | Trả lời bằng |
|---|---|---|
| 1 | Chạy được ngay trên máy khác: trước ở chế độ web, sau cùng bằng bộ cài không cần quyền admin, không cần mạng? | Phép kiểm tra W1 đến W4 (chế độ web) và phép kiểm tra cài đặt (chế độ ứng dụng) ở Phần 6 |
| 2 | Phụ đề có theo kịp người nói trên máy mức tối thiểu và mức khuyến nghị? | Ba đại lượng độ trễ ở mục 5.2, so với Bảng 7.2 của tài liệu Kỹ thuật |
| 3 | Lời nói được chép lại và dịch đủ đúng? | Tỷ lệ lỗi từ, điểm dịch tự động, điểm người chấm, tỷ lệ thuật ngữ đúng ở mục 5.3 và 5.4 |
| 4 | Phụ đề có dễ đọc, ít nhấp nháy, không tự sinh khi im lặng? | Độ nhấp nháy, quy ước hiển thị, bài thử im lặng ở mục 5.5 |
| 5 | Chạy liên tục nhiều giờ có ổn định? | Bài chạy liên tục ở Phần 6 |
| 6 | Thêm, gỡ ngôn ngữ có đúng như thiết kế? | Bài thử gói ngôn ngữ ở Phần 6 |

---

## Phần 2. Các chặng và lịch

### 2.1. Nguyên tắc chung

- Mỗi chặng kết thúc bằng một cổng: chỉ đi tiếp khi mọi điều kiện của cổng đạt, đo trên máy thử, có nhật ký đi kèm.
- Code của sản phẩm chỉ được viết sau khi hợp đồng của dự án (data_schema và api_contract) ở trạng thái đã duyệt.
- Mỗi phiên viết code do một phiên coding agent làm theo plan; sau mỗi phiên, Orchestrator kiểm lại bằng cách tự chạy lại phép đo, không dựa vào lời báo cáo của agent.
- Số đo chỉ có giá trị khi chạy ở chế độ chỉ dùng CPU và ghi đủ thông tin môi trường trong nhật ký.

### 2.2. Lịch 11 tuần

**Bảng 2.1. Các chặng**

| Tuần | Chặng | Việc chính | Cổng để đi tiếp |
|---|---|---|---|
| 1 đến 2 | Thiết kế và khảo sát | Soạn và duyệt hợp đồng; chuẩn bị bộ dữ liệu thử; khảo sát nhanh các mô hình mặc định và phương án thay thế trên ba máy thử bằng script đo riêng (không thuộc layer nào, không vào bộ cài); đối chiếu văn bản giấy phép gốc | Hợp đồng đã duyệt; mô hình mặc định cho từng mức máy đã chốt theo Phần 7; giấy phép mặc định đã đối chiếu |
| 3 đến 5 | Chuỗi xử lý | Engine: thu âm, VAD, nhận dạng, chốt kết quả, dấu câu, thuật ngữ, dịch, quản lý gói, nhật ký; chạy không giao diện bằng lệnh phát lại. Bench: tạo gói, phát lại dữ liệu, tính chỉ số. Một lần dựng thử PyInstaller (không phải sản phẩm) để biết sớm thư viện native nào khó đóng gói | Chạy đầu cuối bằng phát lại trên máy mức tối thiểu; thời gian chốt câu gốc và thời gian dịch (đo trong engine) đạt ngưỡng mức tối thiểu |
| 6 đến 7 | Ứng dụng web | Engine: máy chủ cục bộ, WebSocket, phục vụ trang giao diện, mở trình duyệt, kiểm tra mã phiên, Host và Origin. Giao diện: màn hình phụ đề, chọn micro và chiều dịch, nhập gói (tải tệp zip lên), cài đặt, thuật ngữ | Chạy đầu cuối với micro thật qua trình duyệt trên máy mức tối thiểu; ba đại lượng độ trễ (tính tới lúc giao diện vẽ) đạt ngưỡng mức tối thiểu; phép kiểm tra W1 đến W4 ở Bảng 6.1 đạt |
| 8 đến 9 | Độ bền | Kiểm tra máy và hiệu chuẩn; xử lý lỗi micro; xuất chẩn đoán; màn hình kiểm tra máy và giấy phép; tất cả ở chế độ web | Các phép kiểm tra 5 đến 8, 11 và 12 ở Bảng 6.1 đạt ở chế độ web; chạy liên tục 3 giờ đạt |
| 10 đến 11 | Đóng gói và phát hành | Cửa sổ pywebview và hộp thoại hệ điều hành; PyInstaller; bộ cài Inno Setup; thư viện Visual C++ đặt cạnh tệp chạy; WebView2; bản zip chạy trực tiếp; đo chất lượng cuối trên tập kiểm tra; tài liệu cài đặt có hình; điền Phần 9 | Các phép kiểm tra cài đặt 1 đến 4, 9 và 10 đạt trên Windows 10 và Windows 11 sạch; phép kiểm tra 5, 6, 11 chạy lại ở chế độ ứng dụng; bản phát hành qua toàn bộ Phần 8 |

### 2.3. Khi bị trễ

Nếu một cổng không đạt đúng hạn, cắt việc theo thứ tự dưới đây cho tới khi lịch khớp lại. Việc ở cột "không được cắt" giữ nguyên trong mọi trường hợp.

| Cắt trước (theo thứ tự) | Không được cắt |
|---|---|
| 1. Gói nhận dạng nhiều ngôn ngữ cho ngôn ngữ thứ ba | Chạy được trên máy sạch không cần quyền admin (bằng bộ cài, hoặc bằng bản zip chạy trực tiếp nếu bộ cài bị cắt) |
| 2. Chữ tạm trên máy mức tối thiểu (chỉ hiện câu đã chốt) | Kiểm tra micro và báo lỗi dễ hiểu |
| 3. Cấu hình riêng cho mức khuyến nghị (mọi máy dùng cấu hình mức tối thiểu) | Hiệu chuẩn chọn mức máy |
| 4. Bộ thuật ngữ do người dùng nhập (chỉ giữ bộ mặc định) | Màn hình giấy phép và tệp thông báo giấy phép |
| 5. Bộ cài Inno Setup (phát hành bản zip chạy trực tiếp thay thế) | Chạy liên tục 3 giờ |
| | Bảo vệ máy chủ cục bộ (mã phiên, Host, Origin) |

---

## Phần 3. Máy thử và môi trường thử

**Bảng 3.1. Máy thử**

| Máy | Thông số chính | Mức dự kiến | Mục đích |
|---|---|---|---|
| Máy để bàn i5-12400, một thanh RAM 8 GB | 6 nhân, 12 luồng, kênh đơn | Tối thiểu | Đại diện máy để bàn phổ thông bán chạy nhất; đo lại sau khi lắp thêm thanh RAM thứ hai để biết lợi ích của hai thanh |
| Laptop Ryzen 5 7530U | 6 nhân, 12 luồng | Khuyến nghị nếu có 16 GB, tối thiểu nếu 8 GB | Đại diện laptop phổ thông bán chạy |
| Laptop i3-1115G4 | 2 nhân, 4 luồng | Dưới mức tối thiểu | Xác định ranh giới: chạy được ở chế độ nhẹ nhất hay không |
| Máy ảo Windows 10 22H2 sạch | Chưa cài gì thêm | Không đo hiệu năng | Kiểm tra cài đặt |
| Máy ảo Windows 11 sạch, hoặc Windows Sandbox | Chưa cài gì thêm | Không đo hiệu năng | Kiểm tra cài đặt |

Nếu không có đủ ba máy thật, máy phát triển được dùng để giả lập bằng cách giới hạn số nhân CPU mà ứng dụng được dùng. Kết quả giả lập phải ghi rõ là giả lập và không thay thế được phép đo trên máy thật trước khi phát hành.

**Bảng 3.2. Điều kiện giữ cố định khi đo hiệu năng**

| Yếu tố | Quy định |
|---|---|
| Tải nền | Mở thêm một trình duyệt có 5 thẻ và một ứng dụng gọi video, đại diện cho tải nền thường gặp khi dùng công cụ |
| Giao diện khi đo (chế độ web) | Microsoft Edge bản hiện hành, đúng một thẻ giao diện ở phía trước; phép đo chỉ dùng xác nhận vẽ của thẻ đó |
| Nguồn điện | Đo hai lần: cắm sạc ở chế độ năng lượng mặc định, và chạy pin ở chế độ cân bằng |
| Nhiệt độ | Máy chạy không tải 10 phút trước khi đo; bỏ lượt chạy đầu tiên |
| Số lần chạy | Mỗi cấu hình chạy 3 lần; báo cáo giá trị giữa (trung vị) của các lần chạy và p95 trong từng lần |
| Âm thanh đầu vào | Phát lại tệp qua micro ảo để mọi lần chạy nhận cùng một âm thanh |
| Tài khoản | Một tài khoản Windows thường, có một tài khoản phụ tên có dấu tiếng Việt |
| Phiên bản | Phiên bản ứng dụng, thư viện và gói ngôn ngữ ghi trong nhật ký đầu phiên |

---

## Phần 4. Dữ liệu thử

### 4.1. Các bộ dữ liệu

**Bảng 4.1. Bộ dữ liệu**

| Bộ | Nội dung | Cách tạo | Đáp án | Dùng để đo |
|---|---|---|---|---|
| Câu theo kịch bản | Khoảng 100 câu tiếng Việt và 100 câu tiếng Anh, trải đều nhiều thể loại (hội thoại đời thường, giảng giải, thuyết trình, trao đổi công việc), từ 3 người nói trở lên | Người nói đọc kịch bản hư cấu, không chứa thông tin cá nhân hay thông tin thật của tổ chức nào | Chữ đúng (kịch bản đã nghe lại để sửa) và bản dịch đúng do người viết | Tỷ lệ lỗi từ, chất lượng dịch, độ trễ, độ nhấp nháy |
| Micro khác nhau | 30 câu mỗi ngôn ngữ, thu cùng lúc bằng micro laptop, tai nghe có dây và tai nghe Bluetooth đặt cạnh nhau | Một lần đọc, ba micro thu đồng thời trên một hoặc nhiều máy, căn chỉnh theo thời gian | Như bộ câu theo kịch bản | Chênh lệch chất lượng giữa các micro |
| Thuật ngữ | Khoảng 50 thuật ngữ chuyên ngành, mỗi thuật ngữ nằm trong một câu | Soạn cùng kịch bản | Bản dịch đúng của từng thuật ngữ, kèm các cách dịch chấp nhận được | Tỷ lệ thuật ngữ đúng, độ bền của ký hiệu giữ chỗ |
| Lời nói tự nhiên | 30 phút lời nói không theo kịch bản, ví dụ một buổi họp, một tiết học hoặc một cuộc trò chuyện, có sự đồng ý của mọi người nói, có chêm ngôn ngữ khác | Ghi bằng micro laptop | Chữ đúng do người chép | Tỷ lệ lỗi từ trên giọng nói tự nhiên |
| Im lặng và nhiễu | 5 phút gồm im lặng, tiếng điều hòa, gõ phím, nhạc nền nhỏ | Thu tại nơi dùng thật (phòng họp, lớp học, phòng làm việc) | Không có phụ đề nào | Phụ đề tự sinh |
| Bản ghi dài | 3 giờ ghép từ các bộ trên, xen khoảng lặng | Ghép bằng script | Không cần | Độ ổn định khi chạy lâu |
| Hiệu chuẩn | Một đoạn tiếng Việt và một đoạn tiếng Anh, mỗi đoạn 10 giây | Chọn từ bộ câu theo kịch bản | Không cần | Đi kèm bộ cài, dùng cho bước hiệu chuẩn |

### 4.2. Chia dữ liệu

Bộ câu theo kịch bản được chia ngẫu nhiên theo từng người nói thành hai phần: phần chọn lựa (khoảng 60%) dùng trong tuần 1 đến 9 để chọn mô hình và chỉnh tham số, và phần kiểm tra (khoảng 40%) chỉ dùng một lần ở tuần 10 đến 11 để báo cáo kết quả cuối. Nếu chọn lựa và báo cáo trên cùng một phần dữ liệu, kết quả sẽ đẹp hơn thực tế.

### 4.3. Đồng ý và bảo vệ dữ liệu

| Quy định | Nội dung |
|---|---|
| Phiếu đồng ý | Mỗi người nói ký phiếu ghi rõ mục đích, nơi lưu, thời gian lưu, quyền rút lui; nếu âm thanh được gửi lên dịch vụ đám mây để so sánh thì ghi rõ tên dịch vụ |
| Nội dung | Kịch bản hư cấu; bản ghi lời nói tự nhiên không chứa thông tin nhạy cảm |
| Lưu trữ | Dữ liệu thử không đưa vào kho mã công khai và không đưa vào bộ cài, trừ hai đoạn hiệu chuẩn đã được người nói đồng ý |

---

## Phần 5. Cách đo

### 5.1. Mốc thời gian trong nhật ký

Mọi độ trễ được tính từ các mốc thời gian mà engine và giao diện ghi vào nhật ký.

**Bảng 5.1. Các mốc**

| Mốc | Ai ghi | Ý nghĩa |
|---|---|---|
| Bắt đầu nói | Engine, theo VAD | Vị trí trong dòng âm thanh khi VAD mở đoạn |
| Dứt câu | Engine, theo VAD | Vị trí trong dòng âm thanh khi người nói ngừng (đầu khoảng im lặng, không phải cuối) |
| Chữ tạm đầu tiên | Giao diện | Lúc chữ tạm đầu tiên của câu được vẽ lên màn hình |
| Câu gốc chốt | Giao diện | Lúc câu gốc đã chốt được vẽ |
| Bản dịch | Giao diện | Lúc bản dịch được vẽ |

Âm thanh phát lại theo đúng tốc độ thật, nên vị trí trong dòng âm thanh quy đổi được sang đồng hồ máy. Giao diện ghi thời điểm vẽ theo đồng hồ của trình duyệt; engine đo độ lệch giữa hai đồng hồ bằng một lượt hỏi đáp đầu phiên và hiệu chỉnh lại. Vì giao diện ghi thời điểm ngay trước khi màn hình được vẽ lại, sai số khoảng một khung hình (khoảng 16 ms) là chấp nhận được. Khi nhiều giao diện cùng mở (nhiều thẻ, màn hình chiếu), mỗi giao diện gửi kèm mã riêng của nó; phép đo chỉ dùng xác nhận vẽ của một giao diện đã chọn.

### 5.2. Độ trễ

| Đại lượng | Cách tính | Báo cáo |
|---|---|---|
| Thời gian tới chữ đầu tiên | Chữ tạm đầu tiên trừ bắt đầu nói | Trung vị và p95 |
| Thời gian chốt câu gốc | Câu gốc chốt trừ dứt câu | Trung vị và p95 |
| Thời gian tới bản dịch | Bản dịch trừ dứt câu | Trung vị và p95 |
| Thời gian dịch | Thời gian khâu dịch xử lý một câu, ghi trong engine | Trung vị và p95 |
| Tốc độ nhận dạng | Thời gian xử lý chia cho độ dài âm thanh; nhỏ hơn 1 là theo kịp | Trung vị |

Chỉ dùng "thời gian từ khi dứt câu" thì không phát hiện được trường hợp màn hình trống suốt một câu dài. Vì vậy đại lượng thứ nhất là bắt buộc trên máy có hiện chữ tạm.

### 5.3. Độ chính xác nhận dạng

| Mục | Quy định |
|---|---|
| Công cụ | jiwer |
| Đơn vị | Tiếng Anh: từ. Tiếng Việt: mỗi tiếng (âm tiết) là một đơn vị, vì tiếng Việt viết cách nhau theo tiếng; báo cáo thêm tỷ lệ lỗi theo ký tự |
| Chuẩn hóa chữ, áp như nhau cho mọi cấu hình | Đưa về dạng Unicode NFC (một cách mã hóa duy nhất cho chữ có dấu); viết thường; bỏ dấu câu; giữ nguyên dấu thanh tiếng Việt; thống nhất vị trí dấu thanh (ví dụ "hòa" và "hoà" coi là một); số viết bằng chữ và bằng chữ số được quy về một dạng theo bảng quy đổi của dự án |
| Cách tính tổng | Tổng số lỗi chia cho tổng số từ của cả bộ, không lấy trung bình các câu |

### 5.4. Chất lượng dịch và thuật ngữ

| Mục | Quy định |
|---|---|
| Điểm tự động | chrF++ (sacrebleu) và COMET (mô hình wmt22-comet-da), tính trên chữ đúng của bộ câu theo kịch bản để lỗi nhận dạng không lẫn vào lỗi dịch; tính thêm một lần trên chữ do hệ thống nhận dạng để biết chất lượng thực tế |
| Ảnh hưởng của dấu câu | Dịch cùng một bộ câu ở ba dạng: chữ đúng có dấu câu, chữ đúng qua quy tắc dấu câu của engine, chữ đúng bỏ hết dấu câu |
| Thuật ngữ | Một thuật ngữ được tính là đúng khi bản dịch chứa một trong các cách dịch chấp nhận được trong đáp án; báo cáo tỷ lệ đúng và số ký hiệu giữ chỗ bị hỏng |
| Người chấm | Ít nhất 2 người, chấm 50 câu mỗi chiều dịch, không biết bản dịch đến từ cấu hình nào; thang 1 đến 5 cho đúng nghĩa và tự nhiên; gắn nhãn lỗi (sai nghĩa, sai thuật ngữ, sai xưng hô, sót ý); báo cáo mức đồng thuận giữa hai người chấm |

### 5.5. Độ dễ đọc và phụ đề tự sinh

| Mục | Quy định |
|---|---|
| Độ nhấp nháy | Tổng số từ chữ tạm bị xóa hoặc sửa chia cho tổng số từ của câu đã chốt, tính trên cả bộ; mục tiêu dưới 0,2. Báo cáo thêm số lần sửa trung bình mỗi câu |
| Quy ước hiển thị | Tối đa 42 ký tự mỗi dòng, 2 dòng; tốc độ đọc tối đa 17 ký tự mỗi giây cho tiếng Việt và 20 cho tiếng Anh. Báo cáo tỷ lệ phụ đề vượt ngưỡng, dùng để mô tả, không dùng để kết luận đạt hay không, vì trong phụ đề trực tiếp tốc độ đọc do tốc độ nói quyết định |
| Phụ đề tự sinh | Phát bộ im lặng và nhiễu; đạt khi không có phụ đề nào. Tiếng người nói xa micro hay tiếng TV là bài thử riêng, không tính vào bài này |

### 5.6. Tài nguyên

| Mục | Cách đo |
|---|---|
| CPU | Tổng phần trăm CPU của tiến trình ứng dụng, lấy mẫu mỗi giây, báo cáo p95 |
| Bộ nhớ | Bộ nhớ thật tiến trình đang giữ, giá trị đỉnh và giá trị cuối phiên |
| Mất âm thanh | Số lần thư viện thu âm báo tràn bộ đệm |

### 5.7. So sánh hai cấu hình

Hai cấu hình được so sánh trên cùng các câu. Hiệu số của một chỉ số được tính lại nhiều lần bằng cách lấy mẫu lại ngẫu nhiên các câu, có giữ nguyên tỷ lệ câu của từng người nói, ít nhất 1000 lần (phương pháp paired bootstrap). Khoảng chứa 95% các hiệu số thu được là khoảng tin cậy 95%. Hai cấu hình được coi là khác nhau thật khi khoảng này không chứa 0. Với khoảng 100 câu mỗi ngôn ngữ, chênh lệch nhỏ hơn khoảng 1,5 điểm COMET hoặc 3 điểm chrF++ thường không phân biệt được.

### 5.8. Mốc tham chiếu

Để đặt kết quả vào bối cảnh, bộ câu theo kịch bản được chạy thêm trên hai mốc. Hai mốc này không phải điều kiện đạt.

| Mốc | Cấu hình | Dùng để |
|---|---|---|
| Mốc chất lượng cao trên máy | Whisper large-v3-turbo và một mô hình dịch lớn chạy bằng card đồ họa trên máy phát triển | Biết chất lượng mất đi bao nhiêu khi chuyển sang CPU |
| Mốc đám mây | Một dịch vụ nhận dạng và dịch trả phí, chi phí không quá 10 USD | Biết khoảng cách với dịch vụ thương mại |

---

## Phần 6. Kiểm tra cài đặt và độ bền

**Bảng 6.1. Các phép kiểm tra**

| STT | Phép kiểm tra | Cách làm | Đạt khi |
|---|---|---|---|
| 1 | Cài đặt sạch | Cài trên Windows 10 22H2 và Windows 11 sạch, tài khoản thường | Không hỏi quyền admin; cài, chạy, gỡ thành công; không có lỗi thiếu thư viện |
| 2 | Tên tài khoản có dấu | Cài và chạy bằng tài khoản tên có dấu tiếng Việt | Nạp được mọi gói |
| 3 | Không có mạng | Rút mạng trước khi cài | Cài và chạy được với gói Anh và Việt |
| 4 | Phần mềm diệt virus | Microsoft Defender quét toàn bộ thư mục cài | Không cảnh báo |
| 5 | Quyền micro bị tắt | Tắt quyền micro cho ứng dụng desktop trong cài đặt Windows | Giao diện báo trong vòng 3 giây và đưa người dùng tới đúng trang cài đặt (chế độ web: liên kết mở trang cài đặt; chế độ ứng dụng: mở trực tiếp) |
| 6 | Cắm rút micro | Rút và cắm lại micro USB và tai nghe Bluetooth giữa phiên | Ứng dụng báo rõ và tự thu lại khi thiết bị trở lại |
| 7 | Hiệu chuẩn | Chạy hiệu chuẩn trên ba máy thử, so với mức tốt nhất đo bằng tay | Chọn đúng mức trên cả ba máy; không chọn mức cao hơn khả năng thật |
| 8 | Dưới mức tối thiểu | Chạy trên máy i3 hai nhân | Ứng dụng tự chuyển sang chế độ nhẹ nhất hoặc báo rõ máy không đủ, không treo |
| 9 | Thêm và gỡ gói | Nhập gói từ tệp zip khi không có mạng (tải tệp lên ở chế độ web, chọn tệp ở chế độ ứng dụng); nhập tệp zip bị cắt cụt; nhập gói có tệp bị sửa | Không phải sửa code; gói sai mã kiểm tra bị từ chối; gỡ gói không để lại tệp |
| 10 | Thiếu WebView2 | Gỡ WebView2 trên máy ảo Windows 10 | Bộ cài tự cài lại; nếu không được thì ứng dụng chuyển sang chế độ web |
| 11 | Chạy liên tục | Phát bản ghi 3 giờ trên máy mức tối thiểu | Không lỗi dừng; độ trễ cuối phiên không tăng quá 20% so với đầu; bộ nhớ không tăng quá 10%; không mất âm thanh |
| 12 | Lợi ích của hai thanh RAM | So máy i5-12400 với một thanh và hai thanh RAM | Ghi tỷ lệ; nếu nhanh hơn từ 1,3 lần thì đưa lời khuyên lắp thêm RAM vào màn hình kiểm tra máy |
| W1 | Khởi động chế độ web | Trên máy sạch có Python 3.11 (hoặc từ bản zip chạy trực tiếp), chạy đúng một lệnh | Trình duyệt mặc định tự mở giao diện; phụ đề hiện khi nói; không lỗi thiếu thư viện |
| W2 | Bảo vệ máy chủ cục bộ | Từ một trang web khác mở trong cùng trình duyệt, gọi API và mở WebSocket của engine: không có mã phiên; có mã phiên nhưng Origin lạ; tiêu đề Host lạ | Mọi lời gọi bị từ chối; không có thay đổi trạng thái nào |
| W3 | Tải lại trang và nhiều giao diện | Giữa phiên: tải lại trang; mở thêm một thẻ giao diện thứ hai; đóng thẻ đầu | Giao diện thấy phiên đang chạy; phụ đề nối tiếp không mất câu đã chốt; hai thẻ cùng nhận phụ đề |
| W4 | Trình duyệt | Chạy phiên trên Edge và Chrome bản hiện hành | Hiển thị đúng, không lỗi trong bảng điều khiển của trình duyệt |

---

## Phần 7. Quy tắc chọn và chốt

### 7.1. Thứ tự áp dụng

Khi chọn giữa lựa chọn mặc định và phương án thay thế của một khâu (Phần 4 tài liệu Kỹ thuật), áp dụng theo thứ tự, dừng ở bước đầu tiên phân định được:

1. Loại lựa chọn không có văn bản giấy phép gốc rõ ràng. (Bản 1.1 ghi "cho phép doanh nghiệp sử dụng"; từ 11/11/2026 dự án phi thương mại, giấy phép phi thương mại và bản chuyển đổi của bên thứ ba được dùng, chỉ cần ghi lại; CLAUDE.md điều cấm 5, 8.)
2. Loại lựa chọn vượt ngưỡng tài nguyên hoặc độ trễ của mức máy đang xét.
3. Chọn lựa chọn có chất lượng cao hơn theo chỉ số chính của khâu (tỷ lệ lỗi từ cho nhận dạng, COMET cho dịch).
4. Nếu khoảng tin cậy của hiệu số chất lượng chứa 0, chọn lựa chọn có độ trễ thấp hơn.
5. Nếu vẫn hòa, chọn lựa chọn dùng ít bộ nhớ hơn.

### 7.2. Ghi quyết định

Mỗi quyết định chốt được ghi thành một dòng: khâu, lựa chọn, số đo làm căn cứ, ngày, tệp nhật ký. Nếu quyết định làm thay đổi tài liệu Kỹ thuật hoặc hợp đồng, tài liệu đó được sửa trước khi viết code theo quyết định mới.

---

## Phần 8. Phát hành

**Bảng 8.1. Danh sách trước khi phát hành**

| STT | Việc | Cách kiểm |
|---|---|---|
| 1 | Dựng bản từ môi trường dựng riêng, chỉ chứa thư viện đã ghim của engine | Danh sách thư viện trong thư mục bộ cài khớp với danh sách cho phép; không có PyTorch |
| 2 | Tệp thông tin bản dựng | Có phiên bản mã nguồn, danh sách thư viện, mã SHA-256 của từng gói |
| 3 | Giấy phép | Tệp `THIRD_PARTY_NOTICES` đầy đủ; màn hình giấy phép hiện đủ mọi gói đang cài; văn bản giấy phép gốc đã đối chiếu |
| 4 | Kiểm tra cài đặt | Phép kiểm tra 1 đến 6, 9, 10 và W1 đến W4 ở Bảng 6.1 đạt trên bản dựng cuối |
| 5 | Phần mềm diệt virus | Defender không cảnh báo; gửi tệp chạy cho Microsoft kiểm tra nếu có cảnh báo nhầm |
| 6 | Hiệu năng | Ngưỡng ở Bảng 7.2 tài liệu Kỹ thuật đạt trên máy mức tối thiểu và mức khuyến nghị |
| 7 | Tài liệu cài đặt | Có hình hướng dẫn vượt cảnh báo SmartScreen, yêu cầu máy, cách nhập gói ngôn ngữ, cách xuất chẩn đoán |
| 8 | Bản zip chạy trực tiếp | Chạy được trên máy ảo sạch khi giải nén vào thư mục bất kỳ |

Phiên bản đánh số theo dạng chính.phụ.sửa. Bản phát hành đầu là 1.0.0. Gói ngôn ngữ có phiên bản riêng, độc lập với phiên bản ứng dụng.

---

## Phần 9. Ghi kết quả

Các bảng dưới đây để trống, điền sau khi đo. Mỗi ô ghi trung vị, p95 nếu là độ trễ, và khoảng tin cậy 95% nếu là chỉ số chất lượng.

**Bảng 9.1. Khảo sát mô hình (tuần 1 đến 2)**

| Khâu | Lựa chọn | Máy | Chất lượng | Độ trễ hoặc tốc độ | Bộ nhớ | Kết luận |
|---|---|---|---|---|---|---|
| Nhận dạng tiếng Việt | Zipformer tiếng Việt | | | | | |
| Nhận dạng tiếng Việt | PhoWhisper-small | | | | | |
| Nhận dạng tiếng Anh | Parakeet 0.6B | | | | | |
| Nhận dạng tiếng Anh | Gói tiếng Anh nhẹ | | | | | |
| Dịch | envit5 | | | | | |
| Dịch | OPUS-MT | | | | | |

**Bảng 9.2. Kết quả cuối trên tập kiểm tra**

| Chỉ số | Mức tối thiểu | Mức khuyến nghị | Mốc chất lượng cao | Mốc đám mây |
|---|---|---|---|---|
| Thời gian tới chữ đầu tiên | | | không so | không so |
| Thời gian chốt câu gốc | | | không so | không so |
| Thời gian tới bản dịch | | | không so | không so |
| Tỷ lệ lỗi tiếng Việt | | | | |
| Tỷ lệ lỗi tiếng Anh | | | | |
| chrF++ | | | | |
| COMET | | | | |
| Điểm người chấm | | | | |
| Tỷ lệ thuật ngữ đúng | | | | |
| Độ nhấp nháy | | | không so | không so |
| CPU p95, bộ nhớ đỉnh | | | không so | không so |

**Bảng 9.3. Kết luận**

| STT | Câu hỏi ở Bảng 1.1 | Kết quả | Đạt hay không |
|---|---|---|---|
| 1 | Chạy được trên máy khác (chế độ web, bộ cài) | | |
| 2 | Phụ đề theo kịp người nói | | |
| 3 | Chép và dịch đủ đúng | | |
| 4 | Dễ đọc, không tự sinh | | |
| 5 | Ổn định khi chạy lâu | | |
| 6 | Thêm, gỡ ngôn ngữ đúng thiết kế | | |

## Phần 10. Quy trình đo v3 (bổ sung 13/11/2026)

Tài liệu này viết cho v1; v2 vận hành theo `.plans/history/v2/roadmap_v2.md` và `.plans/lanes.md` (làn song song, `check_scope.py`). Quy trình v3 tóm tắt dưới đây; chi tiết ở `.plans/v3/`.

### 10.1. Dữ liệu
- **Bộ phát triển** (dùng để chọn): 4 chủ đề, 344 câu (vi 170 / en 174), một giọng (chủ dự án); câu nguồn Orchestrator nháp, chủ dự án viết lại 36 câu nguồn tiếng Việt (`||*`), tham chiếu do AI; băm SHA-256 trước khi thu (`.plans/owner/v3_dev/`).
- **Bộ kiểm tra** (dùng một lần ở S5): 2 chủ đề do chủ dự án viết, nằm ngoài kho, Orchestrator không mở; chỉ băm vào kho (`.plans/v3/test_set_hashes.md`).

### 10.2. Ba mức đo
1. Dịch trên chữ đúng: `bench text-eval` → `bench text-score` (chrF++, COMET wmt22, thuật ngữ, thời gian).
2. Cả chuỗi lời nói: `bench run` (4 lần lặp, bỏ lần đầu) → `bench summarize`.
3. Chấm tay mù: `.reviews/tools/v3_blind_sheet.py` (`pick`, `sheet`, `decode`, `compare`); thang 1-5; cổng chỉ **Nghĩa** và **Tự nhiên khi nói**; chủ dự án chấm điểm cổng, Orchestrator chấm độc lập; ~10 % dòng lặp ẩn; chấm Tự nhiên khi che câu nguồn, rồi mới Nghĩa; không dùng ngữ cảnh của lượt trước (`.plans/v3/eval_protocol.md`).

### 10.3. Khóa ngưỡng trước khi nhìn số
Khóa A (văn bản, 11/11) và Khóa B (âm thanh, 13/11) ở `.plans/v3/thresholds.md`, ghi SHA-256 lúc khóa, không nới. Mọi số đã thấy trước khi khóa được liệt kê ở mục "Disclosed before locking".

### 10.4. Máy và điều kiện đo
Máy chủ dự án, chỉ CPU; mọi lần đo thời gian chạy khi máy yên (tắt trình duyệt nặng, phần mềm diệt virus không quét, cắm điện); không chạy hai việc nặng CPU cùng lúc. Số đo khi máy bận chỉ dùng cho kết quả không phụ thuộc thời gian.

## Phần 11. Quy trình v4–v5 (bổ sung 30/11/2026)

Phần này ghi cách làm đã dùng thật để đi tới 5.0.0. Các Phần 2–3 (lịch 11 tuần, máy phổ thông) là của v1, giữ để truy vết.

### 11.1. Dữ liệu đo

- **Bộ phát triển và bộ kiểm tra lời nói dài (A0):**
  - Dựng từ FLEURS (vi, en, ru, de) và phần chưa dùng của L2-ARCTIC (tiếng Anh giọng Việt).
  - Câu được nối theo cùng người nói hoặc cùng giới tính. Âm lượng chuẩn hóa từ bản `-v3`.
  - Đáp án ranh giới và dấu câu dựng sẵn.
  - Công cụ và quy tắc: S-020d, S-028.
- **Bộ kiểm tra chỉ dùng một lần.** Không mở chữ của bộ kiểm tra; script chỉ in mã đoạn và số đo.

### 11.2. Khóa trước khi đo

- **Mỗi quyết định có một tệp khóa,** soạn và khóa **trước khi** nhìn số: `lock_a1_v5.md`, `lock_a2_v5.md`, `lock_b0_de.md`, `lock_de_v5.md`.
- **Mỗi khóa ghi:** ngưỡng, bộ dữ liệu, số lượt chạy, cách chấm, và hướng xử lý khi trượt. Nếu cần sửa khóa thì ghi rõ ngày sửa (ví dụ phụ lục 26/11 của `lock_de_v5.md`).
- **Đo rẻ trước khi quyết.** Một phiên đo nhỏ, chỉ đọc hoặc bật bằng cờ, đi trước thay đổi lớn. Ví dụ D19: S-031 phân tích, rồi E-033 đo, rồi E-034 sửa.

### 11.3. Vận hành làn và đợt

- **Một đợt gồm một hoặc nhiều làn, không giao nhau.** Chụp `check_scope.py ... snapshot` khi cây sạch; khi các làn xong thì chạy `check`.
- **Bài học về máy:**
  - Không chạy song song các làn có test nạp mô hình thật. Wave 94 từng hết RAM.
  - Đóng app đã cài khi chạy test engine, vì app ghi vào thư mục dữ liệu thật.
  - Bench chạy với `LT_PACKS_DIR` **không đặt**. `packs_all` chỉ chứa zip, dùng cho test engine.
  - Test chập chờn chạy lại khi máy yên **trước khi** coi là lỗi.
- **Audit:** đọc diff, so mtime log với lần sửa cuối, đọc đuôi log, và tự chạy lại số chính. Lời khai của agent không phải bằng chứng.

### 11.4. Phát hành

- **Phiên sửa và phiên dựng tách nhau.** Bản `--release` chỉ dựng trên cây sạch, nên mọi sửa mã phải commit trước. Ví dụ P-014 sửa, rồi P-015 dựng.
- **Kiểm khói phát hành:**
  - cài ×5, lần đầu ngay sau khi dựng;
  - cài đè từ bản trước và từ bản ứng viên trước;
  - gỡ cài có và không có `/KEEPDATA`;
  - so biểu tượng bằng băm pixel;
  - so notices với bản trước;
  - chụp ảnh trang cài (ảnh để ngoài kho).
- **Nghiệm thu:**
  - Chủ dự án nghiệm thu trên bản web trước (W1–W11), rồi trên app đã cài (A1–A8).
  - Nghiệm thu nhiều người dùng (ITM, các máy Lễ tân) để trống. Chỉ đo cấu hình và tài nguyên khi có phản hồi máy chạy không ổn (quyết định 30/11).
