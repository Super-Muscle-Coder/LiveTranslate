# Danh sách mở rộng hợp đồng chờ bản 1.2.0

Soạn: Orchestrator, 23/10/2026. Hợp đồng hiện **1.1.0** (khóa). Mỗi mục dưới đây cần thay đổi hợp đồng; **chưa làm**, gom lại để quyết một lần cùng plan phiên liên quan thay vì sửa lắt nhắt giữa chừng một đợt. Chủ dự án đồng ý trước khi mở Điều khoản (`CLAUDE.md` mục 3).

| # | Vấn đề | Nguồn | Phương án | Quyết ở |
|---|---|---|---|---|
| 1 | Mô tả `translate_text` nói "tự chuyển sang gói dự phòng khi quá chậm", nhưng `translation_begin` không mang gói dự phòng và `pack_route` chỉ có `mt_hops`. Thông báo `mt_fallback_active` và sự kiện `fallback_model_switched` đã có trong hợp đồng nhưng không workflow nào có dữ liệu để phát | audit E-005 | (a) `translate_live` giữ việc chuyển: hỏi `manage_packs` thêm tuyến phụ (cần trường mới ở `pack_route` hoặc điểm giao tiếp mới) rồi gọi lại `begin_translation`; (b) bỏ câu đó khỏi mô tả và hai tên trên, nếu tuyến phụ không cần ở bản đầu | plan E-008 |
| 2 | `user_settings.glossary_enabled` không có đường tới `translate_text`: `session_request`, `file_session_request`, `translation_begin` đều không mang cờ này | audit E-005 | (a) thêm `glossary_enabled: boolean` vào ba kiểu trên (ảnh hưởng UI, `run_replay` của bench, test hợp đồng); (b) bỏ trường khỏi `user_settings`; người dùng muốn tắt thì lưu bảng thuật ngữ rỗng | plan E-007/E-008 (khi có `manage_settings`) |
| 3 | Từ vựng của gói `ct2_seq2seq` (`shared_vocabulary.*` hoặc cặp `source/target_vocabulary.*`) không nằm trong `required_files` | audit E-005 | **Đã xử lý không đổi hợp đồng:** `build_pack` kiểm trước khi tạo zip (B-003 Việc 0b-3); `translate_text` trả 422 nếu gói vẫn thiếu. Mở lại nếu nhập gói từ nguồn khác | — |
| 4 | `run_score` không có chỗ báo số câu chốt nằm ngoài mọi đoạn (`unassigned_segments`); hiện chỉ cảnh báo ở stderr nên báo cáo không truy được | audit B-003 F5 | Thêm `unassigned_segments: integer` vào `run_score`; `summarize_runs` đưa vào khối cảnh báo | plan B-004 |
| 5 | chrF++ mức bộ (corpus) cần thống kê n-gram, `run_score` chỉ mang điểm câu; báo cáo đang dùng trung bình điểm câu (đã ghi rõ) | audit B-003 F6 | Thêm thống kê n-gram vào `run_score` hoặc chấp nhận trung bình điểm câu cho O-3 (S-002 có chrF++ mức bộ riêng) | trước O-3 |
| 6 | Định dạng `session_start.detail` (`key=value` nối `;`, đầu là `engine_version=`) chỉ có trong mã E-006; bench phụ thuộc vào nó (khâu khác biệt, `engine_version`) | audit E-006 F6, B-003 F1 | Ghi định dạng vào mô tả sự kiện `session_start` của hợp đồng (thay đổi mô tả, không phá vỡ) | cùng 1.2.0 |

Mục chuyển từ các audit trước (chưa đóng, chờ plan tương ứng): gói đang dùng bị gỡ → 409 (E-006), chọn tuyến theo tầng máy (E-006), `stream_ms` sau khi mất micro (E-006), kiểm token/Host/Origin cho HTTP (E-007), `run_calibration` (E-008).
