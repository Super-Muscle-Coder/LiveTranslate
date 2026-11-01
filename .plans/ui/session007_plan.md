# Plan phiên 007 — ui (U-006b: Cài đặt gọn, xuất báo lỗi một bước, lớp phủ mất kết nối, câu chữ)

Mã trong roadmap: U-006b · Soạn: Orchestrator, 01/11/2026 · Bản 1.0 · Trạng thái: chính thức
**Chạy sau khi U-006a (`session006_plan.md`) đã được audit và commit.** Plan này giả định nền kit mới, `SideNav`, `enabledPages`, `Card`/`Panel`/`Alert`/`Icon`/`Button` biến thể, trang `session` của U-006a đã có trong cây.

> **Đợt 19 (01/11 trở đi):** một làn (U-006b). Ước 3-5 giờ.

**Căn cứ:** bản thiết kế `.plans/ui/u006_design/` (`Settings.dc.html`, `Disconnected.dc.html`); hợp đồng **1.2.0, không đổi**; `CLAUDE.md` quy ước 6, 12, 13, 14; điều cấm 1, 3, 11, 13; skill iWCA; `.plans/open_items_20261101.md` mục B (B1, B4, B6); báo cáo `results/ui/u006a_report.md` và "Cần Orchestrator biết" trong đó.

## Phạm vi

Ngoài các quyết định Q1-Q10 của plan U-006a (vẫn hiệu lực), phiên này thêm các quyết định sau và làm bốn khối việc.

