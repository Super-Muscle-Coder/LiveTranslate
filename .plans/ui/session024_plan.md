# Plan phiên 024: ui, TRÊN MÁY (U-018: ui nhận gói `punct` và `engine_type` mới của hợp đồng 2.6.0)

Mã: U-018 (v5, A2, việc chuẩn bị) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.6.0** · Làn U-018 (`.plans/lanes/wave70.toml`).

## Đọc trước

- `CLAUDE.md`;
- skill `iwca-implementation`;
- changelog 2.6.0 ở đầu `.contracts/data_schema.yaml`, cùng các kiểu `pack_kind`, `engine_type`, `installed_pack`;
- `results/engine/e025_design.md`, mục F5;
- `ui/src/logic/workflows/manage_packs_ui/` (`adapters.ts` dòng 32-33, `entities.ts`);
- `ui/src/logic/workflows/choose_session/entities.ts`;
- trang Gói ngôn ngữ trong `ui/src/screens/`.

## Lý do

Hợp đồng 2.6.0 thêm `pack_kind` `'punct'` và `engine_type` `'onnx_token_classifier'`. Ui đang kiểm hai danh sách này rất chặt, nên khi bộ cài mang gói `punct`, trang Gói ngôn ngữ sẽ báo lỗi. **Phiên này phải xong trước khi có bộ cài mang gói `punct`.**

## Việc

1. **Thêm hai giá trị mới** vào mọi nơi ui khai hoặc kiểm `PackKind` và `EngineType`: kiểu TypeScript, danh sách kiểm trong adapter, và các bản sao khác nếu tìm thấy. Dùng `git grep` tìm hết.
2. **Trang Gói ngôn ngữ:** gói `punct` hiện như mọi gói khác, kèm nhãn loại bằng chữ (vi: "Dấu câu", en: "Punctuation"). Thêm vào cả `texts_vi.ts` và `texts_en.ts`.
   - Không đổi bố cục.
   - Không thêm tính năng.
   - Gói `punct` có `directions` rỗng; trang phải hiện được mà không lỗi.
3. **Màn Mở phiên:** danh sách ngôn ngữ để chọn **không được** thêm ngôn ngữ chỉ vì có gói `punct`.
   - Kiểm xem ui lấy danh sách ngôn ngữ từ đâu (`GET /packs/languages` hay tự tính từ gói đã cài).
   - Nếu ui tự tính thì chỉ dựa vào gói `asr`.
   - Nếu lấy từ engine thì ghi vào báo cáo để E-026 bảo đảm phía engine.
4. **Test:**
   - Thêm test cho gói `punct` ở cả adapter lẫn trang.
   - Phép cắn: bỏ `'punct'` khỏi danh sách kiểm thì test phải đỏ.
   - `npm test` chạy ×3 (mốc 1620 cộng số test mới), cùng `npm run build`, `lint`, `lint:style`, `lint:deps`.
   - Nếu có test ui ghim phiên bản hợp đồng thì đổi sang 2.6.0.

## Giao

`results/ui/u018_report.md`, gồm:
- các nơi đã sửa;
- nguồn của danh sách ngôn ngữ;
- số test trước và sau;
- mục **chưa kiểm**.

Kèm khối checkpoint của các workflow ui đã sửa.

## Không làm

- Chỉ ghi `ui/**` và `results/ui/u018_*`.
- Không đổi giao diện ngoài nhãn loại gói.
- Không thêm thư viện.
- Không chụp ảnh vào kho.
- Không `git add/commit/push`, không `git worktree`.
- Không hẹn giờ báo tiến độ.
