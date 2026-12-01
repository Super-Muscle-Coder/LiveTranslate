# Tài liệu Kỹ thuật: Live Translate

Bổ sung 13/11/2026: Phần 10 (v3); bổ sung 30/11/2026: Phần 11 (v4) và Phần 12 (v5); sửa 16/11/2026 theo rà soát wave 45: Bảng 7.2 (mức tiếng Anh giọng Việt), WebView2, thư viện native, bản zip, mục 2.2. · Phiên bản 2.0 · 04/11/2026 · Thay thế bản 1.1. Cập nhật theo bản 1.0.0 đã giao và số đo E-013: gỡ cửa sổ phụ đề riêng và màn hình kiểm tra máy, thêm Phần 9 (nhiều làn trong một phiên), định nghĩa lại cách đo bộ nhớ. Các mục khác giữ như bản 1.1.

Tài liệu này chốt các lựa chọn kỹ thuật cho phạm vi của dự án: một công cụ phụ đề và dịch lời nói trực tiếp, dùng được trong mọi tình huống có người nói (học tập, thuyết trình, hội thảo, họp, gọi video, trò chuyện, phát trực tiếp, hỗ trợ tiếp cận), chạy hoàn toàn bằng CPU trên máy tính Windows phổ thông. Công cụ chạy trước ở chế độ web (lõi xử lý là dịch vụ cục bộ, giao diện mở trong trình duyệt); đóng gói thành ứng dụng có bộ cài là bước sau cùng. Mỗi lựa chọn đi kèm lý do, phương án thay thế và điều kiện để chuyển sang phương án thay thế. Cách đo các điều kiện đó nằm trong tài liệu Quy trình.

---

## Phần 1. Phạm vi kỹ thuật

### 1.1. Công cụ làm gì

Người dùng khởi động công cụ, chọn ngôn ngữ người nói và ngôn ngữ hiển thị (chọn trùng nhau nếu chỉ cần phụ đề, không dịch), rồi nói vào micro. Công cụ nghe, chuyển lời nói thành chữ, dịch nếu cần và hiện phụ đề (chữ gốc và bản dịch) trên giao diện: một thẻ trình duyệt ở chế độ web, cửa sổ riêng ở chế độ ứng dụng. Nhiều giao diện trên cùng máy có thể cùng nhận phụ đề (thẻ thứ hai, màn hình chiếu, lớp phủ trong phần mềm phát trực tiếp). Mọi xử lý diễn ra trên máy, không gửi âm thanh hay chữ ra ngoài.

**Bảng 1.1. Phạm vi của phiên bản này**

| Được thiết kế để | Chưa thiết kế để |
|---|---|
| Chạy trên Windows 10 22H2 và Windows 11, bản 64 bit | macOS, Linux, Android, iOS |
| Chạy hoàn toàn bằng CPU trên máy tính phổ thông | Dùng card đồ họa rời, card đồ họa tích hợp hoặc NPU để tăng tốc |
| Chạy ở chế độ web trước; sau cùng cài bằng bộ cài, không cần quyền quản trị (admin), không cần mạng | Cập nhật tự động, ký số bộ cài |
| Gửi phụ đề tới một hoặc nhiều giao diện trên cùng máy | Phát phụ đề qua mạng cho máy khác |
| Thu âm từ một micro, mỗi lượt một người nói | Thu âm thanh hệ thống (tiếng phát từ ứng dụng khác), nhiều micro, phân biệt người nói |
| Cặp ngôn ngữ đầu tiên là tiếng Anh và tiếng Việt, chọn chiều bằng tay; chế độ chỉ phụ đề (không dịch) khi ngôn ngữ người nói trùng ngôn ngữ hiển thị | Tự nhận biết ngôn ngữ, người nói đổi ngôn ngữ giữa câu |
| Thêm, gỡ ngôn ngữ bằng gói ngôn ngữ, không sửa code nếu dùng loại mô hình đã hỗ trợ | Ngôn ngữ thứ ba trong bản phát hành đầu |
| Bộ thuật ngữ do người dùng nhập, dịch đúng theo bộ thuật ngữ | Tự học thuật ngữ mới |
| Ghi nhật ký để đo độ trễ và chất lượng | Lưu âm thanh hoặc nội dung lời nói khi chạy bình thường |

### 1.2. Nguyên tắc chọn công nghệ

| Nguyên tắc | Nghĩa cụ thể |
|---|---|
| Hiện đại | Được phát hành hoặc cập nhật trong 1 đến 3 năm gần đây. Công nghệ cũ hơn chỉ được chọn nếu vẫn có bản phát hành trong 12 tháng gần nhất |
| Phù hợp | Chạy đủ nhanh bằng CPU của máy tính phổ thông, có mô hình tốt cho tiếng Việt và tiếng Anh |
| Tương thích | Có bản cài sẵn (wheel, tức gói Python đã biên dịch) cho Windows 64 bit và Python 3.11, không cần tự biên dịch |
| Ổn định | Có người dùng thật ngoài dự án, có lịch sử sửa lỗi trên Windows, không phụ thuộc chéo nhiều thư viện |
| Giấy phép | Cho phép phân phát miễn phí. Gói mặc định chỉ chứa thành phần có giấy phép cho phép tổ chức sử dụng, vì công cụ được phát miễn phí cho cả cá nhân lẫn tổ chức, dùng vào mọi mục đích hợp pháp kể cả công việc |

---

## Phần 2. Máy mục tiêu

### 2.1. Máy tính phổ thông hiện nay

Máy để bàn văn phòng bán nhiều nhất trong năm 2025 và 2026 tại các chuỗi bán lẻ lớn có cấu hình gần như giống nhau: Intel Core i5-12400 hoặc i5-12500 (6 nhân, 12 luồng), card đồ họa tích hợp UHD 730, một thanh RAM 8 GB, ổ SSD, giá khoảng 11 đến 13 triệu đồng. Laptop văn phòng và laptop học tập giá 19 đến 27 triệu đồng dùng các CPU như Core 5 120U, i5-1334U, Ryzen 5 7530U, phần lớn có 16 GB RAM. Tại Việt Nam, Windows 11 chiếm khoảng 76% và Windows 10 khoảng 23% số máy Windows truy cập web (tháng 9/2026), nên vẫn phải hỗ trợ Windows 10.

Ba đặc điểm của các máy này quyết định cách chọn mô hình:

- CPU từ thế hệ 12 của Intel chỉ có tập lệnh AVX2 và AVX-VNNI (hai tập lệnh giúp CPU tính nhiều số cùng lúc), không có AVX-512. Mọi mô hình phải chạy tốt với AVX2.
- Máy chỉ có một thanh RAM chạy ở chế độ kênh đơn (single-channel), băng thông bộ nhớ bằng khoảng một nửa so với hai thanh (dual-channel). Việc sinh từng từ của mô hình nhận dạng và mô hình dịch phụ thuộc nhiều vào băng thông bộ nhớ, nên đây là trường hợp chậm nhất dù CPU khá mạnh.
- Card đồ họa tích hợp UHD 730 quá yếu để tăng tốc mô hình. Vì vậy phiên bản này chỉ dùng CPU.

### 2.2. Ba mức máy

Máy cũ còn nhiều trong các tổ chức, trường học và gia đình (i3 hai nhân, máy 4 GB RAM, ổ cứng HDD) không đủ sức vừa nhận dạng vừa dịch trực tiếp. Mức tối thiểu vì vậy được nâng lên trên mức máy cũ, nhưng vẫn bao phủ mọi máy tính phổ thông mua trong 3 đến 4 năm gần đây.

**Bảng 2.1. Các mức máy**

| Mục | Dưới mức tối thiểu | Mức tối thiểu | Mức khuyến nghị |
|---|---|---|---|
| CPU | 2 nhân, 4 luồng (ví dụ i3-1115G4, i3-10110U, Pentium, Celeron) | 4 nhân, 8 luồng, có AVX2 (ví dụ i5-10400, i5-1135G7, i3-12100, Ryzen 5 5500U) | 6 nhân trở lên, Intel thế hệ 12 trở lên hoặc Ryzen 5 7530U trở lên |
| RAM | 4 GB hoặc 8 GB | 8 GB, còn trống ít nhất 3,5 GB khi ứng dụng chạy | 16 GB, hai thanh |
| Ổ đĩa | HDD | SSD, trống ít nhất 3 GB | SSD NVMe, trống ít nhất 5 GB |
| Hệ điều hành | Windows 10 hoặc 11 | Windows 10 22H2 hoặc Windows 11, 64 bit | Windows 11 |
| Cam kết | Cho chạy thử ở chế độ nhẹ nhất nếu bước kiểm tra máy cho kết quả đạt, không cam kết | Phụ đề dịch hiện chậm nhất 3 giây sau khi người nói dứt câu, với 95% số câu | Phụ đề dịch hiện chậm nhất 2 giây sau khi người nói dứt câu, với 95% số câu |

Một mức thứ tư, dùng card đồ họa tích hợp đời mới (Intel Arc, Radeon 680M) hoặc NPU để tăng tốc, được để lại cho phiên bản sau. Lý do: chưa có số đo đáng tin trên các card tích hợp phổ biến, và thêm đường tăng tốc sẽ thêm một loại lỗi theo từng hãng.

Máy 8 GB một thanh RAM được khuyên lắp thêm một thanh 8 GB. Các máy để bàn nói trên còn một khe trống, chi phí thấp, và gấp đôi cả dung lượng lẫn băng thông.

### 2.3. Máy phát triển không phải máy mục tiêu

Máy dùng để phát triển có card đồ họa rời. Mọi phép đo chất lượng và độ trễ của sản phẩm phải chạy ở chế độ chỉ dùng CPU, và phải được xác nhận lại trên máy thử thuộc mức tối thiểu và mức khuyến nghị. Kết quả đo trên máy phát triển chỉ dùng để thử nhanh trong lúc viết code.

---

## Phần 3. Kiến trúc tổng thể

### 3.1. Ba layer

Hệ thống chia thành ba layer (một layer là một phần có code và vòng đời riêng). Ranh giới giữa các layer được khai báo trong hợp đồng của dự án.

**Bảng 3.1. Ba layer**

