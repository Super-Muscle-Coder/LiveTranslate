# Plan phiên U-003 — ui (gói ngôn ngữ, giấy phép, cài đặt, thuật ngữ)

Mã roadmap: U-003 · Soạn: Orchestrator, 25/10/2026 · Bản 1.0

**Căn cứ:**
- Hợp đồng 1.1.0:
  - `manage_packs`: `GET /packs`, `POST /packs/upload`, `POST /packs/remove`, `POST /packs/verify`, `GET /packs/licenses`; kiểu `installed_pack`, `pack_upload`, `pack_import_result`, `removal_order`, `pack_check_report`, `license_entry`.
  - `manage_settings`: `GET`/`PUT /settings`, kiểu `user_settings`.
  - `manage_glossary`: `GET`/`PUT /glossary`, kiểu `glossary_table`, `glossary_entry`, `direction`.
- Skill iWCA (`i3`-`i6`).
- `ui/docs/i1_decomposition.md` (cập nhật ở U-002).
- `engine/README_dev.md`: mục "Chế độ web" (bảng điểm, cách lỗi vận chuyển thành 400) và "manage_packs".
- `CLAUDE.md`: quy ước 4, 5, 6, 12, 13, 14; điều cấm 3, 13.
- Audit U-002. Orchestrator đã đọc; agent **không** đọc: mọi điều cần làm đã chép vào đây.

## Bối cảnh và phạm vi

U-002 làm xong phần dùng hằng ngày: phụ đề, chuẩn bị phiên, cửa sổ chỉ phụ đề, hồ sơ máy khi khởi động. Audit tích hợp đợt 6 chạy được cả chuỗi trong Chromium thật: hai thẻ, 23/23 `ui_rendered` mỗi thẻ, ack sau khi vẽ (22-51 ms). Phiên này làm các trang quản trị, để người dùng **không cần dòng lệnh** nữa: thêm/gỡ gói, xem giấy phép, chỉnh cài đặt hiển thị, sửa bảng thuật ngữ.

| Workflow / trang | Làm |
|---|---|
| `manage_packs_ui` (mới) | Danh sách gói, tải gói zip lên, gỡ gói, kiểm toàn vẹn, danh sách giấy phép |
| `manage_settings_ui` (mở rộng từ phần tối thiểu của U-002) | Đọc/lưu đủ `user_settings`; báo cho các workflow khác khi cài đặt đổi để phụ đề áp dụng ngay |
| `manage_glossary_ui` (mới) | Chọn chiều dịch, đọc bảng, thêm/sửa/xóa dòng, lưu cả bảng |
| Trang `packs` | Bảng gói, nút "Thêm gói" (chọn tệp zip), "Gỡ", "Kiểm tra gói"; mục giấy phép mở/đóng được |
| Trang `settings` | Cỡ chữ phụ đề, chủ đề, hiện/ẩn dòng nguồn, chế độ đo (kèm cảnh báo) |
| Trang `glossary` | Bảng hai cột "Thuật ngữ gốc / Cách dịch", chọn chiều, Lưu, Hoàn tác thay đổi chưa lưu |

**Không làm:** kiểm tra máy đầy đủ và chẩn đoán (U-004); `native_dialogs` (U-005); giấy phép của chính các thư viện giao diện (gom ở đóng gói P-001, tệp NOTICE). Không màn hình hay nhánh theo tình huống (điều cấm 13).

## Làn và phạm vi ghi

- **Làn:** U-003 · **Song song:** S-002 (`scripts/survey`, khi D-1a thu xong). Chung cấu hình `.plans/lanes/wave7.toml`, snapshot một lần trước phiên mở đầu tiên.
- **Được ghi:** `ui/**`. Không đưa `node_modules/`, `dist/` vào git.
- **Không** đọc `engine/workflows/**`. Engine chỉ được biết qua hợp đồng và `engine/README_dev.md`.
- **Chạy thử với engine thật:** `engine\.venv\Scripts\python engine\main.py --mode web --data-root <thư mục tạm của bạn>`. Gói thật lấy từ `E:\LiveTranslate_models\packs`; ở phiên này nhập gói **qua giao diện** (tải lên), không qua `POST /packs/import`.
- **L10:** chỉ dừng tiến trình theo PID do chính bạn khởi động.

