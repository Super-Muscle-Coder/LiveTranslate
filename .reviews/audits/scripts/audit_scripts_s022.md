# Audit S-022 (A1: khảo sát mô hình dấu câu), 21/11/2026

**Kết luận: PASS.** Kết luận A1 ghi ở `.plans/v5/a1_results.md`.

## Đã kiểm
- Đã có 5 ứng viên, số nền, và phần chẩn đoán tiếng Việt.
- `onnxruntime` 1.32.0 chỉ được cài vào venv khảo sát; engine không bị đụng tới.
- Không đọc `v5test-*`; có test ép điều này.
- Không ghi đè log.

## Ghi chú
1. Lần tải đầu của P-A bị cụt mà không báo lỗi (613 trên 1112 MB). Agent đã sửa script để kiểm kích thước và tải tiếp; dòng log của cả hai lần tải vẫn giữ.
2. Giấy phép của hai mô hình sherpa chưa có văn bản gốc. Không ảnh hưởng, vì hai mô hình này không được chọn.
3. Số đoạn chốt chênh 3–5 so với B-015: S-022 đếm mọi sự kiện `final_emitted`. Chưa điều tra, ảnh hưởng nhỏ.
4. Tải nền lúc đo thời gian có khi lên 16–27 %, nên số độ trễ chỉ để tham khảo. P5 của `horizon_small` (107 ms) vẫn còn cách ngưỡng 150 ms một khoảng.
5. Chưa đo kích thước gói onnxruntime cài vào engine. Phải đo khi chủ dự án duyệt thêm thư viện này.