| Layer | Viết bằng | Làm gì | Có trong bộ cài |
|---|---|---|---|
| engine | Python 3.11 | Thu âm, lọc tiếng nói, nhận dạng, chốt kết quả, dịch, quản lý gói ngôn ngữ, kiểm tra máy, ghi nhật ký; chạy máy chủ cục bộ phục vụ giao diện | Có |
| ui | React và TypeScript | Hiển thị phụ đề, cài đặt, quản lý gói ngôn ngữ, màn hình kiểm tra máy, màn hình giấy phép; chạy trong trình duyệt (chế độ web) hoặc trong cửa sổ ứng dụng (chế độ ứng dụng) | Có, dưới dạng trang web đã biên dịch |
| bench | Python 3.11 | Phát lại bộ dữ liệu thử, đọc nhật ký, tính chỉ số chất lượng và độ trễ, chuẩn bị gói mô hình | Không, chỉ dùng trên máy phát triển |

Tách bench khỏi engine vì bench cần PyTorch để tính điểm chất lượng dịch và để chuyển đổi mô hình. Nếu PyTorch lọt vào bộ cài, bộ cài sẽ nặng thêm hàng trăm MB. Engine khi chạy không được cần PyTorch.

### 3.2. Luồng dữ liệu

```mermaid
flowchart LR
    MIC["Micro"] --> CAP["Thu âm<br/>(chuẩn hóa về 16 kHz, 1 kênh)"]
    CAP --> VAD["Lọc tiếng nói (VAD)<br/>(mở và đóng đoạn nói)"]
    VAD --> ASR["Nhận dạng (ASR)<br/>(chữ tạm và chữ chốt)"]
    ASR --> COM["Chốt kết quả<br/>(chọn phần chữ ổn định, tách câu)"]
    COM --> PUN["Dấu câu và thuật ngữ"]
    PUN --> MT["Dịch (MT)"]
    COM --> UI["Giao diện phụ đề"]
    MT --> UI
    PACK["Gói ngôn ngữ"] -.-> ASR
    PACK -.-> MT
    CAP -.-> LOG["Nhật ký"]
    VAD -.-> LOG
    ASR -.-> LOG
    COM -.-> LOG
    MT -.-> LOG
    UI -.-> LOG
```

Đường liền là dữ liệu chính. Đường đứt là nạp mô hình từ gói ngôn ngữ và ghi nhật ký.

### 3.3. Cách các phần chạy trong một tiến trình

Toàn bộ ứng dụng là một tiến trình (process) duy nhất, chia việc cho các luồng (thread). Thư viện nhận dạng và thư viện dịch đã chọn đều nhả khóa GIL của Python khi tính toán (GIL là khóa chỉ cho một luồng Python chạy tại một thời điểm), nên các luồng chạy song song được trên nhiều nhân CPU.

**Bảng 3.2. Các luồng**

| Luồng | Việc | Ghi chú |
|---|---|---|
| Luồng âm thanh | Nhận khối âm thanh từ driver, chép vào hàng đợi | Không xử lý gì khác, để không làm mất âm thanh |
| Luồng nhận dạng | Chuẩn hóa âm thanh, chạy VAD, chạy ASR, chốt kết quả | Dùng một số nhân CPU cố định theo mức máy |
| Luồng dịch | Thêm dấu câu, che thuật ngữ, dịch, trả thuật ngữ | Chỉ nhận câu đã chốt; dùng số nhân còn lại |
| Luồng máy chủ cục bộ | Máy chủ web chỉ mở cho chính máy này, gửi phụ đề tới các giao diện qua WebSocket (kết nối hai chiều, giữ mở liên tục) | Chạy vòng lặp bất đồng bộ (asyncio) |
| Luồng chính | Chế độ web: mở trình duyệt mặc định rồi chờ tín hiệu dừng. Chế độ ứng dụng: mở và giữ cửa sổ | Thư viện cửa sổ yêu cầu chạy ở luồng chính |

Giữa các luồng là hàng đợi có giới hạn kích thước. Khi hàng đợi phụ đề tạm đầy, bản cũ bị thay bằng bản mới nhất. Câu đã chốt thì không bao giờ bị bỏ.

---

## Phần 4. Lựa chọn công nghệ theo từng khâu

Mỗi khâu dưới đây ghi lựa chọn chính, lý do, phương án thay thế và điều kiện chuyển. Ngưỡng ở cột "điều kiện chuyển" là ngưỡng đo trên máy thử, theo cách đo trong tài liệu Quy trình.

### 4.1. Thu âm

| Mục | Lựa chọn |
|---|---|
| Thư viện | sounddevice 0.5.x, dựa trên PortAudio (thư viện âm thanh đa nền tảng, đi kèm sẵn trong gói cài) |
| Chế độ Windows | WASAPI chế độ dùng chung (shared), để các ứng dụng khác vẫn dùng được micro |
| Tần số lấy mẫu | Mở micro ở tần số gốc của thiết bị (thường 48 kHz), rồi tự chuyển về 16 kHz một kênh bằng thư viện soxr |
| Kích thước khối | 30 ms mỗi khối, khớp với VAD |
| Lưu thiết bị | Lưu theo tên thiết bị kèm loại driver, không lưu theo số thứ tự, vì số thứ tự đổi khi cắm rút |
| Phát hiện lỗi | Thu thử 1 đến 2 giây khi khởi động và đo độ lớn tín hiệu. Nếu tín hiệu bằng 0 tuyệt đối, báo người dùng rằng quyền micro có thể đang bị tắt và mở thẳng trang cài đặt quyền micro của Windows |
| Cắm rút | Có nút làm mới danh sách thiết bị; khi luồng thu báo lỗi thì tự mở lại; đếm số lần mất khối âm thanh và ghi vào nhật ký |
| Tai nghe Bluetooth | Ghi tần số gốc vào nhật ký. Khi tai nghe Bluetooth dùng micro, Windows chuyển sang chế độ chất lượng thấp (8 hoặc 16 kHz), ứng dụng hiện cảnh báo nhẹ |

Lý do chọn sounddevice: trưởng thành, đã dùng ở bản trước, bản cài cho Windows có sẵn PortAudio. Phương án thay thế là thư viện soundcard, dùng khi sounddevice không mở được thiết bị trên một máy cụ thể. soundcard cũng hỗ trợ thu âm thanh hệ thống, có ích cho phiên bản sau.

### 4.2. Lọc tiếng nói (VAD)

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

| Mục | Lựa chọn |
|---|---|
| Mô hình | Silero VAD (mô hình nhỏ khoảng 2 MB, chạy dưới 1 ms cho mỗi khối 30 ms trên một nhân CPU) |
| Cách chạy | Bản Silero tích hợp trong sherpa-onnx, chạy liên tục theo dòng âm thanh và giữ trạng thái giữa các khối |
| Mở đoạn | Xác suất có tiếng nói từ 0,5; đoạn nói ngắn nhất 250 ms |
| Đóng đoạn (dứt câu) | Im lặng liên tục 400 đến 500 ms |
| Cắt cưỡng bức | Đoạn nói dài quá 8 đến 10 giây thì cắt ở điểm âm lượng thấp nhất gần đó |

Không dùng bộ lọc VAD có sẵn bên trong faster-whisper. Bộ lọc đó xử lý cả đoạn âm thanh một lần, xóa trạng thái mỗi lần gọi và mặc định chờ 2 giây im lặng, nên không dùng được cho phụ đề trực tiếp. Không dùng TEN VAD vì giấy phép có điều khoản cấm dùng theo cách cạnh tranh với công ty phát hành.

Phương án thay thế là VAD theo năng lượng âm thanh, chỉ dùng cho máy dưới mức tối thiểu nếu Silero làm chậm luồng nhận dạng.

### 4.3. Nhận dạng tiếng nói (ASR)

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

**Thư viện chạy mô hình.** Chọn sherpa-onnx 1.13.7 trở lên (giấy phép Apache-2.0). Đây là thư viện chạy mô hình nhận dạng trên ONNX Runtime (bộ chạy mô hình của Microsoft), có bản cài sẵn cho Windows và Python 3.11. Lý do chọn:

- Một giao diện lập trình chung cho VAD, nhận dạng theo dòng và nhận dạng theo đoạn.
- Hỗ trợ sẵn các mô hình tốt nhất trên CPU cho tiếng Việt và tiếng Anh.
- Bản 1.13.7 (9/2026) sửa lỗi không nạp được mô hình khi đường dẫn có ký tự không phải tiếng Anh, ví dụ thư mục người dùng tên `Nghĩa`.
- Có bản cho Android và iOS, nên đường lên ứng dụng di động sau này không phải đổi mô hình.

**Vì sao không dùng họ Whisper làm lõi.** Whisper đa ngôn ngữ chạy trên CPU phổ thông hoặc quá chậm, hoặc quá kém với tiếng Việt. Trên một CPU 8 nhân đời 2020, Whisper large-v3-turbo chỉ xử lý nhanh gấp 1,4 lần thời gian thực, không đủ để chạy lại nhiều lần cho phụ đề tạm. Whisper small đủ nhanh nhưng tỷ lệ lỗi từ tiếng Việt khoảng 22,5% trên bộ thử FLEURS. Các mô hình chuyên cho một ngôn ngữ vừa nhanh hơn vừa chính xác hơn trên CPU.

**Bảng 4.1. Mô hình nhận dạng mặc định**

| Ngôn ngữ | Mô hình | Kích thước | Giấy phép | Lý do |
|---|---|---|---|---|
| Tiếng Việt | Zipformer tiếng Việt bản int8 ngày 20/04/2025, do sherpa-onnx cung cấp | Khoảng 74 MB | Apache-2.0 | Huấn luyện trên khoảng 70.000 giờ tiếng Việt; rất nhẹ (xử lý 1 giây âm thanh mất khoảng 0,06 giây trên máy mẫu của nhà phát hành) |
| Tiếng Anh | Parakeet TDT 0.6B v2 của NVIDIA, bản int8 | Khoảng 0,7 GB | CC-BY-4.0 | Tỷ lệ lỗi từ tiếng Anh khoảng 4,1%, nhanh gấp khoảng 14 lần thời gian thực trên CPU 8 nhân đời 2020; có sẵn dấu câu và chữ hoa |

"int8" nghĩa là trọng số của mô hình được lưu bằng số nguyên 8 bit thay vì số thực, làm mô hình nhỏ và nhanh hơn mà chất lượng giảm không đáng kể.

