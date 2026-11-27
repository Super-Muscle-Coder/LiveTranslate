# Audit P-012: dựng lại bộ cài phát hành 5.0.0

> Orchestrator, 27/11/2026. Plan `.plans/packaging/p012_plan.md`, làn wave 95. HEAD `593c16c`.

## 1. Tự kiểm

| Hạng mục | Cách kiểm | Kết quả |
|---|---|---|
| SHA-256 bộ cài | Tôi tự tính lại trên tệp `E:\LiveTranslate_build\p012\LiveTranslate-Setup-593c16c-20261127.exe` | `5a9cf228…4baa`, **khớp** với log dựng và báo cáo |
| Kích thước | `ls` | 2 205 911 908 B, dưới trần 2,5 GB |
| Log dựng | Đuôi `p012_build_log.txt` | Notices: 37 pip, 3 npm, 11 gói, `unresolved: 0`; WebView2 bootstrapper có chữ ký Microsoft hợp lệ; ISCC 7; `EXIT 0`; 147,7 s |
| Cài ×5 | Đuôi `p012_smoke_installer_1..5.txt` và `p012_smoke_end_*` | Cả 5 lần `PASSED`, `exit=0` (14:08 → 14:23). Lần 1 bắt đầu 14:05:46, ngay sau khi dựng xong |
| Test | `p012_unittest_final_1..3.txt` | 164 OK ×3 |
| Mtime | Hai tệp test sửa lúc 14:03:48, test cuối chạy 14:04:07–14:04:46 | Hợp lệ |
| Diff | `git diff packaging/tests` | 3 dòng, mỗi dòng chỉ đổi `\L` thành `\\L`. Giá trị chuỗi không đổi |

## 2. Cách dựng: revert rồi áp lại

- Bản dựng `--release` từ chối cây có thay đổi. Agent không được commit, nên đã lưu bản sửa vào `p012_test_fix.patch`, trả tay hai tệp test về HEAD, dựng, rồi áp lại.
- `BUILD_INFO`: `git_head 593c16c`, `dirty_tree false`.
- Hai tệp bị revert chỉ là test, không vào bộ cài, nên bộ cài đúng là HEAD. Chấp nhận.
- **Bài học cho plan sau:** sửa mã thì để ở một phiên riêng, hoặc commit trước rồi mới dựng. Không gộp sửa mã và dựng `--release` trong cùng một phiên.

## 3. Phát hiện

| # | Phát hiện | Quyết định |
|---|---|---|
| F1 | `packaging/assemble_packs.py` dòng 3 (docstring) vẫn còn `\L` | Hoãn. Không ảnh hưởng chạy; ghi vào nợ |
| F2 | Script kiểm khói app ghi JSON với tiền tố `p010_app_*_20261127_*`; agent chép thêm thành bản `p012_app_*` | Tệp mới, không ghi đè số đo cũ. Commit cả hai, theo quy tắc không xóa `results/` |
| F3 | Mở `LiveTranslate.exe` đã cài tạo thư mục `webview2` trong `%LOCALAPPDATA%\LiveTranslate` thật | Đây là cache của WebView2, ứng dụng nào dùng nó cũng tạo. Các tệp khác không đổi. Để nguyên |
| F4 | Lỗi đọc nhầm làn de → en trong phiên 3 làn, một đoạn | Cùng hiện tượng thời điểm chuyển làn đã ghi ở P-010. Không phải lỗi mới |

## 4. Chưa kiểm (cần mắt người)

1. Đổi giao diện Sáng / Tối / Theo Windows.
2. Nút "Mở trang Gói ngôn ngữ" khi gói ASR hỏng.
3. Tự kiểm gói khi mở ứng dụng.
4. Số phím tắt trên nút đang chọn (U-023).
5. Favicon trên tab trình duyệt.
6. Nhìn bằng mắt biểu tượng ở lối tắt, thanh tác vụ và cửa sổ trình cài. Agent đã kiểm bằng băm pixel.

Sáu mục này chuyển vào nghiệm thu phần B: chủ dự án tự kiểm trên máy mình trước, rồi kiểm tiếp trên máy ITM.

## 5. Kết luận

**P-012 đạt.** Bộ cài phát hành 5.0.0 là `LiveTranslate-Setup-593c16c-20261127.exe`, SHA-256 `5a9cf228434ec990ca43adf21f16ea976921643fe386967fa2a9994a5cb34baa`. Bộ cài P-010 (`d4c3ac1`) không được dùng để phát hành nữa.
