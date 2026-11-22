# Audit E-026 (engine chuẩn bị cho A2), 22/11/2026

**Kết luận: PASS**, còn chờ chủ dự án chạy toàn bộ bộ test engine.

**Đã kiểm:**
- 6 thư mục test chịu ảnh hưởng, chạy ×3: 1174 passed, 8 skipped, 0 failed, kể cả test dùng gói `punct` thật.
- Khối checkpoint đã cập nhật ở 4 workflow và Main.
- venv engine không có `torch` hay `huggingface_hub`.

**Ba điểm agent nêu, Orchestrator quyết như sau:**

1. **Khóa `punct=` trong `session_start`: bỏ.** Agent đúng: hợp đồng 2.6.0 không khai khóa này, và test của bench khóa thứ tự các khóa. Lỗi nằm ở plan của Orchestrator. Đã làm rõ trong hợp đồng (không đổi số phiên bản): gói `punct` đang dùng được ghi bằng sự kiện `pack_loaded` của recognize_speech.
2. **`tokenizers` phải cài `--no-deps`**, vì gói này khai phụ thuộc `huggingface-hub`. Cách chốt:
   - đưa `tokenizers` sang tệp riêng `engine/requirements-nodeps.txt`;
   - cài tệp đó bằng `--no-deps`, sau khi đã cài `requirements.txt`;
   - ghi bổ sung vào quy ước 16 của CLAUDE.md.

   E-027 tạo tệp này; phiên đóng gói kế tiếp dùng nó.
3. **Detail của `pack_load_failed`:** định dạng agent đang dùng **làm mất nguyên văn lỗi**, trong khi giữ nguyên văn lỗi là mục đích chính của D-6. Đã làm rõ trong hợp đồng: `<pack_id>@<version>;attempt=<n>/<m>;<Loại lỗi>: <thông điệp>`. E-027 sửa lại cho đúng.

**Chưa kiểm:**
- RAM và thời gian nạp khi phiên thật chạy nhiều làn.
- Hai bản `onnxruntime.dll` trong bản dựng engine thật (P-008 mới thử bằng chương trình nhỏ).
