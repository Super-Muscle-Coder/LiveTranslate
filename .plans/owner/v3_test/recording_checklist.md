# Phiếu thu âm bộ kiểm tra v3 (t5, t6)

Soạn 13/11/2026, Orchestrator v3, theo phiếu của bộ phát triển (`.plans/owner/v3_dev/recording_checklist.md`). Cùng người đọc, cùng phòng, cùng micro, cùng cách đọc như bộ phát triển. Orchestrator không mở kịch bản hay tệp lượt đã dựng.

## Làm một lần trước khi thu (cmd, trong `E:\LiveTranslate`)
1. Kịch bản đã đóng băng: `E:\LiveTranslate_work\script_test\SHA256SUMS.txt` (mã băm ghi ở `.plans/v3/test_set_hashes.md`). **Không sửa** `topic5.md`, `topic6.md`.
2. Đặt biến:
   ```
   set DT=scripts\dataset_tools\.venv\Scripts\python scripts\dataset_tools\dt.py
   set DATA=E:\LiveTranslateData
   set V3T=E:\LiveTranslate_work\script_test_build
   ```
3. Dựng tệp lượt vào **thư mục riêng** (không bao giờ dựng vào `E:\LiveTranslate_work\script`, chỗ đó là của bộ phát triển):
   ```
   py -3.11 .reviews\tools\v3_script_tool.py build E:\LiveTranslate_work\script_test %V3T%
   ```
   Phải in `hashes OK (2 files)`, số câu (t5: en 40 / vi 39; t6: en 40 / vi 34) và không có dòng `warning`. Chỉ dán cho Orchestrator các dòng đó, không dán câu chữ.
4. Kiểm hai tệp lượt: `for %t in (5 6) do %DT% check-script --script %V3T%\topic%t_turns.jsonl` → mỗi tệp `"ok": true`.

## Mỗi chủ đề (N = 5, rồi 6; thu cả hai trong một tối được)
1. **Máy yên:** không chạy bench, COMET, phiên agent hay trình duyệt nặng; cắm điện.
2. **Cùng phòng, cùng micro** như lúc thu bộ phát triển; nếu đã dùng `--device <số>` thì dùng đúng số đó.
3. Kiểm mức tiếng: `%DT% level-check --seconds 5` → đỉnh khoảng −20 đến −6 dBFS, không "QUÁ NHỎ", không "VỠ TIẾNG".
4. Chia lượt: `%DT% assign --script %V3T%\topicN_turns.jsonl --speakers spk01 --seed 20261113 --out %DATA%\v3test-tN_assign.csv`
5. Thu: `%DT% record --data-root %DATA% --dataset-id v3test-tN --speaker spk01 --script %V3T%\topicN_turns.jsonl --assignment %DATA%\v3test-tN_assign.csv`
6. Sao lưu ngay `%DATA%\v3test-tN\` sang ổ khác.
7. Ghi một dòng vào `%DATA%\v3test_log.txt`: ngày, số chủ đề, micro (tên + `--device`), phòng, ghi chú. Không ghi câu chữ.

## Cách đọc (giữ nguyên như bộ phát triển)
- **Mỗi mục là một lượt nói:** đọc liền cả lượt một lần, nghỉ ngắn tự nhiên giữa các câu; không ngắt quá 2 giây trong một lượt.
- Vấp, đọc sai, bỏ hay thêm từ → **thu lại (`r`)**. **Không dùng `e`** (gõ lại chữ): âm thanh phải khớp đúng chữ đã đóng băng.
- Nếu chính kịch bản có lỗi chính tả: đọc đúng như đã viết, ghi mã lượt vào nhật ký.
- Nghỉ 1–2 phút sau mỗi khoảng 8 lượt. Dừng giữa chừng được: chạy lại đúng lệnh `record`, công cụ bỏ qua lượt đã chấp nhận.

## Sau khi thu xong cả hai chủ đề
Báo Orchestrator. **Không chạy** `build-manifest`, `bench run`, `text-eval` hay bất kỳ hệ dịch nào trên bộ kiểm tra cho tới khi Khóa B đã khóa và S5 bắt đầu (`writing_guide.md` mục 9).
