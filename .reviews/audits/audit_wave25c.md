# Audit đợt 25c — E-014b-code, U-007b, B-006 (Orchestrator, 05/11/2026)

Kết luận: **E-014b-code Đạt có điều kiện; U-007b Đạt có điều kiện; B-006 Đạt.** Tôi tự chạy lại trên Linux (Python 3.11, node) từ cây `origin/cloud/*`.

| Nhánh | Hash | Số tôi chạy lại | Khớp báo cáo |
|---|---|---|---|
| cloud/e014b-code | d32d1f7 | pytest engine: 2367 passed, 48 skipped, 0 failed (1 lần, 89 s) | Có |
| cloud/u007b | 0162c8f | `npm run check`: 85 tệp, 1435 test xanh (1 lần) | Có |
| cloud/b006 | 1623695 | log_tools 20 passed; kiểm tay mẫu mới (6 chuỗi) đúng; bench: lỗi thu thập `run_replay` do thiếu playwright, có từ trước | Có |

Phạm vi ghi đúng làn (engine + results/engine; ui + results/ui; 8 tệp bench/log_tools). Không sửa package*.json. Mẫu `final_emitted.detail` của engine (`decode_ms=%.1f;lane=%d`) khớp mẫu bench mới.

## Điều kiện
1. **Windows**: chủ dự án chạy lại pytest engine (nhánh locale Windows và e2e đổi hình dạng chưa chạy trên Windows), ui `npm run check`, bench/log_tools. Chạy engine ≥3 lần: agent báo một lần đỏ thoáng qua không rõ test nào.
2. **Engine, lỗ hợp đồng**: (a) lỗi nạp làn nền ghi `session_error` kèm `lane_load_failed=N:<mã>` — chuỗi không có trong hợp đồng; (b) nhận ra luồng thu chết bằng chuỗi `internal_error` của `capture_audio`. Hành vi tối thiểu chấp nhận được; **ghi backlog hợp đồng 2.0.1** trước phát hành. (c) `GetUserDefaultLocaleName` là locale định dạng vùng; đổi sang ngôn ngữ giao diện Windows ở phiên engine kế tiếp.
3. Hai test bị xóa (cơ chế `segment_id_source` đã bỏ) chấp nhận; khẳng định "segment_id duy nhất toàn phiên" còn test giữ (theo báo cáo; tôi chưa tự cắt thử).
4. Chưa kiểm tới G1 (gói thật): an toàn luồng khi hai lần chạy dùng chung mô hình CT2 thật (`translate_model_lock` giữ `per_model`), đổi làn với micro thật.

## Quyết định 7 mục của U-007b
1. Space khi tiêu điểm ở nút khác: **chấp nhận** (`listen_keys.ts`: chỉ nhóm nút ngôn ngữ nhận Space làm phím tắt).
2. Phiên một chiều giữ dòng gốc + dịch như U-007a: **chấp nhận** (D7).
3. Thời điểm bắt đầu = min `stream_ms` theo `segment_id`: **chấp nhận**; kiểm thực tế ở G1.
4. `ENGINE_STOP_FLUSH_MS = 60000` (hạn 75 s): **chấp nhận**; đối chiếu hằng xả thật của engine ở G1.
5. Nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên không bao giờ hiện: **lỗi sót, vá ở phiên ui kế tiếp** (trỏ tới Cài đặt → Nâng cao).
6. `origin/master` cũ hơn nhánh gốc: không ảnh hưởng.
7. Bản English: **chủ dự án rà bảng 117 khóa** trong `results/ui/u007b_report.md`.

## B-006
Mẫu đúng, giữ tương thích dạng cũ. Ghi chú Thấp (có từ trước): `$` của Python khớp cả khi có `\n` cuối.
