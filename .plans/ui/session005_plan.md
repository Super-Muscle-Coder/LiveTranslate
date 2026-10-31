# Plan phiên U-005 — ui (dùng `native_dialogs` khi chạy trong cửa sổ ứng dụng)

Mã trong roadmap: U-005 · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức (rà sau audit E-010, 31/10)

**Căn cứ:** hợp đồng 1.2.0 (**không đổi**): `cross_cutting.native_dialogs` (3 lối vào `js_bridge`: `pick_pack_archive`, `pick_save_path`, `open_system_settings`), `POST /packs/import`, `POST /diagnostics/export`; `data_schema` (native_dialogs chỉ ở chế độ `desktop`; ở `web` dùng tải lên/tải về); `CLAUDE.md` quy ước 12, 13, 14; skill iWCA.

## Bối cảnh và phạm vi

Khi giao diện chạy trong cửa sổ ứng dụng (E-010), nó nên dùng **hộp thoại của Windows** cho ba việc: chọn tệp zip gói, chọn nơi lưu tệp chẩn đoán, mở trang quyền micro. Ở trình duyệt (chế độ `web`) giữ nguyên đường tải lên/tải về/liên kết như hiện nay. **Một mã nguồn giao diện, hai đường**, chọn lúc chạy theo việc cầu nối có hiện diện hay không; không hai bản giao diện, không cờ build.

Phạm vi: lớp logic bọc cầu nối + ba màn hình dùng nó. **Ngoài phạm vi:** chuốt bố cục/thông tin thừa (U-006, sau khi có bộ cài), bất kỳ thay đổi hợp đồng/engine.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave16.toml`, làn `U-005`. **Được ghi:** `ui/**` (trừ `ui/node_modules`, `ui/dist`) và tệp **mới** `results/ui/u005_*`. **Chỉ đọc:** `engine/**`, `packaging/`, hợp đồng.
- Luật L1-L9 của `.plans/lanes.md` mục 2. Không thêm thư viện.

## Ràng buộc

- Cầu nối nằm ở `window.pywebview.api` và chỉ sẵn sàng sau sự kiện `pywebviewready`; mã phải chịu được thứ tự khởi động (nghe sự kiện, hết thời hạn có tên thì coi như không có cầu nối).
- Giao diện **không** biết `desktop` hay `web` qua chuỗi User-Agent hay cờ môi trường; chỉ qua hiện diện cầu nối. Không nhánh theo tình huống ứng dụng.
- Đường dẫn trả từ hộp thoại đi vào endpoint đúng như hợp đồng quy định (`POST /packs/import` nhận đường dẫn tệp; `POST /diagnostics/export` nhận nơi lưu theo `export_request`): đọc hợp đồng, không đoán trường. Hủy hộp thoại (`path: null`) không phải lỗi: im lặng quay lại, không hiện cảnh báo đỏ.
- Quy ước 12: không localStorage. Token trong sessionStorage như cũ.

## Việc 0 — Đọc

`CLAUDE.md`, plan này, skill iWCA (`SKILL.md` và tệp liên quan), hợp đồng các mục đã nêu; `ui/src/logic/workflows/manage_packs_ui/`, `export_diagnostics_ui/`, `connect_engine/`, `ui/src/configs/layer_configs.ts` (hướng dẫn quyền micro: `linkHref`); `results/engine/e010_*` (cách cầu nối hoạt động, tên phương thức, định dạng kết quả).

## Hình dạng kết quả của cầu nối (theo E-010, đã audit)

Thành công: `pick_pack_archive`/`pick_save_path` trả `{path: string|null}`; `open_system_settings` trả `null`. Lỗi: cầu nối **trả về** (không ném) một đối tượng `{code, message, details}` (`code` là `ERR_VALIDATION` khi đầu vào sai, `ERR_INTERNAL` khi lỗi bất ngờ hoặc khi cầu nối từ chối vì cửa sổ không ở nguồn của engine). Phân biệt bằng sự hiện diện của khóa `code`. Giao diện coi mọi `code` là lỗi hiển thị bằng thông điệp thân thiện đã có, không bao giờ hiện `message` thô của cầu nối.

## Việc 1 — Bọc cầu nối (logic)

Một thành phần trong lớp logic dùng chung: `native_bridge` với `isAvailable()`, `pickPackArchive()`, `pickSavePath(suggestedName)`, `openSystemSettings('microphone_privacy')`. Mỗi hàm trả kết quả đúng hình dạng hợp đồng; lỗi cầu nối (ném ngoại lệ, `ERR_INTERNAL`) thành lỗi giao diện đã có sẵn kiểu thông điệp, không sập màn hình.

## Việc 2 — Ba nơi dùng

1. **Nhập gói:** có cầu nối → nút chọn tệp gọi `pickPackArchive`, rồi `POST /packs/import`; không → giữ đường tải lên hiện tại. Cùng một nút, cùng thông báo kết quả/lỗi (gói hỏng bị từ chối thấy được lý do).
2. **Xuất chẩn đoán:** có cầu nối → `pickSavePath('<tên gợi ý>')` rồi `POST /diagnostics/export` với nơi lưu; không → tải về như hiện tại.
3. **Quyền micro:** có cầu nối → nút/liên kết gọi `openSystemSettings('microphone_privacy')`; không → liên kết `ms-settings:` như hiện tại.

## Việc 3 — Kiểm thử

Bộ test ui hiện có phải xanh nguyên. Thêm test với `window.pywebview.api` giả (có và không có, sự kiện trễ, hủy `null`, ném lỗi): cho ba nơi dùng, cả hai đường. Phép cắn cho: hủy không hiện lỗi; không cầu nối thì dùng đường cũ. Chạy lệnh kiểm kiểu (tsc), lint và test của `ui/` theo `package.json`, dán kết quả thật.

## Điểm dễ sai

1. Cầu nối xuất hiện **trễ** sau khi trang nạp: đừng đọc `window.pywebview` một lần lúc khởi động rồi đóng băng kết quả.
2. Tên tệp gợi ý có ký tự cấm đường dẫn: engine/cầu nối làm sạch, giao diện chỉ gợi ý.
3. Không thay đổi diện mạo màn hình (việc của U-006).

## Dừng và báo khi

Cần đổi hợp đồng/engine; cầu nối của E-010 không khớp hợp đồng (báo, đừng bù ở giao diện); test ui cũ đỏ vì thay đổi này.

## Tiêu chí hoàn tất

Test ui xanh 3 lần liên tiếp (dán số), tsc/lint sạch, `check_scope ... wave16.toml check` chỉ ghi trong `ui/**` và `results/ui/u005_*`. Chưa kiểm, ghi thẳng: hộp thoại thật trong cửa sổ (chủ dự án kiểm: common_cases 14, 16, 17).

## Ghi chú bàn giao và báo cáo

Khối checkpoint theo skill iWCA/`07`, `last_updated_by: coding-agent@<ngày>#U005`. Báo cáo: kết luận một dòng; tệp tạo/sửa; kết quả lệnh thật; "Cần Orchestrator biết"; điều chưa kiểm.
