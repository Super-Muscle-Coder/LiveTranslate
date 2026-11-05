# Plan phiên E-014c (engine, CLOUD): làm test dừng đồng thời xác định

Soạn: Orchestrator, 05/11/2026 · ~30-60 phút · nhánh `cloud/e014c` · làn E-014c (`.plans/lanes/wave26c.toml`). **Credits hết hạn 14:59 (GMT+7) 05/11: commit + push ngay khi xong.**

## Vấn đề
Trên Windows, `engine/tests/translate_live/test_translate_live_lanes.py::test_two_concurrent_stops_return_the_same_summary_and_close_each_lane_once` đỏ một lần trong 3 lần chạy toàn bộ: lần dừng thứ hai nhận `404 ERR_NOT_FOUND "no such session"`. Nguyên nhân nghi ngờ: bộ giả dừng tức thì và luồng thứ hai khởi động sau khi lần dừng đầu đã xong và xóa phiên, nên hai lệnh không chồng nhau. Theo Orchestrator mã sản phẩm có thể đúng (dừng phiên đã đóng trả 404 là hợp lý); test phụ thuộc thời gian. Đây cũng chính là lần "đỏ thoáng qua" mà agent E-014b báo.

## Việc
1. Tái hiện trên Linux: chạy test này lặp (ví dụ 200 lần, tiền cảnh) và thêm độ trễ ép buộc (ví dụ làm luồng thứ hai khởi động trễ vài chục ms) để thấy 404. Ghi tỉ lệ.
2. **Phán đoán trước khi sửa:** hợp đồng nói gì về hai lần `stop_session` đồng thời, và về lần dừng sau khi phiên đã đóng? Đọc `.contracts/api_contract.yaml`. Nếu hợp đồng buộc lần dừng thứ hai (đến khi lần đầu đang xả) nhận cùng bản tóm tắt mà mã trả 404 trong khoảng đó thì là **lỗi mã**: sửa mã, giữ test. Nếu 404 chỉ xảy ra khi lần đầu đã xong thì là **lỗi test**.
3. Nếu lỗi test: làm test xác định bằng cổng đồng bộ (ví dụ `threading.Event`/`Barrier`): giữ lần dừng đầu đang xả (bộ giả đợi cổng) cho tới khi lần dừng thứ hai đã vào `stop`, rồi mở cổng. **Giữ nguyên các khẳng định** (cùng bản tóm tắt, mỗi làn đóng một lần); không nới.
4. Kiểm xác định: chạy test 200 lần liên tiếp xanh 100%; chạy lại với độ trễ ép buộc vẫn xanh. Chạy toàn bộ `engine/tests` (tiền cảnh) 1 lần: 0 đỏ.
5. Phép cắn: sửa mã dừng để lần hai nhận 404 khi lần đầu đang xả → test đỏ ổn định; khôi phục.
6. Báo cáo ngắn `results/engine/e014c_report.md`: tỉ lệ tái hiện, kết luận (lỗi mã hay lỗi test) kèm trích hợp đồng, diff, kết quả ×200, chưa kiểm (Windows).

## Không làm
Chỉ ghi trong `engine/tests/translate_live/**`, `results/engine/e014c_*` (và mã sản phẩm CHỈ nếu bước 2 kết luận lỗi mã: khi đó **dừng và báo** trước, ghi rõ trong báo cáo, vì làn này không cho ghi `engine/workflows/**`). Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`. Không thêm thư viện.
