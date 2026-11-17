# Plan phiên 019 — ui, TRÊN MÁY (U-013: hội thoại ba làn và tiếng Nga, hợp đồng 2.3.0)

Mã: U-013 (v4, nhóm B) · Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (mở rộng: `max_lanes` 3) · Làn U-013 (`.plans/lanes/wave51.toml`) · Ước 2-3 giờ · Trên máy (Windows), không cần mạng.
**Điều kiện mở:** `git status --short` trống; snapshot wave51. Đọc trước: `CLAUDE.md` (2, 4, 5, 6), skill `iwca-implementation`, changelog 2.3.0 của `.contracts/data_schema.yaml`, `.plans/v4/b0_results.md`, `.plans/ui/session018_plan.md` (U-012, mẫu đổi phiên bản ghim), `ui/src/logic/workflows/choose_session/`, `ui/src/logic/workflows/connect_engine/configs.ts`, `ui/src/screens/pages/session/` (đặc biệt `listen_keys.ts`, `language_summary.ts`), `ui/src/logic/shared/i18n/translator.ts`.

## Nguồn gốc
Cổng B0: thêm tiếng Nga; chế độ hội thoại cần ba ngôn ngữ (vi, en, ru) → hợp đồng 2.3.0 nâng `max_lanes` lên 3. Engine (E-023) và gói (B-014) đã xong. Ngôn ngữ trên ui là dữ liệu từ `GET /packs/languages` và tên ngôn ngữ lấy bằng `Intl.DisplayNames` (quy ước 5): **không** ghi cứng "ru" ở đâu.

## Phạm vi ghi
`ui/**` và `results/ui/u013_*`. Không gì khác.

## Việc
1. **Bản sao hợp đồng.** `maxLanes` 2 → 3 ở `choose_session/configs.ts` và `connect_engine/configs.ts` (chú thích `[CONTRACT] … v2.3.0`). Đổi mọi chỗ ghim phiên bản hợp đồng `2.2.0` → `2.3.0` trong test (`contract_support.ts`, `frames_conformance.test.ts`, `connect_engine/tests/contract_conformance.test.ts`; grep thêm, liệt kê). Xác nhận bằng đọc YAML rằng giữa 2.2.0 và 2.3.0 không kiểu hay điểm giao tiếp nào ui dùng bị đổi hình dạng.
2. **Trang Mở phiên, chế độ hội thoại:** chọn được tới **3** ngôn ngữ trong số ngôn ngữ nghe được (`speech_languages`); chọn thứ tư bị chặn kèm thông điệp đã có (hoặc thêm khóa i18n vi/en nếu chưa có); kiểm từng cặp nguồn/đích có trong `reachable` như hiện tại cho mọi cặp trong ba ngôn ngữ (đường qua tiếng Anh vẫn là "tới được").
3. **Trang Phụ đề/hội thoại khi đang chạy ba làn:** ba nút ngôn ngữ đủ chỗ (bề ngang tối thiểu đang hỗ trợ; không tràn, không xuống dòng vỡ bố cục); Space đi vòng qua **cả ba** làn theo thứ tự; phím 1-3 chọn đúng làn; tóm tắt ngôn ngữ (`language_summary`) đúng với ba; chữ Kirin hiển thị đúng phông (kiểm bằng test hiển thị nếu có khung; không thì ghi "chưa kiểm bằng mắt").
4. **Test mới** (vitest): mở phiên ba làn gửi đúng `lanes` 3 phần tử; chặn làn thứ tư; Space vòng 1→2→3→1; phím 3 chọn làn 3; tên ngôn ngữ `ru` lấy từ `Intl.DisplayNames` (không chuỗi cứng). Phép cắn: để `maxLanes` 2 → ít nhất một test đỏ; Space chỉ vòng hai làn → đỏ.
5. **Kiểm.** `npm run check` ×3 (dán dòng tổng; kỳ vọng 1508 + số test mới, 0 failed); `npm run build`; nhật ký `results/ui/u013_check_1..3.txt`, `u013_build.txt`.

## Giao
`results/ui/u013_report.md`: kết luận một dòng; danh sách tệp đổi; chỗ ghim phiên bản đã đổi; kết quả đọc hợp đồng; test mới và phép cắn; dòng tổng ×3; build; **chưa kiểm** (chưa chạy với engine thật và gói tiếng Nga; chưa xem bằng mắt). Checkpoint giao thức 07 nơi iWCA quy định.

## Không làm
Không ghi cứng mã ngôn ngữ hay tên "Russian/Tiếng Nga"; không sửa engine, bench, hợp đồng; không đổi các việc nhỏ ui tồn đọng (việc D) trừ khi chạm đúng chỗ; không `npm install` thêm gói; không `git add/commit/push`.

## Dừng và báo khi
Hợp đồng đổi hình dạng một kiểu ui dùng; bố cục không thể chứa ba nút mà không đổi thiết kế lớn (báo kèm ảnh mô tả, không tự thiết kế lại); test cũ đỏ ngoài các chỗ ghim phiên bản.

## Sau phiên (chủ dự án, chạy thật)
Nhập ba gói tiếng Nga (`E:\LiveTranslate_models\packs_v4\asr-ru-vosk-1.0.0.zip`, `mt-opus-en-ru-1.0.0.zip`, `mt-opus-ru-en-1.0.0.zip`) qua trang Gói ngôn ngữ hoặc `engine import-pack` vào thư mục dữ liệu dùng thử; mở hội thoại vi + en + ru; nói thử, đổi làn bằng Space; ghi cảm nhận. Orchestrator soạn hướng dẫn chi tiết khi U-013 audit xong.
