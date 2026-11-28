# Plan P-014: packaging, TRÊN MÁY (ảnh logo cho trình cài, câu chào đúng bộ gói, biểu tượng lối tắt; không dựng)

Mã: P-014 (v5, đợt 98) · Soạn: Orchestrator, 28/11/2026 · Hợp đồng **2.8.0** · Làn P-014 (`.plans/lanes/wave98.toml`, một làn).

**Không dựng bộ cài.** Lý do: bộ cài `--release` từ chối cây có thay đổi (bài học P-012). Phiên này chỉ sửa và test. Chủ dự án commit xong thì P-015 mới dựng. Phiên không cần máy yên, nhưng không chạy test engine song song.

## Căn cứ

`.plans/v5/debt_5_0_final.md`, mục 4:

- **D20:** trang chào, trang cài và trang hoàn tất vẫn hiện ảnh mặc định của Inno (hộp và đĩa CD).
- **D21:** `WelcomeLabel2` ghi "Vietnamese, English and Russian", **thiếu tiếng Đức**. Câu "Click Next to install." lặp với câu mặc định của Inno.
- **Lối tắt:** thêm `IconFilename` rõ ràng.

Ảnh chụp các trang của trình cài do chủ dự án gửi ngày 28/11 đang nằm trong cuộc trao đổi với Orchestrator. Mô tả ở trên là đủ, không cần ảnh.

## Đọc trước

- `CLAUDE.md`, nhất là quy ước 5: ngôn ngữ là dữ liệu.
- `.plans/v5/brand/README.md`, mục "Bổ sung 28/11", và thư mục `.plans/v5/brand/wizard/`.
- `packaging/installer/LiveTranslate.iss`, `build_installer.py`, mô-đun sinh `generated.inc` (`render_generated_inc`), `pack_set.toml`.
- `results/packaging/p012_report.md`, `p013_report.md`.
- Tài liệu Inno Setup đi kèm ISCC 7 trên máy (`ISetup.chm` hoặc tài liệu trực tuyến chính thức của jrsoftware.org): các mục `WizardImageFile`, `WizardSmallImageFile`, `WizardStyle=modern`, `[Icons] IconFilename`.

## Mốc

`packaging/tests` cho 169 OK, không test nào bị bỏ qua. Trước khi chạy, xác nhận máy không còn bản Live Translate nào đang cài. Nếu còn thì dừng và báo, **không tự gỡ**.

## Việc

1. **D20: ảnh trình cài.**
   - Chép các tệp `wizard_small_*.bmp` và `wizard_large_*.bmp` từ `.plans/v5/brand/wizard/` sang `packaging/installer/wizard/`.
   - Đối chiếu danh sách cỡ ảnh với tài liệu của ISCC 7. Cỡ nào ISCC 7 không nhận thì báo; **không tự vẽ ảnh mới**.
   - Khai báo trong `.iss`:
     - `WizardImageFile=wizard\wizard_large_164x314.bmp,...` (danh sách cách nhau bằng dấu phẩy, đúng cú pháp nhiều cỡ của Inno);
     - `WizardSmallImageFile=` tương tự.
   - `build_installer.py`:
     - chép cả thư mục `wizard\` vào stage, cạnh `.iss`, như cách P-011 làm với `.ico`;
     - dừng nếu thiếu tệp.
   - Có thể đổi nền ảnh lớn cho hợp panel trái của WizardStyle modern. Nếu đổi thì làm trên **bản sao trong `packaging/`**, ghi lý do và công cụ đã dùng. **Không** sửa `.plans/v5/brand/`.
2. **D21: câu chào.**
   - Danh sách ngôn ngữ trong `WelcomeLabel2` phải **sinh từ dữ liệu bộ gói** của bản phát hành, cụ thể là `pack_set.toml` hoặc manifest của các gói ASR, qua `generated.inc`. Ví dụ: một `#define` ngôn ngữ, hoặc sinh hẳn đoạn `[Messages]`.
   - Tên ngôn ngữ tiếng Anh lấy từ một bảng ánh xạ mã → tên: `vi` → Vietnamese, `en` → English, `ru` → Russian, `de` → German. Mã nào không có trong bảng thì **dừng dựng** kèm thông báo rõ.
   - Bỏ câu "Click Next to install.". Giữ nguyên các câu khác (quyền riêng tư, WebView2), chỉnh lại cho liền mạch.
   - Test:
     - với bộ gói hiện tại, câu chào sinh ra có đủ 4 ngôn ngữ: Vietnamese, English, Russian và German;
     - **phép cắn:** bỏ gói `de` khỏi một bộ gói giả thì chữ "German" biến mất;
     - mã ngôn ngữ lạ làm dừng dựng.
3. **Lối tắt.**
   - `[Icons]` thêm `IconFilename: "{app}\LiveTranslate.exe"` cho hai lối tắt của app (Start Menu và Desktop).
   - Lối tắt giấy phép giữ nguyên.
   - Test đọc `.iss` để kiểm hai dòng này.
4. **Biên dịch thử, không dựng phát hành.**
   - Nếu `test_iss_data_root` đã biên dịch `.iss` thật bằng ISCC trong thư mục tạm, cập nhật để thư mục đó có cả `wizard\`.
   - Ghi kết quả ISCC: không lỗi, không cảnh báo về ảnh.
5. **Kiểm cuối ×3:**
   - chạy `py -3.11 -m unittest discover -s packaging\tests` ba lần sau lần sửa cuối;
   - log ghi vào `results/packaging/p014_unittest_*`;
   - kỳ vọng 169 + số test mới, OK, không bỏ qua.

## Giao

`results/packaging/p014_report.md`:

- danh sách cỡ ảnh đã đối chiếu với tài liệu ISCC 7;
- diff `.iss`;
- cách sinh câu chào;
- test và phép cắn;
- log ×3 và mtime;
- mục **chưa kiểm**: ảnh thật trên trình cài sẽ kiểm ở P-015;
- khối checkpoint.

## Không làm

- Chỉ ghi `packaging/**` và `results/packaging/p014_*`.
- Không dựng, không cài, không gỡ.
- Không sửa `.plans/`, `engine/`, `ui/`.
- Không `git add`, `commit` hay `push`. Không ghi đè log.

## Dừng và báo khi

- Máy còn bản cài.
- ISCC 7 không nhận định dạng hoặc cỡ ảnh.
- Không sinh được danh sách ngôn ngữ từ dữ liệu mà không phải sửa ngoài `packaging/`.
