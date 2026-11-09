# Đề xuất hợp đồng 2.1.0 (P1 và hướng P3 đã duyệt 09/11; CHƯA chép vào `.contracts/`)

09/11/2026, Orchestrator v3. Theo thỏa thuận: chủ dự án duyệt từng mục trước khi tôi sửa `.contracts/`. Mục nào không duyệt thì bỏ. Tất cả là **mở rộng, không phá vỡ** (v2.0.0 → v2.1.0), trừ ghi chú ở P3.

## P1. `engine translate-text` (cần cho S1)

**Mục đích:** chạy riêng khâu dịch trên văn bản đúng, để đo MT độc lập với nhận dạng và tách đoạn (S1) và để bench chấm. Không ghi âm, không ghi chữ ra đĩa hay nhật ký (quy ước 6); kết quả chỉ ra stdout/tệp đầu ra mà bench chỉ định.

- Workflow: `translate_live` (thêm một điểm giao tiếp `cli`, `called_by: external`, bên gọi là bench bằng tiến trình con, giống `replay`).
- **Đường cli riêng cho bench (chủ dự án yêu cầu, 09/11):** giống `replay`/`replay-web`/`import-pack`: bench gọi bằng tiến trình con; **kết quả ghi ra tệp do bench chỉ định** (tham số đường dẫn đầu ra), không phải điểm giao tiếp HTTP/WebSocket và giao diện không gọi.
- **Thứ tự câu được giữ:** `items[i]` ứng với `sentences[i]`, `index` tăng dần từ 0; engine không sắp lại, gộp hay bỏ câu.
- **Chuẩn bị cho mở rộng ngữ cảnh (chưa làm ở 2.1.0):** việc đưa ngữ cảnh (theo lượt hoặc chủ đề, ví dụ câu trước trong cùng làn) vào dịch sẽ là **mở rộng sau** ở S3, thêm vào `text_translation_order` như một thay đổi cộng thêm. Để S3 không phải thiết kế lại: 2.1.0 nhận danh sách câu có thứ tự và đã tính trạng thái dịch theo thứ tự đó; không ghi cứng giả định "mỗi câu độc lập" vào kiểu dữ liệu hay tài liệu hợp đồng. (Vì hợp đồng không có trường tùy chọn, khi thêm sẽ là trường bắt buộc có giá trị mặc định rõ ràng và nâng phiên bản nhỏ.)
- Đầu vào (phác, khớp phong cách hợp đồng, không trường tùy chọn):
  `text_translation_order { direction, glossary_enabled, mt_threads, sentences: [string] }`
- Đầu ra:
  `text_translation_result { items: [{ index, source, translation, translate_ms, placeholders_broken }], engine_version, pack_ids, load_ms }`
- Lỗi: `ERR_PACK_MISSING`, `ERR_PACK_INVALID` (mã đã có; tái dùng). Không mã lỗi mới.
- `translate_ms` đo bằng đồng hồ đơn điệu (quy ước 7). Cấu hình giống đường chạy thật (greedy, `max_decoding_length` hiện hành) để số đo đại diện.

## P2. Bench đo văn bản (phác; chi tiết cùng plan B-008)

Lệnh bench đọc `sentences.jsonl` (từ `v3_script_tool.py`), gọi `engine translate-text`, ghi `results/bench/...jsonl` + chấm COMET/chrF++ (venv `bench/comet`). Đây là hợp đồng nội bộ của layer bench; nếu `data_schema` cần kiểu dữ liệu dùng chung cho tập câu thử, tôi sẽ nêu cụ thể khi viết plan B-008. Chưa cần quyết định ở bước này.

## P3. Chọn gói nâng cao (D14)

Vấn đề: `manage_packs` chọn gói có `min_tier` thấp nhất, nên gói nâng cao không bao giờ được chọn tự động. Ba hướng:

| | Mô tả | Ưu | Nhược |
|---|---|---|---|
| (a) **Khuyến nghị** | Thêm một trường vào `user_settings` (ví dụ `quality_tier`: `base` \| `advanced`); `manage_packs` chọn gói theo giá trị này nếu máy đạt `min_tier` | Người dùng chọn rõ ràng; kiểm thử dễ | Thêm trường → `user_settings` 13 trường; giao diện cần ô chọn (UI đang đóng băng, nên có thể để mặc định `base` và chỉ bật qua cài đặt khi cần) |
| (b) | Manifest gói khai `preferred: true`; chọn gói được ưu tiên nếu máy đạt | Không đổi `user_settings` | Ý định "ưu tiên" nằm trong dữ liệu gói, khó biết vì sao chọn; hai gói cùng `preferred` mâu thuẫn |
| (c) | Đổi D14: chọn gói có `min_tier` **cao nhất mà máy đạt** | Không thêm trường; tự động tốt nhất | Người dùng không có cách quay về gói nền khi gói nâng cao chậm; thay đổi hành vi (phá vỡ nhẹ) với ai đã cài cả hai gói |

**Đã duyệt hướng (a)** (09/11); chi tiết hợp đồng quyết trước S3.

**Cách người dùng bật gói nâng cao khi giao diện đang đóng băng** (phương án để quyết cùng chi tiết ở S3, không làm ở chặng 0):
1. Mặc định `quality_tier = base`: người dùng hiện tại không thấy khác gì.
2. Bật không cần sửa giao diện: `manage_settings` đã có điểm cập nhật cài đặt cho giao diện; trường mới được ghi qua đó bằng lệnh/cấu hình cục bộ của engine (ví dụ lệnh cli đặt giá trị, hoặc tệp cài đặt) trong giai đoạn thử; chỉ phục vụ chủ dự án và bench.
3. Khi gói nâng cao đạt ngưỡng và chủ dự án quyết mở giao diện, một ô chọn nhỏ ở trang Cài đặt là một phiên ui riêng, đi sau hợp đồng. Nếu máy không đạt `min_tier` của gói nâng cao, chọn `advanced` bị từ chối bằng mã lỗi đã có, không âm thầm hạ xuống.

## P4. Làm rõ greedy / beam (chỉ khi thử beam)

Nếu S2–S4 thử `beam_size > 1`: ghi rõ trong hợp đồng giá trị `beam_size` hiện hành là một hằng số cấu hình của gói/engine, không phải trường người dùng, và nêu ảnh hưởng độ trễ. Chưa cần nếu không thử beam.

## P5. `session_transcript.lanes` (chỉ khi U-010 dừng)

Nếu U-010 không phân biệt chính xác bảng một chiều/hội thoại khi tải lại bằng cài đặt đã lưu và ngôn ngữ trong dòng, tôi đề xuất thêm `lanes` (danh sách làn của phiên) vào `session_transcript`. Hiện không đề xuất; chờ báo cáo U-010.

## Cần chủ dự án quyết

1. ~~P1~~ đã duyệt (kèm hai điều kiện ở trên).
2. ~~P3 hướng (a)~~ đã duyệt, quyết chi tiết trước S3.
3. P2, P4, P5: chỉ ghi nhận, chưa cần quyết.

Bước tiếp: chép P1 vào `.contracts/` (phiên bản 2.1.0), chạy `check_contract.py` (0 lỗi) rồi báo chủ dự án trước khi commit riêng.
