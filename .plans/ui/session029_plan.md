# Plan phiên 029: ui, TRÊN MÁY (U-022: nút "Mở trang Gói ngôn ngữ"; test Space từng đỏ)

Mã: U-022 (v5, dọn nợ N8, N9) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn U-022 (`.plans/lanes/wave87.toml`, song song với B-021, P-009, S-028).

Căn cứ:
- `.plans/v5/release_5_0_plan.md` mục 1;
- chủ dự án quyết ngày 25/11: **không** chuyển logic ra khỏi `screens` (N7). Ghi là nợ kiến trúc đã biết.

## Đọc trước

- `CLAUDE.md`;
- skill `iwca-implementation`;
- `.plans/v5/release_5_0_plan.md`;
- `ui/src/screens/pages/session/` (phần hiện thông báo thiếu gói và nút mở trang Gói);
- `ui/src/screens/pages/settings/SettingsPage.tsx` (mục Nâng cao chứa phần gói);
- `ui/src/screens/navigation.ts`;
- `ui/src/screens/pages/session/tests/u007b_listen.test.tsx`.

## Việc

0. **Mốc trước khi sửa:** toàn bộ test ui một lần, cùng build. Mốc của U-021 là 1713 passed.
1. **N8, nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên không bao giờ hiện.**
   - Tìm điều kiện làm nút không hiện. Trang Gói đã gộp vào Cài đặt › Nâng cao ở U-007b, nên đích cũ có thể không còn.
   - Sửa để khi trang Mở phiên báo thiếu gói, nút **hiện ra** và đưa tới Cài đặt, **mở sẵn mục Nâng cao**, cuộn tới phần gói.
   - Nếu không làm được điều đó mà không đổi cấu trúc điều hướng thì bỏ nút, và sửa lời nhắc thành chỉ đường bằng chữ. Ghi rõ đã chọn cách nào.
   - Không bật lại trang ẩn.
2. **N9, test Space `u007b_listen` từng đỏ một lần trên Windows.**
   - Chạy riêng tệp đó **20 lần liên tiếp**, lúc không có lane khác đang build hay đo, và ghi số lần đỏ.
   - **Đỏ ≥ 1 lần:** tìm nguyên nhân (thời gian, bộ hẹn giờ giả, thứ tự sự kiện), rồi sửa test hoặc mã cho tất định, **không nới kỳ vọng**. Chạy lại 20 lần, phải 0 đỏ.
   - **0 đỏ:** đóng có bằng chứng (log 20 lần).

### Test

- **N8:** test cho thấy nút hiện ra khi thiếu gói, và bấm vào thì tới đúng chỗ. Nếu chọn bỏ nút thì test cho lời nhắc mới.
- **Phép cắn:** đặt lại điều kiện cũ làm nút không hiện, test phải đỏ.
- **Toàn bộ test ui ×3**, lint và build, sau lần sửa cuối. Log mới.

## Giao

`results/ui/u022_report.md`, gồm:
- mốc trước khi sửa;
- nguyên nhân N8 và cách sửa;
- kết quả 20 lần của N9;
- số test và phép cắn;
- mtime của tệp sửa cuối và log cuối;
- mục **chưa kiểm**.

## Không làm

- Chỉ ghi `ui/**` (trừ `ui/node_modules`) và `results/ui/u022_*`.
- Không chuyển logic khỏi `screens`.
- Không đổi giao diện đã nghiệm thu.
- Không sửa `engine/`, hợp đồng.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
