# Audit P-004 — bộ cài/bộ gỡ tiếng Anh, bản 2.0.0 giao ITM (09/11/2026)

**Kết luận cuối (09/11, 10:10): Đạt.** Bộ cài dựng đúng và đã kiểm. Chủ dự án cài/chạy/gỡ bằng mắt: không còn tiếng Việt, chức năng và giao diện đúng. ITM cài và dùng được trên máy Lenovo ThinkPad: ngôn ngữ tiếng Anh đúng ý, nạp gói lần đầu mất khá lâu nhưng chỉ một lần, sau đó chạy mượt, không sự cố. Lần FAIL của smoke cài lần 1 vẫn **chưa giải thích được** và vẫn là rủi ro theo dõi (không tái hiện; ITM không báo thư mục cài có hai `unins*.exe`).

## Tự kiểm lại
- Bộ cài `E:\LiveTranslate_build\p002\LiveTranslate-Setup-1373a82-20261109.exe`: tôi tự tính lại SHA-256 = `22891de1d9996d5e9a6ab20231039c6c3ad0ad3d4da078bfd37ff2a5eb5b7c06` (khớp `index.jsonl` và báo cáo), 1 069 641 810 B. `index.jsonl` thêm một dòng đúng (`git_head 1373a82`, `dirty_tree=false`); các bản cũ còn nguyên.
- Việc 1-5 đã duyệt trước (unittest 131 x3 OK, phép cắn đỏ đúng). Việc 6 dựng từ cây sạch sau commit `CAC`; ISCC không dùng `/Q`: "Successful compile", không dòng cảnh báo (`p004_iscc_warnings.txt`); bộ cài gốc không bị ghi đè (SHA không đổi).
- Cài đè từ 1.0.0: `upgrade check PASSED` (một mục gỡ, một `unins000.exe`, lối tắt cũ bị xóa, lối tắt mới có, ứng dụng chạy, gỡ sạch). Nhật ký có ba đoạn nối (giả định sai về `DisplayVersion`: bộ cài 1.0.0 ghi 0.1.0; script vỡ một lần vì mã hóa console) — agent khai đầy đủ và đánh dấu RESUME; kết quả đáng tin vì dựa trên trạng thái thật trên đĩa, không dựng lại.
- Smoke: app PASSED; installer lần 1 **FAILED (62 OK / 15 FAIL)**, lần 2-4 và lần chạy trên bản sao `-copy.exe` đều PASSED (81 OK / 0 FAIL).

## Smoke lần 1: chưa giải thích được (nói thẳng)
Chứng cứ: `unins000.exe` (08:21:40) và `unins000.dat` 0 byte có TRƯỚC `setup1.log` (mở 08:22:06); Restart Manager đã thấy 25 tệp trong thư mục cài mới; lần cài đầu đo 71 s nhưng phần ghi log chỉ 34 s. Nghĩa là có một lần cài khác chạm thư mục trước lần có log. Agent không ghi giờ lệnh và không loại trừ được việc chạy chồng. Giả thuyết "diệt virus quét lần chạy đầu của .exe mới" **không được ủng hộ** (bản sao chạy lần đầu vẫn đạt). Không có bằng chứng lỗi sản phẩm: lần FAIL vẫn cài xong, chỉ thừa một cặp `unins000`. Tiền lệ: P-003 lần 1 cũng là lần chạy smoke cài đầu sau một bản dựng mới và cũng có `unins000.dat` 0 byte; sau đó 9 lần chạy liên tiếp đều đạt. **Ghi là rủi ro theo dõi**, không phải lỗi đã biết. Chứng cứ giữ ở `results/packaging/p004_evidence_run1/`.
Quy trình lần sau: agent ghi giờ (Get-Date) trước mỗi lệnh smoke và chạy tuần tự, không nền.

## Lỗi quy trình nhỏ
- `check_scope.py check` agent chạy ra làn B-001/E-004 (không phải P-004; thiếu `--lanes-file .plans\lanes\wave34.toml` hoặc snapshot không khớp): kết quả không dùng được. Chủ dự án chạy lại đúng lệnh. Phạm vi kiểm tay bằng `git status`: chỉ `results/packaging/p004_*` mới.
- Hai tệp thừa trong thư mục build (ngoài git): `LiveTranslate-Setup-1373a82-20261109-copy.exe` (cùng SHA với bản gốc) và `iscc_check_091439\` (~1 GB). Chủ dự án tự xóa; không để bản sao cạnh bản giao ITM.

## Chưa kiểm
Đọc các màn hình cài và gỡ bằng mắt (chữ còn sót tiếng Việt?), AVG/diệt virus trên máy ITM, nguyên nhân lần FAIL 1, so `ui/dist` với nguồn từng byte (đã kiểm có mã U-008/U-009), cài trên máy tối thiểu thật.
