# Plan P-012: packaging, TRÊN MÁY (dựng lại bộ cài phát hành 5.0.0 sau dọn dẹp; biểu tượng logo)

Mã: P-012 (v5, đợt 95) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn P-012 (`.plans/lanes/wave95.toml`).

**Căn cứ:**
- Wave 94 đạt (`.reviews/audits/audit_wave94.md`), commit `db9cd0a` + `2e3e3b2`.
- Bộ cài của P-010 (`d4c3ac1`) dựng trước khi dọn dẹp và chưa có logo, nên bị thay bằng bản này.
- `app_version = "5.0.0"` đã nằm trong `engine/configs/engine.toml`; không đổi.

**Máy yên suốt phiên, khoảng 3 giờ.** Không chạy test của layer khác, không mở bản Live Translate đang cài (bài học wave 94: thiếu RAM và ghi vào thư mục dữ liệu thật).

## Đọc trước

- `CLAUDE.md`: quy ước 9 và 16, điều cấm 6;
- `.plans/packaging/p010_plan.md` và `results/packaging/p010_report.md` — **P-012 làm lại đúng các bước kiểm của P-010**;
- `.plans/packaging/p011_plan.md` và `results/packaging/p011_report.md` (biểu tượng);
- `.reviews/audits/audit_wave94.md` mục 4 (chuỗi `\L`).

## Chuẩn bị (chủ dự án)

- `git status --short` trống, ghi lại `git rev-parse HEAD`.
- **Gỡ bản 5.0.0 cũ** (bộ cài `d4c3ac1`) qua Settings → Apps. Ghi lại thư mục dữ liệu `%LOCALAPPDATA%\LiveTranslate` còn hay mất; **không xóa tay**.
- Chuẩn bị sẵn bộ cài 4.0.1 (đường dẫn như P-010) và bộ cài 5.0.0 `d4c3ac1` (`E:\LiveTranslate_build\p010\`).

## Việc

0. **Sửa hai chuỗi `\L`** bằng tiền tố `r` hoặc `\\`, không đổi giá trị chuỗi:
   - `packaging/tests/test_icon.py:48`
   - `packaging/tests/test_iss_data_root.py:332`

   Chạy `py -3.11 -W error::SyntaxWarning -W error::DeprecationWarning -m py_compile` trên hai tệp: không còn cảnh báo. Chạy `packaging/tests` ×3: kỳ vọng 164 OK. Nếu sửa xong mà cảnh báo vẫn còn ở tệp khác thì ghi tên tệp, không sửa thêm.
1. **Dựng phát hành:** `build_installer.py --release` từ cây sạch của HEAD, cùng cách P-010 đã làm:
   - `npm ci` và `npm run build` mới, để `ui/dist` có `favicon.ico` của U-024;
   - bộ gói `packs_release_v5`;
   - venv sạch.

   Đầu ra ở `E:\LiveTranslate_build\p012\`. Ghi lại:
   - kích thước (trần 2,5 GB);
   - SHA-256;
   - `BUILD_INFO` (commit phải là HEAD, kèm băm `ui/dist`);
   - kiểm sạch (không `torch`);
   - notices (`unresolved` rỗng; diff so với bản P-010).
2. **Biểu tượng** (lần đầu kiểm trên bản dựng thật). Kiểm từng chỗ và ghi đạt/không đạt:
   - tệp `LiveTranslate-Setup-*.exe` trong Explorer;
   - cửa sổ trình cài;
   - `LiveTranslate.exe` và `engine.exe` trong thư mục cài;
   - lối tắt Start Menu và Desktop;
   - thanh tác vụ và góc trái cửa sổ app khi chạy (pywebview);
   - mục trong Settings → Apps (`UninstallDisplayIcon`);
   - tab trình duyệt ở chế độ web (favicon).

   Để đọc biểu tượng trong exe một cách khách quan, dùng PowerShell `[System.Drawing.Icon]::ExtractAssociatedIcon` rồi so với `.plans/v5/brand/livetranslate.ico`, hoặc dùng tài nguyên RT_GROUP_ICON. **Không chụp màn hình vào kho.** Nếu cần ảnh để chủ dự án nhìn thì để ở ngoài kho, `E:\LiveTranslate_build\p012\screens\`.
3. **Kiểm khói app trên bản đã cài:** đúng toàn bộ danh sách bước 3 của P-010:
   - desktop;
   - vi→en;
   - 3 làn có de;
   - dấu câu;
   - Sáng / Tối / Theo Windows;
   - tự kiểm gói;
   - gói ASR hỏng ra `ERR_PACK_INVALID` và nút "Mở trang Gói ngôn ngữ";
   - gói `punct` hỏng thì phiên vẫn mở;
   - RAM đỉnh 3 làn.

   Thêm hai việc:
   - số phím tắt trên nút đã chọn đọc được (U-023);
   - **không hiển thị số phiên bản** trong giao diện (quyết định 27/11), nên không cần kiểm phiên bản trên giao diện; chỉ kiểm phiên bản trong `BUILD_INFO`, notices và Inno.
4. **Cài ×5:** `smoke_installer.py` 5 lần liên tiếp, lần đầu ngay sau khi dựng. Ghi lần hỏng kèm nhật ký Inno (N4).
5. **Cài đè**, hai trường hợp, mỗi trường hợp bắt đầu từ trạng thái sạch:
   - **(a) từ 4.0.1**, kiểm đúng như P-010 bước 5;
   - **(b) từ 5.0.0 `d4c3ac1`** (bản ITM và máy Lễ tân có thể đã cài): cài đè cùng số phiên bản. Kiểm:
     - cài được;
     - biểu tượng mới hiện ở lối tắt;
     - cài đặt và gói còn nguyên;
     - phiên mở được.
6. **Gỡ cài:** sạch, giữ dữ liệu người dùng như P-010.
7. Không ký số.

### Test

`packaging/tests` ×3 sau lần sửa cuối. Kỳ vọng 164.

## Giao

`results/packaging/p012_report.md`:
- commit;
- đường dẫn bộ cài, kích thước, SHA-256;
- `BUILD_INFO`;
- kiểm sạch;
- notices và diff;
- bảng biểu tượng;
- bảng kiểm khói;
- RAM;
- kết quả cài ×5;
- cài đè (a) và (b);
- gỡ cài;
- mtime;
- **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi: `packaging/**`, `results/packaging/p012_*`, `E:\LiveTranslate_build\p012\`, thư mục dữ liệu thử ngoài kho.
- Không sửa `engine/`, `ui/`, `bench/` hay hợp đồng. Gặp lỗi sản phẩm thì dừng và báo.
- Không đụng dữ liệu thật của chủ dự án.
- Không xóa bản dựng cũ (giữ `p010\`). Không tắt diệt virus. Không ký số. Không `--onefile`, không UPX.
- Không `git add/commit/push`. Không `git worktree`. Không ghi đè log. Không kill tiến trình theo tên.

## Dừng và báo khi

- Kích thước vượt 2,5 GB, có `torch`, thiếu DLL, hoặc `unresolved` không rỗng.
- Biểu tượng mặc định (không phải logo) xuất hiện ở bất kỳ chỗ nào trong bảng bước 2.
- Phiên không mở được, hoặc cài đè làm mất cài đặt hay gói.
