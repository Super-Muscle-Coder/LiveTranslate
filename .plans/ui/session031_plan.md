# Plan phiên 031: ui, TRÊN MÁY (U-024: dọn dẹp ui; biểu tượng tab của bản web)

Mã: U-024 (v5, đợt dọn dẹp) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn U-024 (`.plans/lanes/wave94.toml`; năm làn chạy song song: E-032, U-024, B-023, S-030, P-011).

**Không cần máy yên.** Đọc và làm đúng `.plans/v5/cleanup_policy_v5.md`; mọi quy tắc ở đó áp cho phiên này.

## Đọc trước
- `CLAUDE.md`;
- `.plans/v5/cleanup_policy_v5.md`;
- `.plans/v5/release_5_0_plan.md`;
- skill `iwca-implementation`;
- `.plans/v5/brand/README.md`.

## Việc riêng của làn
1. **Dọn `ui/src`** theo quy tắc chung:
   - export thừa trong `kit/index.ts`;
   - component, hàm, lớp CSS và token không ai dùng;
   - **khóa i18n** không còn dùng trong `texts_en.ts` và `texts_vi.ts` (đối chiếu cả hai);
   - `console.log`;
   - chú thích về `subtitle_theme`, vàng kim, thanh mép trái hay các phiên bản cũ.
2. **Biểu tượng tab của bản web:**
   - lấy từ `.plans/v5/brand/livetranslate_logo_1024.png`, sinh các cỡ favicon cần thiết vào `ui/public/`, hoặc dùng `.ico` từ `.plans/v5/brand/livetranslate.ico`;
   - khai trong `ui/index.html`;
   - không dùng CDN;
   - test kiểm `index.html` có khai biểu tượng và tệp tồn tại sau build.
3. **Phụ thuộc:** đối chiếu `package.json` với import thật. Chỉ **báo**.

## Kiểm cuối
- **Mốc:** test ui một lần cùng build (mốc 1718).
- **Kiểm cuối:** toàn bộ test ×3, `npm run lint`, `npm run lint:style`, `npm run build`, sau lần sửa cuối.
- Nếu môi trường chặn lệnh chạy, dừng và báo; chủ dự án sẽ chạy thay. **Không** thử lại bằng lệnh khác.

## Giao
`results/ui/u024_report.md`, theo mục 5 của quy tắc chung.

## Vùng ghi
Chỉ ghi: `ui/**` (trừ `ui/node_modules`) và `results/ui/u024_*`. Không ghi vào vùng của làn khác. Không `pip install` hay `npm install`.
