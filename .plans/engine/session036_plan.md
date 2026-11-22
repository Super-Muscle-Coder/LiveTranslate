# Plan phiên 036: engine, TRÊN MÁY (E-026: engine nhận gói `punct`, thêm onnxruntime và tokenizers, các sự kiện mới của 2.6.0)

Mã: E-026 (v5, A2) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.6.0** · Làn E-026 (`.plans/lanes/wave71.toml`).

## Đọc trước

- `CLAUDE.md`.
- Skill `wca-implementation` (`00`–`08`).
- Changelog 2.6.0 và các kiểu `pack_kind`, `engine_type`, `pack_route`, `recognition_begin`, `pack_file_layouts`, `log_event_names`.
- `results/engine/e025_design.md` (mục 4 và 5).
- `results/packaging/p008_report.md`.
- `results/bench/b018_report.md`.
- Ghi chú của U-018 về danh sách ngôn ngữ: `results/ui/u018_report.md`.
- `engine/workflows/manage_packs/`, `engine/configs/`, `engine/requirements.txt`, `engine/main.py`.

## Phạm vi

Phiên này **chưa** có ghép câu (đó là E-027). Phiên này chỉ chuẩn bị nền:

1. **Thư viện.** Thêm vào `engine/requirements.txt`, ghim đúng phiên bản như E-025 và P-008:
   - `onnxruntime==1.32.0`, cùng các phụ thuộc của nó;
   - `tokenizers==0.23.3`, **không** kéo `huggingface_hub`.

   Cài theo quy ước 16. Sau khi cài, kiểm venv không có `torch`, cũng không có `huggingface_hub`.
2. **Bản sao `shared_values`.** Cập nhật `engine/configs/shared_values.toml` cho khớp nguyên văn hợp đồng 2.6.0: `pack_file_layouts.onnx_token_classifier`, `log_event_names`. Đổi các test ghim phiên bản hợp đồng sang 2.6.0.
3. **`manage_packs`:**
   - Nhập, kiểm và gỡ gói `punct` theo đúng ràng buộc: `languages` không rỗng, `directions` rỗng, `commit_mode` null, `needs_punctuation` false.
   - `resolve_route` trả `punct_pack`: gói `punct` dùng được có `source_lang` nằm trong `languages`; nếu không có thì null. Có nhiều gói thì chọn theo cùng luật chọn gói hiện có, ghi rõ luật đó là gì.
   - **`GET /packs/languages` không được thêm ngôn ngữ chỉ vì có gói `punct`.** Phải có test chứng minh.
4. **`translate_text`:** lỗi nạp mô hình (E-024) ghi sự kiện **`pack_load_failed`** thay cho `pack_rejected`. Detail theo đúng chú thích của hợp đồng. Sửa test tương ứng; đây là thay đổi do hợp đồng đổi tên sự kiện.
5. **`recognize_speech`:**
   - Nhận `recognition_begin.punct_pack`, chỉ kiểm hình dạng và nạp mô hình bằng onnxruntime và tokenizers qua một adapter mới, có bộ nhớ đệm.
   - **Chưa dùng mô hình để ghép câu.** Khi `punct_pack` khác null, ghi một sự kiện `pack_loaded` và chạy y như hiện nay.
   - Lỗi nạp không phải do gói hỏng thì trả 500 theo 2.6.0 và ghi `pack_load_failed`.
   - Đặt `intra_op_num_threads` lấy từ `recommended_threads` của gói.
6. **`translate_live`:**
   - Nhận cờ `sentence_assembly` từ `environment_config` (thêm khóa vào `engine.toml`, mặc định `false`, kèm biến môi trường ghi đè).
   - Khi cờ tắt thì gửi `punct_pack = null`; khi bật thì chuyển `punct_pack` từ `pack_route` xuống.
   - Ghi khóa `punct=<pack_id|none>` ở cuối detail của `session_start`.
7. **Test:**
   - Mỗi mục trên có test, kèm ít nhất 3 phép cắn: bỏ luật loại trừ ngôn ngữ của `punct`; gửi `punct_pack` khi cờ tắt; đổi lại tên sự kiện cũ.
   - Có test với gói thật: dùng `LT_PACKS_DIR` trỏ vào thư mục có `punct-horizon-small-1.0.0.zip` (`E:\LiveTranslate_models\packs_v5`), nhập gói và nạp mô hình thành công.
   - Chạy các thư mục test của những workflow đã sửa ×3.

## Giao

Báo cáo `results/engine/e026_report.md`, gồm:
- danh sách sửa;
- thư viện đã cài, phiên bản, dung lượng đĩa;
- bằng chứng venv không có `torch` và `huggingface_hub`;
- số test trước và sau;
- mục **chưa kiểm**.

Cập nhật khối checkpoint của mọi workflow đã sửa và của Main.

## Không làm

- Chỉ ghi `engine/**`, trừ `engine/engine.py` và `engine/engine.pyproj`, và `results/engine/e026_*`.
- Không làm phần ghép câu.
- Không sửa hợp đồng, `ui/`, `bench/`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Cài thư viện kéo theo `torch` hoặc `huggingface_hub` mà không tránh được.
- Phải đổi hợp đồng ngoài những gì 2.6.0 đã khai.
