# Plan phiên 018 — ui, TRÊN MÁY (U-012: cập nhật phiên bản hợp đồng được ghim trong test, 2.1.0 → 2.2.0)

Mã: U-012 (v3, S1) · Soạn: Orchestrator, 10/11/2026 · Bản 1.0 (hợp đồng 2.2.0 đã duyệt và chép 10/11; mở sau khi chủ dự án commit hợp đồng) · Hợp đồng **2.2.0** (mở rộng; ui không dùng phần mới) · Làn U-012 (`.plans/lanes/wave38.toml`) · Ước 20-40 phút · Trên máy.
**Điều kiện mở:** `git status --short` trống; snapshot `check_scope.py --lanes-file .plans\lanes\wave38.toml snapshot`. Đọc trước: `CLAUDE.md` (4, 5, 6), `.plans/lanes.md` mục 2, `.plans/ui/session017_plan.md` (cùng việc ở U-011).

## Làn và phạm vi ghi
- **Làn:** U-012 · **Song song:** B-009 (bench; bạn không đọc, không sửa).
- **Được ghi:** `ui/**` (thực tế ba tệp test như U-011) và `results/ui/u012_*`.

## Việc
1. Đổi ba chỗ ghim `2.1.0` → `2.2.0` (`api.api_version` và `schema.schema_version`, cùng lời mô tả `approved 2.2.0`) trong: `ui/src/logic/shared/tests/frames_conformance.test.ts`, `ui/src/logic/shared/tests/contract_support.ts`, `ui/src/logic/workflows/connect_engine/tests/contract_conformance.test.ts`. Không nới khẳng định nào khác, không đọc phiên bản từ YAML để "luôn xanh". Không sửa chú thích `[CONTRACT] ... v2.0.0` trong mã.
2. Xác nhận bằng đọc `.contracts/*.yaml` rằng không điểm giao tiếp hay kiểu nào ui dùng bị đổi giữa 2.1.0 và 2.2.0 (phần đổi: `text_eval_query`, `text_score_*`, `score_text_eval`, `run_text_eval.read_manifest`; xem changelog đầu hai tệp). Ghi kết luận vào báo cáo.
3. **Kiểm:** `npm run check` ×3 (kỳ vọng **93 tệp, 1508 passed, 0 failed**), nhật ký thô `results/ui/u012_check_1..3.txt`; `npm run build` → `results/ui/u012_build.txt`; `check_scope.py --lanes-file .plans\lanes\wave38.toml check`. **Phép cắn:** đổi một ghim về `2.1.0` → test đó đỏ; khôi phục bằng bản sao.
4. Báo cáo `results/ui/u012_report.md`: kết luận một dòng; diff (đúng ba tệp); dòng tổng ×3; kết luận mục 2; `check_scope`; **chưa kiểm**.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/` và `results/` cũ. Không đổi mã sản phẩm, không thêm test mới ngoài phép cắn tạm, không `git add/commit/push`.

## Dừng và báo khi
Một test đỏ ngoài ba tệp trên; có nơi khác ghim `2.1.0` mà plan chưa nêu (liệt kê); cần ghi ngoài `allow`.
