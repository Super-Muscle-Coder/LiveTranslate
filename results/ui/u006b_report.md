# Báo cáo U-006b — Cài đặt gọn, xuất báo lỗi một bước, lớp phủ mất kết nối, câu chữ

Agent: coding-agent ui · 01/11/2026 (đồng hồ máy) · nhãn `#U006b` · hợp đồng 1.2.0 **không đổi**.

## 1. Kết luận

**Xong Việc 0-5; chưa gọi là "đạt" khi chưa có audit.** `npm run check` xanh 3 lần liên tiếp (thực tế 4/4 sau lần sửa cuối), `npm run build` xanh, `dist` không có URL ngoài, 7/7 phép cắn (a)-(g) bị bắt, `check_scope` sạch. Chưa kiểm: hộp thoại lưu thật của Windows, lớp phủ khi tắt engine thật, máy ngủ/thức, WebView2, chữ 150 %, bề rộng ≥ 900 px (mục 9). Một chỗ **cần Orchestrator quyết** nằm ở mục 8.3 (câu mô tả gói báo lỗi: tôi chỉ khẳng định đúng chữ của hợp đồng, nên câu khác với bản thiết kế).

## 2. Kết quả lệnh thật

| Lệnh | Kết quả |
|---|---|
| Mốc đầu phiên `npm run check` (trước khi sửa gì) | exit 0 · **61 tệp, 1098 test** |
| `npm run check` ×3 cuối (4 lần liên tiếp sau lần sửa cuối) | exit 0 mỗi lần · **67 tệp, 1177 test** (tsc, eslint `--max-warnings 0`, check_deps, stylelint, vitest) |
| `npm run build` | xanh: `index.html` 0,45 kB, css 34,17 kB, js 391,07 kB (117,85 kB gzip) |
| Quét URL `grep -rhoE "https?://[A-Za-z0-9._/-]+" dist` | chỉ còn 4 tên miền namespace XML/SVG/MathML của React và `https://react.dev/errors/` (chuỗi báo lỗi của React, không tải gì). Không `@import`, không `data:`, `<link>/<script>` chỉ là tệp cục bộ. Giống mốc U-006a |
| `check_scope --lanes-file .plans\lanes\wave19.toml check` | `{"ok": true, "per_lane": {"U-006b": 65}, "outside_lanes": [], "forbidden": [], "ambiguous": [], "orchestrator_zone": []}` (chạy lại sau khi viết báo cáo này; 65 tệp gồm `results/ui/u006b_report.md`, mọi tệp còn lại trong `ui/**`) |

Ghi chú trung thực: giữa chừng có **một** lần chạy vitest in "Unhandled Error: window is not defined" (exit 1, 1177 test vẫn qua). Nguyên nhân: các test mức Main dựng cả ứng dụng bằng `start()` mà không gỡ cây, nên hẹn giờ "thời gian chờ trước lần mở đầu" của lớp phủ chạy sau khi môi trường test đã đóng. Sửa trong **test** (`src/tests/app_roots.ts`: bốn tệp `main_*` gỡ cây ở `afterEach`); sau đó 4/4 lần sạch. Mã sản phẩm không đổi vì lỗi này.

## 3. Tệp tạo / sửa / xóa

**Logic**
- `manage_settings_ui`: `entities.ts` (`FontControlView`, `SettingsTimingView`; `SettingsView.fontControl`, `.timing`), `configs.ts` (`fontScale.percentStep`, `timing`), `services.ts` (hàm kẹp duy nhất `within` kéo ra khỏi `steppedScale`; `setFontPercent`), `routers.ts` (`setFontPercent`).
- `export_diagnostics_ui`: `configs.ts` (`suggestedFileName`, `supportTexts`), `services.ts` (`exportAndSave`, `supportText`), `routers.ts`.
- `connect_engine`: `services.ts` (`connect` kéo ra thành hàm, thêm `retryNow`), `routers.ts` (`retryNow`).
- `check_machine_ui` (A1: `configs.ts` `missingClip`, `services.ts` `rejected`), `choose_session` (A3: `services.ts`; câu `ERR_PACK_MISSING` bỏ "nhập gói còn thiếu"), `show_subtitles` (R6: `configs.ts`).