**Bảng 4.2. Phương án thay thế và điều kiện chuyển**

| Khâu | Phương án thay thế | Chuyển khi |
|---|---|---|
| Tiếng Việt | PhoWhisper-small của VinAI (BSD-3-Clause), chỉ chạy một lần khi chốt câu, không dùng cho chữ tạm | Tỷ lệ lỗi tiếng Việt của Zipformer trên bộ thử nội bộ vượt 15%, hoặc không xác nhận được giấy phép Apache-2.0 bằng văn bản giấy phép gốc |
| Tiếng Anh trên máy tối thiểu | Mô hình tiếng Anh nhẹ hơn do sherpa-onnx hỗ trợ: Moonshine streaming small (MIT) hoặc Parakeet 110M | Trên máy tối thiểu, phụ đề dịch hiện chậm hơn 3 giây sau khi dứt câu với hơn 5% số câu |
| Ngôn ngữ thứ ba (phiên bản sau) | Qwen3-ASR 0.6B (Apache-2.0, khoảng 30 ngôn ngữ), chỉ chạy khi chốt câu, chỉ trên máy khuyến nghị | Khi cần một ngôn ngữ mà chưa có mô hình chuyên |

Ba mô hình tiếng Việt nhanh hơn trên giấy không được làm mặc định (quyết định của v1, khi dự án còn tính tới tổ chức sử dụng; từ 11/11 điều cấm 5 đã nới vì dự án phi thương mại, quyết định này giữ vì lõi đã chốt) vì giấy phép không cho tổ chức sử dụng: Zipformer tiếng Việt 30M (CC-BY-NC-ND, cấm dùng thương mại và cấm sửa đổi), moonshine-base-vi (giấy phép cộng đồng của Moonshine, chỉ miễn phí cho dùng phi thương mại) và các mô hình ChunkFormer.

### 4.4. Chốt kết quả theo dòng âm thanh

sherpa-onnx không có mô hình tiếng Việt chạy theo dòng âm thanh thật (mô hình nghe tới đâu nhả chữ tới đó). Cả hai mô hình mặc định đều nhận một đoạn âm thanh rồi trả chữ. Vì vậy cảm giác "chữ chạy theo người nói" được tạo bằng cách chạy lại mô hình trên đoạn đang nói.

**Bảng 4.3. Chính sách chốt kết quả**

| Bước | Cách làm |
|---|---|
| Mở đoạn | VAD báo có tiếng nói |
| Chữ tạm | Trong lúc đoạn còn mở, chạy lại mô hình trên toàn bộ đoạn. Khoảng cách giữa hai lần chạy bằng hai lần thời gian của lần chạy trước, giới hạn trong khoảng 0,3 đến 1,5 giây. Máy càng chậm thì chữ tạm cập nhật càng thưa, không làm nghẽn CPU |
| Phần ổn định | Phần đầu giống nhau giữa hai lần chạy liên tiếp được coi là ổn định và hiện đậm; phần đuôi còn thay đổi hiện nhạt |
| Chốt câu | Khi VAD báo dứt câu hoặc đoạn bị cắt cưỡng bức, chạy mô hình lần cuối, chốt câu và gửi sang khâu dịch |
| Máy dưới mức tối thiểu | Không hiện chữ tạm, chỉ hiện câu đã chốt |

Mỗi gói ngôn ngữ khai báo một trong ba chế độ: chạy theo dòng thật (dành cho mô hình hỗ trợ), chạy lại theo đoạn (mặc định) và chỉ chốt câu. Nhờ vậy, khi thêm một mô hình chạy theo dòng thật, logic phụ đề không phải viết lại.

Không dùng whisper_streaming và cách chốt LocalAgreement chạy trên Whisper như bản 0.4, vì ngay trên card đồ họa máy chủ, cách đó đã có độ trễ khoảng 3,3 giây, và chính tác giả ghi rằng dự án đang lỗi thời.

### 4.5. Dấu câu và chữ hoa

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

Mô hình tiếng Việt mặc định có khả năng trả chữ thường, không dấu câu. Văn bản thiếu dấu câu làm khâu dịch kém đi.

| Mục | Lựa chọn |
|---|---|
| Mặc định | Quy tắc đơn giản: mỗi đoạn VAD là một câu, viết hoa chữ đầu, thêm dấu chấm cuối |
| Điều kiện thêm mô hình dấu câu | Trên bộ thử dịch, văn bản qua quy tắc cho điểm chrF++ (điểm giống nhau theo cụm ký tự giữa bản dịch máy và bản dịch đúng) thấp hơn văn bản gốc có dấu từ 3 điểm trở lên |
| Tiếng Anh | Parakeet đã trả dấu câu và chữ hoa, không cần bước này |

### 4.6. Dịch máy (MT)

**Thư viện chạy mô hình.** Chọn CTranslate2 4.8.3 trở lên (MIT). Thư viện này chạy mô hình dịch dạng mã hóa và giải mã (encoder-decoder) rất nhanh trên CPU, có bản cài sẵn cho Windows và Python 3.11. Bản 4.8.3 (13/10/2026) sửa lỗi treo và rò bộ nhớ khi chạy CPU trên Windows.

**Bảng 4.4. Mô hình dịch**

| Vai trò | Mô hình | Kích thước | Giấy phép | Ghi chú |
|---|---|---|---|---|
| Mặc định | envit5-translation của VietAI, chuyển sang CTranslate2 bản int8 | Khoảng 275 triệu tham số, khoảng 0,3 GB | OpenRAIL | Một mô hình dịch cả hai chiều Anh sang Việt và Việt sang Anh. Trên bộ thử FLORES-200 đạt chrF 60,9 (Anh sang Việt) và 64,9 (Việt sang Anh). Dịch bằng cách chọn từ có xác suất cao nhất ở mỗi bước (greedy), vì cách tìm nhiều nhánh (beam) làm bản dịch lệch nghĩa |
| Thay thế | OPUS-MT en-vi và vi-en của Helsinki-NLP, chuyển sang CTranslate2 | Mỗi chiều khoảng 0,1 GB | Apache-2.0 | Nhỏ và nhanh hơn, chất lượng thấp hơn |

Điều kiện chuyển sang OPUS-MT: thời gian dịch một câu vượt 0,8 giây với hơn 5% số câu trên máy đang chạy, hoặc trên bộ thử nội bộ OPUS-MT cho điểm chất lượng cao hơn envit5.

Mô hình envit5 được tự chuyển đổi từ bản gốc của VietAI bằng công cụ chuyển đổi của CTranslate2 trong layer bench, không dùng bản chuyển đổi sẵn của cá nhân trên mạng. Đầu vào phải có tiền tố `en: ` hoặc `vi: `; đầu ra có thể lặp lại tiền tố này và phải được cắt bỏ.

**Mô hình ngôn ngữ lớn không dùng cho phụ đề trực tiếp.** Đo trên CPU laptop i5, mô hình 0,6 tỷ tham số sinh khoảng 35 từ con (token) mỗi giây, mô hình 3,8 tỷ tham số khoảng 7 token mỗi giây. Một câu phụ đề tiếng Việt cần 25 đến 35 token, tức mất 1 đến 7 giây. Các mô hình như TranslateGemma 4B, Qwen hay Gemma vì vậy không dùng cho phụ đề trực tiếp trên máy tính phổ thông.

**Không dùng:** NLLB-200 (giấy phép cấm dùng thương mại, nhà phát hành ghi không dành cho sản phẩm), VinAI Translate (giấy phép AGPL-3.0 buộc toàn bộ ứng dụng theo giấy phép này), HY-MT của Tencent (giấy phép loại trừ một số khu vực).

### 4.7. Bộ thuật ngữ

| Mục | Lựa chọn |
|---|---|
| Cách làm | Trước khi dịch, thay mỗi thuật ngữ trong câu bằng một ký hiệu giữ chỗ; dịch; rồi thay ký hiệu bằng bản dịch đã định trong bộ thuật ngữ |
| Lưu trữ | Mỗi gói dịch có một bộ thuật ngữ mặc định; người dùng thêm bộ thuật ngữ riêng dạng bảng hai cột |
| Kiểm soát | Đếm số ký hiệu giữ chỗ bị mô hình làm hỏng. Nếu hỏng, dịch lại câu không che thuật ngữ và ghi vào nhật ký |

Không đưa bộ thuật ngữ vào câu lệnh của mô hình ngôn ngữ lớn, vì phiên bản này không dùng mô hình ngôn ngữ lớn.

### 4.8. Giao diện, chế độ web và chế độ ứng dụng

Giao diện là một trang web, dùng chung cho hai chế độ chạy. Chế độ web được làm trước để kiểm thử và đo toàn bộ sản phẩm sớm; chế độ ứng dụng chỉ thêm phần vỏ ở chặng cuối.

| Mục | Lựa chọn |
|---|---|
| Giao diện | React và TypeScript, biên dịch bằng Vite thành trang web tĩnh; engine phục vụ trang này từ máy chủ cục bộ của chính nó |
| Chế độ web (làm trước) | Engine khởi động máy chủ cục bộ rồi mở trình duyệt mặc định tới địa chỉ của trang, kèm mã phiên trong tham số địa chỉ. Trình duyệt hỗ trợ: Microsoft Edge và Google Chrome bản hiện hành |
| Phát triển giao diện | Máy chủ phát triển của Vite chạy ở cổng riêng; engine chỉ chấp nhận đúng địa chỉ đó khi được bật bằng cấu hình phát triển |
| Chế độ ứng dụng (làm sau cùng) | pywebview, thư viện Python mở cùng trang web trong cửa sổ riêng bằng WebView2 (bộ hiển thị web của Microsoft Edge, có sẵn trên hầu hết máy Windows 10 và 11); thêm hộp thoại của hệ điều hành (chọn tệp, chọn nơi lưu) |
| Kết nối với engine | Máy chủ web FastAPI chạy trong engine, chỉ nhận kết nối từ chính máy (địa chỉ 127.0.0.1), cổng chọn ngẫu nhiên khi khởi động (cố định được bằng cấu hình), kèm mã phiên ngẫu nhiên. Engine kiểm tra thêm tiêu đề Host và Origin của mọi yêu cầu, để một trang web lạ mở trong cùng trình duyệt không điều khiển được engine |
| Gửi phụ đề | WebSocket; mỗi bản tin có số thứ tự để giao diện bỏ bản tin cũ và nối lại sau khi mất kết nối hay tải lại trang. Engine vẫn cho nhiều giao diện cùng nhận một dòng phụ đề (thẻ thứ hai); cửa sổ phụ đề riêng và lớp phủ không còn trong sản phẩm từ 1.0.0 |
| Xác nhận đã hiển thị | Giao diện gửi lại thời điểm đã vẽ phụ đề lên màn hình, kèm mã riêng của giao diện, để đo độ trễ tới mắt người xem trên đúng một giao diện |
| Tệp từ người dùng | Chế độ web: gói ngôn ngữ được tải lên qua HTTP; tệp chẩn đoán được tải về qua HTTP. Chế độ ứng dụng: thêm cách chọn đường dẫn bằng hộp thoại hệ điều hành |
| Cấu hình giao diện | Lưu phía engine, không lưu trong bộ nhớ của trình duyệt: cổng đổi mỗi lần khởi động làm trình duyệt coi đó là một trang khác và mất dữ liệu đã lưu |
| Thiếu WebView2 (chế độ ứng dụng) | Bộ cài kiểm tra; nếu máy chưa có WebView2 Runtime thì chạy Evergreen Bootstrapper của Microsoft đi kèm (cần mạng). Không có mạng hoặc cài lỗi thì ứng dụng mở bằng trình duyệt (chế độ web) |

