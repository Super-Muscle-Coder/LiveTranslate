# Plan phiên U-004 — ui (kiểm tra máy, chẩn đoán, thông báo lỗi dễ hiểu, quyền micro; đưa ui lên hợp đồng 1.2.0)

Mã roadmap: U-004 · Soạn: Orchestrator, 26/10/2026 · **Bản 1.1** (26/10, rà sau audit U-003: thêm H6, H7 và bảng "Dọn U-003") · Trạng thái: chính thức, mở khi hợp đồng 1.2.0 đã duyệt và nằm ở `.contracts/`.

**Căn cứ:**
- Hợp đồng **1.2.0**:
  - `inspect_hardware` (`GET /machine/hardware`), `assess_machine` (`GET /machine/profile`, `POST /machine/assess` có nhãn 422 mới, `PUT /machine/tier`);
  - `export_diagnostics` (`POST /diagnostics/export`, `GET /diagnostics/download`);
  - `inspect_audio_input` (`POST /audio/probe`);
  - kiểu `hardware_report`, `machine_profile`, `tier_name`, `advice_code`, `tier_choice`, `assessment_request`, `diagnostic_bundle`, `bundle_ref`, `mic_probe_result`, `error_body`, `error_codes`;
  - `notice_code` (thêm `session_stopped`); `session_started.log_text` (mới);
  - nhãn 409 mới của `POST /packs/upload` (gói đang dùng);
  - `shared_values.subtitle_font_scale_range`, `shared_values.subtitle_stream_close_codes`;
  - khuôn `websocket` và `http_download`; luật fragment.
- `.plans/contract_1_2/decisions.md` mục 2 (mục 2, 10, 11, 13, 16, 17).
- Skill iWCA (`i3`-`i6`); `ui/docs/i1_decomposition.md` (đã dự trù trang `machine_check` và `diagnostics`, workflow `export_diagnostics_ui`).
- `engine/README_dev.md`: "Chế độ web", "Máy và hiệu chuẩn", "Chẩn đoán". **Đọc bản mới sau khi E-009b xong**; trước đó đọc bản hiện có và theo hợp đồng.
- `CLAUDE.md`: quy ước 4, 6, 12, 13, 14; điều cấm 3, 13.

## Bối cảnh và phạm vi

U-001..U-003 làm xong phụ đề, chuẩn bị phiên, cửa sổ chỉ phụ đề, gói, giấy phép, cài đặt, thuật ngữ. Phiên này làm phần **độ bền với người dùng**:
- trang kiểm tra máy đầy đủ;
- trang chẩn đoán;
- một bộ thông báo lỗi dễ hiểu dùng chung;
- hướng dẫn khi micro bị tắt quyền.

Phiên này cũng đưa ui lên hợp đồng 1.2.0. Ngay khi 1.2.0 vào `.contracts/`, test đối chiếu của ui đỏ (ví dụ danh sách `notice_code` có thêm `session_stopped`), nên phần này làm **trước tiên**.

| Workflow / trang | Làm |
|---|---|
| Đồng bộ 1.2.0 (nhiều workflow) | `session_stopped`; 422 khi kiểm tra máy; dải cỡ chữ; mã đóng WebSocket; công tắc `glossary_enabled` |
| `check_machine_ui` (mở rộng từ U-002) | Đọc phần cứng và hồ sơ; đo lại; chọn mức bằng tay; lời khuyên |
| `export_diagnostics_ui` (mới) | Tạo gói chẩn đoán, tải về |
| Bộ thông báo lỗi (logic dùng chung, theo iWCA) | Một câu tiếng Việt cho mỗi mã lỗi của hợp đồng, ghi đè theo từng điểm khi cần |
| Trang `machine_check`, `diagnostics` (mới) | Theo `i1_decomposition.md` |
| Hướng dẫn quyền micro (trang `session_setup` và thông báo phụ đề) | Khi thử micro ra `digital_silence`/`open_failed`, hoặc khi có `mic_silent` |

**Không làm:**
- `native_dialogs` (U-005);
- bất kỳ trang hay nhánh nào theo tình huống (điều cấm 13);
- xin quyền micro của **trình duyệt**: engine thu âm, không phải trang, nên **không** gọi `getUserMedia`.

