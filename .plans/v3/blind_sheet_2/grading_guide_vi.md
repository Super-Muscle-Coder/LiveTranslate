# Hướng dẫn chấm phiếu mù số 2 (baseline sạch v3)

Tệp chấm: `sheet\sheet_owner.csv` (330 dòng = 100 câu × 3 hệ, trong đó 30 dòng lặp ẩn). Thang 1–5, số nguyên.
**Không mở** `key.json`, `reference.csv` cho tới khi chấm xong. Không dùng Google hay công cụ dịch để đối chiếu.

## Thứ tự làm (bắt buộc)

1. Chia 6 khối: dòng 2–56, 57–111, 112–166, 167–221, 222–276, 277–331. Nghỉ ít nhất 10 phút giữa hai khối; không quá 3 khối mỗi buổi.
2. Mỗi khối, **lượt 1: ẩn cột `source`** (chuột phải cột B → Hide). Chỉ đọc `translation`, chấm **`tu_nhien`** cho cả khối.
3. **Lượt 2: hiện lại cột `source`**, chấm **`nghia`** và **`ngu_canh`** cho cả khối. **Không sửa điểm `tu_nhien`** ở lượt này.
4. **`thuat_ngu`**: chỉ chấm dòng có chữ ở cột `thuat_ngu_can_cham` (51 dòng); dòng khác để trống.
5. `ghi_chu`, `doan_he`: không bắt buộc, bỏ qua được.
6. Một dòng = một bản dịch độc lập. Nhiều dòng có cùng câu nguồn (3 hệ hay giống nhau): bản giống hệt nhau thì cho điểm giống nhau; không so bản này với bản kia để "xếp hạng".

## Tự nhiên khi nói (`tu_nhien`) — chấm khi KHÔNG thấy câu nguồn

Câu hỏi duy nhất: *Một người bản ngữ có nói đúng câu này ra miệng trong tình huống thường ngày không?* Không xét đúng/sai nghĩa.

| Điểm | Dấu hiệu | Ví dụ (tiếng Việt) |
|---|---|---|
| 5 | Nói ra là như người thật nói; không cần sửa | "Để em kiểm tra giúp chị nhé." |
| 4 | Tự nhiên, chỉ một chi tiết nhỏ hơi lạ (một từ hơi sách vở, thiếu một tiểu từ) | "Để tôi kiểm tra giúp chị." |
| 3 | Hiểu ngay nhưng nghe là "văn dịch": cấu trúc sách vở, dịch từng chữ, thừa đại từ | "Hãy để tôi kiểm tra điều đó cho bạn." |
| 2 | Phải đọc lại mới hiểu; trật ngữ pháp, ghép từ sai | "Tôi kiểm tra cái đó cho bạn được làm." |
| 1 | Không đọc nổi, rời rạc, còn nguyên tiếng nước khác, câu rỗng | "kiểm tra cái bạn được tôi" |

Tiếng Anh tương tự: 5 "Let me check that for you."; 3 "Please allow me to perform the checking for you."; 1 "Check you me that."
Lỗi chính tả/dấu câu nhỏ (thiếu dấu chấm, thừa khoảng trắng): trừ tối đa 1 điểm. Sai nghĩa nhưng câu trơn tru: **vẫn có thể 5** ở cột này.

## Nghĩa (`nghia`) — chấm khi THẤY câu nguồn

Câu hỏi: *Người nghe bản dịch hiểu đúng điều người nói muốn nói không?* Không xét câu có hay không.

| Điểm | Định nghĩa | Ví dụ (nguồn: "Phòng hướng biển chưa dọn xong.") |
|---|---|---|
| 5 | Đúng và đủ mọi ý | "The sea-view room isn't ready yet." |
| 4 | Sai/thiếu chi tiết nhỏ, ý chính còn nguyên | "The ocean room isn't ready." |
| 3 | Mất hoặc thêm một ý đáng kể; người nghe hiểu được một phần | "The room isn't ready." (mất "hướng biển") |
| 2 | Sai ý chính; người nghe hiểu sai điều quan trọng | "The sea-view room is ready." |
| 1 | Không liên quan, vô nghĩa, rỗng, hoặc chưa dịch | "Room sea clean done not." |

Quy tắc khó:
- Sai **số, giờ, tên, tiền, màu, phủ định**: tối đa 2 (nếu là ý chính) hoặc 3 (nếu phụ).
- Đổi chủ ngữ ("chúng tôi" → "nó"): tối đa 3.
- Diễn đạt khác chữ nhưng cùng nghĩa: không trừ.
- Câu tốt nhưng **lỗi nghĩa cũng không được kéo lên** vì câu hay — điểm `tu_nhien` đã ghi rồi.

## Hợp ngữ cảnh (`ngu_canh`) — chỉ để báo cáo

Xưng hô, mức trang trọng có hợp tình huống trong câu nguồn không (khách–lễ tân, đồng nghiệp, bạn bè, diễn giả–khán giả). 5 hợp hẳn; 3 đúng nhưng trung tính hoặc lệch giọng nhẹ; 1 sai xưng hô gây hiểu lầm. Chỉ dựa vào chính câu nguồn, không đoán thêm.

## Không dùng ngữ cảnh của topic gốc (áp cho mọi cột)

Hệ thống dịch từng câu riêng lẻ, không biết câu trước. Chấm từng dòng chỉ dựa vào câu nguồn và bản dịch của dòng đó; không nhớ lại lượt trước trong hội thoại gốc. Ví dụ nguồn "Nó bị lỗi rồi." → "It's broken." = 5 Nghĩa, dù trong topic "nó" là cổng thanh toán. Cột Ngữ cảnh chỉ xét quan hệ mà chính câu nguồn để lộ (chị/em/ạ → lễ phép; mày/nha → bạn bè; quý vị → khán giả); câu không để lộ quan hệ thì 5, trừ khi bản dịch chọn giọng sai rõ ràng.

## Thuật ngữ (`thuat_ngu`) — chỉ dòng có `thuat_ngu_can_cham`

Thuật ngữ ghi ở cột đó (theo câu nguồn) có được dịch đúng cách người trong nghề dùng không. 5 đúng; 3 hiểu được nhưng không phải từ chuẩn; 1 sai hoặc bỏ mất. Giữ nguyên tiếng Anh khi người Việt trong nghề vẫn nói tiếng Anh (vd. "sprint", "staging") = 5.

## Chống trôi điểm

- Đầu mỗi buổi đọc lại hai bảng trên một lần.
- Không mở lại khối đã chấm để sửa (lệch cuối buổi là dữ liệu thật; dòng lặp ẩn sẽ đo nó).
- Phân vân giữa hai mức: chọn mức thấp hơn nếu có lỗi cụ thể chỉ ra được, mức cao hơn nếu không chỉ ra được.
