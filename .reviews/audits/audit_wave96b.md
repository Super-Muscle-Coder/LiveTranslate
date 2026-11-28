# Audit wave 96b: B-024b, U-026

> Orchestrator, 28/11/2026.

## B-024b: đạt

- **Mtime:** `services.py` sửa lúc 02:25:20 UTC, ba lần chạy cuối lúc 02:27, 02:29 và 02:31 UTC, đều sau lần sửa. Hợp lệ.
- **Kết quả:** 909 passed + 8 skipped ×3 (906 cũ + 3 test mới). Phép cắn: bỏ nhánh mới thì test thứ ba đỏ.
- **Thay đổi hành vi:** chỉ trường hợp đáp án không có dấu câu mà chữ ASR có dấu, kết quả đổi từ danh sách F1 bằng 0 sang null, đúng `data_schema` dòng 526.
- **Số cũ bị ảnh hưởng:** 5 tệp `longform_score.json` en-l2vi của B-015, B-015v3, B-019, B-019b. Không sửa các tệp này. Không khóa nào dùng chỉ số này.

## U-026: đạt về mã, còn một quyết định giao diện

- **Mtime:** test sửa cuối lúc 02:32:39 UTC; chu kỳ `check_*` chạy từ 02:33 đến 02:36 UTC. Hợp lệ. Lượt chạy đầu có một lần đỏ ở `u020_selected_nav_slider`; log được giữ ở `u026_superseded/`.
- **Kết quả:** 1730 passed ×3. lint, lint:style, lint:deps, build đều xanh. Băm `ui/dist`: `38a795be…c3ff`.
- **Cách làm:** `BrandMark` dùng `mask-image` với token `--color-brand-mark` (`#207CC7` cho sáng, `#FFFFFF` cho tối). `SideNav` bỏ `title`, thay bằng `brand`. Tên truy cập vẫn là "Live Translate". Đúng plan và đúng ý chủ dự án.
- **Ảnh chụp:** đã xem ảnh tối và ảnh thu gọn sáng. Logo rõ ở cả hai nền.
- **Cần chủ dự án quyết: `hiddenBrand`.** Khi thu gọn, cả thanh điều hướng trượt ra khỏi màn hình. Trước đây chữ tên app cũng biến mất theo thanh. Plan của Orchestrator ghi "khi thu gọn, logo vẫn hiện", nhưng plan viết vậy vì hiểu sai cách thu gọn hoạt động. Agent đã thêm logo cạnh nút ☰ khi thanh ẩn, tức là một phần tử bố cục mới. Hai lựa chọn: giữ, hoặc bỏ để quay về như cũ.
- **Test sửa:** 4 test đổi từ tìm theo chữ sang tìm theo tên truy cập, nghĩa giữ nguyên. Test `u020_selected_nav_slider` đổi phần tử được kiểm vì `.title` không còn; kiểm căn trái bằng `padding-inline-start` của `.brand`. Chấp nhận.
- **Chưa kiểm:** vỏ desktop và chế độ Theo Windows trên máy thật. Cả hai sẽ kiểm ở bước V1–V6 sau P-014.

## Kết luận

Hai làn đạt. Chỉ còn chờ chủ dự án quyết `hiddenBrand`: giữ thì commit nguyên trạng; bỏ thì làm một phiên sửa nhỏ, khoảng 20 phút.

## Bổ sung 28/11, 10:10: sửa U-026 theo quyết định của chủ dự án

- **Quyết định:** giữ logo trên thanh điều hướng; bỏ logo hiện cạnh nút ☰ khi thanh thu gọn. Chủ dự án xem trên bản web và thấy logo đó cuộn theo trang, nổi đè lên nội dung.
- **Đã kiểm:**
  - `grep hiddenBrand ui/src` chỉ còn một dòng trong checkpoint `kit/index.ts`, ghi lại việc đã bỏ.
  - `AppShell` không còn trong danh sách tệp đổi so với git, tức là đã trở lại đúng như trước U-026.
  - Mtime: tệp sửa cuối lúc 02:59:45 UTC; chu kỳ `u026_fix_*` chạy 03:01–03:04 UTC, sau thời điểm đó. Hợp lệ.
  - Test: 1729 passed ×3 (bỏ một test của `hiddenBrand`). lint, lint:style, lint:deps và build đều xanh.
  - Băm `ui/dist`: `e7b5eb23…6e66e`. P-014 đối chiếu với băm này.
- **Kết luận:** wave 96b đạt.