## Làn và phạm vi ghi

- **Cấu hình làn:** `.plans/lanes/wave8.toml`. Ba làn chạy song song:
  - **U-004** (làn này);
  - **E-009b** (`engine/**`): engine lên 1.2.0;
  - **B-004** (`bench/**`).
  Không đọc, không sửa thư mục của hai làn kia.
- **Được ghi:** `ui/**`. Không đưa `node_modules/`, `dist/` vào git.
- **Không** đọc `engine/workflows/**`.
- **Engine thật trong lúc E-009b đang chạy:** engine trên đĩa có thể đang sửa dở. Phần dùng hành vi 1.2.0 thì test bằng adapter giả. Chạy với engine thật chỉ theo Việc 6.
- **L10:** chỉ dừng tiến trình theo PID do chính bạn khởi động.

## Ràng buộc

- **Quy ước 4:** hình dạng chặt hai chiều. Mọi giá trị lấy từ hợp đồng (bốn mã đóng, dải cỡ chữ, `tier_name`, `advice_code`, `notice_code`, `error_codes`) nằm trong Configs, kèm test đối chiếu YAML như các workflow trước.
- **Điều cấm 3:** không chép ngưỡng của Bảng 7.2 hay ngưỡng nội bộ của engine (mức máy, thời gian đo) vào giao diện. Giao diện hiện số đo engine trả, không tự xếp hạng.
- **Quy ước 6 và token:** không chữ nào ra console. URL tải chẩn đoán có token trong query (khuôn `http_download`): chỉ dựng ngay trong Adapters lúc tải, không lưu vào state, DOM hay nhật ký.
- **Quy ước 12:** không `localStorage`/`indexedDB`.
- **Tiếp cận:** trang kiểm tra máy đọc được bằng trình đọc màn hình (bảng có tiêu đề, trạng thái đo qua `aria-live`); hộp xác nhận "Đo lại máy" có tiêu điểm đúng.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2.
2. Skill iWCA đầy đủ.
3. Hợp đồng 1.2.0: changelog v1.2.0, rồi các mục ở "Căn cứ". `.plans/contract_1_2/decisions.md` mục 2.
4. `ui/docs/i1_decomposition.md` và các khối checkpoint của `ui/src`, đặc biệt `connect_engine`, `check_machine_ui`, `show_subtitles`, `choose_session`, `manage_settings_ui`.
5. `engine/README_dev.md` (xem "Căn cứ").

## Việc 1 — Quyết định của plan

### H. Đồng bộ 1.2.0 (làm trước)

| # | Điểm | Quyết định |
|---|---|---|
| H1 | `session_stopped` | Thêm vào bảng thông báo: mức `info`, câu "Phiên dịch đã dừng.", tác động giống `source_ended`: phiên của giao diện về trạng thái không chạy, các dòng cuối giữ nguyên trên màn hình. Mọi thẻ đang mở (cả cửa sổ chỉ phụ đề) phải đổi trạng thái **ngay** khi nhận, không chờ lần đọc lại 30 s. Giữ lần đọc lại 30 s làm dự phòng |
| H2 | 422 khi kiểm tra máy | `POST /machine/assess` 422 (`ERR_PACK_INVALID`): "Đoạn mẫu dùng để đo máy không dùng được." 404 (`ERR_PACK_MISSING`): "Thiếu gói ngôn ngữ hoặc đoạn mẫu dùng để đo máy." Cả hai hiện `details` trong mục "Chi tiết kỹ thuật". **Không** phân tích chuỗi `details` để chọn câu (nó không có cấu trúc). Đường khởi động của U-002 (`ensureProfile`) cũng dùng hai câu này thay cho "lỗi nội bộ" |
| H3 | Dải cỡ chữ | Configs chép `subtitle_font_scale_range` (0,5-3,0), có test đối chiếu YAML. Nút "Nhỏ hơn"/"Lớn hơn" của U-003 kẹp vào dải: tới biên thì nút tắt. Engine vẫn là bên kiểm cuối (400 giữ nguyên cách xử lý của U-003). Thay cho lệnh cấm "không chép dải" của U-003 P7, vì giờ dải đã ở hợp đồng |
| H4 | Mã đóng WebSocket | Configs chép `subtitle_stream_close_codes`, có test đối chiếu YAML. Cách xử lý ở `connect_engine`: xem bảng W |
| H6 | `session_started.log_text` | Nhãn "Đang ghi chữ để đo" lấy từ `log_text` của phiên hiện hành (`POST /session/start` và `GET /session/current`), không còn đoán theo `measurement_mode`. Cửa sổ chỉ phụ đề cũng hiện nhãn này. Bỏ cờ `recordsText` ước đoán của U-003 |
| H7 | 409 khi tải gói lên | `POST /packs/upload` 409: "Gói này đang được dùng trong phiên dịch. Dừng phiên rồi thử lại." (giống câu 409 của gỡ gói ở U-003) |
| H5 | `glossary_enabled` | Hiện công tắc "Dùng bảng thuật ngữ khi dịch" ở trang Cài đặt, kèm dòng "Áp dụng từ phiên dịch sau". Trang Thuật ngữ có một dòng nhắc khi công tắc đang tắt. `PUT /settings` vẫn gửi đủ 9 khóa |