**Kit (mới)**: `Slider`, `SegmentedControl`, `Switch`, `AlertDialog` (mỗi cái `.tsx` + `.module.css`); `AppShell` thêm `inert`; `tokens.css` thêm token công tắc/thanh trượt/lớp phủ/bóng hộp và màu tắt công tắc; `index.ts`.
**Kit (xóa)**: `Toggle/` (bị `Switch` thay hẳn; không nơi nào còn dùng).

**Màn hình**: `pages/settings/{SettingsPage.tsx (viết lại), use_settings.ts (viết lại), SupportCard.tsx, use_support.ts, walkthrough.yaml}`; `use_connection_lost.ts`; `app_root.tsx`, `layouts/main_layout/MainLayout.tsx`, `layer_settings.ts`; `pages/session/SessionPage.tsx` (bỏ `ConnectionWarning`).
**Cấu hình / Main**: `configs/layer_configs.ts` (`connectionLost`), `main.tsx` (đưa xuống `AppRoot`).
**Test mới**: `kit_components_u006b` (20), `connection_lost` (9), `settings/support` (11), `export_and_save` (12), `retry_now` (5), `technical_strings` (4), `slider_support.ts`, `app_roots.ts`; thêm ca vào `changes.test` (setFontPercent ×5), `machine.test` (A1), `choose_session/services.test`, `show_subtitles.test`, `session/page.test` (A5 ×2), `main_u003` (R2 ×2).
**Khối checkpoint** `last_updated_by: coding-agent@2026-11-01#U006b` ở: `kit/index.ts`, `main.tsx`, `manage_settings_ui`, `export_diagnostics_ui`, `connect_engine`, `check_machine_ui`, `choose_session`, `show_subtitles` (services); mỗi nơi có EXPERIENCES/EVIDENCE hoặc NOTES.

## 4. Quyết định R1-R6 — chỗ làm

R1 ba thẻ "Phụ đề", "Xem trước", "Hỗ trợ"; bỏ công tắc thuật ngữ, công tắc đo, ba nút cỡ chữ. R2 hàng cảnh báo "Đang ghi chữ để đo" + công tắc tắt, chỉ khi `measurementMode === true`; trang **không** còn cách bật (hộp xác nhận "Bật chế độ đo?" và `askingMeasurement` bỏ vì không còn lối vào). R3 thanh trượt: `fontControl` (min/max/step bằng %) do logic dựng từ `fontScaleRange` × `percentScale`; kéo → chỉ xem trước; thả → một `PUT`; phím → lưu sau `timing.sliderCommitMs` = 600 ms; lưu chồng thì xếp hàng, chỉ giữ giá trị mới nhất. R4 `exportAndSave` một `POST` mỗi lần bấm ở cả hai đường. R5 `AlertDialog` ở `AppRoot`, nền `inert`. R6 "Micro đã hoạt động trở lại."

## 5. Bảng test cũ → mới

