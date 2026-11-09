# Plan phiên 017 — ui, TRÊN MÁY (U-011: cập nhật phiên bản hợp đồng được ghim trong test, 2.0.0 → 2.1.0)

Mã: U-011 (v3, S1) · Soạn: Orchestrator, 09/11/2026 · Bản 1.0 · Hợp đồng **2.1.0** (mở rộng, ui không dùng phần mới) · Làn U-011 (`.plans/lanes/wave36.toml`) · Ước 20-40 phút · Trên máy.
**Điều kiện mở:** `git status --short` trống; snapshot `check_scope.py --lanes-file .plans\lanes\wave36.toml snapshot`. Đọc trước: `CLAUDE.md` (4, 5, 6), `.plans/lanes.md` mục 2.

## Làn và phạm vi ghi
- **Làn:** U-011 · **Làn song song:** E-018 (engine; bạn không đọc, không sửa).
- **Được ghi:** `ui/**` (thực tế chỉ ba tệp test, xem dưới) và `results/ui/u011_*`.

## Vấn đề
Hợp đồng đã lên 2.1.0 (thêm lệnh dịch văn bản `engine translate-text` và workflow bench `run_text_eval`; **ui không có điểm giao tiếp mới và không đổi hành vi**). Bảy test của ui ghim cứng `2.0.0` nên đỏ (chủ dự án chạy 09/11, Windows: `7 failed | 1501 passed (1508)`):
- `ui/src/logic/shared/tests/frames_conformance.test.ts` (dòng 14-15)
- `ui/src/logic/shared/tests/contract_support.ts` (dòng 140-143, dùng chung cho `check_machine_ui`, `choose_session`, `export_diagnostics_ui`, `manage_packs_ui`, `manage_settings_ui`)
- `ui/src/logic/workflows/connect_engine/tests/contract_conformance.test.ts` (dòng 140-143)

## Việc
1. Đổi ba chỗ đó: `api.api_version` và `schema.schema_version` kỳ vọng `'2.1.0'`; sửa lời mô tả test (`approved 2.1.0`). **Không** nới khẳng định nào khác, không bỏ test, không đọc phiên bản từ YAML để "luôn xanh" (ghim là chủ ý: đổi hợp đồng thì ui phải được xem lại).
2. **Không sửa** các chú thích `// [CONTRACT] ... v2.0.0` và `Realises data_schema ... (v2.0.0)` trong mã: chúng ghi phiên bản mà từng kiểu được hiện thực, vẫn đúng (kiểu đó chưa đổi từ 2.0.0).
3. Xác nhận bằng đọc `.contracts/*.yaml` rằng không điểm giao tiếp hay kiểu nào ui đang dùng bị đổi giữa 2.0.0 và 2.1.0 (phần đổi nằm ở changelog đầu hai tệp: `text_translation_*`, `text_eval_*`, `translate_live.run_text_translation`, `run_text_eval`, `manage_packs.import_pack_cli` thêm bên gọi). Ghi kết luận vào báo cáo.
4. **Kiểm:** `npm run check` x3 (kỳ vọng **93 tệp, 1508 passed, 0 failed**), nhật ký thô `results/ui/u011_check_1..3.txt`; `npm run build` → `results/ui/u011_build.txt`; `check_scope.py --lanes-file .plans\lanes\wave36.toml check`. **Phép cắn:** đổi một ghim về `2.0.0` → test tương ứng đỏ; khôi phục.
5. Báo cáo `results/ui/u011_report.md`: kết luận một dòng; diff (đúng ba tệp); dòng tổng x3; kết luận mục 3; `check_scope`; **chưa kiểm**.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/` và `results/` cũ. Không đổi mã sản phẩm của ui, không thêm test mới ngoài phép cắn tạm, không `git add/commit/push`.

## Dừng và báo khi
Một test đỏ ngoài bảy test trên; có nơi nào khác ghim `2.0.0` mà plan chưa nêu (liệt kê); thấy cần ghi ngoài `allow`.
