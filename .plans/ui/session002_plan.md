# Plan phiên U-002 — ui (màn hình phụ đề, chuẩn bị phiên, hồ sơ máy khi khởi động)

Mã roadmap: U-002 · Soạn: Orchestrator, 24/10/2026 · Bản 1.0

**Căn cứ:**
- Hợp đồng 1.1.0: `translate_live` (`GET /session/current`, `POST /session/start`, `POST /session/stop`), `publish_subtitles` (`stream_message`, `display_item`, `session_notice`, `render_ack`), `inspect_audio_input`, `manage_packs` (`GET /packs`, kiểu `installed_pack`), `manage_settings`, `assess_machine` (`POST /machine/assess`, `GET /machine/profile`).
- Skill iWCA (`i3`-`i6`).
- `ui/docs/i1_decomposition.md` (đầu ra U-001).
- `CLAUDE.md`: quy ước 4, 6, 12, 13, 14; điều cấm 3, 13.
- Audit U-001 (Orchestrator đã đọc; agent **không** đọc: mọi điều cần làm đã chép vào đây).

## Bối cảnh và phạm vi

Từ E-008, engine web chạy được phiên dịch thật. Audit tích hợp đợt 5 cho thấy trang trạng thái U-001 nhận đủ 23 khung của một phiên thật. Phiên này làm phần người dùng thật sự dùng: **xem phụ đề**, **chuẩn bị và bắt đầu/dừng phiên**, và **bảo đảm có hồ sơ máy** trước khi bắt đầu.

| Workflow / trang | Làm |
|---|---|
| `show_subtitles` (mới) | Gom `display_item` theo `segment_id` thành dòng hiển thị: chữ tạm (`source_partial`) thay thế nhau theo `stable_prefix_chars`; chữ chốt (`source_final`) khóa dòng; `translation` gắn vào đúng dòng. Giữ tối đa N dòng (Configs). Phát `render_ack` **sau khi vẽ xong**. |
| `choose_session` (mới) | Danh sách micro (`GET /audio/devices`), thử micro (`POST /audio/probe`), chiều dịch suy từ gói đã cài, bắt đầu/dừng phiên, lưu lựa chọn qua `PUT /settings` |
| `check_machine_ui` (mới, **phần tối thiểu**) | `ensureProfile()`: `POST /machine/assess {force_recalibration:false}` một lần sau khi kết nối, kèm trạng thái chờ có tiến trình; hiện mức máy và `advice` dạng chữ ngắn. Màn hình đầy đủ là việc của U-004. |
| `manage_settings_ui` (mới, **phần tối thiểu**) | Đọc cài đặt khi khởi động; lưu `direction`, `input_device_name`, `input_host_api` khi người dùng chọn. Cỡ chữ, chủ đề, `show_source_line` chỉ **đọc và áp dụng** (màn hình cài đặt ở U-003). |
| Trang `subtitle_view` | Phụ đề lớn, dòng nguồn có thể ẩn (`show_source_line`), cỡ chữ (`subtitle_font_scale`), chủ đề sáng/tối/hệ thống; thông báo phiên (`session_notice`) thành thanh trạng thái dễ hiểu bằng tiếng Việt |
| Trang `session_setup` | Chọn micro, thử micro (mức âm, `digital_silence`/`too_quiet`/`open_failed` có lời khuyên), chọn chiều (gồm **chỉ phụ đề** = cùng ngôn ngữ), nút Bắt đầu/Dừng, hiện mức máy |
| Cửa sổ **chỉ phụ đề** | Nút "Mở cửa sổ chỉ phụ đề" mở thẻ/cửa sổ mới chỉ có phụ đề (cho màn hình phụ hoặc chia sẻ màn hình); nhận cùng luồng khung bằng **`client_id` riêng** |

**Không làm:** màn hình gói ngôn ngữ, giấy phép, thuật ngữ, cài đặt đầy đủ (U-003); kiểm tra máy đầy đủ và chẩn đoán (U-004); `native_dialogs` (U-005). Không màn hình hay nhánh theo tình huống (điều cấm 13): "chỉ phụ đề" là một cách hiển thị chung, không phải "chế độ họp".

## Làn và phạm vi ghi

- **Làn:** U-002 · **Song song:** E-009 (engine). Chung cấu hình `.plans/lanes/wave6.toml`, snapshot một lần.
- **Được ghi:** `ui/**` (không đưa `node_modules/`, `dist/` vào git).
- **Không** đọc `engine/workflows/**`. Engine chỉ được biết qua hợp đồng và qua `engine/README_dev.md`.
- **Chạy thử với engine thật:** `engine\.venv\Scripts\python engine\main.py --mode web --data-root <thư mục tạm của bạn>` (gói thật nhập qua `POST /packs/import` từ `E:\LiveTranslate_models\packs`). E-009 chạy song song có thể đổi engine giữa chừng: nếu engine lỗi vì tệp đang sửa dở thì đợi và chạy lại, **không** sửa `engine/`.
- **L10:** chỉ dừng tiến trình theo PID do chính bạn khởi động. Không lọc theo dòng lệnh hay tên.

