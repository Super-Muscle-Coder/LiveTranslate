# Hướng dẫn chạy tay các phép kiểm Bảng 6.1 trên máy phát triển (W2, W3, W4, số 5, 6, 8, 9)

Soạn: Orchestrator, 31/10/2026. Căn cứ: tài liệu 03 Bảng 6.1; `gate2_checklist.md` mục 4-5; hợp đồng `api_contract.yaml` (WS, token `X-LT-Token`).
Mục đích: làm trước ở máy nhà những gì không cần máy thử. Kết quả ở máy nhà là **bằng chứng sơ bộ**, không thay thế lần chạy ở Cổng chặng 2 trên máy tối thiểu. Mỗi lệnh cmd để trong một khối riêng, chạy từng khối.
Thời gian dự kiến: khoảng 60-90 phút nếu làm hết; mỗi mục độc lập, làm mục nào cũng được.

## 0. Chuẩn bị chung (10 phút)

Dùng bản chạy từ mã nguồn hoặc bản zip (khuyên dùng **zip**, vì đó là thứ sẽ giao). Zip hiện có là bản cũ (trước E-009f), chấp nhận được cho các phép kiểm này vì chúng không liên quan tới đường dẫn mô hình. Giải nén vào thư mục có dấu cách, ví dụ `E:\lt test\portable`.

```
cd /d "E:\lt test\portable"
```

```
import_packs.cmd
```

```
run_web.cmd
```

Cửa sổ cmd sẽ in đúng một dòng bắt đầu bằng `listening:`. **Chép dòng đó vào ghi chú** (cổng và token nằm ở đó). Trình duyệt tự mở trang có dạng `http://127.0.0.1:<CỔNG>/#api=...&token=<TOKEN>`. Dùng `<CỔNG>` và `<TOKEN>` thật ở các mục dưới. Giữ cửa sổ cmd này mở suốt các mục W2-W4. Đóng cửa sổ là tắt engine, lần sau cổng và token **đổi**.

Ghi vào bảng kết quả (mục 9): ngày giờ, tên zip, Windows bản nào, trình duyệt và phiên bản.

## 1. W2 - Máy chủ cục bộ từ chối kẻ lạ (15 phút)

Kỳ vọng theo hợp đồng: thiếu hoặc sai token là **401**; WebSocket sai token/Host/Origin là **403 không thân**; Host hoặc Origin lạ bị từ chối ở mọi điểm.

### 1a. Gọi bằng cmd, không token, sai token, đúng token

Dùng `curl.exe` (có sẵn trong Windows 10/11). Thay `<CỔNG>` và `<TOKEN>`.

```
curl.exe -i http://127.0.0.1:<CỔNG>/settings
```
Kỳ vọng: `HTTP/1.1 401`. Ghi mã trả về.

```
curl.exe -i -H "X-LT-Token: sai-token-123" http://127.0.0.1:<CỔNG>/settings
```
Kỳ vọng: `401`.

```
curl.exe -i -H "X-LT-Token: <TOKEN>" http://127.0.0.1:<CỔNG>/settings
```
Kỳ vọng: `200` và thân JSON cài đặt. (Đây là đối chứng: nếu đúng token mà cũng lỗi thì các kết quả trên vô nghĩa.)

### 1b. Host lạ (giả tên máy chủ)

```
curl.exe -i -H "X-LT-Token: <TOKEN>" -H "Host: evil.example.com" http://127.0.0.1:<CỔNG>/settings
```
Kỳ vọng: bị từ chối (mã 4xx, không phải 200). Ghi mã.

### 1c. Origin lạ

```
curl.exe -i -H "X-LT-Token: <TOKEN>" -H "Origin: http://evil.example.com" http://127.0.0.1:<CỔNG>/settings
```
Kỳ vọng: bị từ chối (4xx, không phải 200). Ghi mã.

Đối chứng Origin hợp lệ (phải được chấp nhận):

```
curl.exe -i -H "X-LT-Token: <TOKEN>" -H "Origin: http://127.0.0.1:<CỔNG>" http://127.0.0.1:<CỔNG>/settings
```
Kỳ vọng: `200`.

### 1d. Từ một trang web lạ trong trình duyệt (đúng kịch bản tấn công thật)

Mở một trang bất kỳ khác (ví dụ `https://example.com`), nhấn F12, tab **Console**, dán:

```
fetch("http://127.0.0.1:<CỔNG>/settings").then(r=>console.log("status",r.status)).catch(e=>console.log("blocked",e.message))
```
Kỳ vọng: `blocked` (lỗi mạng/CORS) hoặc `status 401`. Không được thấy nội dung cài đặt.

Lần hai, **kèm token** (kịch bản xấu nhất: trang lạ biết token):

```
fetch("http://127.0.0.1:<CỔNG>/settings",{headers:{"X-LT-Token":"<TOKEN>"}}).then(r=>console.log("status",r.status)).catch(e=>console.log("blocked",e.message))
```
Kỳ vọng: không đọc được nội dung (bị chặn bởi Origin hoặc CORS). Ghi chính xác dòng Console in ra. Nếu in `status 200` kèm nội dung: **đây là lỗi nghiêm trọng, dừng và báo ngay**.

### 1e. WebSocket từ trang lạ

Cùng Console trang lạ:

```
var w=new WebSocket("ws://127.0.0.1:<CỔNG>/ws/subtitles?token=<TOKEN>");w.onopen=()=>console.log("OPEN");w.onerror=()=>console.log("error");w.onclose=e=>console.log("close",e.code)
```
Kỳ vọng: **không** in `OPEN`; thấy `error` rồi `close 1006` (trình duyệt không đọc được 403). Nếu thiếu tham số bắt buộc của đường WS mà engine trả 400 thì cũng chấp nhận (vẫn không `OPEN`) - ghi lại.

### 1f. Sau khi xong, kiểm engine vẫn khỏe

Quay lại thẻ giao diện thật, bấm vài thứ (mở Cài đặt). Kỳ vọng: vẫn hoạt động, cmd không in traceback.

**Đạt W2 khi**: 1a hai dòng đầu 401, đúng token 200; 1b-1c bị từ chối, đối chứng 200; 1d, 1e không đọc được dữ liệu / không `OPEN`; engine không sập.

## 2. W3 - Tải lại trang và hai thẻ (15 phút)

Cần một phiên đang chạy, nên làm khi đã có micro (hoặc phát tiếng nói từ điện thoại gần micro).

1. Vào màn hình phụ đề, chọn chiều dịch, bấm bắt đầu, nói/phát khoảng 8-10 câu. Ghi lại ba câu chốt gần nhất (chụp ảnh).
2. **F5** giữa phiên. Kỳ vọng: trang nạp lại, **vẫn thấy phiên đang chạy** (không báo "không kết nối" mãi), phụ đề tiếp tục. Ghi: câu đã chốt có còn không? mất bao nhiêu giây để thấy lại?
3. Mở **thẻ thứ hai**: lấy địa chỉ từ thanh địa chỉ thẻ đầu (có `#api=...&token=...`), dán vào thẻ mới. Kỳ vọng: thẻ mới thấy phiên đang chạy.
4. Nói thêm 3-4 câu. Kỳ vọng: cả hai thẻ nhận phụ đề. Ghi: có thẻ nào bị trễ/rớt câu không? Nếu engine giới hạn số kết nối WS và từ chối thẻ thứ hai thì ghi đúng thông báo hiển thị (không coi là lỗi, nhưng phải rõ ràng, không treo trắng).
5. Đóng **thẻ đầu**. Kỳ vọng: phiên **không dừng**, thẻ hai vẫn nhận phụ đề.
6. Đóng cả hai thẻ rồi mở lại bằng địa chỉ đã chép. Kỳ vọng: nếu token còn hợp lệ, thấy lại phiên; nếu không, thông báo rõ. Ghi hành vi thật, **không cần đúng ý tôi đoán**, chỉ cần không treo và không mất dữ liệu đã chốt trong engine.

Lưu ý: giao diện giữ token trong sessionStorage (quy ước 12), nên thẻ mới mở bằng địa chỉ trần không có `#token` **sẽ không tự có token** - đó là hành vi đúng, không phải lỗi.

## 3. W4 - Hai trình duyệt (15 phút)

Làm một phiên ngắn (5-6 câu) trên **Edge**, rồi dừng, rồi dán cùng địa chỉ vào **Chrome** và làm lại. Ở mỗi trình duyệt:

1. F12 → tab Console, bấm biểu tượng xóa log, rồi thao tác: mở Cài đặt, mở Quản lý gói, vào phụ đề, chạy phiên, dừng.
2. Ghi: hiển thị có lệch bố cục không (chụp ảnh)? có dòng **đỏ** trong Console không (chép nguyên văn nếu có)? phụ đề hiện đúng chữ có dấu tiếng Việt?
3. Tab **Network**, lọc `WS`: kết nối `/ws/subtitles` ở trạng thái `101` suốt phiên?

