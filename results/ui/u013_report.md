# U-013 — báo cáo (ui, 17/11/2026)

**Kết luận:** đạt phần mã và test: `maxLanes` 3, hội thoại tới ba ngôn ngữ; `npm run check` ×3 xanh (1518 passed); build xanh. Chưa chạy engine thật, chưa xem bằng mắt.

## Tệp đổi (ui)
- `logic/workflows/choose_session/configs.ts`, `connect_engine/configs.ts`: `maxLanes` 2 → 3, chú thích `[CONTRACT] v2.3.0`.
- Ghim phiên bản 2.2.0 → 2.3.0: `logic/shared/tests/contract_support.ts`, `frames_conformance.test.ts`, `connect_engine/tests/contract_conformance.test.ts` (grep cả ui: chỉ 3 tệp này + package-lock, không liên quan).
- Test cũ sửa vì giá trị `maxLanes` (không nới ngưỡng): `choose_session/tests/adapters.test.ts` (3 làn nay hợp lệ, 4 làn vi phạm), `connect_engine/tests/adapters.test.ts` (4 làn thay 3), `services.test.ts` (tập đầy nay là 3; 4 ngôn ngữ → `IN_violates`, 3 ngôn ngữ chưa được mời → `IN_not_in_list`), `src/tests/main_u007a.test.tsx` (vi+en chưa đầy nên Pháp bị khóa kèm lý do "Chưa có gói dịch…", trước đó khóa không lý do).
- Không đổi `services.ts` hay mã màn hình: Space/phím số/`language_summary` (MAX_SUMMARY_CODES = 3) đã tổng quát theo số làn; `ChoiceToggles` dùng `flex-wrap` nên ba nút xuống hàng nguyên nút, không tràn.

## Đọc hợp đồng
Changelog 2.3.0 của `data_schema.yaml` và `api_contract.yaml`: chỉ `shared_values.max_lanes` 2 → 3 và đổi mô tả `translate_text` (thuật ngữ gói theo từng chặng); không đổi hình dạng kiểu hay điểm giao tiếp ui dùng.

## Test mới và phép cắn
- services: chặn ngôn ngữ thứ tư (khóa, không lý do — thông điệp "đã có" vẫn là không lý do khi đầy); ba ngôn ngữ chọn được; mọi cặp có thứ tự được kiểm (thiếu fr→vi thì không bắt đầu; đường qua tiếng Anh vẫn "tới được"); tên `ru` bằng `Intl.DisplayNames`, không chuỗi cứng.
- lane_switch (ba làn): `start` gửi 3 `lanes` đúng thứ tự; Space 1→2→3→1; phím 3 chọn làn 3 rồi tắt; nhãn `ru` từ `Intl.DisplayNames`.
- màn hình: 3 nút trong nhóm, phím 3 gọi `pressPosition(3)`; `languageSummary` ba mã = "VI, EN, RU".
- Cắn 1: `maxLanes` về 2 → 9 test đỏ (`u013_bite1.txt`). Cắn 2: `pressNext` chỉ vòng 2 làn → test Space ba làn đỏ (`u013_bite2.txt`). Đã khôi phục (git diff `services.ts` rỗng).

## Dòng tổng ×3
`Tests 1518 passed (1518)` ×3 (1508 + 10 mới), exit 0 — `u013_check_1..3.txt`. Build: `✓ built in 2.32s` — `u013_build.txt`.

## Chưa kiểm
Chưa chạy với engine thật và ba gói tiếng Nga; chưa xem bằng mắt (bố cục ba nút, phông Kirin); lỗi phông Kirin chưa có test hiển thị. Khối checkpoint WCA không cập nhật (không đổi logic ngoài Config).
