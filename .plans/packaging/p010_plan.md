# Plan P-010: packaging, TRÊN MÁY (dựng bộ cài phát hành 5.0.0; kiểm khói app, cài, cài đè, gỡ cài)

Mã: P-010 (v5, B2, đợt 92) · Soạn: Orchestrator, 26/11/2026 · Hợp đồng **2.8.0** · Làn P-010 (`.plans/lanes/wave92.toml`).

**Căn cứ:** G11 đạt (`.reviews/audits/integration/audit_integration_i001.md`). Việc chuyển từ P-009 sang (`.plans/v5/release_5_0_plan.md` mục 7).

**Cần máy yên khoảng 30 phút**, trong lúc kiểm khói app (bước 3). Tổng thời gian khoảng 3 giờ.

## Đọc trước

- `CLAUDE.md`, gồm quy ước 9, 16 và điều cấm 6;
- `.plans/v5/release_5_0_plan.md`;
- `.plans/packaging/p009_plan.md` và `results/packaging/p009_report.md`;
- `.plans/packaging/p004_plan.md` (bộ cài 2.0.0: cách kiểm khói, cài đè);
- `packaging/build_installer.py`, `smoke_installer.py`, `smoke_portable.py`, `pack_set.toml`.

## Chuẩn bị (chủ dự án)

- `git status --short` trống, ghi `git rev-parse HEAD`.
- Có sẵn bộ cài **4.0.1** để thử cài đè, kèm đường dẫn của nó. Cần tìm thì xem `results/packaging/` của bản 4.0.1.

## Việc

1. **Phiên bản 5.0.0.**
   - Đổi số phiên bản ứng dụng thành `5.0.0` ở **đúng nơi** P-009 đọc `app_version` (header notices hiện vẫn ghi 4.0.1). Đây là cấu hình của packaging hoặc engine; nếu nằm ngoài `packaging/` thì dừng và báo.
   - Liệt kê mọi nơi hiển thị phiên bản (cửa sổ, trang Cài đặt, `BUILD_INFO`, notices, Inno) và kiểm tất cả đều là 5.0.0.
2. **Dựng phát hành:** `build_installer.py --release` từ cây sạch của HEAD, theo đường P-009 đã làm (`--from-head`, hoặc đúng cách script yêu cầu).
   - `npm ci` và `npm run build` mới;
   - bộ gói `packs_release_v5`;
   - venv sạch, `requirements-nodeps.txt` cài `--no-deps`.

   Đầu ra ở `E:\LiveTranslate_build\p010\`. Ghi lại:
   - kích thước (trần **2,5 GB**);
   - SHA-256;
   - `BUILD_INFO` (commit, băm `ui/dist`);
   - kết quả kiểm sạch (không `torch`; có đủ `onnxruntime`, `tokenizers`, DLL);
   - notices (`unresolved` rỗng; diff so với 4.0.1).
3. **Kiểm khói app trên bản đã cài, máy yên.**
   - **Chế độ desktop** (pywebview/WebView2). Chạy `engine/tests/e2e/test_e2e_desktop.py` với `LT_DESKTOP_E2E=1` nếu dùng được trên bản cài; nếu không thì làm bằng tay theo danh sách dưới đây và ghi nhật ký.
   - **Phiên một chiều vi→en** từ âm thanh phát lại hoặc micro thật. Nếu có micro thì chạy 2 test `LT_HARDWARE_TESTS=1`.
   - **Phiên hội thoại 3 làn có một làn de.**
   - Kiểm trong nhật ký:
     - `pack_loaded` của gói `punct`;
     - `sentence_committed`;
     - phụ đề có dấu câu;
     - chuyển Sáng / Tối / Theo Windows;
     - tự kiểm gói chạy khi mở.
   - **Gói ASR hỏng:** trên một **bản sao** thư mục dữ liệu, làm hỏng một gói ASR. Lúc mở phiên phải ra `ERR_PACK_INVALID`, và nút "Mở trang Gói ngôn ngữ" phải hiện (việc chuyển từ U-022).
   - **Gói `punct` hỏng:** trên bản sao, phiên vẫn mở, có `pack_load_failed`, phụ đề không có dấu câu (E-031).
   - Ghi RAM đỉnh của phiên 3 làn.
4. **Cài ×5:** `smoke_installer.py` 5 lần liên tiếp từ trạng thái sạch, lần đầu ngay sau khi dựng xong. Ghi lần nào hỏng, kèm nhật ký Inno (N4).
5. **Cài đè từ 4.0.1**, trên trạng thái sạch:
   1. cài 4.0.1, mở một phiên, đổi vài cài đặt;
   2. cài 5.0.0 đè lên.

   Kiểm:
   - `settings.json` cũ đọc được, có `ui_theme` mặc định `system`, các cài đặt cũ giữ nguyên;
   - gói cũ còn, gói de và `punct` có mặt;
   - phiên mở được;
   - `subtitle_theme` cũ không làm hỏng gì.
6. **Gỡ cài:** sạch, giữ dữ liệu người dùng đúng như 4.0.1 đã làm (theo `p004`/`p005`).
7. **Không ký số** (giới hạn đã biết).

### Test

- `packaging/tests` ×3 sau lần sửa cuối. Mốc: 159.
- Nếu đổi `app_version` có test phủ thì thêm phép cắn: đặt về 4.0.1, test phải đỏ.

## Giao

`results/packaging/p010_report.md`, gồm:
- commit;
- đường dẫn bộ cài, kích thước, SHA-256;
- `BUILD_INFO`;
- kiểm sạch;
- notices;
- bảng kiểm khói app;
- RAM;
- kết quả cài ×5;
- cài đè;
- gỡ cài;
- mtime;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi:
  - `packaging/**`;
  - `results/packaging/p010_*`;
  - `E:\LiveTranslate_build\p010\`;
  - các thư mục dữ liệu thử ngoài kho.
- Không đụng thư mục dữ liệu thật của chủ dự án: thử trên bản sao hoặc tài khoản sạch.
- Không sửa `engine/`, `ui/`, `bench/`, hợp đồng. Lỗi sản phẩm thì dừng và báo.
- Không xóa bản dựng cũ. Không tắt diệt virus. Không ký số.
- Không dùng `--onefile` hay UPX.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Kích thước vượt 2,5 GB.
- Kiểm sạch có `torch`, hoặc thiếu DLL.
- `unresolved` không rỗng.
- Phiên không mở được trên bản cài.
- Cài đè làm mất cài đặt hoặc gói.
