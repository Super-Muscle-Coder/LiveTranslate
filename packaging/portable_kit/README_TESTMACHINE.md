# Live Translate — bản chạy thử (máy thử)

Đây là **bản chạy thử**, không phải bản phát hành: không cài đặt, không ký số, chạy ở chế độ web (giao diện mở trong trình duyệt). Mọi thứ nằm trong một thư mục; xóa thư mục là sạch máy.

## 1. Giải nén

Giải nén tệp zip vào một thư mục **có đường dẫn chỉ gồm chữ không dấu, số và dấu cách** (ví dụ `C:\LT\LiveTranslate-portable`). Đường dẫn có dấu cách vẫn chạy. **Tránh ký tự có dấu (tiếng Việt) trong đường dẫn:** đã kiểm thấy gói dịch không nạp được khi thư mục `data` nằm dưới đường dẫn có dấu (lỗi của thư viện sentencepiece trên Windows; engine báo `ERR_PACK_INVALID`), còn `engine.exe` đặt ở đường dẫn có dấu thì vẫn chạy. Thư mục có `engine.exe`, `_internal\`, `ui\`, `data\` và các tệp `.cmd`. Không cần cài Python, không cần quyền quản trị để chạy; chỉ cần được phép chạy tệp `.exe`.

## 2. Nhập gói ngôn ngữ và mô hình

Gói (`*.zip`) không nằm trong bản này. Hai cách, chọn một:

- Mở cmd trong thư mục vừa giải nén và chạy: `import_packs.cmd <thư_mục_chứa_các_gói_zip>`. Mỗi gói in một dòng kết quả; mã 0 là nhập được.
- Hoặc chạy bước 3 rồi tải gói lên bằng trang quản lý gói trong giao diện.

Gói được chép vào thư mục `data\packs` cạnh `engine.exe`.

## 3. Chạy

Chạy `run_web.cmd`. Một cửa sổ cmd mở; engine tự mở trình duyệt mặc định. **Đóng cửa sổ cmd là tắt engine** (hoặc Ctrl+C trong cửa sổ đó). Địa chỉ giao diện có cổng ngẫu nhiên và token phiên, đổi mỗi lần chạy; chỉ máy này truy cập được (127.0.0.1).

Lần đầu, giao diện sẽ đo máy (khoảng 80 giây trên máy dev; máy yếu có thể lâu hơn). Để kết quả đo đúng, **đừng chạy việc nặng khác** trong lúc đo.

## 4. Nhật ký và chẩn đoán

- Nhật ký nằm ở `data\logs`. Chế độ bình thường không ghi âm thanh và không ghi chữ nhận dạng hay bản dịch.
- Xuất gói chẩn đoán bằng nút trong giao diện (trang kiểm tra máy / chẩn đoán); trình duyệt tải về một tệp zip để gửi lại.
- Cài đặt, hồ sơ máy, gói và nhật ký đều nằm trong `data`. Bản này không ghi gì ngoài thư mục đó (và thư mục tạm của Windows khi cần).

## 5. Xóa sạch

Đóng engine rồi xóa cả thư mục đã giải nén. Không có mục nào trong Registry, Start Menu hay `%LOCALAPPDATA%` do bản này tạo ra.

## 6. Nếu Windows hoặc phần mềm diệt virus cảnh báo

`engine.exe` **chưa được ký số**, nên SmartScreen hoặc phần mềm diệt virus có thể cảnh báo hoặc chặn. Chưa kiểm trên máy có Defender bật, nên không hứa kết quả cụ thể.

- **SmartScreen** ("Windows protected your PC"): chọn **More info** rồi **Run anyway**. Nếu tệp zip tải từ nơi khác về bị đánh dấu, chuột phải tệp zip → Properties → tích **Unblock** trước khi giải nén.
- **Defender / diệt virus khác chặn hoặc xóa tệp:** thêm thư mục giải nén vào danh sách loại trừ (Windows Security → Virus & threat protection → Manage settings → Exclusions) rồi giải nén lại. Việc này cần quyền quản trị của máy; làm theo chính sách của công ty.
- Nếu `engine.exe` không mở hoặc cửa sổ cmd đóng ngay, chạy `run_web.cmd` từ cmd đã mở sẵn để đọc thông báo lỗi, và ghi lại nguyên văn.

## 7. Điều cần ghi lại khi thử

Mức máy mà giao diện báo sau khi đo (recommended / minimum / below_minimum), các con số trong trang kiểm tra máy, và mọi cảnh báo của hệ điều hành hoặc phần mềm diệt virus.
