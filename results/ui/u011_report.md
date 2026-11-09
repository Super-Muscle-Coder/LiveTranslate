# U-011 report

**Kết luận:** ba tệp test của ui ghim hợp đồng `2.0.0` đã đổi sang `2.1.0`; `npm run check` x3 xanh 93 tệp / 1508 passed; build xanh.

## Diff (đúng ba tệp, 8 dòng đổi)
- `ui/src/logic/shared/tests/contract_support.ts` (api_version, schema_version, lời mô tả `approved 2.1.0`)
- `ui/src/logic/shared/tests/frames_conformance.test.ts`
- `ui/src/logic/workflows/connect_engine/tests/contract_conformance.test.ts`

Không sửa chú thích `// [CONTRACT] ... v2.0.0` trong mã. Không nơi nào khác ghim `2.0.0` (grep `ui/`, trừ `package-lock.json` là phiên bản gói npm, không liên quan).

## Dòng tổng x3 (`results/ui/u011_check_1..3.txt`)
Mỗi lần: `Test Files 93 passed (93)`, `Tests 1508 passed (1508)`, exit 0. Build (`u011_build.txt`): exit 0.

## Mục 3: hợp đồng 2.0.0 → 2.1.0
Đọc changelog đầu `api_contract.yaml`: chỉ thêm `translate_live.run_text_translation`, `run_text_eval.run_cli`, bên gọi `run_text_eval` của `manage_packs.import_pack_cli`. Đây là điểm giao tiếp CLI engine/bench; ui không gọi, không kiểu hay điểm giao tiếp ui đang dùng bị đổi. Chưa đọc đối chiếu từng kiểu trong `data_schema.yaml` ngoài phần changelog đầu tệp.

## Phép cắn
Đổi ghim trong `frames_conformance.test.ts` về `2.0.0` → đỏ (`expected '2.1.0' to be '2.0.0'`); đã khôi phục (diff vẫn 3 tệp, 8 dòng).

## check_scope (`.reviews/tools/check_scope.py --lanes-file .plans/lanes/wave36.toml check`)
`ok: true`, không tệp ngoài làn; U-011: 7 tệp (3 test + 4 nhật ký results).

## Chưa kiểm
Phép cắn chỉ làm cho một trong ba ghim; hai ghim còn lại chỉ qua x3 xanh. Không chạy `engine`/`bench`.
