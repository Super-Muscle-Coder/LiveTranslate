# Plan R-001 — rà soát độc lập bản 1.0.0 (CLOUD, chỉ đọc)

Mã: R-001 · Soạn: Orchestrator, 04/11/2026 · Bản 1.0 · Quy tắc cloud: `.plans/cloud_run.md` · Ước 3-5 giờ. **Không sửa mã.**

## Mục đích

Một người đọc độc lập tìm lỗi tiềm ẩn trong `engine/`, `ui/`, `packaging/` mà các phiên và audit trước có thể đã bỏ qua. Kết quả vào backlog v2; không sửa gì trong phiên này.

## Phạm vi đọc và trọng tâm

| # | Chủ đề | Câu hỏi |
|---|---|---|
| 1 | Bền khi chạy lâu | Rò bộ nhớ/luồng/tệp mở trong vòng đời phiên (bắt đầu-dừng lặp lại); hàng đợi không giới hạn; luồng nền không dừng khi lỗi |
| 2 | Đồng thời | Dữ liệu dùng chung giữa luồng không có khóa; thứ tự khóa dễ bế tắc; điều kiện đua khi dừng phiên |
| 3 | Biên giới an toàn | Mọi điểm HTTP/WebSocket kiểm token, Host, Origin (quy ước 13); chỉ bind 127.0.0.1; xử lý tệp tải lên (đường dẫn, kích thước, giải nén gói: chống zip-slip) |
| 4 | Riêng tư | Có đường nào ghi âm thanh/chữ nhận dạng/bản dịch ra đĩa hoặc nhật ký ở chế độ thường (quy ước 6), kể cả trong thông điệp lỗi, ngoại lệ, tệp báo lỗi |
| 5 | Lệch hợp đồng 1.3.0 | So mã với hợp đồng tại commit `9e9f46e` (`git show 9e9f46e:.contracts/api_contract.yaml`): trường thừa gửi đi, input thừa không từ chối, mã lỗi sai |
| 6 | Phụ thuộc | Có import nào kéo `torch`, Whisper, GPU (điều cấm 6); thư viện thừa trong `requirements.txt` |
| 7 | Giao diện | Nơi `localStorage` dùng sai (quy ước 12); xử lý mất kết nối; chuỗi lỗi lộ chi tiết nội bộ |

## Quy tắc bằng chứng

- Mỗi phát hiện: mức (Cao/Trung/Thấp), `tệp:dòng`, **trích đoạn mã ngắn**, kịch bản gây lỗi cụ thể (đầu vào → kết quả sai), và nhãn **Đã chứng minh** (có test/chạy tái hiện, đính kèm lệnh và kết quả) hoặc **Nghi ngờ** (đọc mã, chưa chạy).
- Không suy đoán chung chung; không liệt kê "nên cải thiện" không kèm kịch bản. Không kiểm gì trên đường dẫn Windows mà Linux không tái hiện được: ghi "chưa kiểm".
- Có thể viết test tái hiện **ở thư mục tạm của phiên** (không commit vào `engine/` hay `ui/`); chỉ dán kết quả vào báo cáo.
- Phát hiện nào trùng điều đã biết trong `CLAUDE.md` mục 7 hay `.plans/roadmap_v2.md` thì ghi "đã biết".

## Giao

`results/review/r001_report.md`: tóm tắt ≤ 10 dòng; bảng phát hiện xếp theo mức; phần "đã đọc kỹ" và "chưa đọc" (để biết độ phủ); phần "không tìm thấy gì" theo từng chủ đề 1-7 (ghi rõ đã tìm cách nào). Nhánh `cloud/r001`.

## Điều không làm

Không sửa mã sản phẩm, test, hợp đồng; không đọc `.reviews/audits/` (để đánh giá không bị dẫn); không tải gì từ mạng; không viết lại kiến trúc.
