# Plan phiên 011f — ui, CLOUD (U-007a-fix: 4 test đỏ khi gắn trang Chẩn đoán thật)

Mã: U-007a-fix · Soạn: Orchestrator, 05/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 · Quy tắc cloud: `.plans/cloud_run.md` · Ước 1-2 giờ.
Nguồn: `.reviews/audits/ui/audit_ui_session011c.md` (§2, C1). **Phiên vá nhỏ; không thêm tính năng.**

## Bối cảnh

Trang Chẩn đoán (`ui/src/screens/pages/diagnostics/`) trước đây bị `.gitignore` giữ ngoài git; nay đã vào git. Gắn trang thật vào cây U-007a cho **4 test đỏ** (Orchestrator chạy lại: 1307 qua, 4 đỏ):

1. `src/tests/i18n_source_scan.test.ts` › "no Vietnamese letter in the code of any other file": `HIDDEN_PAGE_FILES` chưa gồm các tệp của `screens/pages/diagnostics/` (chữ Việt trong `DiagnosticsPage.tsx`).
2. `diagnostics/tests/native.test.tsx` (1 test) và `diagnostics/tests/page.test.tsx` (2 test: G2, G3): `TypeError: Cannot read properties of undefined (reading 'language')` ở `src/screens/i18n.tsx:12`, vì `OperationNotice` (đã chuyển sang `useText`) cần bộ cung cấp i18n mà ba test chưa bọc.

Mã chạy thật không lỗi (trang chưa nằm trên menu). Đây là việc đưa test về khớp giao diện đã đổi.

## Việc 0 — Đọc và mốc

`CLAUDE.md` (2, 4, 5, 6); `.plans/cloud_run.md`; plan này; audit ui 011c (chỉ mục §2 và §4 — **ngoại lệ có chủ đích** cho điều "không đọc audit": phiên vá cần danh sách đỏ); `ui/src/screens/i18n.tsx`; `ui/src/tests/i18n_source_scan.test.ts`; skill iWCA (`SKILL.md`, `i5`, `i6`), WCA `07`. `cd ui && npm ci`, chạy `npm run check`, **dán mốc: đúng 4 đỏ ở danh sách trên**. Khác đi (nhiều/ít hơn, tên khác) thì dừng và báo.

## Việc 1 — Danh sách trang ẩn (test quét)

Thêm các tệp của `screens/pages/diagnostics/` (mọi `.tsx`/`.ts` mã nguồn) vào `HIDDEN_PAGE_FILES` đúng cách các trang ẩn khác đang được khai (xem dòng 35-45 của test; kiểu khai bằng tiền tố thư mục nếu test hỗ trợ, nếu không thì từng tệp). Lý do ghi bằng chú thích: trang ẩn chưa dịch, U-007b dịch khi mở lại. **Không** nới quy tắc cho tệp khác. Đây là **thay đổi phạm vi của test do Orchestrator cho phép** (điều cấm 11 không bị vi phạm vì không nới ngưỡng, chỉ khai đúng danh sách trang ẩn đã có trong plan U-007a); nêu rõ ở báo cáo.

## Việc 2 — Ba test của trang Chẩn đoán

Bọc ba test bằng bộ cung cấp i18n **cùng cách các test trang khác đã làm** (tìm hàm hỗ trợ có sẵn trong `ui/src/tests/` hoặc test của trang Mở phiên/Cài đặt; tái dùng, không viết cơ chế mới). Không đổi khẳng định về hành vi (câu lỗi, không có nút tải khi lỗi, không có "đã lưu"). Ngôn ngữ thử là `vi` như các test cũ (`setup_language.ts`).

## Việc 3 — Kiểm

1. `npm run check` **×3 xanh hoàn toàn** (0 đỏ); `npm run build`.
2. Phép cắn (mỗi phép đỏ ≥ một test, khôi phục sau): (a) thêm một chữ có dấu tiếng Việt vào một tệp **không ẩn** (ví dụ `screens/pages/session/…tsx`) → test quét phải đỏ (chứng minh danh sách trang ẩn không bị nới quá); (b) bỏ bộ cung cấp i18n khỏi một test Chẩn đoán → đỏ lại như mốc; (c) xóa tên một tệp trang ẩn khác (ví dụ trang Gói) khỏi danh sách → đỏ.
3. Quét: không tệp ngoài `ui/**` và `results/ui/u007a_fix_*` bị đổi (`git diff --name-only origin/master...HEAD`).

## Giao

`results/ui/u007a_fix_report.md`: một dòng kết luận; mốc (4 đỏ) và ×3 cuối (0 đỏ, tổng số test); diff tóm tắt hai việc; bảng phép cắn (a)-(c); danh sách tệp đổi; "chưa kiểm" (Windows thật, engine thật). Nhánh `cloud/u007a-fix`.

## Điều không làm

Không đụng mã sản phẩm của trang Chẩn đoán hay `OperationNotice`; không dịch trang ẩn; không thêm thư viện; không đổi `package*.json`; không sửa test khác; không nới quy tắc test quét; không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/`.

## Dừng và báo khi

Mốc không đúng 4 đỏ; cần đổi mã sản phẩm để test qua; test quét cần nới quy tắc ngoài trang Chẩn đoán.