### Dọn U-003 (từ audit)

Orchestrator chạy 22 phép cắn trên mã U-003, cộng 3 biến thể qua mặt `tsc`/`eslint`. Tất cả bị bắt, trừ một. Cộng với kết quả chạy thật trong Chromium, có bốn việc:

| # | Phát hiện | Việc |
|---|---|---|
| D1 | Ghi thuật ngữ người dùng nhập ra console bằng một lối truy cập `console` qua mặt luật lint: **không test nào đỏ**. Test console hiện có chỉ tìm token | Một test đi qua trang Thuật ngữ và trang Cài đặt (thêm dòng, lưu, đổi cỡ chữ) với mọi phương thức `console` bị theo dõi, rồi khẳng định không thuật ngữ, cách dịch hay giá trị cài đặt nào xuất hiện. Viết test đỏ trước bằng cách tự cài một dòng ghi |
| D2 | `logic/shared/tests/no_engine_ranges.test.ts` cấm số 0,5/3,0 và mọi phép kẹp cỡ chữ. Đúng với 1.1.0, nhưng **trái** với H3 | Đặc tả đổi vì hợp đồng 1.2.0 (ngoại lệ có chủ đích của điều cấm 11, ghi NOTES): dải cỡ chữ **được** có, nhưng **chỉ** trong `manage_settings_ui/configs.ts`, đúng bằng `shared_values.subtitle_font_scale_range` (test đối chiếu YAML). Sửa test thành: không file logic/màn hình nào khác chứa 0,5/3,0 hay kẹp cỡ chữ; chỗ kẹp duy nhất đọc từ Configs. Giữ nguyên các lệnh cấm còn lại (cỡ tệp tải lên, số dòng thuật ngữ) |
| D3 | Đọc lại cài đặt khi thẻ hiện lại (P9 của U-003) có test, nhưng không kiểm được trong Chromium không cửa sổ (hai thẻ luôn ở trạng thái `visible`) | Thêm vào Việc 6: hai thẻ trong Edge, đổi cỡ chữ ở thẻ A, chuyển sang thẻ B (cửa sổ chỉ phụ đề): cỡ chữ đổi theo |
| D4 | Nhãn "Đang ghi chữ để đo" là ước đoán sau khi tải lại trang (U-003 tự khai) | H6 |

### W. Mã đóng WebSocket (`connect_engine`)

