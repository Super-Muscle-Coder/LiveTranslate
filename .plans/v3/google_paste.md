# Phiếu Google Translate (mốc so sánh trực tuyến, ~100 câu) — chủ dự án làm tay

Quy tắc đã chốt (D9): chỉ **câu nguồn trong kịch bản do chủ dự án viết** (hư cấu, không âm thanh, không dữ liệu người dùng thật) được dán lên dịch vụ trực tuyến; **không bao giờ dán bản dịch tham chiếu**. Không viết code gọi Google; không dùng API; không đăng nhập tài khoản (dùng cửa sổ riêng tư). Chỉ lấy **số chấm**, không dùng bản dịch của Google làm dữ liệu huấn luyện hay tham chiếu.

Làm sau khi kịch bản đã **chốt** (bạn sửa xong `||*`, `v3_script_tool.py check` sạch, và bước build đã chạy), vì mẫu chọn từ tệp `eval_sentences.jsonl` đó. Sửa kịch bản sau bước này thì phải chọn mẫu lại.

## Các bước
1. Dựng tệp câu (nếu chưa):
   `py -3.11 .reviews\tools\v3_script_tool.py build .plans\owner\v3_dev E:\LiveTranslate_work\script`
2. Chọn mẫu 100 câu bằng hạt giống cố định (cân bằng hai chiều và bốn chủ đề; **cùng mẫu này cũng là mẫu chấm tay mù**, nên Google chấm cùng câu với v2 và NLLB):
   `py -3.11 .reviews\tools\v3_blind_sheet.py pick --eval E:\LiveTranslate_work\script\eval_sentences.jsonl --n 100 --seed 20261110 --out E:\LiveTranslate_work\script\pick.json --google-out E:\LiveTranslate_work\script\gp.txt`
   Ra `gp_vi.txt`, `gp_en.txt` (mỗi dòng một câu nguồn, không có mã câu, không có tham chiếu) và `gp_vi.ids`, `gp_en.ids`.
3. Mở `translate.google.com` trong **cửa sổ riêng tư**. Với `gp_vi.txt`: đặt nguồn **Vietnamese**, đích **English** (đừng để "Detect language"). Dán cả tệp (nếu quá dài thì từng khoảng ~25 dòng, **giữ thứ tự**), chép kết quả về `gp_vi_out.txt`, **mỗi dòng nguồn đúng một dòng dịch, cùng thứ tự**, không dòng trống thừa. Làm tương tự `gp_en.txt` (English → Vietnamese) ra `gp_en_out.txt`.
4. Ghép mã câu lại:
   `py -3.11 .reviews\tools\v3_blind_sheet.py join --ids E:\LiveTranslate_work\script\gp_vi.ids --lines E:\LiveTranslate_work\script\gp_vi_out.txt --out E:\LiveTranslate_work\script\google.tsv`
   `py -3.11 .reviews\tools\v3_blind_sheet.py join --ids E:\LiveTranslate_work\script\gp_en.ids --lines E:\LiveTranslate_work\script\gp_en_out.txt --out E:\LiveTranslate_work\script\google.tsv`
   (Báo "N ids but M lines" nghĩa là số dòng lệch: kiểm lại chỗ dịch gộp hoặc tách dòng.)
5. Ghi vào `E:\LiveTranslate_work\script\google_note.txt`: ngày giờ, trình duyệt, ghi chú giao diện (ví dụ phiên bản trang nếu thấy), cặp ngôn ngữ đã chọn. Số của Google không tái lập được về sau (dịch vụ đổi), nên ngày là bắt buộc.
