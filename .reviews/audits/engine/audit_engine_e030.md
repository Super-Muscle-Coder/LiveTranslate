# Audit E-030 (bật ghép câu mặc định; G10; D-7), 24/11/2026

**Kết luận: PASS có điều kiện.**
- Nội dung đạt.
- Điều kiện: chạy lại 4 thư mục test một lần, vì có tệp sửa sau lượt test (mục 2).

## 1. Kết quả
- **Mặc định bật** trong `engine/configs/engine.toml`, đúng nơi E-027 đặt. `LT_SENTENCE_ASSEMBLY=0` vẫn tắt được.
  - Hai test `translate_live` đặt cờ tắt tường minh.
  - Test mặc định của `main` đổi kỳ vọng sang bật.
- **G10 đạt.** Ba làn, 694 s:

  | | Tắt | Bật | Chênh |
  |---|---|---|---|
  | Working set, đỉnh | 2238 MB | 2458 MB | +220 MB |
  | Commit, đỉnh | 4919 MB | 5105 MB | +186 MB |

  Trung bình tăng khoảng 380 MB, dưới 500 MB. Mô hình dấu câu nạp **một phiên dùng chung** cho cả ba làn.
  - **Lệch plan, chấp nhận được cho mục đích đo RAM:** cả ba làn nhận cùng một luồng ghép từ ba ngôn ngữ. Đủ ba mô hình ASR, ba mô hình dịch và mô hình dấu câu đều đã nạp và chạy.
- **D-7 đóng.** Phía trước và thu nhỏ cho p50/p95 bằng nhau: 16/32 ms. Engine đã tắt giảm tốc qua `process_qos` từ E-009e. Số chậm 2,6× của S-024 đo bằng script ngoài engine, không có `process_qos`. Không sửa gì.
- **Test:** 4 thư mục 809 passed ×3; toàn bộ engine 2753 passed + 8 skipped. 3 phép cắn đều bị bắt.

## 2. Thứ tự thời gian: điều kiện
| Mốc | mtime |
|---|---|
| log chạy toàn bộ | 1795519359844 |
| `engine/configs/engine.toml` | 1795519382417 |
| `engine/main.py` | 1795519409221 |

Cả hai tệp **sửa sau** lượt test cuối. Nguyên nhân có thể là phép cắn khôi phục tệp, cộng ghi chú checkpoint trong `main.py`; nhưng không có bằng chứng nội dung trùng bản đã test. **Chạy lại một lần:** `recognize_speech`, `translate_live`, `contract`, `main` (khoảng 16 phút). Mốc: 809 passed.

## 3. Phát hiện cần quyết: gói `punct` nạp lỗi thì không mở được phiên
Plan của Orchestrator ghi sai: E-026 không làm đường "chạy tiếp không dấu câu". Hiện có hai trường hợp:
- **Gói không cài:** `punct_pack = null`, phiên chạy bình thường.
- **Gói có mặt nhưng nạp lỗi:** phiên trả 500 `pack_load_failed`.

Khi ghép câu **bật mặc định**, một gói dấu câu hỏng sẽ chặn **mọi phiên** của người dùng. Họ không tự tắt được, vì `sentence_assembly` là `environment_config`, không nằm trong `user_settings`, nên giao diện không có công tắc nếu không đổi hợp đồng.

Đề xuất gửi chủ dự án: hợp đồng 2.8.0 (nhỏ) cộng phiên E-031. Gói `punct` nạp lỗi thì phiên **vẫn mở**:
- ghi `pack_load_failed`;
- chạy ghép câu không dấu câu, hoặc quay về đường cờ tắt.

## 4. Chưa kiểm
- Mỗi làn nhận âm thanh riêng của ngôn ngữ mình.
- D-7 với trình duyệt hoặc pywebview thật.
