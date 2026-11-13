# Hướng dẫn viết bộ kiểm tra v3 (test set) — cho chủ dự án

Soạn 10/11/2026 (Orchestrator). Hạn viết và dịch xong: **29/11/2026**; thu âm 30/11–01/12; dùng **một lần** ở cổng cuối (S5). Hướng dẫn này **không có câu mẫu**, để bộ kiểm không bắt chước bộ phát triển.

## 1. Vì sao viết riêng, và kín

Bộ phát triển (4 chủ đề) dùng để chọn cấu hình. Bộ kiểm tra chỉ để xác nhận lần cuối, nên: chủ đề khác hẳn, không nhìn lại bộ phát triển khi viết, **không cho ai (kể cả tôi) xem nội dung** trước khi phiên S5 chạy. Tôi chỉ nhận số đếm và mã băm.

## 2. Phạm vi

- **2 chủ đề mới**, khác bốn chủ đề phát triển (họp dự án IT, lễ tân khách sạn, bạn bè cuối tuần, bài giảng năng lượng mặt trời). Tránh cả cùng lĩnh vực gần (ví dụ không viết lại họp kỹ thuật khác).
- Chọn hai chủ đề **khác thể loại nhau** (một đối thoại đời thường hoặc dịch vụ, một thiên về trình bày hoặc giải thích), để bộ kiểm phủ đủ kiểu nói. Đây là gợi ý về cấu trúc, không gắn tình huống vào code (điều cấm 13).
- Hai chiều đều có: mỗi chủ đề là hội thoại hai người, một người nói tiếng Việt, một người nói tiếng Anh, bạn đọc cả hai vai như lần trước.
- Quy mô: mỗi chủ đề **khoảng 35–45 câu mỗi chiều** (tổng bộ kiểm ~150–180 câu). Mục tiêu: mỗi chiều có **ít nhất 60 câu**, vì cổng C2/C3 so từng cặp câu và cần đủ cỡ mẫu cho phép thử dấu. Nếu một chiều dưới 60, thêm lượt cho chiều đó.
- Câu dài vừa phải như lời nói thật: phần lớn 6–25 từ; có một ít câu rất ngắn (1–3 từ) và vài câu dài ~30 từ. Đừng viết câu văn viết.

## 3. Yêu cầu nội dung

1. **Khuôn tệp y hệt bộ phát triển**: `## tN-NN · vi|en · Người nói`, câu đánh số `câu nguồn || bản dịch tham chiếu`, dòng `terms:`. Dùng mã `t5`, `t6` (không trùng `t1`–`t4`).
2. **Mật độ thuật ngữ** gần bộ phát triển: mỗi chủ đề khoảng 6–10 thuật ngữ cần nhất quán, mỗi thuật ngữ xuất hiện ít nhất 3 lần ở các lượt khác nhau, kèm các cách dịch chấp nhận được (`/`). Chỉ là chỉ số báo cáo, không quyết cổng.
3. **Thành phần đa dạng** (không cần đúng tỷ lệ, chỉ cần có đủ): số, ngày giờ, tên riêng hư cấu, từ viết tắt, câu hỏi, câu ngắn xác nhận ("vâng", "được rồi"), câu có đại từ hoặc tỉnh lược cần ngữ cảnh câu trước (như lời nói thật; H1 đã bỏ 12/11), một vài chỗ ngập ngừng hoặc tự sửa như lời nói thật.
4. **Hư cấu**: nhân vật, số liệu, tổ chức đều bịa; không dùng tên người hoặc đơn vị thật.
5. **Tự nhiên**: nghe như người nói thật. Nhớ bài học đã ghi trong README bộ phát triển: tham chiếu sách vở sẽ phạt bản dịch tự nhiên.

## 4. Ai viết gì (giữ cùng cách như bộ phát triển)

- **Câu nguồn tiếng Việt: bạn tự viết** (như bộ phát triển) hoặc nhờ AI soạn rồi bạn sửa; đánh `||*` ở câu bạn viết lại hoàn toàn.
- **Câu nguồn tiếng Anh:** bạn viết hoặc AI soạn rồi bạn sửa; `||*` tương tự.
- **Bản dịch tham chiếu:** có thể để AI dịch, nhưng **dùng AI khác họ với hệ đang đo** nếu có thể, và **không** dùng envit5, NLLB hay Google để soạn tham chiếu (tránh thiên lệch tham chiếu theo hệ). Ghi tên công cụ đã dùng vào ghi chú riêng (xem mục 6).
- Đọc lại **toàn bộ** tham chiếu một lượt, sửa chỗ nghe sai. Không cần đánh bóng.

## 5. Kiểm tra bằng công cụ (không lộ nội dung)

Đặt tệp ngoài kho, ví dụ `E:\LiveTranslate_work\script_test\topic5.md`, `topic6.md` (không `git add`, không gửi qua chat).

```
python .reviews\tools\v3_script_tool.py check E:\LiveTranslate_work\script_test
```

Chỉ dán cho tôi phần **số đếm** (số lượt, số câu mỗi chiều, số thuật ngữ, số câu `||*`) và lỗi nếu có, **không dán câu chữ**. Rồi chốt mã băm:

```
python .reviews\tools\v3_script_tool.py hash E:\LiveTranslate_work\script_test
```

Dán cho tôi dòng SHA-256 (không phải nội dung). Tôi ghi vào `.plans/v3/test_set_hashes.md` làm mốc đóng băng; sau đó **không sửa** tệp, và `build` từ chối nếu mã băm lệch.

## 6. Ghi chú riêng của bạn (không đưa cho ai)

Một tệp nhỏ cạnh bộ kiểm: ngày viết, ai soạn nguồn mỗi chiều, công cụ AI dùng cho tham chiếu, số câu bạn tự viết. Phục vụ truy vết sau này; chỉ cần số liệu tổng nếu muốn báo tôi.

## 7. Thu âm (30/11–01/12)

Như bộ phát triển: cùng phòng, cùng micro, cùng khoảng cách, cùng quy trình `dt.py`, thu mỗi lượt một mạch, sao lưu thư mục thu sau mỗi buổi. Lệnh cụ thể tôi gửi sau, như lần trước.

## 8. Lịch

| Mốc | Hạn |
|---|---|
| Chọn hai chủ đề (tôi không cần biết tên) | 15/11 |
| Viết nguồn + tham chiếu, kiểm bằng `check` | 28/11 |
| Chốt mã băm, báo tôi | 29/11 |
| Thu âm | 30/11–01/12 |
| Dùng ở S5 | một lần duy nhất |

## 9. Điều không được làm

- Không chạy bộ kiểm qua bất kỳ hệ dịch nào trước S5 (kể cả "xem thử").
- Không sửa sau khi chốt mã băm.
- Không đưa nội dung cho agent hay đưa vào repo; chỉ mã băm vào repo.