## Ràng buộc

- Quy ước 12: cài đặt chỉ qua `manage_settings`; không `localStorage`/`indexedDB` ở đâu cả (luật lint đã có từ U-002).
- Quy ước 4: hình dạng chặt hai chiều. Có test đối chiếu YAML cho mọi kiểu mới dùng.
- Điều cấm 3: **không bịa giá trị ranh giới.** Giá trị nào engine kiểm mà hợp đồng không ghi (dải cỡ chữ, cỡ tệp tải lên tối đa, số dòng thuật ngữ tối đa), engine là bên quyết: giao diện gửi, engine trả 400, giao diện hiện câu dễ hiểu. Không chép số từ README của engine vào mã giao diện.
- Quy ước 6: bảng thuật ngữ là dữ liệu người dùng nhập, không phải chữ nhận dạng. Lưu qua engine, không ghi console.
- Tiếp cận:
  - bảng thuật ngữ và bảng gói dùng được bằng bàn phím;
  - hộp xác nhận gỡ gói có tiêu điểm đúng;
  - tiến trình tải lên đọc được bằng trình đọc màn hình (`aria-live`).

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2.
2. Skill iWCA đầy đủ.
3. `ui/docs/i1_decomposition.md` và các khối checkpoint của `ui/src`, đặc biệt `manage_settings_ui`, `choose_session`, `show_subtitles`.
4. Hợp đồng: các mục ở "Căn cứ".
5. `engine/README_dev.md`: "Chế độ web", "manage_packs", "manage_glossary".

