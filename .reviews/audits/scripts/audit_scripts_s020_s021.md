# Audit S-020 ‖ S-021 (wave 60) — 20/11/2026

**S-020: PASS.**
- 7 bộ, mỗi bộ 40 đoạn dài 32–90 s.
- `validate-dataset`: 7/7 ok (agent khai).
- Đáp án (`answer_key.json`) đặt cạnh manifest; hợp đồng không đổi.
- Nhãn "spliced across different same-gender speakers" có ở `consent_ref`, `README.txt` và báo cáo.
- Chữ của bộ test không mở.
- Lưu ý khi đọc số A0:
  - FLEURS vi chỉ có giọng **nam**;
  - en giọng Việt không có bộ test;
  - ranh giới câu là chỗ nối nhân tạo.

**S-021: PASS cho phần đo; B0-de chưa kết luận** (`.plans/v5/b0_de_results.md`).
- Test ×3 qua, 3 phép cắn đều bắt được.
- G3 trượt ở cả hai ứng viên lớn.
- G8 thiếu: chưa lưu giấy phép D1 và D2. Nguồn giấy phép của D2 (model card NVIDIA) không có trong danh sách tải của plan.
- D3 (Vosk de) không tồn tại.
- Không có bản tc-big en↔de, nên dùng opus-mt thường (vẫn đạt G4).
- Phiên mở khi `git status` chưa trống, chỉ có tệp của Orchestrator (plan S-020 sửa). Chấp nhận được, vì đó là lỗi ở phía Orchestrator: chưa commit phần sửa plan.

**Chưa kiểm:** chạy `check_scope` (chủ dự án chạy khi commit).