| Test cũ | Test mới | Lý do |
|---|---|---|
| `settings/page.test` — mở trang ok: dòng "Cỡ chữ phụ đề: 100%", ba nút, ô chủ đề, công tắc nguồn, chế độ đo kèm cảnh báo, xem thử | "ok: thanh trượt, nhóm chọn màu, công tắc câu gốc, xem thử, thẻ Hỗ trợ" + "thanh trượt lấy dải từ logic" + "không nút nhỏ hơn/lớn hơn/mặc định, không công tắc thuật ngữ/đo" | R1 |
| "offers exactly the switches (source line, glossary, measurement mode)" | "chỉ một công tắc (Hiện câu gốc)" | R1: bỏ hai công tắc khỏi màn |
| preview aria-hidden | cùng ca | Chuyển |
| load rejected / contract_violation: "câu, không điều khiển" ; unreachable: câu + "Đọc cài đặt lại" | 3 ca `it.each` + "Đọc lại": thẻ cảnh báo "Không đọc được cài đặt" + câu + "Đọc lại"; không điều khiển | Việc 1.6 |
| "Lớn hơn" một bước; "Nhỏ hơn"/"Mặc định" | kéo (không PUT), thả (một PUT), 20 lần kéo + 1 thả = 1 PUT, thả không dịch = không PUT, bàn phím (đồng hồ giả 599/600 ms), blur lưu, xếp hàng | R3. Ba nút bỏ có chủ ý |
| "engine từ chối cỡ chữ (400)" | cùng ý với thanh trượt (giá trị cũ trở lại, không "Đã lưu") | Chuyển |
| theme (select) / source line / 3 kiểu lỗi khi đổi / "mọi điều khiển khóa khi đang lưu" | cùng ca với nhóm chọn `radio` + công tắc `switch` (thêm ca mũi tên) | Điều khiển mới; không nới |
| "Đã lưu cài đặt." cố định | trạng thái lịch sự `role=status`, tự mờ sau 3000 ms (đồng hồ giả 2999/3000), vùng vẫn còn | Việc 1.5 |
| P8: bật chế độ đo hỏi trước (4 ca) | R2: bật → cảnh báo + công tắc tắt (một lần gọi `false`, không hộp hỏi), tắt → không có hàng, thẻ Hỗ trợ đổi câu | **Bỏ có chủ ý**: trang không còn bật được chế độ ghi chữ |
| H3: nút dừng ở dải (2 ca) | thay bằng ca dải do logic cấp + test logic `fontControl` | **Bỏ có chủ ý** (không còn nút) |
| H5: công tắc thuật ngữ (2 ca) | — (có kiểm "không có công tắc thuật ngữ") | **Bỏ có chủ ý** (R1). Logic `setGlossaryEnabled` còn nguyên |
| `services_routers.test` load → `toEqual(view)` | thêm `fontControl`, `timing` | View có hai trường mới |
| `session/page.test` "connection: không mở thì cảnh báo trên cùng" | "không thêm cảnh báo vào trang" (lớp phủ nói thay) + test lớp phủ ở `connection_lost` | **Bỏ có chủ ý** (Việc 3.4) |
| `hidden_pages` — Cài đặt: `findByText('Cỡ chữ phụ đề: 100%')` | `findByRole('slider', 'Cỡ chữ')` | Truy vấn |
| `main_u003` "Lớn hơn gửi đủ chín trường…" | kéo (chưa PUT) + thả (đúng một PUT, đủ chín trường, 1.1) rồi bảng phụ đề dùng 1.1 | Chuyển theo R3 |
| `main_u003` "chế độ đo hỏi trước khi bật" | 2 ca R2 (tắt: không công tắc; bật: cảnh báo + công tắc, tắt bằng một `PUT`) | Bỏ có chủ ý như trên |
| `main_u004` D1 "bấm Lớn hơn" | kéo+thả 110; vẫn khẳng định không có '110' trong console | Chuyển |
| `kit_components_u003` — Toggle (2 ca) | `kit_components_u006b` — Switch (3 ca: nhãn+mô tả, bấm báo giá trị ngược lại, khóa) | `Toggle` bị `Switch` thay hẳn, xóa cùng test |
| `show_subtitles.test` mic_recovered chỉ kiểm mức | thêm kiểm câu "Micro đã hoạt động trở lại." | R6 (khẳng định thêm) |
| `main_boot/u003/u004/u005` `start()` | `startTracked` + `unmountApps()` ở `afterEach` | Hạ tầng test (mục 2) |

Không test nào được nới điều khẳng định; mọi ca bỏ đều ghi "bỏ có chủ ý" với lý do.

## 6. Phép cắn (sửa tạm → chạy → hoàn lại, kiểm hoàn lại bằng so sánh nguyên văn)

| | Sửa tạm | Kết quả (chạy các tệp test liên quan) |
|---|---|---|
| (a) | `Slider`: gọi `onCommit` ở mỗi sự kiện kéo | **Bắt**: 9 test đỏ (kit "chỉ xem trước và không lưu", "thả lưu một lần", bàn phím, …, và trang Cài đặt) |
| (b) | `exportAndSave` (đường trình duyệt) `POST` hai lần | **Bắt**: 2 đỏ ("ONE export", "two presses are two exports") |
| (c) | lớp phủ hiện cả trước lần mở đầu và chưa quá hạn | **Bắt**: 2 đỏ |
| (d) | lớp phủ không tắt khi nối lại | **Bắt**: 3 đỏ (gồm "tự tắt khi nối lại, tiêu điểm trả về") |
| (e) | hàng cảnh báo đo ẩn khi `measurementMode` bật (đảo điều kiện) | **Bắt**: 5 đỏ (trang + Main) |
| (f) | hủy hộp thoại lưu trả lỗi | **Bắt**: 1 đỏ ("closing the dialog is not an error") |
| (g) | bản kẹp cỡ chữ thứ hai + số 0.5/3.0 trong `SettingsPage` | **Bắt**: 2 đỏ (`no_engine_ranges`: số 0.5/3.0 ngoài configs; kẹp ngoài services) |

