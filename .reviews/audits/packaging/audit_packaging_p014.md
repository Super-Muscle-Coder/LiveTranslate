# Audit P-014 (wave 98): ảnh trình cài, câu chào lấy từ dữ liệu, biểu tượng lối tắt

> Orchestrator, 29/11/2026. Kết luận: **đạt**.

## Đã kiểm

- **Mtime.** Tệp sửa sau cùng là `tests/test_p014.py`, lúc 01:50:15 UTC. Ba log chạy lúc 01:51:25, 01:52:03 và 01:52:34 UTC. Log đều mới hơn tệp sửa, hợp lệ.
- **Test.** Cả ba lần đều `Ran 183 tests ... OK`: 169 test cũ và 14 test mới, không test nào bị bỏ qua. Biên dịch ISCC với `.iss` thật không có lỗi hay cảnh báo (`p014_iscc_compile.log`).
- **Diff `.iss`.**
  - Thêm `WizardImageFile` (7 cỡ) và `WizardSmallImageFile` (8 cỡ), trỏ vào `wizard\`. Thư mục `packaging/installer/wizard/` có đủ 15 tệp.
  - `WelcomeLabel2` dùng `{#WelcomeLanguages}`, sinh từ các gói ASR qua `generated.inc`. Với bộ gói hiện tại, giá trị là "Vietnamese, English, Russian and German". Mã ngôn ngữ lạ làm dừng dựng, và việc kiểm này chạy trước bước dựng lâu.
  - Câu "Click Next to install." đã bỏ.
  - Hai lối tắt app có `IconFilename`.
- **Phép cắn.** Bỏ `de` khỏi bộ gói thì chữ "German" biến mất khỏi câu chào.

## Ghi chú

- Agent không mở được `ISetup.chm`, nên không đối chiếu được danh sách cỡ ảnh với tài liệu chính thức. ISCC 7 biên dịch được là bằng chứng gián tiếp. Riêng cỡ 69×69 chưa xác nhận có trong danh sách chính thức; Inno không dùng tới thì cũng không hại gì. Giữ nguyên.
- Hiển thị thật của ảnh, câu chào và biểu tượng lối tắt sẽ kiểm ở P-015.
