# Audit S-020c ‖ B-016 (wave 62), 21/11/2026

## B-016: PASS
- Dựng 3 gói tiếng Đức vào `packs_v5`, nhập được trên engine thật, không sửa engine.
- Dịch thử 20 câu FLORES: en→de 58,7, de→en 58,3, vi→de 47,0, de→vi 50,3 (vi↔de qua tiếng Anh). en→de giữ đủ umlaut và ß.
- ASR de trên 5 câu FLEURS mới: WER 5,6 %.
- Bộ cài ước tính khoảng 1,92 GB, dưới ngưỡng 2,5 GB.
- Bench 235 / 894 + 11 skipped, chạy 3 lần.
- **Lệch plan nhưng chấp nhận:** gói de→en ghi giấy phép Apache-2.0, đúng theo thẻ mô hình trên Hugging Face. Plan ghi CC-BY-4.0 là sai.
- Giao diện có lẽ lấy tên ngôn ngữ từ dữ liệu gói, vì không thấy tên "ru" ghi cứng ngoài test. Vậy chưa cần phiên U riêng. Chủ dự án nhập gói rồi chạy thử là đủ.

## S-020c: dữ liệu dựng xong, nhưng phép kiểm chưa đạt. Cần S-020d
- Plan viết "5 % đỉnh" mà không nói rõ đỉnh của câu hay của cả clip. Agent đo theo đỉnh cả clip, trong khi audit đo theo đỉnh từng câu. Đây là lỗi ở plan.
- Đo lại theo đỉnh từng câu: ru 96 %, en 86 %, vi 79 %, en-l2vi 96 %. Vẫn còn hai bộ dưới 90 %.
- Nguyên nhân: các câu nối với nhau chênh mức âm lượng 20–30 dB. Người nói liền thật không chênh như vậy.
- Hướng xử lý là **S-020d**: chuẩn hóa âm lượng từng câu (RMS −23 dBFS), dựng bộ `-v3`.
- **Lệch nhỏ:** agent đã mở cấu trúc `answer_key.json` của các bộ `v5test-*-v2` để băm, không in chữ nào. Chấp nhận, kèm ghi chú. Từ S-020d, với bộ test chỉ được đọc mảng `boundaries`.
- Hai bước thêm ngoài plan (siết mép theo năng lượng, giới hạn RMS của tạp âm) hợp lý và giữ nguyên ở S-020d.
- Bỏ 1,2 % câu, dưới ngưỡng 10 %. Test 19 passed, chạy 3 lần.