Lý do làm chế độ web trước: toàn bộ chuỗi xử lý và giao diện được kiểm thử, đo độ trễ tới màn hình và dùng thử ngay mà không chờ đóng gói; rủi ro riêng của đóng gói (phần mềm diệt virus, thư viện Visual C++, WebView2) được xử lý một lần ở chặng cuối. Để rủi ro đó không bị phát hiện quá muộn, chặng chuỗi xử lý có một lần dựng thử PyInstaller để biết sớm thư viện native nào khó đóng gói (xem tài liệu Quy trình).

Lý do chọn pywebview thay vì Tauri hay Electron cho chế độ ứng dụng: chỉ một tiến trình, chỉ một lần đóng gói, giữ nguyên trang web và kết nối WebSocket của chế độ web, không thêm ngôn ngữ Rust hay Node.js vào bộ cài. Tauri là phương án cho giai đoạn sau, khi cần cửa sổ phụ đề nổi trên ứng dụng khác hoặc khi chuyển lõi sang mã máy.

### 4.9. Nhật ký và chẩn đoán

| Mục | Lựa chọn |
|---|---|
| Định dạng | JSON Lines: mỗi dòng là một sự kiện dạng JSON |
| Nội dung mỗi sự kiện | Tên khâu, loại sự kiện, mã câu, thời điểm trong dòng âm thanh, thời điểm theo đồng hồ máy |
| Đồng hồ | Khoảng thời gian đo bằng đồng hồ đơn điệu (không bị lùi khi đổi giờ máy); mốc so với giao diện dùng đồng hồ hệ thống |
| Chế độ bình thường | Chỉ ghi thời điểm và số đo, không ghi chữ và âm thanh |
| Chế độ đo | Bật bằng tay, ghi thêm chữ nhận dạng, bản dịch và tệp âm thanh, để bench tính chỉ số |
| Thông tin môi trường | Đầu mỗi phiên ghi phiên bản ứng dụng, phiên bản thư viện, gói ngôn ngữ đang dùng, thông tin CPU và RAM, mức máy được chọn |
| Chẩn đoán | Nút "Xuất chẩn đoán" gom nhật ký, cấu hình và kết quả kiểm tra máy thành một tệp zip, không kèm âm thanh |
| Vị trí | `%LOCALAPPDATA%\LiveTranslate\logs`, giữ tối đa một dung lượng cố định, tự xóa nhật ký cũ |

### 4.10. Gói ngôn ngữ

Gói ngôn ngữ là cách hiện thực yêu cầu "thêm, gỡ ngôn ngữ như ghép lego". Ranh giới khớp với cách chia của kiến trúc dự án: phần code đọc và chạy mô hình là adapter, phần dữ liệu mô tả mô hình là cấu hình.

**Bảng 4.5. Hai thứ cần phân biệt**

| Thứ | Là gì | Khi thêm cái mới |
|---|---|---|
| Loại mô hình | Một adapter trong engine biết cách chạy một họ mô hình, ví dụ: mô hình nhận dạng theo đoạn của sherpa-onnx, mô hình nhận dạng theo dòng của sherpa-onnx, mô hình dịch của CTranslate2 | Phải viết adapter mới |
| Gói | Một thư mục chứa mô hình của một ngôn ngữ hoặc một chiều dịch, kèm tệp mô tả | Chỉ chép thư mục vào, không sửa code, nếu gói dùng loại mô hình đã có |

**Bảng 4.6. Nội dung tệp mô tả gói (`manifest.json`)**

| Trường | Ý nghĩa |
|---|---|
| Mã gói, phiên bản | Định danh duy nhất và phiên bản của gói |
| Loại | Lọc tiếng nói, nhận dạng hoặc dịch |
| Ngôn ngữ | Với gói nhận dạng: ngôn ngữ nghe được. Với gói dịch: danh sách các chiều dịch, ví dụ envit5 khai cả Anh sang Việt và Việt sang Anh |
| Loại mô hình | Adapter nào chạy gói này |
| Chế độ chốt | Chạy theo dòng thật, chạy lại theo đoạn, hoặc chỉ chốt câu |
| Cần thêm dấu câu | Có hoặc không |
| Mức máy tối thiểu | Gói chỉ được chọn trên máy từ mức này trở lên |
| Số luồng khuyến nghị | Số nhân CPU nên dùng |
| Danh sách tệp | Tên tệp và mã kiểm tra SHA-256 của từng tệp (mã để phát hiện tệp hỏng hoặc bị sửa) |
| Giấy phép | Tên giấy phép, câu ghi nguồn bắt buộc, đường dẫn tới nguồn gốc |
| Phiên bản engine tối thiểu | Engine cũ hơn thì từ chối nạp gói |

**Chọn đường dịch.** Nếu có gói dịch trực tiếp giữa hai ngôn ngữ thì dùng. Nếu không, dịch qua tiếng Anh làm trung gian, tối đa một lần trung gian.

**Phân phối gói.** Bộ cài chứa sẵn gói Anh và Việt đủ cho mức tối thiểu, để ứng dụng chạy ngay khi không có mạng (mạng của tổ chức có thể chặn trang tải mô hình). Ở chế độ web, các gói này được nhập một lần vào thư mục dữ liệu. Gói khác được nhập từ tệp zip: tải tệp lên qua giao diện ở chế độ web, hoặc chọn tệp bằng hộp thoại ở chế độ ứng dụng (ví dụ tệp chép qua USB). Tải gói trực tiếp qua mạng trong ứng dụng để cho phiên bản sau; khi làm: tải tiếp được phần đang dở, kiểm tra mã SHA-256, giải nén vào thư mục tạm rồi mới đổi tên sang thư mục chính thức, để gói hỏng không bao giờ nằm trong thư mục gói. Gói lấy từ Hugging Face được ghim theo mã phiên bản cụ thể, không theo tên nhánh.

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

**Bảng 4.7. Gói trong bộ cài**

| Gói | Kích thước ước tính |
|---|---|
| Silero VAD | Khoảng 2 MB |
| Nhận dạng tiếng Việt (Zipformer) | Khoảng 74 MB |
| Nhận dạng tiếng Anh (Parakeet 0.6B int8) | Khoảng 0,7 GB |
| Dịch Anh và Việt (envit5 int8) | Khoảng 0,3 GB |
| Tổng bộ cài, kèm thư viện và WebView2 Bootstrapper | Khoảng 1,07 GB (3.0.0) |

Nếu điều kiện chuyển ở Bảng 4.2 xảy ra cho tiếng Anh, gói tiếng Anh nhẹ được đưa vào bộ cài và Parakeet 0.6B trở thành gói tải thêm cho máy khuyến nghị.

### 4.11. Kiểm tra máy và chọn mức

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

Thông số tĩnh (số nhân, dung lượng RAM) không đoán trước được việc nhận dạng và dịch tranh nhau CPU. Vì vậy ứng dụng chọn mức bằng hai bước.

**Bảng 4.8. Hai bước kiểm tra**

| Bước | Kiểm tra gì | Khi nào |
|---|---|---|
| Kiểm tra tĩnh | Phiên bản Windows; CPU có AVX2 hay không; số nhân thật; dung lượng RAM và số thanh RAM (đọc qua WMI, công cụ truy vấn phần cứng của Windows) để biết máy có chạy kênh đơn không; dung lượng ổ trống; WebView2; tín hiệu micro; mã SHA-256 của các gói | Mỗi lần khởi động |
| Hiệu chuẩn | Chạy toàn bộ chuỗi nhận dạng và dịch cùng lúc trên một đoạn âm thanh tiếng Việt và một đoạn tiếng Anh, mỗi đoạn 10 giây, đi kèm bộ cài; đo tốc độ nhận dạng, thời gian chốt câu, thời gian dịch | Lần chạy đầu, khi đổi gói, hoặc khi người dùng yêu cầu. Tự hiệu chuẩn lại khi đổi giữa cắm sạc và chạy pin để phiên bản sau |

Kết quả hiệu chuẩn quyết định mức máy, số luồng cho từng khâu và có hiện chữ tạm hay không. **Từ 1.0.0 việc này chạy ngầm hoàn toàn, giao diện không hiện kết quả** (người dùng không làm được gì với thông tin đó, và phép đo chỉ tương đối): hồ sơ `below_minimum` do hiệu chuẩn được đo lại một lần ở lần kiểm tra kế tiếp, giữ mức cao hơn. Bản 2.0 lấy chiều nặng hơn khi phiên có nhiều làn. Máy có một thanh RAM 8 GB được hiện lời khuyên lắp thêm thanh RAM nếu phép đo trên máy thử cho thấy hai thanh nhanh hơn rõ rệt.

**Bảng 4.9. Cấu hình theo mức máy**