## 7. Quét chuỗi kỹ thuật (Việc 4.5) và các điểm nhỏ

Test `technical_strings` (4 ca) quét: (1) mọi câu trong cấu hình lớp và của các workflow hai trang menu (lỗi, thông báo, lời khuyên, kết nối, lớp phủ, câu hỗ trợ) tìm `ERR_…`, `seq`, `rtf`, đường dẫn ổ đĩa/UNC, đuôi `.wav|.json|.zip|.log|.onnx`; (2) văn bản nhìn thấy của trang Mở phiên và Cài đặt sau các lỗi có `details` đầy chữ kỹ thuật (đã bỏ nội dung `<details>` đóng): không còn. Mã và chi tiết còn nằm sau `Disclosure` "Chi tiết kỹ thuật" **đóng sẵn** (có ca kiểm `open === false`).

Chuỗi đã sửa: `choose_session` `ERR_PACK_MISSING` "…hoặc nhập gói còn thiếu" → "…Hãy chọn chiều khác." (không dẫn tới trang bị ẩn). Không tìm thấy chuỗi nào khác có mã/seq/rtf/đường dẫn ở tầng mặc định (có hai nơi U-006a đã sửa). Lớp phủ: chữ lấy từ `LAYER_CONFIGS.connectionLost`, không có chuỗi kỹ thuật (có ca kiểm, kể cả khi `statusMessage` đầy chữ kỹ thuật).

Các điểm khác: A1 `check_machine_ui` — khi 404 đo máy kèm `details` là tên tệp thường (hoặc đuôi đường dẫn), câu là "Thiếu đoạn mẫu đo máy (cal_vi.wav)." (chỉ tên tệp, không thư mục); `details` khác thì giữ câu chung. A3 — "Chỉ phụ đề: Tiếng Anh" (bỏ `toLocaleLowerCase`). A5 — hai ca mới cho nhãn "Đang ghi chữ để đo" với phiên do cửa sổ khác bắt đầu (một cặp "luôn ẩn"/"luôn hiện" đều làm đỏ). `<title>` giữ "Live Translate"; thứ tự Tab theo thứ tự DOM (thanh trái → trang), `Slider/SegmentedControl/Switch` đều có tên truy cập.

## 8. Cần Orchestrator biết

1. **`retryNow` là việc mới của UI trong `connect_engine`** (không đụng hợp đồng): khi đang chờ lượt tự thử lại thì hủy chờ và mở ngay; khi `idle/failed` thì nối lại từ đầu; đang thử hay đang mở thì không làm gì. Lớp phủ không có vòng xoay khi nối đã bỏ cuộc (`failed`), vì khi đó không còn "tự kết nối lại"; câu mô tả vẫn nói "đang tự kết nối lại" (lấy nguyên văn của bạn). Nếu token bị từ chối (`unauthorized`), "Thử lại ngay" sẽ thất bại lặp lại: chỉ đóng và mở lại ứng dụng mới sửa được.
2. **Mã dư sau đợt này** (chưa xóa, để đợt rà soát mã quyết): `stepFontScale`/`setFontScale`/`FontScaleAction` và `canSmaller/canLarger` của `SettingsView` (giữ theo plan, test còn); `setGlossaryEnabled`, `setMeasurementMode(true)` ở logic (không còn lối vào từ giao diện); `createBundle`/`download`/`explanation` của `export_diagnostics_ui` và trang `diagnostics`, `connection_status` (trang ẩn); `OperationNotice` giữ `okMessage`; `Select` bản `label` hiện (trang ẩn dùng).
3. **Câu mô tả gói báo lỗi (Việc 2.2).** Hợp đồng (`data_schema` workflow `export_diagnostics`): "không âm thanh, không chữ nếu phiên không ở chế độ đo". Tôi viết đúng ý đó, **không** khẳng định "Không chứa lời nói hay bản dịch" như bản thiết kế. Bình thường: "…Không có âm thanh; lời nói và bản dịch chỉ có nếu phiên đã bật chế độ ghi chữ."; khi `measurementMode` bật: "…Không có âm thanh, nhưng chế độ ghi chữ đang bật nên tệp có thể chứa lời nói và bản dịch." (và hàng cảnh báo R2 đang hiện). Lưu ý: gói có thể chứa nhật ký của **phiên cũ** đã ghi chữ dù hiện tại đã tắt; câu "chỉ có nếu phiên đã bật chế độ ghi chữ" đúng cả trường hợp đó, nên tôi giữ dạng này. Nếu bạn muốn câu ngắn như thiết kế, cần engine bảo đảm xóa chữ khỏi gói (hợp đồng chưa nói). **Ngoài ra**, dòng `explanation.noText` của trang Chẩn đoán (ẩn) viết "engine đã xóa chúng khi đóng gói": hợp đồng không nói vậy; tôi **không** sửa (trang ẩn, ngoài phạm vi), chỉ báo.
4. **Tên tệp gợi ý** trong hộp thoại lưu là `livetranslate-diagnostics.zip` (cấu hình), vì một lần bấm chưa có gói để lấy tên. Khác tên engine tự đặt (`diagnostics-<thời điểm>.zip`) ở đường trình duyệt; không ảnh hưởng chức năng.
5. **Màu công tắc tắt** `#3A404C` (theo bản thiết kế `switchBg`), tương phản với nền thẻ chỉ ~1,7 : 1 (dưới 3 : 1 của đồ họa); trạng thái còn được cho bởi vị trí núm trắng và `aria-checked`. Nếu cần đạt 3 : 1 cho đồ họa, phải sáng hơn và lệch khỏi thiết kế.
6. **Khung xem trước ở cỡ chữ lớn** (ví dụ 240 %): trong bản xem tạm ở khung 800×600 chữ dài xuống nhiều dòng và bị cắt ở đáy khung; chưa chỉnh (cần thiết kế quyết khung cuộn hay cao tự do).
7. Cửa sổ chỉ-phụ-đề **giữ** `ConnectionWarning` (đổi kiểu theo token như U-006a); không có lớp phủ ở đó (có ca kiểm).
8. Các câu "Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra." (4 nơi) và nhiều câu có từ "engine" còn ở tầng mặc định: không nằm trong danh sách kỹ thuật của plan (không mã/seq/rtf/đường dẫn) nên tôi **không đổi**; nên cân nhắc ở đợt chuốt câu chữ.