## Ràng buộc

- Quy ước 6: **không** ghi chữ phụ đề ra `localStorage`, `sessionStorage`, console hay bất kỳ đâu ngoài DOM đang hiện. Giữ trong bộ nhớ tối đa N dòng.
- Quy ước 12: cài đặt qua `manage_settings`; token chỉ trong `sessionStorage`.
- Quy ước 4: hình dạng chặt hai chiều, có test đối chiếu YAML cho mọi kiểu mới dùng.
- Không chặn luồng giao diện. Khung tới dồn dập (chữ tạm 300-1500 ms một lần mỗi dòng) không làm giật: vẽ theo `requestAnimationFrame`, gộp các khung tới trong cùng một khung hình.
- Tiếp cận: phụ đề có `aria-live="polite"` cho câu chốt (không đọc chữ tạm); tương phản đủ ở cả hai chủ đề; điều khiển dùng được bằng bàn phím.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill iWCA đầy đủ.
3. `ui/docs/i1_decomposition.md` và các khối checkpoint của `ui/src`.
4. Hợp đồng: các mục ở "Căn cứ".
5. `engine/README_dev.md`: mục "Chế độ web", "WebSocket phụ đề", "Máy và hiệu chuẩn" (mã `advice`, thời gian assess).

## Việc 1 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| Q1 | Ack sau khi vẽ | `acknowledgeOnReceipt` **tắt** mặc định. `show_subtitles` gọi `connectEngine.acknowledgeRender(seq, session_id)` sau khi React đã commit và trình duyệt đã vẽ (hai `requestAnimationFrame` lồng nhau sau commit). Mỗi lần vẽ ack **seq lớn nhất** đã vẽ, không ack từng khung bị gộp. Trang trạng thái U-001 giữ ack ngay khi nhận nhưng chỉ khi nó là giao diện duy nhất đang mở; quyết định cụ thể ghi NOTES. Chỉ **một** giao diện ack cho mỗi khung? Không cần: engine ghi `ui_rendered` kèm `client_id`, bench (B-004) lọc theo một `client_id`. |
| Q2 | Ghép dòng | Khóa dòng = `(session_id, segment_id)`. `source_partial` thay chữ tạm; phần `stable_prefix_chars` đầu tiên vẽ như chữ đã ổn định, phần sau vẽ nhạt hơn. `source_final` thay toàn bộ và khóa. `translation` gắn vào dòng có cùng `segment_id`, tới trước chữ chốt cũng được. Dòng cũ cuộn lên; giữ `max_lines` (Configs: 6 dòng hiện, 50 trong bộ nhớ). Khung nhận lại khi nối lại (`last_seq`) không tạo dòng trùng. |
| Q3 | Chiều dịch | Từ `GET /packs` (gói `integrity != 'failed'`): mỗi ngôn ngữ của gói `asr` cho một chiều **chỉ phụ đề** (L→L), cộng mọi `directions` của gói `mt` có `source_lang` là một ngôn ngữ có `asr`. Không suy chiều qua ngôn ngữ trung gian; engine có `pivot_used` nhưng bản đầu chỉ có Anh-Việt. Không có gói `asr` → hướng dẫn tới trang gói (U-003; tạm thời là chữ hướng dẫn). |
| Q4 | Hồ sơ máy | Sau khi kết nối: `GET /machine/profile`. 404 → `POST /machine/assess {force_recalibration:false}` với hạn chờ **180 s**, hiện "Đang đo máy (khoảng 20-60 giây)…". Có rồi vẫn gọi `assess` với `force=false` một lần mỗi lần engine khởi động: README E-008 nói đó là đường khởi động bình thường, engine áp dụng hồ sơ đã lưu. Lỗi 404 `ERR_PACK_MISSING` → "Chưa có gói ngôn ngữ hoặc đoạn hiệu chuẩn". 409 → thử lại sau khi phiên dừng. `POST /session/start` trả 503 thì gọi lại `ensureProfile` rồi thử một lần. |
| Q5 | Hạn chờ HTTP | Mỗi điểm một hạn chờ trong Configs của workflow gọi (không còn một số chung 5 s): assess 180 s, start 60 s (nạp mô hình), các điểm khác 10 s. |
| Q6 | Cửa sổ chỉ phụ đề | `window.open(<origin>/#api=…&token=…&view=subtitles_only, "_blank", "noopener")`. `view` là khóa fragment **chỉ của giao diện** ([UI-ONLY]). Thẻ mới **phải** dùng `client_id` mới: trình duyệt có thể chép `sessionStorage` sang cửa sổ mở bằng `window.open`, và nếu `lt.client_id` bị chép thì engine đóng kết nối cũ bằng mã 1000 (bị thay). Cách làm: fragment có `api`/`token` thì luôn sinh `client_id` mới. Kiểm bằng hai thẻ thật: cả hai đều nhận khung, không thẻ nào báo "bị thay". |
| Q7 | Thông báo phiên | Bảng `notice_code` → câu tiếng Việt và mức hiển thị trong Configs, đủ 11 mã. `mic_lost` → "Mất micro, đang chờ kết nối lại", không dừng phiên. `source_ended` / `recognition_failed` / `translation_failed` → cập nhật trạng thái phiên (sửa F3 của U-001: trạng thái phiên lấy từ luồng khung và `GET /session/current`, không chỉ lúc kết nối). |
| Q8 | Dọn U-001 | **F1:** cấm `localStorage` và `indexedDB` cả trong `scaffold_ui/adapters.ts` (cắn thử). **F2:** test cho tải lại khi `hashchange` có fragment. **N2:** như Q5. |