| # | Quyết định | Nguồn |
|---|---|---|
| R1 | Cài đặt còn **ba thẻ**: "Phụ đề" (cỡ chữ, màu cửa sổ phụ đề, hiện câu gốc), "Xem trước", "Hỗ trợ" (lưu tệp báo lỗi). **Bỏ khỏi màn:** công tắc thuật ngữ, công tắc đo, ba nút chỉnh cỡ chữ (Nhỏ hơn/Lớn hơn/Mặc định) | chủ dự án |
| R2 | **Chốt an toàn:** nếu cài đặt đang có `measurementMode = true` (ghi chữ nhận dạng vào nhật ký, quy ước 6), Cài đặt hiện **một hàng cảnh báo có công tắc Tắt** (và chỉ khi đang bật). Không để chế độ ghi chữ bật mà người dùng không có cách tắt. Cùng điều kiện, trang Mở phiên giữ nhãn "Đang ghi chữ để đo" (U-006a) | Orchestrator (quy ước 6) |
| R3 | Cỡ chữ chỉnh bằng **thanh trượt** theo % (dải lấy từ `fontScaleRange` ở `manage_settings_ui/configs.ts`, đổi sang % bằng `percentScale`; **không** chép 50/300 vào mã khác). Kéo thì **xem trước thay đổi tại chỗ**, **lưu khi thả** (một lần `PUT /settings` cho mỗi lần thả; bàn phím lưu sau khi phím dừng một khoảng ngắn, cấu hình có tên) | thiết kế; Orchestrator |
| R4 | "Lưu tệp báo lỗi…" là **một thao tác**: một lần bấm → (cửa sổ ứng dụng) hộp thoại lưu của Windows rồi tạo và ghi tệp; (trình duyệt) tạo và tải về. **Đúng một lần `POST /diagnostics/export` cho mỗi lần bấm** (B4). Hủy hộp thoại không phải lỗi | open_items B4 |
| R5 | Mất kết nối với engine → **lớp phủ** như `Disconnected.dc.html`, không đổi trang | chủ dự án: "tín hiệu mạnh khi mất kết nối" |
| R6 | Câu của `mic_recovered` đổi thành **"Micro đã hoạt động trở lại."** (đúng cho cả hai nguyên nhân: hết im lặng và mở lại thiết bị) | B1, audit E-011 |

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave19.toml`, làn `U-006b`. **Được ghi:** `ui/**` (trừ `ui/node_modules`, `ui/dist`) và tệp **mới** `results/ui/u006b_*`. Mọi ràng buộc 1-8 của plan U-006a áp dụng nguyên văn (hợp đồng không đổi, không localStorage, không mạng lúc chạy, không sửa test cho qua và bảng test cũ → mới, không thư viện mới, không git).

## Việc 0 — Đọc

`CLAUDE.md` (mục 2, 4, 5, 6); plan U-006a và `results/ui/u006a_report.md`; plan này; skill iWCA (I3, I5, I6); `Settings.dc.html`, `Disconnected.dc.html`; mã: `screens/pages/settings/`, `logic/workflows/manage_settings_ui/`, `logic/workflows/export_diagnostics_ui/`, `logic/workflows/connect_engine/` (routers/services, trang `connection_status` đang bị ẩn), `screens/pages/session/`, `logic/workflows/show_subtitles/configs.ts`, `logic/workflows/check_machine_ui/`. **Chạy `npm run check` trước khi sửa và dán dòng tổng kết.**

## Việc 1 — Trang Cài đặt (như `Settings.dc.html`)

1. **Thẻ "Phụ đề":** thanh trượt cỡ chữ (R3) với nhãn % ở trên phải; nhóm nút chọn một "Màu cửa sổ phụ đề" (Theo hệ thống / Tối / Sáng) dạng `role="radiogroup"` với `role="radio"`/`aria-checked`; công tắc "Hiện câu gốc" (`role="switch"`, nhãn + dòng mô tả). Điều khiển kit mới (`Slider`, `SegmentedControl`, `Switch` hoặc chỉnh `Toggle` hiện có thành công tắc) theo I4, có test kit và dùng token.
2. **Thẻ "Xem trước":** khung mẫu hiện câu mẫu (gốc + dịch) theo cỡ chữ, màu cửa sổ và "hiện câu gốc" **đang chọn** (cập nhật tức thì khi kéo, chưa chờ lưu). Dùng `ThemeScope`/`SubtitleLine` hiện có, không dựng lại.
3. **Logic (`manage_settings_ui`):** thêm thao tác đặt cỡ chữ theo giá trị (đi qua **cùng một hàm kẹp** hiện có trong `services.ts`; test `no_engine_ranges` phải còn xanh, không thêm bản kẹp thứ hai, không thêm số 0.5/3.0 ở nơi khác). Giữ `stepFontScale` và test của nó (dùng lại ở chỗ khác hoặc dư; ghi vào "Cần Orchestrator biết" để đợt rà soát mã quyết).
4. **R2:** hàng cảnh báo đo chỉ khi `measurementMode === true`, có công tắc tắt, câu cảnh báo có sẵn (`MEASUREMENT_WARNING`).
5. Tiêu đề trang ẩn về thị giác (Q10); trạng thái lỗi/đang lưu dùng `OperationNotice` như hiện nay nhưng gọn: "Đã lưu cài đặt." là thông báo lịch sự `aria-live`, không chiếm chỗ cố định (tự mờ sau một khoảng nêu tên trong cấu hình, hoặc nằm trong dòng trạng thái nhỏ cạnh tiêu đề thẻ).
6. Cài đặt bị lỗi khi đọc: thẻ cảnh báo "Không đọc được cài đặt" + "Đọc lại" (giữ `SettingsNotice` ý cũ); điều khiển khóa.

Test: kéo thanh trượt → xem trước đổi, **chưa** có `PUT`; thả → đúng một `PUT /settings` với giá trị đã kẹp; 20 lần kéo liên tiếp + một lần thả → một `PUT`; giá trị ngoài dải bị kẹp; engine từ chối (400) → giá trị cũ trở lại và câu nói rõ; đổi màu/công tắc → lưu; R2 hiện đúng khi `measurementMode` và ẩn khi không; mọi truy vấn theo vai trò. Chuyển các ca của 19 test cũ của trang (bảng cũ → mới).

## Việc 2 — "Hỗ trợ": Lưu tệp báo lỗi một bước (R4)

1. Thẻ "Hỗ trợ" trong Cài đặt: tiêu đề "Gửi báo lỗi", một dòng mô tả, nút "Lưu tệp báo lỗi…".
2. **Câu mô tả phải đúng sự thật.** Bản thiết kế viết "Không chứa lời nói hay bản dịch." Hãy đọc `explanation.lines` của `export_diagnostics_ui`, mô tả `diagnostics_bundle`/`export_diagnostics` trong `data_schema.yaml` và `api_contract.yaml`, và quy ước 6 của `CLAUDE.md`, rồi viết câu **chỉ khẳng định điều các nguồn đó khẳng định**. Khi `measurementMode` đang bật thì gói có thể chứa chữ nhận dạng: câu phải nói điều đó (dùng chung hàng cảnh báo R2). Không chắc thì **dừng và báo**, đừng viết.
3. **Logic (`export_diagnostics_ui`):** một thao tác `exportAndSave` (tên do bạn chọn theo iWCA) gom: (cửa sổ ứng dụng) `pickSavePath` → `POST /diagnostics/export` với nơi lưu đúng như `export_request` của hợp đồng; (trình duyệt) `POST /diagnostics/export` rồi tải về từ phản hồi/đường tải đã có. **Một lần `POST` mỗi lần bấm**, ở cả hai đường. Hủy hộp thoại: im lặng, không lỗi. Mọi kết quả đi qua `ViewResult` hiện có (ok / rejected / unreachable / contract_violation) và không bao giờ hiện thông điệp thô của cầu nối.
4. Kết quả hiện ngay dưới nút: thành công = tên tệp + (cửa sổ ứng dụng) nơi đã lưu; thất bại = câu rõ + "Thử lại".
5. **Trang "Chẩn đoán" vẫn tồn tại và vẫn bị ẩn**; nó không phải sửa. Nếu logic dùng chung thay đổi mà test của trang đó vỡ, sửa test theo cùng nguyên tắc ràng buộc 3 và ghi.

Test: một bấm = một `POST` (đếm), cả hai đường, với cầu nối giả và không có cầu nối; hủy `null` không lỗi; cầu nối ném lỗi/trả `{code,…}` thành câu thân thiện; phép cắn gọi `POST` hai lần → test đỏ.

## Việc 3 — Lớp phủ mất kết nối (R5)

1. Kit: `Overlay`/hộp thoại báo (`role="alertdialog"`, `aria-modal`, `aria-labelledby`, `aria-describedby`), nền phủ mờ, thẻ giữa màn như `Disconnected.dc.html` (biểu tượng cảnh báo cam, tiêu đề "Ứng dụng đang gặp sự cố", đoạn mô tả, dòng "Đang kết nối lại…" có vòng xoay, nút chính "Thử lại ngay"). Tiêu điểm chuyển vào nút khi hiện, trả về khi tắt; phần nền phía sau bị vô hiệu (`inert`) khi lớp phủ hiện; Esc không đóng (không có gì để đóng).
2. Màn hình: `AppRoot` (hoặc `MainLayout`) đọc trạng thái kết nối qua hook có sẵn (`connect_engine` subscribe). Điều kiện hiện: **kết nối không mở sau khi đã từng mở**, hoặc mức `problem`. **Không chớp ở lúc khởi động bình thường**: trước lần mở đầu tiên chỉ hiện khi quá một khoảng nêu tên (cấu hình, mặc định ~3 s) hoặc đã là `problem`. Khi kết nối trở lại thì tự tắt.
3. "Thử lại ngay" gọi thao tác nối lại của `connect_engine` (trang `connection_status` bị ẩn đang dùng một thao tác như thế; nếu chưa có thao tác công khai ở Routers thì thêm trong workflow `connect_engine` — đây là việc của UI, **không** là hợp đồng). Nút khóa và hiện vòng xoay trong khi đang thử.
4. Bỏ `ConnectionWarning` ở trang `session` (U-006a để tạm). Cửa sổ chỉ-phụ-đề **giữ** cảnh báo gọn của nó (nó không có lớp phủ vì không có điều khiển; nhưng phải nói rõ khi mất nối: giữ hành vi hiện tại, chỉ đổi kiểu theo token).
5. Câu chữ: mô tả "Phần dịch của Live Translate đã ngừng phản hồi. Ứng dụng đang tự kết nối lại. Nếu không được, hãy đóng rồi mở lại Live Translate." — nằm trong `layer_configs.ts`/configs của `connect_engine` (UI-only), không rải trong màn hình.

Test: mở bình thường không bao giờ thấy lớp phủ; mất nối sau khi đã mở → lớp phủ + nền `inert`; nối lại → tắt, tiêu điểm trả về; `problem` ngay → hiện không chờ; bấm "Thử lại ngay" gọi đúng thao tác một lần/bấm; phép cắn: hiện lớp phủ khi chưa từng mở và chưa quá hạn → đỏ; không tắt khi nối lại → đỏ.

## Việc 4 — Câu chữ và các điểm nhỏ (open_items B1, B6)

1. **R6** `mic_recovered` ở `show_subtitles/configs.ts`; cập nhật test chứa câu cũ (ghi trong bảng cũ → mới).
2. **A1** (`check_machine_ui`): câu khi `404` đo máy nói **thiếu cái gì** theo `details` (ví dụ tên đoạn mẫu `cal_vi.wav`): "Thiếu đoạn mẫu đo máy (…)." khi có tên, không gộp "gói hoặc đoạn mẫu". Chỉ đọc `details` đã có trong hợp đồng; không có thì giữ câu chung.
3. **A3** viết hoa thống nhất tên ngôn ngữ trong các câu ("Chỉ phụ đề: Tiếng Anh") ở mọi nơi logic dựng nhãn.
4. **A5** thêm test cho nhãn "Đang ghi chữ để đo" (phiên do thẻ khác bắt đầu): có cặp phép cắn "luôn ẩn / luôn hiện" làm đỏ.
5. **Quét "thông tin dành cho nhà phát triển"** ở mọi chuỗi hiện ra trên hai trang menu và lớp phủ: không mã lỗi (`ERR_…`), không số thứ tự `seq`, không `rtf`, không đường dẫn kỹ thuật. Liệt kê trong báo cáo từng chuỗi đã sửa. Mã/chi tiết kỹ thuật vẫn nằm sau `Disclosure` đóng sẵn hoặc trong trang bị ẩn (P4: không xóa dữ liệu, chỉ không hiện ở tầng mặc định).
6. **Hoàn thiện nền:** `<title>` trang, thứ tự Tab hợp lý, mọi nút có tên truy cập, tương phản đạt (ghi bốn cặp màu của Cài đặt và lớp phủ), không thanh cuộn ngang ở 900 px.
7. Dọn **trong phạm vi phiên**: kit/màn hình đã bị thay thế hẳn (ví dụ `Select` bản cũ nếu còn mã chết, `NavTabs` nếu U-006a chưa xóa) thì xóa cùng test; **không** dọn rộng hơn (đợt rà soát mã sau sẽ làm). Liệt kê mã bạn nghĩ là dư nhưng chưa xóa trong "Cần Orchestrator biết".

## Việc 5 — Test, phép cắn, checkpoint

1. Bảng phép cắn bắt buộc (sửa tạm, chạy, hoàn lại; ghi kết quả): (a) thanh trượt lưu ở mỗi sự kiện kéo; (b) `POST` xuất hai lần; (c) lớp phủ hiện trước lần mở đầu và chưa quá hạn; (d) lớp phủ không tắt khi nối lại; (e) hàng cảnh báo đo ẩn khi `measurementMode` bật; (f) hủy hộp thoại lưu hiện lỗi đỏ; (g) bản kẹp cỡ chữ thứ hai ở nơi khác (`no_engine_ranges` đỏ). Mỗi phép làm ít nhất một test đỏ.
2. `walkthrough.yaml` của `settings` cập nhật theo I6; `walkthrough_format.test.ts` xanh.
3. Khối checkpoint ở mọi workflow/tệp bạn sửa: `last_updated_by: coding-agent@<ngày>#U006b`.

## Điểm dễ sai

1. **Lưu theo mỗi sự kiện kéo** làm ngập engine và nhấp nháy giá trị: lưu khi thả (R3).
2. **Hai lần `POST /diagnostics/export`** (B4): đúng lỗi cũ; đếm bằng test.
3. **Hủy hộp thoại không phải lỗi** (`path: null`).
4. **Chớp lớp phủ lúc khởi động**: kết nối mở lần đầu mất vài trăm ms.
5. **Câu "không chứa lời nói hay bản dịch"** có thể sai khi đo đang bật (R2, Việc 2.2).
6. **Phạm vi kẹp cỡ chữ** chỉ ở `manage_settings_ui` (`no_engine_ranges`).
7. Cầu nối `pywebview` có thể xuất hiện trễ (U-005): đọc hiện diện lúc bấm, không đóng băng lúc khởi động.

## Dừng và báo khi

Như plan U-006a, thêm: không xác minh được câu mô tả gói báo lỗi từ hợp đồng; cần trường/điểm giao tiếp mới cho nối lại hay xuất; test cũ mâu thuẫn trực tiếp với thiết kế mà không chuyển được.

## Tiêu chí hoàn tất

- `npm run check` **xanh 3 lần liên tiếp** (dán số mốc đầu phiên và 3 lần cuối); `npm run build` xanh; không URL ngoài trong `dist`.
- Bảng phép cắn (a)-(g); bảng test cũ → mới; quét chuỗi kỹ thuật (Việc 4.5).
- `check_scope --lanes-file .plans\lanes\wave19.toml check`: chỉ `ui/**` và `results/ui/u006b_*`.
- Chưa kiểm, ghi thẳng: hộp thoại lưu thật và lớp phủ khi tắt engine thật (chủ dự án kiểm tay trên bản dựng); máy ngủ/thức thật (kiểm cùng lúc: sửa E-011 + câu R6).

## Báo cáo (`results/ui/u006b_report.md`)

Như plan U-006a: kết luận một dòng; tệp tạo/sửa/xóa; bảng test cũ → mới; kết quả lệnh thật; độ tương phản; chuỗi kỹ thuật đã sửa; "Cần Orchestrator biết"; điều chưa kiểm.
