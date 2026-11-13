# Đề xuất hợp đồng 2.3.0 (NHÁP, chưa duyệt, chưa chép vào `.contracts/`)

> **Trạng thái 13/11/2026: không dùng.** H1 (ngữ cảnh) bỏ sau S-014; H4 không mở thành biến thể riêng. Hợp đồng giữ 2.2.0. Lưu để truy vết.

10/11/2026, Orchestrator v3. Phục vụ H1 (ngữ cảnh câu trước trong cùng làn) và H4 (beam search cho envit5). **Chỉ dùng sau Khóa A**: nếu K-text không chọn H1 hoặc H4 thì bản này bỏ. Mọi thay đổi hợp đồng cần chủ dự án duyệt trước khi chép (quy ước dự án). Tôi chưa đọc `translate_text/services.py`; các chỗ "kiểm khi soạn" bên dưới là việc của plan đợt 41, không phải kết luận.

Hiện trạng đã đọc trong hợp đồng 2.2.0: `translation_request = {session_id, lane_id, segment_id, text}`; `translation_begin` mang `tuning: session_tuning` và `targets`; `text_translation_order = {direction, mt_threads, sentences, output_path}`; `text_eval_order = {label, sentences_path, direction, mt_threads, engine_data_root, pack_archives, out_dir}`; mô tả `translate_text` nói "dịch greedy" (data_schema dòng ~768). Ghi chú v2.1.0 đã dự kiến "ngữ cảnh là mở rộng sau".

## 1. Phương án H1: ngữ cảnh câu trước

**Nguyên tắc:** không đổi hình dạng `translation_request` ở phiên thật. `translate_text` giữ trạng thái theo làn (khóa `session_id`+`lane_id`, đã có khóa theo làn) và tự nối câu nguồn trước đó của cùng làn khi dịch; xóa khi `end_translation`. Lý do: `segment_id` đã tăng theo thứ tự trong một làn, nên không cần bên gọi gửi thêm gì; tránh phình điểm giao tiếp.

Thay đổi hình dạng (chỉ phần phải có để **đo** và **bật/tắt**):

| Kiểu | Thay đổi | Ghi chú |
|---|---|---|
| `text_translation_order` | thêm `context_sentences: integer` (0 = như hiện nay; tối đa theo `shared_values`) | để `translate_live.run_text_translation` chạy biến thể có ngữ cảnh trong text-eval |
| `text_eval_order` | thêm `context_sentences: integer` | chuyển xuống thứ tự trên |
| `translation_begin` hoặc `session_tuning` | thêm `context_sentences: integer` | phiên thật: lấy từ cấu hình gói hay phiên; **chọn khi soạn** (đề nghị `session_tuning`, vì đã chứa tham số theo phiên như `mt_threads`) |
| `shared_values` | thêm `max_context_sentences` | không ghi cứng trong code (quy ước 1) |

Không thêm điểm giao tiếp, không thêm mã lỗi.

**Phải kiểm khi soạn plan (không suy diễn):**
1. envit5 là mô hình mã hóa-giải mã; ghép ngữ cảnh làm vào đầu vào rồi **tách phần dịch của câu hiện tại** khỏi đầu ra là phần rủi ro chính (ranh giới câu trong đầu ra). Cần cách tách có thật trước khi đề xuất; nếu không có cách đáng tin thì H1 loại, không hợp đồng.
2. Ngữ cảnh chỉ gồm **câu nguồn đã chốt** của chính làn đó (không trộn làn; không đi qua nhật ký: quy ước 6 vẫn giữ, bộ nhớ trong RAM).
3. Đường hai chặng (qua tiếng Anh): chỉ áp dụng ở chặng nào? Chỉ nêu nếu gói thật có đường đó trong phạm vi v3.
4. Ngắt ngữ cảnh khi làn im lâu hoặc đổi làn: ngưỡng là con số có tên trong Configs.

## 2. Phương án H4: beam search

**Việc 1 (làm rõ, không đổi hình dạng, như P4/D10):** sửa mô tả `translate_text` từ "dịch greedy" thành "dịch với giải mã theo cấu hình (mặc định greedy)". Không đổi số phiên bản riêng cho việc này nếu đi kèm 2.3.0.

**Việc 2 (nếu K-text chọn H4):** thêm `beam_size: integer` vào cùng chỗ với H1 (`session_tuning`, và hai thứ tự text-eval), mặc định 1 = greedy. Gói nền không đổi.

**Ràng buộc đo:** mọi bảng so sánh ghi cấu hình giải mã và số luồng (eval_protocol). Beam lớn hơn làm tăng thời gian dịch; ngưỡng Bảng 7.2 (`translate_recommended_max_ms=300`, `translate_minimum_max_ms=500`) **không** được nới. Chỉ nhận H4 nếu thời gian dịch p95 vẫn dưới ngưỡng ở tầng đã chọn trên máy đo (số giả lập phải ghi rõ).

## 3. Phía ui và engine (đi cùng, cùng đợt)

- ui: **ghim** hình dạng mới cho `session_tuning`/`translation_begin` nếu đổi (các test hợp đồng của ui đối chiếu kiểu). Không thêm điều khiển trừ khi plan giao; mặc định tắt.
- engine: `manage_settings` có thể cần khóa mới nếu người dùng chọn được; **không** giả định, quyết khi soạn plan đợt 41.
- Phân làn: H1/H4 đều đụng `translate_text`; xếp tuần tự, không song song (`implementation_plan.md` mục 2).

## 4. Phân loại thay đổi

Mở rộng, không phá vỡ (trường thêm có mặc định giữ hành vi cũ), **nhưng** hợp đồng không có trường tùy chọn (quy ước 4): bên nhận input từ chối trường thừa, nên bên gửi (translate_live, run_text_eval, ui) phải cập nhật **cùng đợt**. Đề nghị số phiên bản **2.3.0**, `check_contract.py` phải 0 lỗi, và ba bộ test hợp đồng (engine, ui, bench) chạy lại.

## 5. Quyết cho chủ dự án (khi Khóa A xong, không phải bây giờ)

1. H1 và/hoặc H4 có được chọn không (K-text xếp hạng).
2. Tham số đặt ở `session_tuning` hay cấu hình gói.
3. Có cho người dùng bật/tắt trong cài đặt hay cố định theo kết quả đo.

Trước khi chủ dự án duyệt: **không** chép bản này vào `.contracts/`.
