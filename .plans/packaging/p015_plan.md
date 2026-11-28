# Plan P-015: packaging, TRÊN MÁY (dựng bộ cài phát hành 5.0.0 lần cuối; kiểm khói)

Mã: P-015 (v5, đợt 99) · Soạn: Orchestrator, 28/11/2026 · Hợp đồng **2.8.0** · Làn P-015 (`.plans/lanes/wave99.toml`, một làn).

**Máy yên suốt phiên, khoảng 3 giờ.** Phiên chỉ dựng và kiểm, **không sửa mã** (bài học P-012). Gặp lỗi sản phẩm thì dừng và báo.

## Căn cứ

Đây là bản dựng thay cho P-012 (`593c16c`). Từ bản đó tới nay đã có các thay đổi sau:

- **N7:** logic `mic` và `clock` chuyển vào `choose_session` (U-025).
- **Logo trên thanh điều hướng** (U-026). Băm `ui/dist` mong đợi là `e7b5eb23…6e66e`, nếu build sạch cho cùng kết quả. Nếu khác thì ghi lại, không coi là lỗi, vì cây đã đổi.
- **Bộ đệm trước của làn đóng cổng, 600 ms** (E-034).
- **Ảnh trình cài, câu chào có tiếng Đức, biểu tượng lối tắt** (P-014).
- Các phiên dọn dẹp E-033, B-024/B-024b, P-013, S-031. Các phiên này không vào bộ cài, hoặc chỉ đổi chú thích.

## Đọc trước

- `.plans/packaging/p012_plan.md` và `results/packaging/p012_report.md`. **P-015 làm lại toàn bộ các bước kiểm của P-012.**
- `results/packaging/p014_report.md`, `results/engine/e034_report.md`, `results/ui/u026_report.md`.

## Chuẩn bị (chủ dự án)

- `git status --short` trống. Ghi lại HEAD.
- Không có bản Live Translate nào đang cài. Có sẵn bộ cài 4.0.1 và bộ cài P-012 (`593c16c`) để thử cài đè.

## Việc

1. **Dựng** `--release` từ HEAD sạch vào `E:\LiveTranslate_build\p015\`, với `npm ci` và `npm run build` mới, bộ gói `packs_release_v5`. Ghi lại:
   - kích thước (trần 2,5 GB), SHA-256;
   - `BUILD_INFO`: commit = HEAD, `dirty_tree` false;
   - băm `ui/dist`;
   - kiểm sạch: không có `torch`;
   - notices: `unresolved` = 0; diff so với P-012 phải rỗng hoặc giải thích được.
2. **Ảnh và chữ của trình cài, bằng mắt:**
   - chụp ba trang chào, đang cài, hoàn tất;
   - kiểm logo, không còn hộp và đĩa CD;
   - câu chào nêu đủ Vietnamese, English, Russian, German;
   - không còn câu "Click Next to install.".

   Ảnh để **ngoài kho**, ở `E:\LiveTranslate_build\p015\screens\`.
3. **Biểu tượng:** làm lại bảng P-012 bước 2, gồm exe, lối tắt, thanh tác vụ, Settings, trình gỡ.
4. **Kiểm khói app trên bản cài:** đúng bộ kiểm của P-012, chạy với `--prefix p015` (D12) để tên tệp đúng. Thêm:
   - logo trên thanh điều hướng ở chế độ sáng và tối: chụp ảnh, để ngoài kho;
   - **D19 trên bản cài:** trong phiên 3 làn, gửi lệnh chuyển làn **sau** khi clip đã bắt đầu khoảng 300–500 ms, rồi kiểm các từ đầu câu xuất hiện ở làn mới. Dùng đúng clip của kịch bản `lanes3`. Sửa lịch gửi lệnh theo độ dài thật của clip; lỗi lịch đã nêu ở S-031 (clip en dài 45,8 s, không phải 60 s). Nếu kịch bản phải sửa thì việc đó là sửa mã, **dừng và báo**.
5. **Cài ×5:** `smoke_installer.py` năm lần, lần đầu ngay sau khi dựng.
6. **Cài đè:**
   - (a) từ 4.0.1;
   - (b) từ P-012 `593c16c`: logo trình cài mới hiện, cài đặt và gói còn nguyên, phiên mở được.
7. **Gỡ cài:** sạch, `/KEEPDATA` giữ dữ liệu.
8. **Test:** chạy `packaging/tests` một lần trên HEAD để xác nhận, không sửa gì.

## Giao

`results/packaging/p015_report.md`, đủ các mục như P-012, cộng D19 trên bản cài và đường dẫn ảnh chụp.

## Không làm

- Chỉ ghi `results/packaging/p015_*`, `E:\LiveTranslate_build\p015\` và thư mục dữ liệu thử ngoài kho.
- **Không sửa mã** (`packaging/`, `engine/`, `ui/`).
- Không xóa bản dựng cũ. Không tắt diệt virus. Không ký số.
- Không `git add`, `commit` hay `push`. Không ghi đè log. Không kill tiến trình theo tên.

## Dừng và báo khi

- Kích thước vượt 2,5 GB, có `torch`, hoặc `unresolved` khác 0.
- Còn ảnh mặc định của Inno ở bất kỳ trang nào.
- Câu chào thiếu một ngôn ngữ.
- Phiên không mở được, hoặc cài đè làm mất cài đặt hay gói.
- Cần sửa mã ở bất kỳ đâu.