| Mục | Dưới mức tối thiểu | Mức tối thiểu | Mức khuyến nghị |
|---|---|---|---|
| Chữ tạm | Tắt | Cập nhật mỗi 0,5 đến 1,5 giây | Cập nhật mỗi 0,3 đến 0,8 giây |
| Luồng nhận dạng / dịch | 2 / 1 | 2 đến 3 / 1 đến 2 | 3 đến 4 / 2 |
| Nhận dạng tiếng Anh | Gói tiếng Anh nhẹ | Parakeet 0.6B, hoặc gói nhẹ nếu không đạt ngưỡng | Parakeet 0.6B |
| Dịch | envit5, hoặc OPUS-MT nếu quá chậm | envit5 | envit5 |
| Bộ nhớ ứng dụng dùng, ước tính | 1,2 đến 1,6 GB | 1,5 đến 2 GB | 2 đến 3 GB |

### 4.12. Đóng gói và cài đặt (chặng cuối)

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

Đóng gói làm sau cùng, khi chế độ web đã đạt các cổng về độ trễ, chất lượng và độ bền. Mọi lựa chọn dưới đây áp dụng cho chặng đó; riêng bản zip chạy trực tiếp dùng được cho cả chế độ web.

| Mục | Lựa chọn |
|---|---|
| Đóng gói engine | PyInstaller 6.22 trở lên, chế độ một thư mục (onedir: chương trình và thư viện nằm trong một thư mục, không tự giải nén mỗi lần chạy) |
| Không dùng | Chế độ một tệp duy nhất (onefile) và công cụ nén UPX, vì cả hai hay bị phần mềm diệt virus nhận nhầm là mã độc |
| Thư viện native trong bộ cài | Lõi mô hình chỉ hai họ: sherpa-onnx (có ONNX Runtime bên trong) và CTranslate2; không cài thêm gói onnxruntime riêng để tránh hai bản thư viện trùng nhau. Ngoài lõi, bộ cài còn các thư viện native của pywebview (.NET: ClrLoader, Python.Runtime, WebView2Loader), PortAudio (sounddevice) và libiomp5md (CTranslate2) |
| Bộ cài | Inno Setup 6, cài theo người dùng hiện tại vào `%LOCALAPPDATA%\Programs\LiveTranslate`, không cần quyền admin |
| Thư viện Visual C++ | Ba tệp thư viện chạy Visual C++ mà ONNX Runtime và CTranslate2 cần được đặt ngay cạnh tệp chạy, vì bộ cài chính thức của Microsoft đòi quyền admin |
| WebView2 | Kèm Evergreen Bootstrapper, chỉ chạy khi máy chưa có runtime (cần mạng); Windows 10/11 cập nhật thường đã có sẵn. Bản Standalone (~170 MB) không dùng (chủ dự án quyết 16/11) |
| Dữ liệu người dùng | `%LOCALAPPDATA%\LiveTranslate\` chứa gói ngôn ngữ, cài đặt, nhật ký; tách khỏi thư mục chương trình để cập nhật hay cài lại không mất dữ liệu |
| Gỡ cài đặt | Hỏi người dùng có xóa gói ngôn ngữ và nhật ký hay không |
| Bản dự phòng | Bản zip chạy trực tiếp (`packaging/portable_kit`) **chỉ là công cụ cho máy thử**, không phải sản phẩm giao (chủ dự án quyết 16/11). Sản phẩm giao là bộ cài |
| Ký số | Không ký số. Lần chạy đầu Windows hiện cảnh báo SmartScreen; tài liệu cài đặt có hình hướng dẫn chọn "More info" rồi "Run anyway" |
| Cập nhật | Không có cập nhật tự động; bản mới cài đè lên bản cũ |

Lý do chọn PyInstaller: được duy trì đều, có ứng dụng nhận dạng giọng nói thật trên Windows đã phát hành theo đúng cách này (Buzz dùng Python, PyInstaller và Inno Setup, cũng không ký số). Nuitka cũng bị phần mềm diệt virus nhận nhầm và cần thêm trình biên dịch C. Phương án thay thế: dùng bản Python nhúng của python.org kèm thư viện dựng sẵn, chạy bằng lệnh `pythonw -m`, khi PyInstaller gặp lỗi không khắc phục được với một thư viện native.

---

## Phần 5. Môi trường phát triển và dựng bản phát hành

### 5.1. Phiên bản phần mềm

**Bảng 5.1. Môi trường chung**

| Hạng mục | Phiên bản |
|---|---|
| Hệ điều hành phát triển | Windows 11 64 bit |
| Python | 3.11 (cài trực tiếp trên máy phát triển; bản phát hành và script đo dùng môi trường ảo riêng, xem mục 5.2) |
| Node.js (chỉ để biên dịch giao diện) | Bản hỗ trợ dài hạn (LTS) hiện hành |
| Trình duyệt thử (chế độ web) | Microsoft Edge và Google Chrome bản hiện hành |

> Đã thay (01/12/2026): giá trị đúng với mã 5.0.0 xem §12.5. Phần dưới giữ để truy vết.

**Bảng 5.2. Thư viện của engine (có trong bộ cài)**

| Thư viện | Phiên bản tối thiểu | Việc |
|---|---|---|
| sherpa-onnx | 1.13.7 | VAD, nhận dạng |
| ctranslate2 | 4.8.3 | Dịch |
| sentencepiece | 0.2 | Tách từ cho mô hình dịch |
| sounddevice | 0.5 | Thu âm |
| soxr | Bản ổn định hiện hành | Chuyển tần số lấy mẫu |
| numpy | Bản tương thích với sherpa-onnx và ctranslate2 | Xử lý mảng âm thanh |
| fastapi, uvicorn | Bản ổn định hiện hành | Máy chủ cục bộ, WebSocket |
| pywebview | Bản ổn định hiện hành | Cửa sổ ứng dụng (chỉ chế độ ứng dụng, chặng cuối) |
| pyinstaller | 6.22 | Đóng gói |

Phiên bản cụ thể của từng thư viện được ghim (ghi chính xác số phiên bản) trong tệp danh sách thư viện của engine ở lần dựng bản đầu tiên, và chỉ đổi khi có lý do ghi trong nhật ký thay đổi.

**Bảng 5.3. Thư viện của bench (không có trong bộ cài)**

| Thư viện | Việc |
|---|---|
| jiwer | Tính tỷ lệ lỗi từ của nhận dạng |
| sacrebleu | Tính điểm chrF++ của bản dịch |
| unbabel-comet, PyTorch bản CPU | Tính điểm COMET (điểm chất lượng dịch do một mô hình chấm), dùng mô hình wmt22-comet-da (Apache-2.0) |
| transformers | Chuyển đổi mô hình dịch sang CTranslate2 |

### 5.2. Quy tắc dựng bản phát hành

Máy phát triển dùng chung một bản Python cho cả engine và bench, nên trong đó có PyTorch và các thư viện của bench. PyInstaller gom mọi thư viện mà engine nhập vào, nên chỉ cần một lệnh nhập gián tiếp là PyTorch lọt vào bộ cài.

| Quy tắc | Cách kiểm |
|---|---|
| Bản phát hành chỉ dựng từ một môi trường ảo Python (venv, tức một bản Python riêng có bộ thư viện riêng, không ảnh hưởng tới Python của máy) chỉ chứa thư viện ở Bảng 5.2 | Môi trường ảo được tạo mới từ tệp danh sách thư viện đã ghim mỗi lần dựng bản phát hành. Các script khảo sát và đo cũng chạy trong môi trường ảo riêng của chúng, để kết quả đo lặp lại được |
| Engine không được cần PyTorch | Khi khởi động ở chế độ kiểm tra, engine báo lỗi nếu nhập được PyTorch; danh sách thư viện trong thư mục bộ cài được so với danh sách cho phép |
| Mỗi bản dựng phải kiểm được nguồn gốc | Ghi mã phiên bản của mã nguồn, danh sách thư viện và mã SHA-256 của các gói ngôn ngữ vào tệp thông tin bản dựng |

---

## Phần 6. Giấy phép và nghĩa vụ

Dự án không thương mại; công cụ được phát miễn phí, nhưng người dùng có thể là cá nhân hoặc tổ chức, và dùng cả trong công việc. Các giấy phép cấm dùng thương mại (loại NC, non-commercial) thường được hiểu là cấm cả việc một doanh nghiệp dùng vào hoạt động của mình, dù không bán gì; cách hiểu này còn tranh cãi và tài liệu này không phải ý kiến pháp lý. Để không phụ thuộc vào cách hiểu đó, gói mặc định chỉ chứa thành phần cho phép tổ chức sử dụng. Việc này không làm giảm chất lượng, vì mỗi khâu đều có lựa chọn tốt với giấy phép mở.

**Bảng 6.1. Thành phần và nghĩa vụ**

| Thành phần | Giấy phép | Nghĩa vụ khi phân phát | Vai trò |
|---|---|---|---|
| sherpa-onnx | Apache-2.0 | Kèm văn bản giấy phép và tệp NOTICE | Mặc định |
| ONNX Runtime (bên trong sherpa-onnx) | MIT | Kèm thông báo bản quyền | Mặc định |
| CTranslate2 | MIT | Kèm thông báo bản quyền | Mặc định |
| Silero VAD | MIT | Kèm văn bản giấy phép | Mặc định |
| Zipformer tiếng Việt bản 20/04/2025 | Apache-2.0 | Kèm văn bản giấy phép, ghi nguồn và ghi rõ đã chuyển đổi | Mặc định |
| Parakeet TDT 0.6B v2 | CC-BY-4.0 | Ghi tên tác giả, ghi rõ đã chuyển sang int8 | Mặc định |
| envit5-translation | OpenRAIL | Chuyển nguyên các điều khoản giới hạn sử dụng của giấy phép tới người dùng, trong màn hình giấy phép và tệp thông báo | Mặc định |
| OPUS-MT en-vi, vi-en | Apache-2.0 | Kèm văn bản giấy phép | Thay thế |
| PhoWhisper | BSD-3-Clause | Kèm thông báo bản quyền | Thay thế |
| Qwen3-ASR | Apache-2.0 | Kèm văn bản giấy phép | Gói tải thêm |
| PyInstaller, pywebview, FastAPI, sounddevice, PortAudio, Inno Setup | GPL kèm ngoại lệ cho chương trình đóng gói, BSD, MIT, MIT, MIT, giấy phép riêng của Inno Setup | Kèm thông báo | Công cụ |
| WebView2, thư viện Visual C++ | Điều khoản phân phát lại của Microsoft | Phân phát đúng theo hướng dẫn của Microsoft | Đi kèm bộ cài |
| Zipformer tiếng Việt 30M, moonshine-base-vi | CC-BY-NC-ND-4.0; giấy phép cộng đồng Moonshine | Cấm dùng thương mại | Không dùng |
| NLLB-200 | CC-BY-NC-4.0 | Cấm dùng thương mại | Chỉ dùng trong bench để so sánh |
| TEN VAD | Apache-2.0 kèm điều khoản không cạnh tranh | | Không dùng |
| VinAI Translate | AGPL-3.0 | Buộc toàn bộ ứng dụng theo AGPL | Không dùng |

Bộ cài kèm tệp `THIRD_PARTY_NOTICES` tổng hợp mọi giấy phép. Ứng dụng có màn hình "Giấy phép", lấy nội dung từ tệp mô tả của từng gói đang cài, nên khi người dùng thêm hay gỡ gói, phần ghi nguồn tự cập nhật theo.

Mọi giấy phép ở cột "Mặc định" phải được đối chiếu với văn bản giấy phép gốc tại đúng phiên bản sẽ đóng gói, và lưu bản chụp văn bản đó cùng ngày đối chiếu trong kho mã. Nếu văn bản gốc khác với bảng này, thành phần đó chuyển sang phương án thay thế của nó.

---

## Phần 7. Tiêu chí kỹ thuật

**Bảng 7.1. Tiêu chí bắt buộc**

| STT | Tiêu chí |
|---|---|
| 1 | Chế độ web: khởi động bằng một lệnh (hoặc từ bản chạy trực tiếp), tự mở giao diện trên Edge và Chrome bản hiện hành. Chế độ ứng dụng: cài, chạy và gỡ được trên Windows 10 22H2 và Windows 11 sạch, bằng tài khoản không có quyền admin, kể cả khi tên tài khoản có dấu tiếng Việt |
| 2 | Không cần mạng để chạy (và để cài, ở chế độ ứng dụng) với gói Anh và Việt |
| 2b | Máy chủ cục bộ chỉ nhận lời gọi từ chính máy, có mã phiên đúng, Host và Origin đúng; trang web lạ mở trong cùng trình duyệt không điều khiển được engine |
| 3 | Chỉ dùng CPU; không yêu cầu card đồ họa |
| 4 | Engine chạy không cần PyTorch |
| 5 | Phần mềm diệt virus mặc định của Windows (Microsoft Defender) không cảnh báo bản phát hành |
| 6 | Thêm hoặc gỡ một gói dùng loại mô hình đã hỗ trợ mà không sửa code; gói hỏng hoặc sai mã kiểm tra bị từ chối |
| 7 | Mọi lỗi thường gặp (micro bị tắt quyền, thiếu WebView2, thiếu thư viện, máy dưới mức tối thiểu) được báo bằng thông điệp dễ hiểu, không treo ứng dụng |
| 8 | Chạy bình thường không lưu âm thanh và nội dung lời nói |
| 9 | Mọi khâu ghi nhật ký đủ để đo độ trễ và chất lượng |

**Bảng 7.2. Ngưỡng dùng để chốt các lựa chọn ở Phần 4**

Các ngưỡng này đo khi nhận dạng và dịch chạy cùng lúc, trong lúc máy chạy một tải nền điển hình: một trình duyệt nhiều thẻ và một ứng dụng gọi video. "p95" là giá trị mà 95% số lần đo không vượt quá.

| Chỉ số | Mức tối thiểu | Mức khuyến nghị |
|---|---|---|
| Thời gian từ khi người nói dứt câu đến khi bản dịch hiện, p95 | Không quá 3 giây | Không quá 2 giây |
| Thời gian từ khi người nói dứt câu đến khi câu gốc được chốt, p95 | Không quá 1,5 giây | Không quá 1 giây |
| Thời gian từ khi bắt đầu nói đến khi chữ tạm đầu tiên hiện, p95 | Không quá 1,5 giây | Không quá 1 giây |
| Thời gian dịch một câu, p95 | Không quá 0,5 giây | Không quá 0,3 giây |
| Tỷ lệ lỗi từ tiếng Việt, micro gần | Không quá 15% | Không quá 15% |
| Tỷ lệ lỗi từ tiếng Anh, micro gần | Không quá 12% | Không quá 12% |
| Tiếng Anh giọng Việt (mức riêng, 16/11/2026): tỷ lệ lỗi từ, micro gần | Không quá 25% | Không quá 12% (mục tiêu dài hạn) |
| Tiếng Anh giọng Việt (mức riêng, 16/11/2026; khuyến nghị sửa 18/11): dứt câu → câu gốc chốt, p95 | Không quá 2,5 giây | Không quá 1,5 giây (v4); 1 giây là mục tiêu dài hạn |
| Tiếng Anh giọng Việt (mức riêng, 16/11/2026): dứt câu → bản dịch hiện, p95 | Không quá 3,5 giây | Không quá 2 giây (mục tiêu dài hạn) |
| Tổng CPU ứng dụng dùng, p95 | Không quá 60% | Không quá 40% |
| Bộ nhớ ứng dụng dùng, đỉnh (**đo bằng working set**; báo thêm commit đỉnh) | Không quá 2 GB working set (bản 1.0.0: chưa kiểm trên máy tối thiểu thật; commit đỉnh đo được 3,5-4,1 GB) | Không quá 3 GB working set |
| Khởi động lần đầu đến khi sẵn sàng | Không quá 25 giây | Không quá 20 giây |
| Chạy liên tục 3 giờ | Không lỗi dừng; độ trễ cuối phiên không tăng quá 20% so với đầu phiên; bộ nhớ không tăng quá 10% | Như mức tối thiểu |


Mức riêng cho tiếng Anh giọng Việt (chủ dự án duyệt 16/11/2026, v4 Khóa A-v4): các dòng tiếng Anh ở trên đặt cho giọng bản ngữ và chưa từng đạt với người Việt nói tiếng Anh. Số đo qua engine (B-011, bộ phát triển, ngưỡng im lặng 450 ms): WER khoảng 21 %, chốt câu p95 2,1 s, phần lớn do giải mã lại cả câu dài của mô hình nhận dạng offline. Mức khuyến nghị cũ chỉ đạt được bằng mô hình streaming hoặc tinh chỉnh theo giọng (ngoài v4). Các dòng không ghi "giọng Việt" giữ nguyên. Mức khuyến nghị 1,5 s (chủ dự án duyệt 18/11) để máy chuẩn đạt `recommended` ở `assess_machine` (chốt câu đoạn hiệu chuẩn tiếng Anh khoảng 0,8-1,3 s, D-1); `assess_machine` áp mức riêng này cho đoạn hiệu chuẩn tiếng Anh, tiếng Việt giữ dòng chung.

---

## Phần 8. Rủi ro kỹ thuật chính

**Bảng 8.1. Rủi ro**

| Mức | Rủi ro | Cách giảm |
|---|---|---|
| Nghiêm trọng | Chất lượng nhận dạng tiếng Việt trên lời nói tự nhiên (hội thoại, giảng giải), micro laptop, có chêm tiếng Anh thấp hơn kỳ vọng | Đo trên bản ghi lời nói tự nhiên ngay hai tuần đầu; giữ PhoWhisper-small làm phương án thay thế |
| Nghiêm trọng | Nhận dạng và dịch tranh nhau CPU và băng thông bộ nhớ trên máy 4 nhân một thanh RAM | Chia số luồng cố định cho từng khâu; khâu dịch chỉ nhận câu đã chốt; chữ tạm cập nhật thưa dần khi máy chậm; hiệu chuẩn chọn mức |
| Cao | Thiếu dấu câu làm bản dịch kém | Quy tắc tách câu theo đoạn nói; đo chênh lệch; thêm mô hình dấu câu nếu vượt ngưỡng |
| Cao | Phần mềm diệt virus hoặc chính sách của tổ chức chặn chương trình (chặng đóng gói) | Đóng gói một thư mục, không nén; gửi mẫu cho Microsoft kiểm tra mỗi bản phát hành; có bản zip chạy trực tiếp |
| Cao | Văn bản giấy phép gốc khác với thông tin hiện có | Đối chiếu văn bản gốc trước khi đóng gói; mỗi thành phần mặc định có phương án thay thế |
| Trung bình | Thiếu thư viện Visual C++ hoặc hai bản ONNX Runtime trùng nhau | Đặt thư viện cạnh tệp chạy; chỉ một bản ONNX Runtime; thử trên Windows sạch |
| Trung bình | Micro bị chính sách tắt quyền, tai nghe Bluetooth chất lượng thấp, cắm rút giữa phiên | Kiểm tra tín hiệu khi khởi động; cảnh báo rõ; tự mở lại luồng thu |
| Cao | Trang web lạ mở trong cùng trình duyệt gọi vào máy chủ cục bộ (chế độ web) | Chỉ bind 127.0.0.1; mã phiên ngẫu nhiên; kiểm tra Host và Origin; thử bằng một trang web khác ở bài kiểm tra W2 |
| Trung bình | Đóng gói làm sau cùng nên lỗi đóng gói lộ muộn | Một lần dựng thử PyInstaller ở chặng chuỗi xử lý; giữ danh sách thư viện native tối thiểu |
| Trung bình | Máy Windows 10 không có WebView2 và không có mạng | Bootstrapper cần mạng nên không cài được; ứng dụng mở bằng trình duyệt (chế độ web) |
| Thấp | Windows 10 hết được cập nhật bảo mật | Thử trên Windows 10 22H2 sạch trong mọi đợt kiểm tra |

---

## Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| ASR | Nhận dạng tiếng nói: chuyển âm thanh thành chữ |
| VAD | Lọc tiếng nói: phát hiện đoạn có người nói và điểm người nói dứt câu |
| MT | Dịch máy |
| Chữ tạm, câu chốt | Chữ còn có thể thay đổi khi người nói chưa nói xong; câu đã ổn định, không thay đổi nữa |
| Độ trễ | Thời gian từ lúc người nói dứt câu đến lúc phụ đề hiện trên màn hình |
| Tỷ lệ lỗi từ | Tỷ lệ từ bị nghe sai, thiếu hoặc thừa so với bản chép đúng. Với tiếng Việt, mỗi tiếng được tính là một từ |
| chrF++, COMET | Hai điểm chất lượng dịch: chrF++ so bản dịch máy với bản dịch đúng theo cụm ký tự và cụm từ; COMET do một mô hình học máy chấm |
| int8 | Lưu trọng số mô hình bằng số nguyên 8 bit để mô hình nhỏ và nhanh hơn |
| Gói ngôn ngữ | Thư mục chứa mô hình của một ngôn ngữ hoặc một chiều dịch, kèm tệp mô tả |
| Adapter | Phần code trong engine biết cách chạy một họ mô hình |
| Chế độ web | Engine chạy máy chủ cục bộ, giao diện mở trong trình duyệt; được làm trước |
| Chế độ ứng dụng | Engine và giao diện đóng gói thành ứng dụng Windows có cửa sổ riêng và bộ cài; làm sau cùng |
| Chế độ chỉ phụ đề | Ngôn ngữ hiển thị trùng ngôn ngữ người nói: không chạy khâu dịch |

---

## Nguồn chính

| Nội dung | Nguồn |
|---|---|
| Cấu hình máy tính phổ thông bán lẻ | fptshop.com.vn, phongvu.vn, thegioididong.com (truy cập 10/2026) |
| Tỷ lệ phiên bản Windows tại Việt Nam | gs.statcounter.com, mục Windows version, Việt Nam, tháng 9/2026 |
| Tốc độ và tỷ lệ lỗi các mô hình nhận dạng trên CPU | models.handy.computer (trang Anh và Việt) |
| sherpa-onnx, danh sách mô hình | github.com/k2-fsa/sherpa-onnx và k2-fsa.github.io/sherpa/onnx |
| Zipformer tiếng Việt | huggingface.co/zzasdf/viet_iter3_pseudo_label |
| Bảng xếp hạng nhận dạng tiếng Việt | vietaudio-team-vietnamese-asr-leaderboard.hf.space |
| Silero VAD | github.com/snakers4/silero-vad |
| Giới hạn của whisper_streaming | arXiv 2307.14743; github.com/ufal/whisper_streaming |
| envit5-translation | huggingface.co/VietAI/envit5-translation |
| CTranslate2 | pypi.org/project/ctranslate2; opennmt.net/CTranslate2 |
| Tốc độ mô hình ngôn ngữ lớn trên CPU | itsfoss.com, bài thử mô hình ngôn ngữ chạy không cần GPU |
| Đóng gói và ứng dụng tham chiếu | pyinstaller.org; github.com/chidiwilliams/buzz |
| WebView2 | learn.microsoft.com, mục WebView2 distribution |
| Inno Setup cài không cần admin | jrsoftware.org, mục PrivilegesRequired |
| Thu âm WASAPI | python-sounddevice.readthedocs.io |
| Quyền micro trên máy do tổ chức quản lý | support.microsoft.com, mục camera, microphone and privacy |

---

## Phần 9. Nhiều làn trong một phiên (bản 2.0)

**Căn cứ:** số đo E-013 (`results/engine/e013_report.md`, audit Đạt), máy phát triển i5-12450HX, đọc tệp thay micro, một giọng, bộ nhân 4 giả lập. Ba phương án đã thử: P1 (đổi tại chỗ, bỏ chunk) mất câu khi im lặng ≤ 800 ms; P1b (P1 cộng đệm chunk phát lại) không mất chữ nhưng đổi làn p95 ≈ 1,6-1,9 s vì dịch chỉ cho một run; **P2 (hai lần chạy có cổng, dùng chung mô hình) đổi làn ≈ 31 ms, 0 câu mất qua 50 lần đổi**, ngoại lệ giả lập 4 nhân im lặng 300 ms (p95 609 ms). Chọn P2.

| Mục | Lựa chọn |
|---|---|
| Đơn vị | Làn = ngôn ngữ nghe + danh sách đích; phiên 1..`max_lanes` làn (hợp đồng 2.0.0) |
| Nhận dạng | Mỗi làn một lần chạy `recognize_speech`; mô hình VAD/ASR dùng chung; chỉ lần chạy của làn đang nghe nhận âm thanh mới, các lần khác chốt nốt câu dở |
| Gốc thời gian | `stream_ms` là vị trí trong dòng của phiên; mỗi lần chạy trừ gốc riêng khi bắt đầu giữa dòng (lỗi đệm số 0 ở v1 chỉ lộ khi nhận dạng bắt đầu giữa dòng: 0,14 s ở 30 s, 2,3 s ở 10 phút) |
| Dịch | Một câu dịch sang mọi đích của làn; đường qua tiếng Anh dùng chung kết quả trung gian; khóa theo mô hình, không khóa toàn dịch vụ. An toàn luồng khi hai lần chạy dùng chung một mô hình CTranslate2 phải được chứng minh (Cổng G0 của E-014a) |
| Bộ nhớ | Hai ASR nạp: ≈ 3,0-3,6 GB private (commit), ≈ 1,2-1,9 GB working set; làn thứ hai nạp ở nền làm làn một chậm thêm (finalize ≈ 530 → 806 ms ở 4 nhân giả lập, n = 2). Máy 8 GB là rủi ro, ghi trung thực |
| Luồng | R1-R6 đo cho một nhận dạng cộng một dịch; hai nhận dạng chồng nhau lúc chốt câu dở cần đo lại ở nhịp thực (E-015) |
| Đã kiểm / chưa kiểm | Hai làn trên gói thật: kiểm bằng phiên tệp. Micro thật (WASAPI), máy yếu thật, nhiều giọng, ba làn trở lên: **chưa kiểm** |

## Phần 10. Bản 3 — thay đổi kỹ thuật (bổ sung 13/11/2026)

Các mục dưới đây cập nhật Phần 2, 4.6, 4.7, 6 và 7 cho v3; phần gốc giữ để truy vết. Chi tiết số đo: `.plans/v3/`.

### 10.1. Máy đo chuẩn (thay Phần 2 về vai trò ràng buộc)
Từ 11/11/2026 máy đo chuẩn là máy của chủ dự án (i5-12450HX, 8 nhân vật lý / 12 luồng, 32 GB). Ba mức máy và `assess_machine` vẫn chạy như v2; Bảng 7.2 vẫn là ngưỡng của sản phẩm cho mức máy, nhưng cổng v3 dùng A6 (p95 dịch ≤ 1000 ms) và A7 (RAM đỉnh engine ≤ 12 GB) trên máy chuẩn (`.plans/v3/thresholds.md`).

### 10.2. Dịch máy (bổ sung 4.6)
- **Lõi:** envit5 (275M, CTranslate2 int8, greedy, 2 luồng). Đã sàng lọc MADLAD-400-3B-MT (vi→en COMET tốt hơn nhưng p95 > 1,6 s) và NLLB-200-distilled 600M/1.3B (kém hơn envit5); tra soát độc lập S-015 tái lập envit5 đúng từng chữ. Quyết định: `.plans/v3/core_decision.md`.
- **Hậu xử lý (E-020, `translate_text`):** (1) luật ghép dấu sau giải mã lưu dạng dữ liệu theo mã ngôn ngữ đích (`[[detokenise_rules.en]]` trong `configs.toml`: rút gọn `n't`, `'s/'re/...`, gạch nối, giờ `h:mm`, ký hiệu tiền); tiếng Việt không có luật; (2) viết hoa chữ đầu bản dịch khi câu nguồn viết hoa (nhận Unicode); (3) câu nguồn ≥ 2 từ mà bản dịch trùng nguồn (sau chuẩn hóa) thì dịch lại đúng một lần ở beam 4, giữ bản mới nếu khác; `translate_ms` tính cả hai lượt. `beam_size` mặc định vẫn 1.
- **Ngữ cảnh câu trước:** thử dạng tiền tố bắt buộc của bộ giải mã (S-014), COMET giảm 0,03-0,14 và sinh câu rỗng; không dùng.
- **Số đo (bộ phát triển, chữ đúng):** COMET vi→en 0,8439 → 0,8472, en→vi 0,8738 → 0,8785; p95 dịch ~172-203 ms.