Cảnh báo vàng của extension trình duyệt (AVG, v.v.) không tính; nếu thấy lỗi đỏ lạ, thử lại bằng cửa sổ ẩn danh (tắt extension) để loại nhiễu, và ghi cả hai kết quả.

**Đạt W4 khi**: cả hai trình duyệt chạy hết kịch bản, không lỗi đỏ do ứng dụng, chữ có dấu đúng.

## 4. Bảng 6.1 số 5 - Quyền micro bị tắt (10 phút)

1. Windows: Settings → Privacy & security → Microphone. Tắt **Let desktop apps access your microphone** (Windows 10: tương tự). Không đóng engine.
2. Trong giao diện, bắt đầu phiên. **Bấm giờ** từ lúc bấm bắt đầu tới lúc thấy thông báo lỗi.
3. Kỳ vọng: thông báo rõ về quyền micro **trong vòng 3 giây**, có liên kết/đường dẫn tới trang cài đặt micro của Windows (chế độ web: liên kết `ms-settings:privacy-microphone`). Bấm liên kết, xem có mở đúng trang không.
4. Bật quyền lại, bấm thử lại. Kỳ vọng: phiên chạy bình thường **không cần khởi động lại engine**.

Ghi: số giây (đồng hồ điện thoại cũng được), nguyên văn thông báo, liên kết đúng/sai, có hồi phục được không. Lưu ý: một số bản Windows vẫn cho thu khi tắt quyền ở máy có driver đặc biệt; nếu **không có lỗi** hãy ghi "không tái hiện được trên máy này", đừng đánh là đạt.

## 5. Bảng 6.1 số 6 - Cắm rút micro (10 phút)

Cần micro USB hoặc tai nghe có dây/Bluetooth riêng (không dùng micro tích hợp).

1. Chọn micro rời trong giao diện, bắt đầu phiên, nói vài câu cho thấy chạy.
2. **Rút** micro khi đang nói. Bấm giờ. Kỳ vọng: giao diện báo rõ mất thiết bị (không đứng im không giải thích), engine không sập.
3. **Cắm lại** sau ~10 giây. Kỳ vọng: tự thu lại (hoặc chỉ dẫn rõ một thao tác để thu lại). Nói tiếp 3-4 câu, xem phụ đề có tiếp tục.
4. Lặp lại 2 lần nữa (tổng 3 lần). Lần cuối: rút và **không** cắm lại, đợi 30 giây, bấm dừng. Kỳ vọng: dừng được, không treo.

Ghi mỗi lần: thời gian từ rút tới thông báo, thời gian từ cắm tới thu lại, thông báo nguyên văn. Bluetooth: thử riêng nếu có tai nghe, vì thiết bị Bluetooth đổi mức lấy mẫu khi kết nối lại.

## 6. Bảng 6.1 số 9 - Gói bị cắt cụt / bị sửa (15 phút)

Làm trong một thư mục thử, **không đụng gói thật đang dùng**. Lấy một gói zip nhỏ nhất của dự án (gói VAD hoặc gói nhận dạng nhỏ), ví dụ `E:\lt test\pack.zip`.

Tạo bản cắt cụt (giữ nửa đầu tệp) bằng PowerShell:

```
powershell -NoProfile -Command "$b=[IO.File]::ReadAllBytes('E:\lt test\pack.zip'); [IO.File]::WriteAllBytes('E:\lt test\pack_cut.zip',$b[0..([int]($b.Length/2))])"
```

Tạo bản bị sửa một byte ở giữa tệp:

```
powershell -NoProfile -Command "$b=[IO.File]::ReadAllBytes('E:\lt test\pack.zip'); $i=[int]($b.Length/2); $b[$i]=$b[$i] -bxor 0xFF; [IO.File]::WriteAllBytes('E:\lt test\pack_mod.zip',$b)"
```

Trong giao diện, vào Quản lý gói và tải lần lượt `pack_cut.zip`, `pack_mod.zip`, rồi `pack.zip` gốc:

- `pack_cut.zip`: kỳ vọng **bị từ chối**, thông báo rõ (không phải chữ lỗi kỹ thuật thô), không để lại thư mục dở dang.
- `pack_mod.zip`: kỳ vọng bị từ chối do sai mã kiểm tra (hoặc zip hỏng). Nếu byte rơi vào chỗ không ảnh hưởng nội dung (hiếm) thì sửa byte khác, ghi lại.
- `pack.zip` gốc: kỳ vọng nhập được. Rồi **gỡ gói** và kiểm không để lại tệp:

```
dir /s /b "E:\lt test\portable\data\packs"
```
Kỳ vọng: sau khi gỡ, không còn thư mục của gói đó. Ghi danh sách trước/sau.

Kiểm thêm: sau mỗi lần bị từ chối, giao diện và engine vẫn dùng được (mở Cài đặt, chạy phiên).

## 7. Bảng 6.1 số 8 - Giả lập máy hai nhân (chỉ mang tính chỉ báo, 20 phút)

Không thay thế máy i3 hai nhân thật (quy ước 8: số giả lập phải ghi rõ). Mục tiêu duy nhất: xem ứng dụng có **tự hạ mức hoặc báo rõ, không treo** khi chỉ có 2 nhân.

Đóng engine cũ, rồi chạy bằng ái lực hai nhân đầu (mặt nạ `3` = nhân 0 và 1):

```
cd /d "E:\lt test\portable"
```

```
start "lt2core" /affinity 3 engine.exe --mode web --data-root "%CD%\data"
```

Lưu ý: cửa sổ mới sẽ in dòng `listening:` riêng; dùng địa chỉ trong đó. Trong giao diện: mở **Kiểm tra máy**, chạy đo máy, rồi chạy một phiên 2-3 phút ở chiều nào cũng được.

Kỳ vọng: kiểm tra máy trả về mức phù hợp (nhẹ nhất hoặc báo không đủ), phiên không treo, giao diện không đứng. Ghi: số nhân engine báo, mức được chọn, độ trễ chốt nếu xem được, có cảnh báo không. Nhớ: cùng một lúc không mở trình duyệt nặng/Visual Studio, vì số đo ảnh hưởng bởi tải nền.

## 8. Sau khi làm xong

Tắt engine (đóng cửa sổ cmd). Chép nguyên cửa sổ cmd (nếu có traceback) và thư mục `data\logs` của lần chạy. Gửi Orchestrator: bảng kết quả dưới đây (ảnh chụp bảng điền tay hoặc gõ lại), ảnh chụp các mục cần ảnh, và mọi dòng lạ trong cmd. **Đừng sửa số cho đẹp**: ô "không tái hiện được" hoặc "không rõ" là kết quả hợp lệ.

## 9. Bảng ghi kết quả

Môi trường: ngày giờ ______ | zip ______ | Windows ______ | Edge ______ | Chrome ______ | micro dùng ______

| Mục | Bước | Kết quả thật (mã/thông báo/giây) | Đạt / Không đạt / Không rõ |
|---|---|---|---|
| W2 | 1a không token | | |
| W2 | 1a sai token | | |
| W2 | 1a đúng token (đối chứng) | | |
| W2 | 1b Host lạ | | |
| W2 | 1c Origin lạ | | |
| W2 | 1c Origin hợp lệ (đối chứng) | | |
| W2 | 1d fetch từ trang lạ, không token | | |
| W2 | 1d fetch từ trang lạ, có token | | |
| W2 | 1e WebSocket từ trang lạ | | |
| W2 | 1f engine còn khỏe | | |
| W3 | F5 giữa phiên | | |
| W3 | Thẻ thứ hai thấy phiên | | |
| W3 | Hai thẻ cùng nhận phụ đề | | |
| W3 | Đóng thẻ đầu, phiên không dừng | | |
| W3 | Mở lại bằng địa chỉ cũ | | |
| W4 | Edge: bố cục / Console đỏ / dấu tiếng Việt / WS 101 | | |
| W4 | Chrome: bố cục / Console đỏ / dấu tiếng Việt / WS 101 | | |
| 5 | Thông báo trong ≤3 s | | |
| 5 | Liên kết mở đúng trang cài đặt | | |
| 5 | Bật lại, chạy không khởi động lại | | |
| 6 | Rút: báo rõ (giây) | | |
| 6 | Cắm lại: tự thu lại (giây) | | |
| 6 | Lần 2, lần 3 | | |
| 6 | Rút không cắm, dừng được | | |
| 9 | Zip cắt cụt bị từ chối | | |
| 9 | Zip bị sửa byte bị từ chối | | |
| 9 | Zip gốc nhập được | | |
| 9 | Gỡ gói không để lại tệp | | |
| 8 (giả lập) | Mức được chọn / không treo | | |