| Mã (tên trong hợp đồng) | Xử lý |
|---|---|
| `replaced` (1000) | Kết nối của thẻ này bị một kết nối mới **cùng `client_id`** thay (ví dụ thẻ nhân bản chép cả `sessionStorage`). Tạo `client_id` mới, nối lại ngay **một lần**. Bị thay lần nữa trong 10 s [UI-ONLY]: dừng, hiện "Một cửa sổ khác đang dùng cùng kết nối" kèm nút "Kết nối lại". Đóng của một socket cũ mà thẻ đã bỏ thì bỏ qua (kiểm theo thế hệ, như đã có) |
| `engine_stopping` (1001) | Hiện "Engine đã tắt." Thử nối lại theo nhịp lùi dần đã có, tối đa 5 lần [UI-ONLY], rồi dừng và hiện hướng dẫn mở lại ứng dụng (engine mở lại sẽ có cổng mới, nên trang này không tự tìm được) |
| `message_too_big` (1009) | Lỗi của chính giao diện: ghi một dòng vi phạm hợp đồng (không chữ), nối lại |
| `try_later` (1013) | Nối lại theo nhịp lùi dần (hành vi đã có). Khóa bằng test. **Lưu ý (27/10, sau E-009b):** engine chỉ đóng 1013 khi gửi quá chậm; khi đã đủ số kết nối tối đa, engine từ chối **trước bắt tay** (HTTP 403, giống sai token), không phải 1013 như chú thích hợp đồng ghi. Giao diện không phân biệt được hai trường hợp 403, nên giữ cách xử lý "không kết nối được" hiện có; không viết nhánh riêng cho "đủ kết nối" |
| Mã khác (1006…) | Mất kết nối: hành vi đã có |

Sai token/Host/Origin lúc mở là HTTP 403 trước bắt tay. Trình duyệt không thấy mã này, nên giữ cách xử lý hiện tại (không kết nối được).

### M. Trang kiểm tra máy (`check_machine_ui`, trang `machine_check`)

| # | Điểm | Quyết định |
|---|---|---|
| M1 | Dữ liệu | `GET /machine/hardware` và `GET /machine/profile` khi mở trang. 404 hồ sơ → "Chưa đo máy" kèm nút "Đo máy". Không tự đo khi mở trang này: việc đó vẫn do đường khởi động của U-002 làm |
| M2 | Mức máy | Ba `tier_name` thành chữ: "Dưới mức tối thiểu: máy có thể không theo kịp lời nói", "Mức tối thiểu", "Mức khuyến nghị". Cộng nguồn: "theo lần đo lúc <giờ địa phương>" hoặc "chọn bằng tay" |
| M3 | Số đo | Ba số của `measurements`, mỗi số một câu giải thích: thời gian chốt câu, thời gian dịch một câu, hệ số nhận dạng (dưới 1 là theo kịp). **Không** hiện ngưỡng, không tự tô màu đạt/không đạt (điều cấm 3). `measurements` null → "Chưa có số đo" |
| M4 | Phần cứng | Bảng các trường của `hardware_report` có đơn vị. `ram_stick_count` null → "không đọc được"; `webview2_version` null → "không có (chế độ web không cần)"; `power_source`; `cpu_has_avx2` |
| M5 | Lời khuyên | Bốn `advice_code` thành câu có việc cần làm (ví dụ `add_second_ram_stick`: "Máy đang dùng một thanh RAM. Lắp thêm một thanh cùng loại để RAM chạy kênh đôi sẽ dịch nhanh hơn."). Có test đối chiếu YAML |
| M6 | Đo lại | Nút "Đo lại máy" → hộp xác nhận ("Mất khoảng 20-60 giây, máy sẽ bận trong lúc đo.") → `POST /machine/assess {"force_recalibration": true}`, hạn chờ 180 s, trạng thái qua `aria-live`. Tắt nút khi đang có phiên (trạng thái từ `connect_engine`); vẫn xử lý 409: "Đang có phiên dịch hoặc đang đo. Dừng phiên rồi thử lại." 404, 422: câu của H2. Đường khởi động của U-002 vẫn gửi `false` (khóa D2 của U-003 giữ nguyên) |
| M7 | Chọn mức bằng tay | Danh sách ba mức cộng "Tự động (theo lần đo)" = `tier: null`, gửi `PUT /machine/tier`. Thành công khi đang có phiên: thêm dòng "Áp dụng từ phiên dịch sau". 409: câu của M6 |
| M8 | Đồng bộ | Đo lại hay chọn mức xong thì phát "hồ sơ máy đã đổi" qua tài nguyên do Main trao, để phần hiện mức máy ở trang Chuẩn bị phiên cập nhật. Không import chéo workflow (R2) |

### G. Trang chẩn đoán (`export_diagnostics_ui`, trang `diagnostics`)