### 10.3. Bộ thuật ngữ (bổ sung 4.7)
Thuật ngữ được che bằng ký hiệu giữ chỗ `TERM{n}` trước khi dịch; mô hình không thấy từ thật nên dễ bỏ mạo từ hoặc hiểu sai câu khi mục quá chung. Khuyến nghị cho người soạn bộ thuật ngữ: chỉ dùng **cụm danh từ nhiều từ** (vế tiếng Anh ≥ 2 từ); tránh động từ (ví dụ "đăng xuất" → "log out" sinh "being log out") và từ đơn chung. Đây là hướng dẫn dữ liệu người dùng, không phải code.

### 10.4. Giấy phép (cập nhật Phần 6)
Điều cấm 5 (cấm giấy phép không cho doanh nghiệp) bỏ 11/11/2026: dự án phi thương mại; thay bằng nghĩa vụ ghi giấy phép và nguồn của mọi mô hình. Bản chuyển đổi của bên thứ ba được dùng khi plan nêu kho, commit và băm.

### 10.5. Kết quả cả chuỗi (bổ sung Phần 7)
M1-audio (12/11, `.plans/v3/m1_audio_results.md`): WER nhận dạng tiếng Việt 4-6 %, tiếng Anh 18-28 % (một giọng người Việt); thời gian tới bản dịch p95 ≤ 1,7 s (vi) và 1,5-2,5 s (en, chủ yếu do giải mã Parakeet và chờ VAD); RAM đỉnh ~1,7 GB. Khóa B chỉ canh chuỗi không hỏng vì v3 không đổi nhận dạng.

