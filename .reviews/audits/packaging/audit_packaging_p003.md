# Audit P-003 — bộ cài 2.0.0 (07/11/2026)

**Kết luận cuối (07/11, 12:01): Đạt.** Điều kiện 1 đã đóng: chủ dự án chạy smoke cài 3 lần liên tiếp (`--clean-work`) trên cùng bộ cài, 3/3 `PASSED` (x1-x3 trong `results/packaging/p003_smoke_installer_x*.txt`, 83 dòng mỗi tệp). Với run2 của agent là 4 lần liền đạt sau 1 lần hỏng ở lần chạy đầu. Lỗi gỡ `/KEEPDATA` lần đầu **chưa giải thích**, không tái hiện trong 4 lần; ghi là rủi ro chấp nhận, theo dõi ở D-2 (nếu người dùng thật gặp 'gỡ báo lỗi sau khi cài đè', giữ `unins000.dat`).

*(Kết luận tạm trước đó: Đạt có điều kiện.)*

## Tự kiểm lại (không dựa vào báo cáo)
- Cây: HEAD `d9b00e9` (CAC E-017); thay đổi chưa commit chỉ gồm `packaging/smoke_installer.py`, `packaging/tests/test_smoke_installer.py`, `results/packaging/p003_*`. Trong làn.
- `ui/dist` (mtime 09:22) mới hơn mọi tệp `ui/src` (mới nhất 09:01) và **có** mã U-007c: `requestedSection` (3 lần), `lane_switched` (5 lần) trong `index-*.js`. Điều "chưa xác minh `texts_en`" của agent được đóng ở mức bằng chứng gián tiếp (dist chứa mã làn và điều hướng mới). Dist do chủ dự án dựng sau commit U-007c, không phải dist cũ.
- Smoke lần 1: 13 FAIL **đều là hệ quả của một lỗi gốc**: `[uninstall /KEEPDATA] uninstaller exit code 0` → thực tế mã 1, stderr rỗng. Các ca còn lại (thư mục không gỡ, khóa gỡ/lối tắt còn, hai trình gỡ `unins000/001`, data_root còn, C2(a)) là dọn dở theo sau. Lần 2 cùng bộ cài: 81 OK / 0 FAIL.
- Lệch quy trình (cất Việc 1, dựng từ cây sạch, đặt lại, SHA khớp) chấp nhận: hợp lý, đã khai, không ảnh hưởng nội dung bộ cài (smoke không nằm trong bộ cài). Không dùng `--from-head`/`--reuse-ui-dist` do người gọi (script tự chọn tái dùng dist mới hơn nguồn: hành vi thiết kế).

## Điều kiện đóng
1. Chạy `smoke_installer.py installer` **3 lần liên tiếp** trên cùng bộ cài (mỗi lần `--clean-work`), lưu nhật ký thô. Đạt: 3/3 PASSED. Nếu tái hiện lỗi mã 1: giữ nguyên `unins000.dat` (nghi 0 byte sau lần cài đè, báo cáo mục smoke), `setup*.log` và đừng dọn; báo tôi. Đây có thể là lỗi sản phẩm thật (gỡ sau khi cài đè), không chỉ nhiễu máy.
2. Commit `CAC:` Việc 1 + báo cáo + nhật ký (xem bên dưới).

## Chưa kiểm, chấp nhận chuyển D-2/phát hành
- So `THIRD_PARTY_NOTICES` với 1.0.0 (không còn tệp gốc; 2.0.0: 32 pip, 3 npm, 4 gói, 0 chưa tra). Thư viện engine ghim chính xác nên rủi ro thấp; so khi cần bằng cách gỡ `LiveTranslate-Setup-9e9f46e-20261102.exe`.
- Kiểm tay D-2, máy tối thiểu, giấy phép gói.