## Việc 1 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| P1 | Tải gói lên | `POST /packs/upload` multipart, phần `content` là tệp, phần `file_name` là tên gốc (khuôn `http_upload`). Dùng `XMLHttpRequest` trong Adapters để có tiến trình tải lên (`fetch` không có). Hạn chờ 600 s, vì engine kiểm SHA-256 và giải nén sau khi nhận. Hiện tiến trình gồm hai pha: "Đang tải lên x%", rồi "Đang kiểm và cài gói…". 200: hiện `pack_id`, `version`, `replaced_version`. 400/422: câu tiếng Việt theo mã lỗi, kèm `details` nếu có. Chỉ nhận tệp `.zip` ở ô chọn tệp (UI-only, gợi ý cho người dùng); mọi kiểm tra thật do engine làm. |
| P2 | Gỡ gói | Hộp xác nhận ghi tên gói và hệ quả: "các chiều dịch dùng gói này sẽ không còn". 409 (gói đang dùng trong phiên): "Hãy dừng phiên trước khi gỡ gói". 404: tải lại danh sách. Gói có `bundled = true` vẫn cho gỡ nếu engine cho; giao diện không tự chặn. |
| P3 | Kiểm toàn vẹn | Nút "Kiểm tra gói" gọi `POST /packs/verify` (có thể lâu vì đọc lại mọi tệp: hạn chờ 300 s). Hiện theo từng gói: ok, hoặc `files_failed` cùng `reason`. Sau đó tải lại `GET /packs` để cột `integrity` cập nhật. |
| P4 | Đồng bộ sau thay đổi gói | Thêm, gỡ hoặc kiểm gói xong thì phát một tín hiệu "gói đã đổi" qua tài nguyên Main trao. `choose_session` dựng lại danh sách chiều khi nhận. Không import chéo workflow (R2). Hồ sơ máy có thể không còn khớp (`pack_fingerprint`): giao diện **không** tự đo lại máy. Lần bắt đầu phiên tiếp theo trả 503 thì luồng của U-002 (gọi `ensureProfile` rồi thử lại) tự xử lý. Ghi điều này vào NOTES. |
| P5 | Giấy phép | `GET /packs/licenses`: mỗi `license_entry` một mục, gồm tên thành phần, tên giấy phép, `attribution_text` và `upstream_url`. Liên kết dạng chữ chỉ để đọc, không tự mở mạng. `license_text` đầy đủ nằm trong vùng mở/đóng, chữ đơn cách, cuộn được. |
| P6 | Cài đặt | Trang cài đặt sửa `subtitle_font_scale`, `subtitle_theme`, `show_source_line`, `measurement_mode`. Bốn trường còn lại (`ui_language`, `direction`, `input_device_name`, `input_host_api`) giữ nguyên giá trị đã đọc khi `PUT`, vì `PUT` gửi đủ đối tượng. `glossary_enabled` **không hiện**: hợp đồng chưa có đường đưa cờ này tới bộ dịch (backlog 1.2.0 mục 2), nên công tắc sẽ không có tác dụng. Giữ nguyên giá trị khi `PUT` và ghi NOTES. |
| P7 | Cỡ chữ | Hợp đồng không có dải hợp lệ (backlog mục 16). Nút "Nhỏ hơn" / "Lớn hơn" nhân hoặc chia giá trị hiện tại cho một bước [UI-ONLY] (1,1), kèm nút "Mặc định" gửi 1,0. Engine trả 400 thì hiện "Engine không nhận cỡ chữ này" và giữ giá trị cũ. Không chép dải 0,5-3,0 của engine vào giao diện. |
| P8 | Chế độ đo | Công tắc `measurement_mode` kèm cảnh báo cố định: "Khi bật, chữ nhận dạng và bản dịch của phiên được ghi vào nhật ký trên máy này (dùng để đo chất lượng). Tắt khi dùng bình thường." Bật thì cần bấm xác nhận lần nữa. Thanh trạng thái của trang Phụ đề hiện nhãn "Đang ghi chữ để đo" khi phiên đang chạy với `log_text = true`. |
| P9 | Áp dụng ngay | Lưu cài đặt thành công thì `manage_settings_ui` phát bản cài đặt mới cho mọi người nghe. Trang Phụ đề và cửa sổ chỉ phụ đề **cùng thẻ** áp dụng ngay. Thẻ khác (cửa sổ chỉ phụ đề ở thẻ riêng) không nhận được vì hợp đồng không có tin cài đặt qua WebSocket; thẻ đó đọc lại `GET /settings` khi được hiện lại (`visibilitychange`). Ghi NOTES. |
| P10 | Thuật ngữ | Chọn chiều từ `directions` của các gói `mt` có `integrity != 'failed'` (cùng quy tắc với Q3 của U-002; viết lại trong workflow này hoặc nhận danh sách qua tài nguyên chung, không import chéo). `GET /glossary?source_lang=…&target_lang=…` rồi sửa trong bộ nhớ. Lưu bằng `PUT /glossary` gửi cả bảng. Có thay đổi chưa lưu mà rời trang hoặc đổi chiều thì hỏi lại. Kiểm tại chỗ [UI-ONLY]: hai ô không rỗng sau khi bỏ khoảng trắng hai đầu, không trùng `source_term` trong một bảng. Mọi giới hạn khác (số dòng tối đa, độ dài) để engine trả 400. |
| P11 | Điều hướng | Thêm ba thẻ vào menu: "Gói ngôn ngữ", "Thuật ngữ", "Cài đặt". Giấy phép là mục trong trang Gói. Cửa sổ chỉ phụ đề vẫn không có menu. |
| P12 | Dọn U-002 | Làm bảng "Dọn U-002" dưới đây. Mỗi dòng: viết test đỏ trước, rồi mới sửa. |

### Dọn U-002 (từ audit)

Orchestrator chạy 18 phép cắn trên mã U-002; 15 bị bắt. Ba phép sống thành ba việc:

| # | Phép sống | Việc |
|---|---|---|
| D1 | Bỏ `window.location.reload()` khi `hashchange` có fragment: **không test nào đỏ**. Báo cáo U-002 nói F2 của U-001 đã có test, nhưng thực tế chưa có | Test jsdom cho `start` + sự kiện `hashchange`: có fragment thì tải lại (giả lập `reload`); fragment rỗng thì không. Tách phần đăng ký sự kiện ra một hàm có thể test, nếu cần |
| D2 | Đổi `assessRequest` thành `force_recalibration: true`: không test nào đỏ. Hậu quả nếu xảy ra: mỗi lần mở giao diện đo lại máy 20-60 s | Test khóa thân `POST /machine/assess` của đường khởi động là đúng `{"force_recalibration": false}`. Nút "Kiểm tra máy lại" để U-004 quyết, không đổi ở phiên này |
| D3 | Bỏ phép bảo vệ `target.seq <= lastAcked.current` bên trong `requestAnimationFrame` của `use_subtitle_view`: không test nào đỏ | Hai board liên tiếp trước khi khung thứ hai tới không được ack hai lần cùng một `seq`: viết test. Nếu chứng minh được là không xảy ra thì bỏ phép bảo vệ thừa và ghi NOTES |