| # | Điểm | Quyết định |
|---|---|---|
| G1 | Giải thích | Gói gồm nhật ký và cài đặt; **không có âm thanh**; nhật ký trong gói không có chữ nhận dạng hay bản dịch (engine xóa khi đóng gói: README "Chẩn đoán"). Gói nằm trên máy này cho tới khi người dùng tự gửi đi |
| G2 | Tạo gói | `POST /diagnostics/export {"target_path": null}` → hiện tên tệp (phần cuối của `zip_path`, không hiện đường dẫn đầy đủ), kích thước đọc được (KB/MB), số tệp. 400: câu chung |
| G3 | Tải về | Adapters gọi `GET /diagnostics/download?file_name=<tên>&token=<token>` bằng `fetch`, nhận `Blob`, tạo URL đối tượng, bấm một thẻ `<a download>` tạm, rồi thu hồi URL. Không dùng thẻ `<a href>` trỏ thẳng tới engine: nếu engine trả lỗi, trình duyệt sẽ lưu thân lỗi JSON thành tệp. 404: "Gói này không còn (engine chỉ giữ 5 gói mới nhất). Tạo gói mới." `file_name` lấy đúng tên engine trả, không tự dựng |

### L. Quyền micro

| # | Điểm | Quyết định |
|---|---|---|
| L1 | Khi nào hiện | Thử micro ra `digital_silence` hoặc `open_failed`, hoặc có thông báo `mic_silent` trong phiên |
| L2 | Nội dung | Engine là ứng dụng trên máy, nên cần bật **"Cho phép ứng dụng máy tính truy cập micro"** trong Windows. Các bước: Cài đặt → Quyền riêng tư và bảo mật → Micro. Có một liên kết `ms-settings:privacy-microphone`; trình duyệt sẽ hỏi trước khi mở Cài đặt. Kèm dòng "Quyền micro của trình duyệt không liên quan". Không gọi `getUserMedia`; thêm luật lint hoặc test tìm chuỗi đó trong `ui/src` |
| L3 | Thử micro | Dòng nhắc cố định cạnh nút "Thử micro": "Hãy nói bình thường trong lúc thử" (U-002: im lặng khi thử vẫn có thể ra `ok`). `low_quality_bluetooth_suspected` → câu khuyên dùng micro có dây hoặc micro của máy |

### E. Bộ thông báo lỗi

| # | Điểm | Quyết định |
|---|---|---|
| E1 | Bảng chung | Một bảng trong logic dùng chung: mỗi mã của `error_codes` (11 mã) một câu tiếng Việt, có test đối chiếu YAML (thiếu hay thừa mã là đỏ). Ghi đè theo từng điểm giao tiếp khi nghĩa cụ thể hơn (H2, M6, G3). Mất kết nối, hết hạn chờ, vi phạm hợp đồng: ba câu riêng |
| E2 | Trình bày | Câu dễ hiểu ở trên. Mã và `details` nằm trong mục "Chi tiết kỹ thuật" đóng sẵn |
| E3 | Áp dụng | Các trang đã có dùng bảng này thay cho câu viết rời, **chỉ** ở chỗ đang hiện lỗi. Không đổi luồng |

## Việc 2 — Nhóm H và W

Làm H1-H7 và bảng W trước tiên, rồi D1-D2; `npm run check` phải xanh với hợp đồng 1.2.0 trước khi sang việc khác.

Test:
- `session_stopped` đổi trạng thái ngay ở hai giao diện cùng nhận (giả);
- 422 và 404 khi khởi động;
- kẹp dải cỡ chữ ở hai biên;
- từng mã đóng;
- `client_id` mới sau `replaced`;
- dừng sau lần bị thay thứ hai trong 10 s;
- dừng sau 5 lần với `engine_stopping`.

## Việc 3 — Nhóm M và G

Làm đủ năm lớp cho `export_diagnostics_ui`; mở rộng `check_machine_ui`, không viết lại.

Test:
- mọi nhánh M1-M8, G2-G3;
- thân của `assess` từ trang này là `true`, từ đường khởi động là `false`;
- không token trong state, DOM, console;
- tải về lỗi không tạo tệp.

## Việc 4 — Nhóm L và E

Test:
- bảng lỗi khớp YAML;
- `getUserMedia` không có trong mã;
- hướng dẫn hiện đúng ba tình huống L1.

