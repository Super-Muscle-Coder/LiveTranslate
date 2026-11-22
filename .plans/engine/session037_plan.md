# Plan phiên 037: engine, TRÊN MÁY (E-027: ghép câu theo nghĩa trong `recognize_speech`, sau cờ `sentence_assembly`)

Mã: E-027 (v5, A2, phiên chính) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.6.0** (cùng phần làm rõ ngày 22/11) · Làn E-027 (`.plans/lanes/wave72.toml`).

## Đọc trước

- `CLAUDE.md`, đặc biệt quy ước 16 mới về `requirements-nodeps.txt`;
- skill `wca-implementation` (`00`–`08`);
- hợp đồng 2.6.0: `recognize_speech`, `recognition_begin`, `final_segment`, `partial_segment`, chú thích `log_event_names` (làm rõ 22/11);
- `results/engine/e025_design.md` mục 2 và 3A (thiết kế);
- `results/survey/s024b_report.md` cùng mã mô phỏng `scripts/punct_survey/` (quy tắc đã đo);
- `.plans/v5/lock_a2_v5.md` (tham số và cổng);
- `.reviews/audits/engine/audit_engine_e026.md`;
- `results/engine/e026_report.md`.

## Việc

### 0. Sửa hai điểm còn lại từ E-026

- Tạo `engine/requirements-nodeps.txt` chứa `tokenizers==0.23.3` và bỏ dòng này khỏi `requirements.txt`. Cài lại theo quy ước 16 rồi kiểm venv vẫn không có `torch` hay `huggingface_hub`.
- Detail của `pack_load_failed` phải đúng định dạng đã làm rõ: `<pack_id>@<version>;attempt=<n>/<m>;<Loại lỗi>: <thông điệp>`, cắt theo giới hạn độ dài. Sửa ở cả `translate_text` và `recognize_speech`, có test.

### 1. Sổ từ và ghép câu

Chỉ chạy khi `punct_pack` khác null, tức cờ đang bật. Đặt trong `recognize_speech`, theo phương án A. Logic thuần đặt ở `entities` và `services`; mô hình ONNX đặt sau adapter đã có từ E-026.

- **Nguồn chữ:** chữ tạm đã ổn định (`stable_prefix_chars`) cộng câu ASR đã chốt, tức nguồn S của S-024. Bỏ dấu và chữ hoa trước khi đưa vào sổ, áp dụng như nhau cho mọi ngôn ngữ (không rẽ nhánh theo ngôn ngữ).
- **Cửa sổ** W từ cuối. Chạy mô hình mỗi khi có từ mới đã ổn định.
- **Quy tắc chốt câu**, đúng như S-024b, xét theo thứ tự:
  1. *Nghĩa:* một từ đã có ít nhất K từ phía sau, mang `. ? !` → chốt từ đầu sổ tới từ đó.
  2. *Lặng có mô hình xác nhận:* khi VAD báo hết tiếng, chạy mô hình trên cuối sổ. Nếu xác suất từ cuối mang `. ? !` ≥ θ thì chốt ngay. Nếu không thì đợi từ mới; quá `Y_max` không có từ mới thì chốt hết sổ.
  3. *Độ dài:* sổ vượt N từ → cắt ở dấu đã ổn định gần cuối nhất. Không có dấu nào thì cắt ở từ đã ổn định cuối cùng, kèm `forced_cut=true`.
  4. *Xả:* khi đóng làn, kết thúc nhận dạng hoặc gọi `_flush` → chốt hết sổ. Giữ đúng hợp đồng: làn tạm dừng thì chốt nốt câu dở.
- **Tham số** đặt trong `recognize_speech/configs.toml`, có tên rõ: K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64. Không giá trị nào ghi cứng trong mã.
- **`segment_id`:** dùng đúng bộ đếm sẵn có của `recognize_speech`. Mỗi câu mở nhận một id ở lần chữ tạm đầu tiên, giữ id đó qua nhiều đoạn ASR. Khung gửi ra vẫn là `partial_segment` và `final_segment` hiện có, không đổi hình dạng. Ghi rõ trong checkpoint cách `stable_prefix_chars` và `update_index` vận hành khi một câu kéo dài qua nhiều đoạn.
- **Mốc thời gian câu:** nội suy theo số ký tự trong đoạn ASR, như E-025 giai đoạn 1. Ghi rõ đây là ước lượng.
- **Dấu và chữ hoa đầu ra:** lấy theo mô hình dấu câu. Mô hình cũng sinh chữ hoa (truecase).
- **Sự kiện:** ghi `sentence_committed` và `punct_applied` đúng định dạng đã làm rõ.
- **Khi cờ tắt:** đi đường cũ, **y hệt 4.0.x**. Phải có test chứng minh: nhật ký và đầu ra trùng khớp với trước khi sửa trên cùng một đầu vào giả.

### 2. Test

- Test đơn vị cho sổ từ, dùng mô hình giả tất định. Phủ cả bốn quy tắc, các trường hợp biên (sổ rỗng, câu một từ, nhiều dấu liên tiếp, xả giữa câu) và việc giữ `segment_id` qua nhiều đoạn.
- Ít nhất **4 phép cắn**: tin ngay từ cuối không cần K; bỏ điều kiện θ; không xả khi đóng làn; quên bỏ dấu ASR trước khi đưa vào sổ.
- **Đối chiếu với mô phỏng:** cùng bộ quy tắc và cùng dữ liệu đầu vào lấy từ một clip dev của S-024b, ranh giới engine chốt phải trùng với mô phỏng (cho phép lệch do thời điểm quy đổi; ghi rõ mức lệch).
- Test có gói thật: `LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5` cộng các gói của `packs_release_v4`. Chạy `engine replay` một clip dev `v5dev-vi-longform-v3` khi cờ bật và khi cờ tắt; cờ bật phải có `sentence_committed`. Không đọc `v5test-*`.
- Chạy `engine/tests/recognize_speech`, `translate_live`, `translate_text`, `contract` ×3.

## Giao

`results/engine/e027_report.md`, gồm:
- thiết kế đã cài: lớp, hàm, luồng dữ liệu;
- tham số;
- số test và phép cắn;
- kết quả đối chiếu với mô phỏng;
- mục **chưa kiểm**.

Cập nhật khối checkpoint của `recognize_speech` và Main.

## Không làm

- Chỉ ghi `engine/**` (trừ `engine/engine.py` và `engine/engine.pyproj`) và `results/engine/e027_*`.
- Không đổi hợp đồng. Không sửa `ui/` hay `bench/`.
- Không đo cổng A2: việc này là của B-019.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Giữ một `segment_id` qua nhiều đoạn ASR mà buộc phải đổi kiểu `partial_segment` hoặc `final_segment`.
- Đường cờ tắt không giữ được y hệt 4.0.x.
