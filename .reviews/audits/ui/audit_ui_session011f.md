# Audit U-007a-fix (phiên 011f, cloud) — kết luận: **Đạt**

Orchestrator · 05/11/2026 · Nhánh `cloud/u007a-fix` @ `bb9196c`, dựng trên `master` hiện hành.

- **Phạm vi:** 4 tệp: 3 test (`diagnostics/tests/native.test.tsx`, `page.test.tsx`, `src/tests/i18n_source_scan.test.ts`) và `results/ui/u007a_fix_report.md`. Không đụng mã sản phẩm, `package*.json`, tệp ngoài `allow`. Khớp plan 011f.
- **Nội dung:** thêm đúng một tệp `screens/pages/diagnostics/DiagnosticsPage.tsx` vào `HIDDEN_PAGE_FILES` (có chú thích); hai tệp test thêm `interfaceText: testInterfaceText()` bằng hàm có sẵn; khẳng định hành vi không đổi.
- **Chạy lại (Orchestrator, trang Chẩn đoán thật trong git):** `npm run check` → typecheck, eslint, check_deps, stylelint qua; **vitest 76 tệp, 1311/1311 qua, 0 đỏ**. Mốc đầu do chủ dự án chạy trên Windows: đúng 4 đỏ (1307/1311) — các test đã chuyển xanh đúng bốn test đó.
- **Phép cắn tự chạy lại:** thêm chuỗi `'đ'` vào `session/SessionPage.tsx` → test quét **đỏ** (danh sách trang ẩn không bị nới quá phạm vi). (Chú thích `// đ` không bị bắt: test quét bỏ qua chú thích, đã biết, không phải lỗi.)
- **Chưa kiểm:** chạy ×3 trên Windows (chủ dự án chạy khi gộp), trang Chẩn đoán trên menu (vẫn ẩn).

Gộp được. Không điều kiện mới.

## Đính chính (05/11/2026, sau khi chủ dự án chạy trên Windows)

Kết luận **Đạt** giữ nguyên cho phạm vi phiên vá, nhưng audit Linux **bỏ sót một lỗi nền tảng của test quét** (`i18n_source_scan.test.ts`, phiên U-007a): `codeOf` cắt dòng bằng `split('\n')`; trên tệp CRLF (Windows) dấu `\r` còn lại ở cuối dòng làm biểu thức bỏ chú thích `.*$` không khớp, nên chú thích có chữ Việt bị tính là vi phạm. Windows: 1 đỏ (chú thích trong ~40 tệp); Linux: xanh. Sửa một dòng `split('\n')` → `split(/\r?\n/)` trong `codeOf`, do chủ dự án thực hiện cục bộ (commit `CAC:` riêng). Không phải lỗi mã sản phẩm.

Bài học: số Linux/cloud là bằng chứng hợp lệ cho đúng/sai logic, nhưng **không thay được lần chạy trên Windows** (kết thúc dòng, đường dẫn, quyền). Đã áp dụng đúng quy ước 17 (chủ dự án chạy lại trên Windows trước khi commit).
