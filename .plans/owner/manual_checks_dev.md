# Kiểm tay trước khi giao máy thử (bản tinh gọn)

Soạn: Orchestrator, 31/10/2026, bản 2 (thay bản dài). Chỉ những gì **nếu hỏng thì người dùng gặp ngay** hoặc **có rủi ro an toàn**. Làm trên máy nhà, bằng zip hiện có, khoảng 30 phút. Mỗi lệnh một khối.

## 0. Khởi động

```
cd /d "E:\lt test\portable"
```

```
import_packs.cmd
```

```
run_web.cmd
```

Chép dòng `listening:` (cổng và token). Giữ cửa sổ cmd mở.

## 1. Bảo vệ máy chủ cục bộ (W2) - bắt buộc, 10 phút

Thay `<CỔNG>`, `<TOKEN>`. Kỳ vọng ghi bên dưới mỗi lệnh.

```
curl.exe -i http://127.0.0.1:<CỔNG>/settings
```
401.

```
curl.exe -i -H "X-LT-Token: <TOKEN>" -H "Origin: http://evil.example.com" http://127.0.0.1:<CỔNG>/settings
```
Bị từ chối (4xx, không phải 200).

```
curl.exe -i -H "X-LT-Token: <TOKEN>" http://127.0.0.1:<CỔNG>/settings
```
200 (đối chứng).

Từ trang lạ (ví dụ example.com), F12 → Console:

```
fetch("http://127.0.0.1:<CỔNG>/settings",{headers:{"X-LT-Token":"<TOKEN>"}}).then(r=>console.log("status",r.status)).catch(e=>console.log("blocked",e.message))
```
Phải là `blocked` hoặc không đọc được nội dung. Nếu in `status 200`: **dừng, báo ngay**.

## 2. Chạy thật với micro, hai trình duyệt - 10 phút

Một phiên 6-8 câu trên Edge, rồi trên Chrome (dán cùng địa chỉ). Mỗi trình duyệt: chữ có dấu hiển thị đúng, Console (F12) không dòng đỏ do ứng dụng, F5 giữa phiên không làm hỏng giao diện. Mở thẻ thứ hai chỉ để xem không treo (không cần đo kỹ).

## 3. Hai lỗi người dùng thật chắc chắn gặp - 10 phút

**Quyền micro bị tắt.** Windows Settings → Privacy → Microphone: tắt quyền cho ứng dụng desktop, bấm bắt đầu phiên. Kỳ vọng: thông báo rõ trong vài giây, có đường tới trang cài đặt; bật lại thì chạy tiếp không cần khởi động lại. Nếu không có lỗi nào (máy vẫn thu được) ghi "không tái hiện", đừng ghi đạt.

**Rút micro giữa phiên.** Dùng micro/tai nghe rời: rút khi đang nói, cắm lại sau ~10 giây. Kỳ vọng: có báo, không sập, thu lại được (hoặc chỉ dẫn rõ một thao tác).

## 4. Gói hỏng - 5 phút

Tải lên một zip gói bị cắt cụt (tạo bằng PowerShell):

```
powershell -NoProfile -Command "$b=[IO.File]::ReadAllBytes('E:\lt test\pack.zip'); [IO.File]::WriteAllBytes('E:\lt test\pack_cut.zip',$b[0..([int]($b.Length/2))])"
```
Kỳ vọng: bị từ chối với thông báo hiểu được, engine vẫn dùng tiếp được.

## Ghi kết quả (gửi lại, vài dòng là đủ)

| Mục | Kết quả thật | Đạt / Không / Không rõ |
|---|---|---|
| W2: 401 / Origin lạ / 200 đối chứng / fetch trang lạ | | |
| Edge: dấu, Console, F5 | | |
| Chrome: dấu, Console, F5 | | |
| Quyền micro tắt | | |
| Rút/cắm micro | | |
| Zip cắt cụt | | |

Đã **bỏ** khỏi bản trước: Host giả, đối chứng Origin, WebSocket từ trang lạ, kịch bản W3 chi tiết, zip sửa byte, gỡ gói, giả lập hai nhân. Phần W2 còn lại đã đủ để biết cơ chế token/Origin hoạt động; phần đã bỏ có test tự động ở engine.