## Việc 5 — Kit và màn hình

- Component mới vào kit nếu cần (ví dụ `KeyValueTable`, `StatusLive`); giá trị trình bày lấy từ `tokens.css`.
- Hai trang mới, mỗi trang có `walkthrough.yaml` theo I6.
- Thêm hai mục menu "Kiểm tra máy", "Chẩn đoán". Cửa sổ chỉ phụ đề vẫn không có menu.

## Việc 6 — Chạy thật (Windows, Edge hoặc Chrome)

**Làm được ngay** (không cần 1.2.0 của engine):
1. Trang kiểm tra máy với engine thật: phần cứng, hồ sơ. Đo lại nếu chủ dự án đã đặt `engine\calibration\cal_vi.wav`, `cal_en.wav`; nếu chưa, ghi "chưa kiểm". Chọn mức bằng tay rồi về "Tự động".
2. Chẩn đoán: tạo gói, tải về trong Edge, mở zip xem có `logs/` và `settings.json`.
3. Tắt "Cho phép ứng dụng máy tính truy cập micro" trong Windows → thử micro → hướng dẫn hiện → liên kết mở đúng trang Cài đặt → bật lại.

**Chỉ khi người vận hành báo E-009b đã xong:**

4. Hai thẻ: bấm Dừng ở thẻ A, thẻ B (và cửa sổ chỉ phụ đề) đổi trạng thái trong vòng 1 s.
5. D3: hai thẻ, đổi cỡ chữ ở thẻ chính, chuyển sang thẻ cửa sổ chỉ phụ đề: cỡ chữ đổi theo khi thẻ hiện lại.
6. Gỡ gói đang dùng trong lúc có phiên: hiện câu 409 (cần E-009b xong).
7. "Nhân bản thẻ" của Edge (chép `sessionStorage`, cùng `client_id`): thẻ cũ nhận `replaced`, tự nối lại với `client_id` mới, cả hai thẻ cùng nhận phụ đề.

Dán ảnh chụp và kết quả từng bước. Phần không làm được ghi "chưa kiểm".

## Dừng và báo khi

- Hợp đồng thiếu thứ giao diện cần: không tự bịa.
- Cần sửa `engine/`.
- Test đối chiếu YAML của ui đỏ ở chỗ 1.2.0 **không** đổi (dấu hiệu bản hợp đồng trên đĩa không phải 1.2.0).

## Tiêu chí hoàn tất

- `npm ci` + `npm run check` xanh **3 lần** với hợp đồng 1.2.0 (dán số).
- **Cắn thử tối thiểu** (mỗi phép phải có test đỏ):
  - bỏ `session_stopped` khỏi bảng thông báo;
  - `session_stopped` không đổi trạng thái phiên;
  - nối lại với cùng `client_id` sau `replaced`;
  - `engine_stopping` nối lại mãi;
  - dải cỡ chữ ghi cứng khác YAML;
  - nút "Đo lại máy" gửi `false`;
  - đường khởi động gửi `true`;
  - tải chẩn đoán bằng `<a href>` thẳng;
  - token lọt vào state;
  - câu 422 thay bằng "lỗi nội bộ";
  - thiếu một mã trong bảng lỗi;
  - có `getUserMedia`;
  - hiện ngưỡng Bảng 7.2;
  - nhãn "Đang ghi chữ để đo" lấy từ `measurement_mode` thay cho `log_text`;
  - 409 khi tải lên hiện câu chung;
  - D1: ghi thuật ngữ ra console;
  - D2: thêm một phép kẹp cỡ chữ ngoài `manage_settings_ui/configs.ts`.
- Việc 6 trên Windows có bằng chứng (bước 4, 6, 7 có thể "chưa kiểm" nếu E-009b chưa xong).
- `check_scope.py --lanes-file .plans\lanes\wave8.toml check`: không tệp nào của làn U-004 ngoài `ui/**`.
- Khối checkpoint có `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U004`.

## Báo cáo

Theo khuôn U-003, cộng:
- ảnh chụp hai trang mới;
- bảng lỗi đã dùng;
- kết quả Việc 6;
- mục "Cần Orchestrator biết", đặc biệt mọi chỗ engine thật khác hợp đồng 1.2.0.
