# log_tools — độ trễ tới lúc giao diện vẽ, tính từ nhật ký engine

Công cụ dòng lệnh **chỉ thư viện chuẩn** (Python 3.11, không `pip`, không venv). Đọc nhật ký engine mang về từ máy không cài được Python và in ba đại lượng độ trễ **tới lúc giao diện vẽ**, theo đúng định nghĩa của bench (`bench run-ui`). Nằm ngoài ba layer nên không phải điểm giao tiếp của hợp đồng; số khớp bench được chứng minh ở `results/log_tools/s005_crosscheck.md`.

## Chạy

Trên máy có Python 3.11, sau khi chép thư mục `data\logs` từ máy thử về (ví dụ `D:\mang_ve\logs`):

```
py -3.11 scripts\log_tools\latency_from_log.py D:\mang_ve\logs
py -3.11 scripts\log_tools\latency_from_log.py D:\mang_ve\logs --json D:\mang_ve\latency.json
py -3.11 scripts\log_tools\latency_from_log.py D:\mang_ve\logs --client-id <mã giao diện>
```

Đầu vào là thư mục (lấy mọi `*.jsonl` ở cấp đó) hoặc một/nhiều tệp `.jsonl`. Trong `data\logs` có hai loại tệp, cả hai đều cần: `engine-*.jsonl` (nhật ký tiến trình, mỗi lần khởi động một tệp; chứa lượt hỏi giờ của giao diện) và `s<phiên>.jsonl` (nhật ký từng phiên). Đừng chép thiếu một loại: thiếu `engine-*.jsonl` thì không đổi được đồng hồ giao diện về đồng hồ engine.

Kiểm tra công cụ: `py -3.11 -m unittest discover -s scripts\log_tools\tests`.

## Đọc kết quả

Mỗi phiên (theo `session_id`) in một khối:

- **Cấu hình** từ `session_start`: mức máy (`tier`), gói VAD/nhận dạng/dịch, số luồng, chữ tạm bật hay không. Chiều dịch không ghi riêng trong nhật ký; suy từ tên gói (`asr-vi-…` + `mt-envit5`…).
- **Câu chốt / bản dịch xong**: số câu.
- **Trong engine** (chưa tính tới lúc vẽ): chốt câu (`value_ms` của `final_emitted`), dịch một câu (`translate_done`), giải mã khi chốt (`decode_ms`).
- **Giao diện `<client_id>`**, cho từng giao diện có `ui_rendered`: ba đại lượng, mỗi đại lượng `median / p95 (n)` và so với Bảng 7.2.
  - *chữ tạm đầu tiên*: từ lúc bắt đầu nói (chữ tạm đầu của câu, trừ `value_ms`) tới lúc giao diện vẽ bản tin chữ tạm đầu;
  - *chốt câu gốc*: từ lúc người nói dứt câu (`wall_ms − value_ms` của `final_emitted`) tới lúc giao diện vẽ câu gốc đã chốt;
  - *bản dịch*: cùng mốc dứt câu, tới lúc giao diện vẽ bản dịch.
- **Bản tin không có xác nhận vẽ**: bị loại khỏi mẫu (không tính là 0 ms). Quá 2 % số bản tin cần đo thì **không in số** cho giao diện đó và báo lỗi (cùng ngưỡng bench).
- Phiên **không có `ui_rendered`**: chỉ in số trong engine, ghi rõ "Không có mốc giao diện"; công cụ không thay ba đại lượng giao diện bằng số engine.
- Phiên **không có `session_start`**: được ghi rõ là không có. Công cụ không đoán loại phiên (phiên đo máy cũng ghi `final_emitted`, nên có thể xuất hiện trong danh sách; nhận ra bằng thời điểm và việc không có bản tin).

Ngưỡng nằm ở `thresholds.toml`, chép nguyên Bảng 7.2 (`.docs/LiveTranslate_02_KyThuat.md`): **đạt** khi p95 ≤ ngưỡng, **không đạt** khi lớn hơn, **không đủ mẫu** khi không có mẫu nào. Với n ≤ 20, p95 (thứ hạng gần nhất, không nội suy) chính là giá trị lớn nhất; công cụ ghi chú điều này. Bảng 7.2 quy định đo khi nhận dạng và dịch chạy cùng lúc, máy có tải nền điển hình; phiên thử nhẹ hơn thì số đo đẹp hơn thực tế.

`--json` ghi cùng số liệu dạng máy đọc được (chỉ số đo, mã phiên, mã giao diện, tên gói; không chữ).

## Giới hạn

- Đồng hồ giao diện và engine **cùng một máy**: độ lệch lấy từ `clock_offset_estimated` (một chiều, gồm độ trễ gửi), nên mỗi số có sai số cỡ vài ms. Vẽ trước lúc engine gửi quá 20 ms được coi là đồng hồ lỗi và không in số.
- Mốc "đã vẽ" là lúc giao diện báo `render_ack` (xác nhận dồn: bản tin có `seq` nhỏ hơn tính theo lần vẽ đầu tiên phủ nó).
- **Bộ nhớ không có trong nhật ký** (engine không ghi RSS); công cụ không tính hay kết luận gì về bộ nhớ. Đo bằng tay theo phiếu Cổng chặng 2 mục 6.
- Công cụ không in và không ghi chữ nhận dạng hay bản dịch, kể cả khi nhật ký có `text` (chế độ đo): trường `text` không được đọc vào bộ nhớ.
- Dòng nhật ký hỏng bị bỏ qua và đếm (cảnh báo ở đầu kết quả), không làm dừng công cụ.
- Số đo từ lượt B-004 (Edge headless, máy phát triển) không phải số đo máy mục tiêu.

## Tệp

| Tệp | Nội dung |
|---|---|
| `latency_from_log.py` | Công cụ; mỗi hàm chép từ bench có dòng "nguồn:" |
| `configs.toml` | Hằng số, chép từ `bench/workflows/score_run/configs.toml` (nguồn ghi cạnh từng dòng) |
| `thresholds.toml` | Bảng 7.2, chép nguyên |
| `tests/` | `unittest`, nhật ký tổng hợp viết tay, đáp án tính tay |
