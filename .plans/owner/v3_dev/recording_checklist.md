# Phiếu thu âm bộ phát triển v3 (T10)

Soạn 10/11/2026, Orchestrator v3. Người thu: chủ dự án, một giọng đọc cả hai vai. Mỗi tối một chủ đề, dự kiến 11-14/11.

## Trước buổi thu đầu tiên (một lần)
1. Kịch bản đã đóng băng: `.plans/owner/v3_dev/SHA256SUMS.txt` đã commit (bước T0). **Từ đây không sửa `topic*.md`**; `build` sẽ từ chối nếu tệp đổi.
2. Đã dựng tệp lượt: `E:\LiveTranslate_work\script\topic1_turns.jsonl` … `topic4_turns.jsonl` (bước T0).
3. Sổ đồng ý có dòng `spk01` (`E:\LiveTranslateData\consent\consent_register.csv`, đã có từ D-1a).
4. Đặt biến (cmd, trong `E:\LiveTranslate`), dùng lại mỗi tối:
   ```
   set DT=scripts\dataset_tools\.venv\Scripts\python scripts\dataset_tools\dt.py
   set DATA=E:\LiveTranslateData
   set V3=E:\LiveTranslate_work\script
   ```
5. Kiểm cả bốn tệp lượt: `for %t in (1 2 3 4) do %DT% check-script --script %V3%\topic%t_turns.jsonl` → mỗi tệp `"ok": true`.

## Mỗi buổi thu (thay N = 1, 2, 3, 4)
1. **Máy yên:** không chạy T1/T2, bench, COMET hay phiên agent; đóng Zoom/Teams/trình duyệt nặng; cắm điện.
2. **Phòng và micro giữ nguyên cả bốn tối:** cùng phòng, cùng micro, cùng khoảng cách miệng-micro (~30-40 cm), tắt quạt/điều hòa nếu được. Nếu đã chọn `--device <số>` ở tối đầu thì dùng đúng số đó mọi tối.
3. Kiểm mức tiếng: `%DT% level-check --seconds 5` → đỉnh khoảng -20 đến -6 dBFS, không "QUÁ NHỎ", không "VỠ TIẾNG".
4. Chia lượt (một người, nhận cả chủ đề):
   `%DT% assign --script %V3%\topicN_turns.jsonl --speakers spk01 --seed 20261111 --out %DATA%\v3dev-tN_assign.csv`
5. Thu:
   `%DT% record --data-root %DATA% --dataset-id v3dev-tN --speaker spk01 --script %V3%\topicN_turns.jsonl --assignment %DATA%\v3dev-tN_assign.csv`
6. Sao lưu ngay sau buổi: chép cả `%DATA%\v3dev-tN\` sang ổ khác.
7. Ghi một dòng vào `%DATA%\v3dev_log.txt`: ngày, chủ đề, micro (tên + `--device`), phòng, ghi chú (ồn, mệt…).

## Cách đọc
- **Mỗi mục là một lượt nói**: đọc liền cả lượt trong một lần thu, nghỉ ngắn tự nhiên giữa các câu như khi nói thật. Không ngắt lâu (> 2 giây) giữa câu, không đọc từng câu tách rời.
- Giọng nói chuyện bình thường, tốc độ bình thường; đổi vai thì không cần giả giọng.
- Thuật ngữ in đậm: đọc như người trong nghề sẽ nói (tiếng Anh trong câu tiếng Việt đọc kiểu Việt Nam quen dùng).
- **Vấp, đọc sai, bỏ hay thêm từ: thu lại (`r`).** **Không dùng `e`** (gõ lại chữ): bộ v3 cần âm thanh khớp đúng chữ đã đóng băng, vì bản dịch tham chiếu gắn với chữ đó.
- Nghỉ 1-2 phút sau mỗi ~8 lượt. Dừng giữa chừng được: chạy lại đúng lệnh `record`, công cụ bỏ qua lượt đã chấp nhận.

## Sau khi thu xong cả bốn chủ đề
Báo Orchestrator; bước dựng manifest và chạy cả chuỗi (M1 mục B) Orchestrator điền vào `runbook_m1.md`. Không chạy `build-manifest` trước khi có hướng dẫn.