## Phần 11. Bản 4: tiếng Nga và ba làn (bổ sung 30/11/2026)

- **Nhận dạng tiếng Nga.** Dùng Vosk ru qua sherpa-onnx. Đã khảo sát GigaAM v2 RNN-T, Parakeet v3 và Vosk ru trên FLEURS-ru và Golos (S-018).
- **Dịch.**
  - en↔ru dùng OPUS-MT tc-big, chuyển sang CTranslate2 int8.
  - vi↔ru đi qua tiếng Anh. Bộ thuật ngữ áp theo từng chặng (hợp đồng 2.3.0).
- **Làn.** `max_lanes` tăng từ 2 lên 3 (hợp đồng 2.3.0). Mô hình vẫn dùng chung giữa các làn.
- **Tiếng Anh giọng Việt.** Mức chốt câu khuyến nghị 1,5 s, chủ dự án chốt ngày 18/11.

## Phần 12. Bản 5: ghép câu, dấu câu, tiếng Đức, bộ đệm trước (bổ sung 30/11/2026)

### 12.1. Ghép câu và dấu câu (A1, A2)

- **Mô hình dấu câu:** `horizon_small`, loại `onnx_token_classifier`, chạy bằng onnxruntime và tokenizers. Engine chỉ thêm hai thư viện này, **không** dùng PyTorch. Gói `punct` mới (hợp đồng 2.6.0) liệt kê các ngôn ngữ đã kiểm, hiện gồm cả de.
- **Cách chạy khi `punct_pack` có trong route:**
  - Bỏ dấu và chữ hoa có sẵn trong chữ ASR, dồn các từ đã ổn định vào sổ từ của làn.
  - Chạy mô hình dấu câu trên một cửa sổ trượt.
  - Chốt câu theo nghĩa: dấu kết câu đã có đủ số từ phía sau. Ngoài ra còn chốt theo khoảng lặng có mô hình xác nhận, theo độ dài, hoặc khi xả.