## Việc 2 — Logic (I3)

Làm bốn workflow ở bảng trên, đủ năm lớp. `show_subtitles` nhận khung qua tài nguyên Main trao (`connectEngine.onFrame`), như đề xuất ở `i1_decomposition.md` mục 2, không import `connect_engine` (R2).

Test:
- Bảng ghép dòng Q2: chữ tạm thay nhau; `stable_prefix`; chữ chốt khóa; bản dịch tới trước hoặc sau chữ chốt; khung trùng khi nối lại; vượt `max_lines`.
- Q3 với các bộ gói khác nhau.
- Q4 mọi nhánh.
- Q6 `client_id` mới khi fragment có giá trị.
- Q7 đủ 11 mã.
- Không chữ nào đi vào `sessionStorage`/console.

## Việc 3 — Kit và màn hình (I4, I5)

- Component mới vào kit: `SubtitleLine`, `LevelMeter`, `Select`, `Toggle`, `ProgressNote` (tên tùy bạn). Mọi giá trị trình bày lấy từ `tokens.css`.
- Hai trang và cửa sổ chỉ phụ đề. Bảng điều hướng cập nhật; trang trạng thái U-001 giữ làm trang "Kết nối" phụ.
- `walkthrough.yaml` cho mỗi trang, đủ điều kiện `hoàn_tất` theo I6 (người chạy, ảnh chụp từng bước).

## Việc 4 — Chạy thật với engine thật (Windows)

Engine `--mode web` với gói thật. Mở trang bằng địa chỉ engine in ra, trong **Edge hoặc Chrome thật**.
1. Có hồ sơ máy (Q4): ghi thời gian chờ thật.
2. Chọn micro thật, thử micro.
3. Chọn vi→en, Bắt đầu, nói 3-4 câu: phụ đề chữ tạm rồi chữ chốt, bản dịch hiện.
4. Mở cửa sổ chỉ phụ đề: hai thẻ cùng chạy.
5. Dừng.
6. Chọn chiều chỉ phụ đề vi→vi, chạy lại.
7. Rút micro giữa phiên nếu là micro USB: thấy thông báo, cắm lại chạy tiếp.

Sau đó đếm `ui_rendered` theo từng `client_id` trong nhật ký engine. Dán: số khung, số `ui_rendered`, ảnh chụp. Phần không làm được ghi "chưa kiểm".

## Dừng và báo khi

- Hợp đồng thiếu thứ giao diện cần: không tự bịa.
- Cần sửa `engine/`.
- Trình duyệt chặn `window.open` hoặc không cho dùng `client_id` riêng mà không đổi thiết kế.
- Hiệu năng vẽ không giữ được 60 khung hình/giây ở tốc độ khung thật.

## Tiêu chí hoàn tất

- `npm ci` + `npm run check` xanh **3 lần** (dán số).
- Cắn thử: F1 (localStorage trong adapters) bị bắt; ack trước khi vẽ bị bắt; `client_id` dùng lại ở cửa sổ phụ bị bắt; chữ phụ đề lọt vào `sessionStorage` bị bắt; dòng trùng khi nối lại bị bắt; thiếu một `notice_code` bị bắt.
- Việc 4 trên Windows thật, có bằng chứng.
- `check_scope.py --lanes-file .plans\lanes\wave6.toml check`: không tệp ngoài `allow`.
- Khối checkpoint với `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U002`.

## Báo cáo

Theo khuôn U-001. Thêm: bảng `ui_rendered` theo `client_id`; thời gian assess thật; danh sách "Cần Orchestrator biết", đặc biệt điểm hợp đồng còn thiếu cho giao diện.
