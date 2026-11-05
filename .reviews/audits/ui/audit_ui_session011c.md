# Audit U-007a (phiên 011c, cloud) — kết luận: **Đạt có điều kiện**

Orchestrator · 05/11/2026 · Nhánh `cloud/u007a` @ `2386eb5` (136 tệp, +3831/−2718). Lời khai là lời khai; số do Orchestrator tự chạy lại.

## 1. Phát hiện nền (trước audit): trang Chẩn đoán chưa từng vào git

`.gitignore` dòng 88 `diagnostics/` nuốt `ui/src/screens/pages/diagnostics/` nên bản clone `master` không biên dịch được; agent U-007a đặt tệp thay thế tối thiểu và khai đúng. Đối chiếu trên máy chủ dự án: chỉ thư mục này bị bỏ sót (quét `git ls-files --others --ignored` trên `ui/src`, `engine/workflows`, `bench/workflows`, `packaging`). **Đã sửa** `.gitignore` (`/diagnostics/`, `engine/diagnostics/`); chủ dự án `git add ui/src/screens/pages/diagnostics` (5 tệp, thuộc commit CAC). Bài học lặp lại của §9 CLAUDE.md (mẫu chung trong `.gitignore`).

## 2. Chạy lại (clone `cloud/u007a`, `npm ci`, **trang Chẩn đoán thật** chép từ máy chủ dự án)

| Kiểm | Agent khai (có stub) | Orchestrator (trang thật) |
|---|---|---|
| typecheck, eslint, check_deps, stylelint | qua | **qua** |
| vitest | 1289 qua, 8 đỏ (do stub) | **1307 qua, 4 đỏ** (1311 test, 76 tệp) |
| Phạm vi ghi | trong `ui/**`, `results/ui/u007a_*` | Khớp; `vite.config.ts` chỉ thêm `setupFiles` |

Một lần chạy (không lặp ×3: kết quả agent đã ×3 giống nhau; số của Orchestrator hợp lý với +14 test của trang thật).

**4 đỏ khi gắn trang thật (đều là hệ quả của việc trang thật chưa từng nằm trong cây agent, không phải lỗi của U-007a, nhưng phải sửa trước khi commit):**

1. `i18n_source_scan` › "no Vietnamese letter in the code of any other file": danh sách `HIDDEN_PAGE_FILES` chưa gồm `screens/pages/diagnostics/*` (10 dòng chữ Việt trong `DiagnosticsPage.tsx`).
2. Ba test của trang Chẩn đoán (`native.test.tsx` 1, `page.test.tsx` 2): `TypeError … reading 'language'` ở `screens/i18n.tsx:12` — `OperationNotice` (đã chuyển sang `useText`) cần bộ cung cấp i18n mà ba test này chưa bọc.

Không có lỗi ở mã chạy thật (trang Chẩn đoán chưa nằm trên menu).

## 3. Đọc mã và quan sát

- `buildConversationLanes`: mỗi ngôn ngữ một làn, đích là các ngôn ngữ còn lại theo thứ tự chọn (đúng plan); `start` kiểm lại `startable` ở logic, không tin màn hình; một chiều: đích trùng nguồn = chỉ phụ đề; `maxLanes` có tên và test đối chiếu hợp đồng.
- Ảnh chụp trình duyệt thật (Chromium, engine giả): trang Mở phiên hai chế độ không lộ chữ "làn"; chế độ Hội thoại chỉ có công tắc ngôn ngữ (đúng quyết định Q1).
- Lỗi thật do agent tự tìm khi viết test (đổi ngôn ngữ nghe làm đích rơi lặng lẽ thành chỉ phụ đề `en→en`) và đã sửa: ghi nhận tốt.

## 4. Điều kiện và việc chuyển tiếp

| # | Việc | Ai |
|---|---|---|
| C1 | Sửa 4 test đỏ ở §2 (thêm `screens/pages/diagnostics/*` vào danh sách trang ẩn; bọc bộ cung cấp i18n cho ba test) | phiên ui nhỏ U-007a-fix (sau khi trang Chẩn đoán đã vào git) |
| C2 | **Mặc định ngôn ngữ giao diện**: engine mặc định `ui_language = "vi"` nên không phân biệt "chưa lưu" với "đã lưu vi" (ảnh `u007a_05_gap_…`). Quyết định: **engine tạo cài đặt đầu tiên theo ngôn ngữ Windows** (Config tính một lần khi chưa có tệp cài đặt; không đổi hình dạng hợp đồng); giao diện không đoán bằng `navigator.language` nữa khi đã nhận giá trị từ engine | E-014b |
| C3 | Ba trang ẩn chưa dịch (Gói ngôn ngữ, Chẩn đoán, Kết nối): U-007b dịch khi mở lại trong Cài đặt → Nâng cao | U-007b |
| C4 | Bản English do agent tự dịch, chưa ai rà: chủ dự án rà bảng vi/en ở `results/ui/u007a_report.md` | Chủ dự án |
| C5 | Chưa kiểm với engine thật (`GET /packs/languages` chưa có), bản đóng gói, máy yếu | E-014b, U-007b |
