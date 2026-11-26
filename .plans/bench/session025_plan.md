# Plan phiên 025: bench, TRÊN MÁY (B-022b: hai lượt tiếng Đức de→en cho cổng D3)

Mã: B-022b (v5, N5) · Soạn: Orchestrator, 26/11/2026 · Hợp đồng **2.8.0** · Làn B-022b (`.plans/lanes/wave88b.toml`).

**Cần máy yên khoảng 1,5 giờ.** Căn cứ: phần bổ sung ngày 26/11 của `.plans/v5/lock_de_v5.md`. `replay_order` chỉ nhận một hướng dịch mỗi lượt, nên chiều de→en phải chạy riêng.

## Trước khi mở phiên (chủ dự án)

Ở B-022, tải nền trước lượt cờ bật là 20 %, đợi 5 phút còn lên 28 %. Trước khi mở phiên:
- đóng mọi ứng dụng khác;
- để máy cắm sạc, chế độ nguồn hiệu năng cao;
- nếu được, mở phiên khi phần mềm diệt virus không đang quét định kỳ.

**Không** tắt phần mềm diệt virus.

## Việc

1. **Order:** lấy 2 order của B-022, chỉ đổi đích dịch thành `en` và tiền tố thành `b022b`. Lưu diff so với order B-022.
2. **Chạy:** cờ tắt (`LT_SENTENCE_ASSEMBLY=0`, không gói `punct`) rồi cờ bật (`=1`, có gói `punct`), mỗi lượt 1 lần.
   - Trước mỗi lượt, đo tải nền như B-022.
   - **Thêm:** nếu tải nền trên 15 %, ghi 5 tiến trình dùng CPU nhiều nhất bằng `Get-Process` (tên và CPU), để biết nguồn tải. Không dừng, không đổi tiến trình nào.
3. **D5 trên nhật ký:** `source_ended`, `error_code`, `chunks_dropped`, `pack_loaded` của gói `punct`, `punct_applied`, số lần V2.
4. **Ghi:** RAM đỉnh; đường dẫn nhật ký vào `results/bench/b022b_log_index.json`.
5. **Kiểm chữ dịch:** nhật ký phải có chữ bản dịch en (`log_text` bật). Thiếu thì dừng và báo.
6. **Test bench:** contract + build_pack ×3 và toàn bộ ×3, không đặt `LT_PACKS_DIR`.

Không chấm tham khảo, không kết luận đạt/trượt.

## Giao

`results/bench/b022b_report.md`, gồm:
- diff order;
- tải nền và tiến trình gây tải;
- D5;
- RAM;
- chỉ mục nhật ký;
- khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` (khi thật cần) và `results/bench/b022b_*`.
- Không sửa `engine/`, gói, hợp đồng.
- Không chạy lại vì kết quả.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