### Độ tương phản (tính tay từ giá trị token)

| Cặp | Tỉ số |
|---|---|
| chữ chính `#F4F5F7` / thẻ `#171A20` (nhãn Cài đặt, câu trong lớp phủ) | 16,0 : 1 |
| chữ mô tả `#A9B0BC` / thẻ `#171A20` | 8,0 : 1 |
| đoạn đang chọn `#FFFFFF` / `#22304A` ; đoạn chưa chọn `#A9B0BC` / `#0F1115` | 13,2 : 1 ; 8,7 : 1 |
| tiêu đề cảnh báo `#FFB074` / nền lớp phủ `#171A20` ; thân cảnh báo `#E3D3C4` / `#2A1F15` | 9,7 : 1 ; 11,0 : 1 |
| nút lớp phủ `#0B1324` / `#5B9BFF` ; nút đang bận `#A9B0BC` / `#22304A` | 6,7 : 1 ; 6,1 : 1 |
| (đồ họa) công tắc bật `#5B9BFF` / thẻ ; công tắc tắt `#3A404C` / thẻ | 6,3 : 1 ; ~1,7 : 1 (xem 8.5) |

## 9. Chưa kiểm (ghi thẳng)

- **Hộp thoại lưu thật của Windows** (cửa sổ pywebview): test dùng cầu nối giả; chủ dự án kiểm tay trên bản dựng.
- **Lớp phủ khi tắt engine thật** và khi engine tự dừng 1001: test dùng `connectEngine` giả và lớp logic với socket giả; chưa chạy với engine thật.
- **Máy ngủ/thức thật** (kiểm cùng sửa E-011 + câu R6).
- **WebView2, Windows 10, chữ trình duyệt 150 %, bề rộng ≥ 900 px / không thanh cuộn ngang ở 900 px**: tôi chỉ nhìn bản xem tạm (vite dev, Routers giả, đã xóa `_preview/`) trong khung trình duyệt của ứng dụng cỡ 800×600: Cài đặt có ba thẻ xếp hàng, không thanh cuộn ngang ở khung đó; kéo thanh trượt thật bằng chuột ra đúng **một** lần lưu cho cả lần kéo, xem trước đổi theo tay; lớp phủ nằm giữa, nền mờ. Orchestrator chụp ở 900/1280/1920.
- Cuộn mượt/`requestAnimationFrame` trong trình duyệt thật vẫn như ghi ở báo cáo U-006a.