## Việc 2 — Logic (I3)

Làm ba workflow ở bảng trên, đủ năm lớp; `manage_settings_ui` mở rộng, không viết lại.

Test:
- P1: thành công; 400; 422; mất kết nối giữa chừng; hết hạn chờ; tiến trình hai pha.
- P2: 409; 404 thì tải lại danh sách.
- P3: mọi hình `pack_check_report`.
- P4: tín hiệu gói đổi làm `choose_session` dựng lại chiều.
- P6/P7: `PUT` gửi đủ 9 khóa; giá trị không hiện được giữ nguyên; 400 giữ giá trị cũ.
- P9: người nghe nhận cài đặt mới.
- P10: chưa lưu thì hỏi lại; trùng; ô rỗng; `PUT` đúng hình.
- Không chữ nào vào console.

## Việc 3 — Kit và màn hình (I4, I5)

- Component mới vào kit, tên tùy bạn: `FilePicker`, `ProgressBar`, `ConfirmDialog`, `DataTable` (hoặc `EditableTable`), `Toggle`, `Disclosure`. Mọi giá trị trình bày lấy từ `tokens.css`.
- Ba trang, mỗi trang có `walkthrough.yaml` theo I6.

## Việc 4 — Chạy thật với engine thật (Windows, Edge hoặc Chrome)

1. Engine mới (thư mục dữ liệu rỗng). Trang Gói: tải lên lần lượt bốn gói ở `E:\LiveTranslate_models\packs`. Ghi thời gian từng gói; gói Parakeet khoảng 660 MB.
2. Trang Chuẩn bị phiên: bốn chiều hiện ra mà không phải tải lại trang (P4).
3. Kiểm tra gói: cả bốn ok.
4. Gỡ `mt-envit5`: chiều dịch chỉ còn "chỉ phụ đề". Tải lên lại.
5. Cài đặt: cỡ chữ lớn hơn ba lần, chủ đề tối, ẩn dòng nguồn. Trang Phụ đề đổi ngay (nếu có phiên thì quan sát trên phiên; không thì quan sát trên khung trống). Tải lại trang: cài đặt còn.
6. Thuật ngữ vi→en: thêm 3 dòng, lưu, tải lại trang: còn. Thử dòng trùng và dòng rỗng.
7. Nếu chủ dự án đã đặt đoạn hiệu chuẩn: chạy một phiên micro vi→en có thuật ngữ vừa thêm.

Dán: thời gian tải lên, ảnh chụp, kết quả từng bước. Phần không làm được ghi "chưa kiểm".

## Dừng và báo khi

- Hợp đồng thiếu thứ giao diện cần: không tự bịa.
- Cần sửa `engine/`.
- Tải lên gói lớn làm treo trang hoặc trình duyệt hết bộ nhớ.

## Tiêu chí hoàn tất

- `npm ci` + `npm run check` xanh **3 lần** (dán số).
- Cắn thử tối thiểu, mỗi phép phải bị bắt:
  - `PUT /settings` thiếu một khóa;
  - `glossary_enabled` bị đổi khi lưu;
  - dải cỡ chữ ghi cứng trong giao diện (test tìm số 0.5/3.0 trong mã logic);
  - tiến trình tải lên không qua tài nguyên;
  - gỡ gói không hỏi lại;
  - đổi chiều mất thay đổi chưa lưu không hỏi;
  - `choose_session` không dựng lại chiều sau khi gói đổi;
  - D1, D2, D3: mỗi phép sống ở bảng "Dọn U-002" nay phải đỏ.
- Việc 4 trên Windows thật, có bằng chứng.
- `check_scope.py --lanes-file .plans\lanes\wave7.toml check`: không tệp ngoài `allow`.
- Khối checkpoint có `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U003`.

## Báo cáo

Theo khuôn U-002. Thêm: thời gian tải lên từng gói; bảng giấy phép thấy được trên trang; danh sách "Cần Orchestrator biết", đặc biệt điểm hợp đồng còn thiếu cho giao diện.