- **Tham số đã khóa** (`.plans/v5/lock_a2_v5.md`, `.plans/v5/a2_decision.md`): K = 2, θ = 0,7, Y_max = 3000 ms, N = 60, W = 64, M = 4, V2 bật. Khi cắt cưỡng bức, mô hình xác nhận rồi mới chốt; nhật ký ghi `reason=pause`.
- **Cờ `sentence_assembly`:** mặc định **true** từ hợp đồng 2.8.0. Đặt `LT_SENTENCE_ASSEMBLY=0` thì tắt.
- **Khi gói `punct` nạp lỗi:** engine ghi `pack_load_failed` rồi chạy làn như `punct_pack = null`, tức đúng đường 4.0.x.
- **Kết quả trên bộ kiểm tra:**
  - G1, F1 ranh giới mức chữ gộp: 0,630.
  - G2, F1 vi: 0,522.
  - G4, độ trễ chốt câu khi nói liền: p50 1,96 s, p95 5,86 s.
  - G5, độ trễ chốt câu khi có lặng: p50 0,96 s, p95 3,69 s.
  - Riêng nói liền ở bộ en và en-l2vi: p95 5,6–7,2 s (N12).

### 12.2. Tiếng Đức (B0, B1)

- **Nhận dạng:** fastconformer-de qua sherpa-onnx.
- **Dịch:** OPUS-MT en↔de, dịch trực tiếp cả hai chiều (gói `mt-opus-en-de`, `mt-opus-de-en`), chuyển sang CTranslate2. de↔vi và de↔ru đi qua tiếng Anh, đúng một chặng.
- **Kiểm:** bộ kiểm `v5chk-de-longform-v3` (FLEURS-de). Đạt cả D1–D5 với ghép câu bật (`.plans/v5/lock_de_v5.md`). Bộ này chỉ có giọng nam.
- **Bộ cài:** 11 gói. Trước tiếng Đức có 4 gói v1 và 3 gói tiếng Nga; tiếng Đức thêm 3 gói (ASR và hai chiều dịch); cuối cùng là gói `punct`.

### 12.3. Bộ đệm trước của làn đóng cổng (D19, E-034)

- **Vấn đề:** làn đóng cổng bỏ âm thanh ngay khi nhận. Vì vậy nếu bấm đổi làn sau khi người kia đã bắt đầu nói thì mất đầu câu. Đo được với tiếng Việt: Δ = 500 ms mất trung vị 38 %.
- **Cách sửa:** mỗi làn đóng cổng giữ một bộ đệm vòng trong bộ nhớ, dài tối đa `pre_roll_ms`. Bộ đệm không đưa vào VAD hay mô hình. Khi cổng mở, bộ đệm được nạp trước âm thanh mới (hợp đồng làm rõ 28/11).
- **Mặc định `pre_roll_ms = 600`.** Đây là giá trị nhỏ nhất mà, với mọi Δ ≤ 600, trung vị từ mất ≤ 5 % ở cả vi và en. Ví dụ: vi ở Δ = 500 từ 37,5 % xuống 0 %.
- **G1 không đổi:** 0 câu mất, 0 câu lẫn làn, p95 đổi làn ≤ 31 ms. RAM tăng khoảng 3 MB.
- **Giới hạn còn lại:**
  - làn cũ vẫn chốt vài từ đầu của người nói mới thành chữ sai ngôn ngữ (L4);
  - đổi làn muộn hơn khoảng 0,6 s thì vẫn mất đầu câu (L11).

### 12.4. Giao diện và đóng gói

- **Giao diện:**
  - Hai chế độ sáng và tối dựa trên token màu (`.plans/v5/ui_theme_v5.md`); `ui_theme` thuộc `user_settings` (hợp đồng 2.7.0).
  - Logo trên thanh điều hướng dùng `mask-image` tô bằng token `--color-brand-mark`.
  - Gói được tự kiểm khi kết nối.
- **Bộ cài 5.0.0:** 2 205 968 052 B, dưới trần 2,5 GB.
  - Có ảnh logo ở các trang của trình cài.
  - Danh sách ngôn ngữ trong câu chào sinh từ dữ liệu bộ gói.
  - Biểu tượng logo dùng cho exe, lối tắt và trình gỡ.
  - Bản dựng `--release` chỉ chạy trên cây sạch.
- **Thư mục dữ liệu tùy chọn** (`/DataRoot`): chỉ được truyền qua lối tắt. Mở exe trực tiếp thì app dùng `%LOCALAPPDATA%\LiveTranslate` (L10).

### 12.5. Đối chiếu với mã 5.0.0 (bổ sung 01/12/2026)

Rà soát mã chỉ đọc ngày 01/12/2026 (engine, ui, bench, scripts, packaging; HEAD `23a39a3`) cho thấy một số mục gốc của Phần 4 và 5 không còn đúng. Bảng dưới đây ghi giá trị thật; mục gốc giữ nguyên để truy vết.

| Mục gốc | Giá trị thật trong 5.0.0 | Nguồn |
|---|---|---|
| 4.2 VAD | Ngưỡng 0,5; tiếng nói ≥ 250 ms; lặng **450 ms** thì dứt đoạn; cửa sổ 512 mẫu (32 ms), 1 luồng. Cắt cưỡng bức đoạn ở **9 s**, tại khung 30 ms có năng lượng thấp nhất trong 1,5 s cuối. `vad_max_speech_ms` = 30 s là giới hạn riêng của Silero, không kích hoạt trước. Không có VAD theo năng lượng | `engine/workflows/recognize_speech/configs.toml` (R6, R9) |
| 4.3 ASR | Chỉ một kiểu chạy: `OfflineRecognizer.from_transducer` của sherpa-onnx (`sherpa_offline_transducer`), giải mã greedy, cho cả bốn gói (vi Zipformer, en Parakeet TDT 0.6B v2, ru Vosk zipformer, de NeMo FastConformer). `sherpa_streaming` có trong hợp đồng nhưng chưa có adapter. Không có gói tiếng Anh nhẹ hay PhoWhisper | `recognize_speech/adapters.py`, `services.py` (ghi chú dòng 204) |
| 4.5 Dấu câu | Dấu câu và chữ hoa do mô hình `horizon_small` (gói `punct`, ngôn ngữ vi, en, ru, de) đặt lại cho mọi ngôn ngữ, kể cả tiếng Anh: dấu có sẵn của ASR bị bỏ rồi chấm lại (12.1). Quy tắc "mỗi đoạn một câu, viết hoa, thêm dấu chấm" chỉ còn là đường lùi khi gói `punct` nạp lỗi | 12.1; `bench/orders/punct-horizon-small-1.0.0.json` |
| Bảng 4.7 Gói | 11 gói, mô hình khoảng 2,1 GB; bộ cài 2 205 968 052 B. Gói lớn nhất: asr-en-parakeet 661 MB. Gói đi trong bộ cài dạng zip và được nạp bằng `engine import-pack` lúc cài | `results/packaging/p015_BUILD_INFO.json`; `packaging/installer/LiveTranslate.iss` |
| 4.11 Chọn mức | Mỗi đoạn hiệu chuẩn (`cal_vi.wav`, `cal_en.wav`) xếp mức riêng, máy lấy mức thấp nhất. recommended: chốt ≤ 1000 ms (đoạn en ≤ 1500), dịch ≤ 300 ms, RTF ≤ 1,0. minimum: chốt ≤ 1500 ms (đoạn en ≤ 2500), dịch ≤ 500 ms, RTF ≤ 1,0. Việc này chạy ngầm khi giao diện kết nối, không có màn hình | `engine/workflows/assess_machine/configs.toml`, `entities.py` (`choose_tier_for_clips`); `ui/src/screens/use_app_startup.ts` |
| Bảng 4.9 Luồng | Luồng nhận dạng **luôn 1** (`asr_threads_with_mt_cap = 1`, kẹp ở mọi mức). Luồng dịch: below_minimum 1, minimum 2, recommended 2, kẹp thêm bởi min(3, số luồng logic − 1). Nhịp chữ tạm khớp bảng gốc. Không có dòng gói tiếng Anh nhẹ hay OPUS-MT thay envit5 | `assess_machine/configs.toml`; `entities.py` (`asr_threads`) |
| 4.12 Thư viện native | Có thêm onnxruntime 1.32.0 và tokenizers 0.23.3 (cho mô hình dấu câu), cài cạnh sherpa-onnx | `engine/requirements.txt`, `engine/requirements-nodeps.txt` |
| 4.12 Bộ cài | Inno Setup 7 (script dựng lùi về 6 nếu không có 7); bản 5.0.0 dựng bằng 7 | `packaging/build_installer.py`; `p015_BUILD_INFO.json` (`iscc_file_version` 7) |
| Bảng 5.2 | sherpa-onnx 1.13.8 (không phải 1.13.7); thêm onnxruntime 1.32.0, tokenizers 0.23.3 | `engine/requirements.txt` |
| 4.7 Thuật ngữ | Cơ chế giữ chỗ vẫn chạy trong engine (`default_glossary_enabled = true`, bộ thuật ngữ của gói áp ở từng chặng), nhưng giao diện không còn chỗ để người dùng sửa | `engine/workflows/manage_settings/configs.toml`; `ui/src/main.tsx` (U-007a) |
