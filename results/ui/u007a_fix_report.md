# U-007a-fix — báo cáo (cloud)

**Kết luận:** 4 test đỏ về xanh; `npm run check` ×3 xanh hoàn toàn (76 tệp, 1311 test, 0 đỏ), `npm run build` qua. Không đụng mã sản phẩm.

## Mốc và kết quả
- Mốc (trước khi sửa): 4 đỏ / 1311 — đúng danh sách plan: `i18n_source_scan` › "no Vietnamese letter in the code of any other file"; `diagnostics/tests/native.test.tsx` (1); `diagnostics/tests/page.test.tsx` (2: G2, G3).
- Sau: ×3 = 76 passed (tệp), 1311 passed (test), 0 đỏ.

## Diff tóm tắt
1. Việc 1: `src/tests/i18n_source_scan.test.ts` — thêm `screens/pages/diagnostics/DiagnosticsPage.tsx` vào `HIDDEN_PAGE_FILES` (kèm chú thích: trang ẩn, U-007b dịch khi mở lại). Chỉ tệp này chứa chữ Việt trong mã; `use_diagnostics.ts` không cần. Đây là thay đổi **danh sách trang ẩn** do plan cho phép, không nới quy tắc quét hay ngưỡng.
2. Việc 2: `diagnostics/tests/page.test.tsx`, `native.test.tsx` — thêm `interfaceText: testInterfaceText()` (hàm có sẵn `src/tests/interface_text_support.ts`, cùng cách test trang Gói/Cài đặt) vào routers. Khẳng định hành vi không đổi.

## Phép cắn (đã khôi phục)
| Phép | Kết quả |
|---|---|
| (a) thêm chữ "đ" vào `session/SessionPage.tsx` | `i18n_source_scan` đỏ (1) |
| (b) bỏ `interfaceText` khỏi `page.test.tsx` | đỏ (2 test) |
| (c) xóa `packs/PacksPage.tsx` khỏi danh sách | `i18n_source_scan` đỏ (1) |
| (c2) xóa `diagnostics/DiagnosticsPage.tsx` khỏi danh sách | `i18n_source_scan` đỏ (1) |

## Tệp đổi
- `ui/src/tests/i18n_source_scan.test.ts`
- `ui/src/screens/pages/diagnostics/tests/page.test.tsx`
- `ui/src/screens/pages/diagnostics/tests/native.test.tsx`
- `results/ui/u007a_fix_report.md`

Khối checkpoint: ba tệp sửa đều là tệp test, vốn không mang khối `last_updated_by` trong repo này (kiểm `main_u007a.test.tsx`, `packs/tests/page.test.tsx`), nên không thêm.

## Chưa kiểm
Windows thật; engine thật; trang Chẩn đoán chạy thật trên menu (chưa mở menu).
