# U-007b — báo cáo (cloud, nhánh `cloud/u007b` và `claude/upbeat-bardeen-eqormw`)

Soạn: coding agent ui, 05/11/2026. Hợp đồng **2.0.0**. Chạy trên **cloud (Linux, Node 22)**; **không** có engine thật, gói, mô hình; không đo hiệu năng. Ghi trong `ui/**` và `results/ui/u007b_*`.

## Kết luận một dòng

Màn hội thoại có nút theo tên ngôn ngữ (khóa khi chưa `ready`, Space xoay vòng, phím 1-9, bấm lại để về "Không nghe"), dòng thời gian chung sắp theo thời điểm câu bắt đầu, ngôn ngữ đọc (`read_language`) và sao chép `[hh:mm:ss] <Ngôn ngữ>: <chữ>`, hạn dừng phiên 75 s với trạng thái "đang dừng", nhập/gỡ gói trong Cài đặt → Nâng cao, và mọi trang ẩn đã dịch en/vi (`HIDDEN_PAGE_FILES` rỗng); `npm run check` ×3 xanh (85 tệp, **1435 test**), 12/12 phép cắn đỏ, kiểm trong Chromium với engine **giả**; **chưa kiểm với engine thật**.

## Việc cần Orchestrator quyết / đọc trước

1. **Space khi tiêu điểm ở nút khác.** D3 nói Space không được kích hoạt nút đang có tiêu điểm hai lần. Tôi làm: Space chạy phím tắt khi tiêu điểm ở thân trang hoặc ở một nút làn (chặn cả keydown lẫn keyup để nút không bị bấm thêm); khi tiêu điểm ở **nút khác** (Dừng, Thử micro, công tắc, liên kết) thì Space để nút đó tự xử lý, không chạy phím tắt — nếu không, người dùng bàn phím không thể bấm Dừng bằng Space và một lần nhấn sẽ làm hai việc (xoay làn rồi dừng phiên). Phím số vẫn chạy ở mọi nơi trừ ô nhập, danh sách chọn, hộp thoại. Nếu muốn Space chạy cả khi tiêu điểm ở nút khác: một dòng ở `listen_keys.ts` (nhóm `ACTIVATED_BY_SPACE`).
2. **Thời điểm câu bắt đầu.** `display_item` chỉ có `stream_ms` của từng bản tin. Tôi dùng **giá trị nhỏ nhất của `stream_ms` trong mọi bản tin cùng `segment_id`** (rồi `segment_id`); bản tin đầu thường là chữ tạm nên đúng nghĩa "bắt đầu". Hai chỗ lệch: (a) câu **không có chữ tạm** (engine tắt chữ tạm khi quá tải) bắt đầu ở bản tin đầu thật có, thường là câu chốt (thời điểm kết thúc), nên có thể xếp muộn hơn một chút; (b) `session_transcript` (tải lại trang / nối lại) chỉ có câu chốt và bản dịch nên mọi câu ở đó xếp theo `stream_ms` của câu chốt. Không bịa trường: nếu cần thứ tự chính xác hơn, cần một trường "thời điểm bắt đầu" ở hợp đồng. **Không dừng** vì dữ liệu hiện có đủ cho yêu cầu D4 (câu chốt muộn của làn cũ vẫn về đúng chỗ, có test).
3. **Mặc định ngôn ngữ đọc** (D5) đã làm đúng: đã lưu và có trong phiên → ngôn ngữ giao diện nếu có trong phiên → ngôn ngữ của làn đầu. **Phiên một chiều (một làn) không dùng ngôn ngữ đọc** (bảng phụ đề giữ hành vi U-007a: dòng gốc rồi dòng dịch; sao chép giữ định dạng U-007a) — vì áp mặc định "ngôn ngữ giao diện" vào một chiều Việt→Anh sẽ ẩn bản dịch. D7 nói giữ nguyên hành vi một chiều nên tôi coi đây là đúng ý; báo để chốt.
4. **Hạn xả của engine = 60 s** lấy từ audit R1-02 (không có trong hợp đồng); đặt tên `ENGINE_STOP_FLUSH_MS` trong Configs, giao diện chờ thêm `STOP_WAIT_MARGIN_MS` = 15 s (tổng 75 s ≥ 70 s). Nếu engine đổi hạn xả, đổi một hằng số ở Configs `choose_session`.
5. **Nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên** (hiện khi không có gói nhận dạng) vẫn chỉ hiện khi trang Gói là trang bật (`isEnabled(packs)`), tức hiện giờ **không bao giờ hiện**; gói đã nằm trong Cài đặt → Nâng cao. Chưa sửa nút này (nằm ngoài các Việc 1-6; cần đổi chữ và test); đề nghị phiên sau cho nó dẫn tới Cài đặt.
6. **`origin/master` cũ hơn nhánh gốc.** `origin/master` ở `13961c1`, còn nhánh cloud xuất phát từ `98fe167` (có U-007a và audit). Vì vậy `git diff origin/master...HEAD` kéo theo cả các commit OAC/CAC trước đó; danh sách tệp của **riêng U-007b** lấy bằng `git diff --name-only 98fe167 HEAD` (bên dưới): 100% trong `ui/**` và `results/ui/u007b_*`.
7. **Bản English** cần chủ dự án rà (bảng chuỗi bên dưới, 117 khóa mới).
8. **`results/ui/u007b_mutate_results.json`** ghi tên các test đỏ đầy đủ; mỗi phép cắn chạy **toàn bộ** bộ test.

## Mốc và ×3

- Mốc `98fe167` (trước phiên, sau `npm ci`): `npm run check` xanh: **76 tệp, 1311 test**.
- Cuối phiên: `npm run check` chạy **3 lần liên tiếp**, giống nhau: typecheck, eslint, check_deps, stylelint qua; vitest **85 tệp, 1435 test, 0 đỏ** (+9 tệp, +124 test). Chạy thêm một lần sau khi cập nhật khối checkpoint: cùng kết quả.
- `npm run build` thành công. `dist`: **437.722 B → 463.931 B** (+26.209 B, +6,0%; mốc dựng từ `98fe167`). Quét URL ngoài trong `dist`: chỉ `w3.org` (namespace SVG/MathML/XLink/XML) và `react.dev/errors/`; không URL nào gọi ra ngoài.

## Tiến độ từng Việc (mỗi Việc một commit `CAC: U-007b step N`, đã push)

| Việc | Trạng thái | Nội dung chính |
|---|---|---|
| 1 | Xong | `POST /session/lane` (`setActiveLane`): Configs (nhãn 200/400/404/409, `laneErrorMessages` riêng), Adapters (đọc `lane_switch_result`, gửi đúng hai trường), Services, Routers. `lane_ready` ghi nhớ cả khi đến **trước** câu trả lời của `start` (`readyEarly`); `lane_switched` lấy `detail` (`lane=2`/`lane=none`) ngay, `detail` đọc không được hoặc làn lạ thì hỏi lại `GET /session/current`. `SessionView` thêm `listenOptions`, `listeningText`, `sessionLanguages`, `stopping`. Test đối chiếu hợp đồng (`set_active_lane`, `lane_switch_*`) |
| 2 | Xong | Kit `ChoiceToggles` (nút bật/tắt, `aria-pressed`, nút chờ khóa + vòng quay, tắt vòng quay khi `prefers-reduced-motion`) và `PageKeys` (nghe bàn phím cả trang qua `ownerDocument`, không dùng `window`). Logic: `pressLane` / `pressPosition` / `pressNext` xếp hàng, nút chưa `ready` hoặc ngoài phiên **không gọi API** (D2); phiên một làn không có nút (D7). Màn hình: `ListenStrip` + `listen_keys.ts` (quy tắc phím thuần, test riêng) + `use_listen.ts`. Chữ trạng thái "Đang nghe: …" / "Không nghe" |
| 3 | Xong | Dòng thời gian theo `startMs` (nhỏ nhất `stream_ms` của câu, rồi `segment_id`), chèn nhị phân, di chuyển khi `startMs` giảm; `read_language` qua `manage_settings_ui.setReadLanguage` (+ `SettingsView.readLanguage`) và `choose_session.readLanguageView`; nhãn ngôn ngữ nói khi bảng có ≥ 2 ngôn ngữ; dấu chờ `…` khi chưa có bản dịch; sao chép D6. Nhóm chọn gọn "Đọc phụ đề bằng" (chỉ ngôn ngữ trong phiên). 3000 khối: một bản tin mới chỉ dựng lại khối đổi (các khối khác giữ nguyên đối tượng, test đo < 500 ms), `memo` ở màn hình không đổi |
| 4 | Xong | D8: hạn chờ `stopSession` 75 s (hằng có tên); hết hạn → hỏi `GET /session/current`: hết phiên = đã dừng; còn phiên hoặc không rõ = "Đang dừng phiên. Việc này có thể mất tới một phút." (không tuyên bố mất kết nối), nút Dừng vẫn bấm lại được, notice kết thúc xóa trạng thái. Nối lại: `readSession`/`prepare` dựng lại làn từ `GET /session/current` (test logic, test màn hình, Chromium) |
| 5.1 | Xong | Cài đặt → **Nâng cao** (`Disclosure lazy`: thu gọn, trang Gói chỉ dựng và chỉ gọi engine khi mở). Menu vẫn hai trang. Nhập/gỡ/xác nhận/tiến trình giữ nguyên (test cũ của trang Gói xanh) |
| 5.2 | Xong | Dịch en/vi: Gói ngôn ngữ (+ `manage_packs_ui` Configs), Chẩn đoán (+ `export_diagnostics_ui` Configs), Kết nối (+ `connect_engine` Configs). Số theo ngôn ngữ giao diện. **`HIDDEN_PAGE_FILES` rỗng**; quét chuỗi nay phủ mọi màn hình, thêm tiền tố khóa `packs|conn|diag` |
| 6 | Xong (trừ chưa kiểm) | ×3, build, quét URL, 12 phép cắn, Chromium + engine giả, báo cáo |

## Phép cắn (a)-(k)

Mỗi phép sửa mã thật, chạy **toàn bộ** vitest, xác nhận đỏ, khôi phục (`git status` sạch sau khi chạy). Kịch bản: `results/ui/u007b_mutate.py`; số liệu thô: `results/ui/u007b_mutate_results.json`.

| Phép cắn | Kết quả | Số test đỏ (trên 1435) | Test đỏ đầu tiên |
|---|---|---|---|
| (a) Space may pick a language that is not ready | RED | 4 | main_u007b.test.tsx: the language buttons of a running conversation the second language is locked unt |
| (b) a number key picks a locked language | RED | 3 | main_u007b.test.tsx: the language buttons of a running conversation the second language is locked unt |
| (c) pressing the language heard does not switch everything off | RED | 1 | lane_switch.test.ts: pressLane / pressPosition / pressNext (D2, D3) pressLane: a language not heard b |
| (d) the board is ordered by arrival, not by when a sentence began | RED | 3 | timeline_read.test.ts: D4 - the board is ordered by when a sentence BEGAN, not by when its frames came  |
| (e) the copy holds tentative text | RED | 3 | timeline_read.test.ts: D6 - copy everything only settled sentences: tentative text is never copied |
| (f) the copy writes the clock wrongly | RED | 5 | main_u007b.test.tsx: the shared timeline, the language read and the copy choosing English saves read_ |
| (g) read_language is ignored (the board and the page) | RED | 6 | main_u007b.test.tsx: the shared timeline, the language read and the copy choosing English saves read_ |
| (h) the keys also work while the focus is in a text box | RED | 3 | main_u007b.test.tsx: the language buttons of a running conversation Space goes round, a number key pi |
| (i) the wait for the stop is 30 s (shorter than the engine flush) | RED | 1 | lane_switch.test.ts: D8 (audit R1-02) - stopping takes as long as the engine takes the wait for POST  |
| (j) a page opened again (or a connection back) loses the state of the languages | RED | 4 | main_u004.test.tsx: H1 and W: the stream, through Main session_stopped turns the running session off |
| (k) a Vietnamese sentence outside the dictionary (a screen attribute) | RED | 49 | i18n_source_scan.test.ts: no Vietnamese sentence outside the dictionary (the pages that are on) no Vietnam |
| (k2) a Vietnamese sentence outside the dictionary (a logic string) | RED | 1 | i18n_source_scan.test.ts: no Vietnamese sentence outside the dictionary (the pages that are on) no Vietnam |

Ghi chú: (a) và (b) cắn **cả hai** chỗ chặn (ở `pressNext`/`pressPosition` và ở `switchTo`) vì chặn hai lớp; cắn chỉ lớp ngoài thì lớp trong vẫn giữ (không gọi API), đúng chủ ý phòng thủ. (k) làm hỏng cả bài kiểm tên tiêu đề nên đỏ nhiều.

## Test cũ → mới (không sửa test hay ngưỡng cho qua; mỗi dòng là thay đổi do giao diện mới)

| Test cũ (tệp) | Thay đổi | Lý do |
|---|---|---|
| `choose_session/tests/services.test.ts` (1 dòng), `screens/pages/session/tests/{page.test,support,u007a.test}.tsx` | đối tượng `SessionView` thêm `listenOptions`, `listeningText`, `sessionLanguages`, `stopping` | kiểu mới của Việc 1/4 |
| `choose_session/tests/{adapters,contract_conformance,support}` | thêm `setActiveLane` vào bảng nhãn, đối chiếu YAML, tuyến giả `POST /session/lane`, `noticeFrame` nhận `detail` | Việc 1 |
| `show_subtitles/tests/show_subtitles.test.ts`, `screens/shared/tests/subtitle_board.test.tsx`, `session/tests/support.tsx` | Routers nhận mẫu mã ngôn ngữ; `SubtitleLineView` thêm `startMs`, `languageLabel`, `pending` | Việc 3 |
| `manage_settings_ui/tests/services_routers.test.ts`, `settings/tests/page.test.tsx`, `session/tests/support.tsx` | `SettingsView.readLanguage`; chữ "Nâng cao" vào danh sách chữ được phép | Việc 3, 5.1 |
| `connect_engine/tests/{services,retry_now,transcript}.test.ts` | `MESSAGES` giả có `text`/`languageName`/`language`; so câu qua `MESSAGES.text(khóa)` thay vì chuỗi trong Configs; từ điển thật ở `services.test.ts` | Việc 5.2 |
| `export_diagnostics_ui/tests/diagnostics.test.ts` | câu giải thích đọc qua từ điển | Việc 5.2 |
| `manage_packs_ui/tests/{import_dialog,services_routers}.test.ts` | `CFG.xxxTexts(...)` (hàm) → `MESSAGES.text(khóa, tham số)` | Việc 5.2 |
| `tests/i18n_source_scan.test.ts` | `HIDDEN_PAGE_FILES` rỗng; quét mọi màn hình; thêm tiền tố khóa `packs|conn|diag`; bỏ qua mã `case/return` bị nhận nhầm là chữ giữa thẻ | Việc 5.2 (siết chặt, không nới) |
| **Mới** | `choose_session/tests/lane_switch.test.ts` (43), `show_subtitles/tests/timeline_read.test.ts` (26), `manage_settings_ui/tests/read_language.test.ts` (4), `session/tests/{listen_keys,u007b_listen,u007b_read}` (5 + 14 + 8), `settings/tests/advanced.test.tsx` (4), `tests/kit_components_u007b.test.tsx` (4), `tests/main_u007b.test.tsx` (6), các test thêm vào `adapters.test.ts` (nhãn 200/400/404/409 và hình dạng `lane_switch_*`) | Việc 1-5 |

Không xóa test nào; không đổi ngưỡng.

## Kiểm kê chuỗi

- Từ điển: **164 → 281 khóa** (+117), `texts_vi` và `texts_en` cùng bộ khóa, cùng `{placeholder}` (test so khóa có sẵn). Mọi khóa có nơi dùng (quét "không câu chết").
- **Không còn chữ cái tiếng Việt trong mã ngoài từ điển** ở bất kỳ tệp nào (`HIDDEN_PAGE_FILES` rỗng; chỉ `walkthrough.yaml` giữ tiếng Việt, đó là tài liệu kiểm tay, không phải chữ người dùng thấy).
- Chữ "làn"/"lane" không xuất hiện ở bất kỳ đâu người dùng thấy (test Main-level và Chromium kiểm `innerText`; nhãn trợ năng "Nghe Tiếng Việt" / "Listen to Vietnamese").
- Số có phần thập phân theo ngôn ngữ giao diện (trang Gói, Chẩn đoán, Kết nối).

## Bảng chuỗi mới vi/en (chủ dự án rà bản English)

| Khóa | Tiếng Việt | English |
|---|---|---|
| `session.lane.error.validation` | Không đổi được ngôn ngữ đang nghe vì sai định dạng. Đây là lỗi phần mềm. | Could not change the language being heard because of a format error. This is a software error. |
| `session.lane.error.not_found` | Phiên đã kết thúc nên không đổi được ngôn ngữ đang nghe. | The session has ended, so the language being heard cannot be changed. |
| `session.lane.error.conflict` | Ngôn ngữ này chưa sẵn sàng. Hãy đợi một lát rồi chọn lại. | This language is not ready yet. Wait a moment and choose it again. |
| `session.lane.error.internal` | Engine báo lỗi nội bộ khi đổi ngôn ngữ đang nghe. | The engine reported an internal error while changing the language being heard. |
| `session.lane.not_ready` | Ngôn ngữ này chưa sẵn sàng. | This language is not ready yet. |
| `session.lane.none` | Không nghe | Not listening |
| `session.lane.listen_aria` | Nghe {language} | Listen to {language} |
| `session.lane.group_aria` | Ngôn ngữ đang nghe | Language being heard |
| `session.lane.waiting` | Đang chuẩn bị | Preparing |
| `subtitles.pending` | Đang chờ bản dịch | Waiting for the translation |
| `session.read.label` | Đọc phụ đề bằng | Read subtitles in |
| `session.stopping` | Đang dừng phiên. Việc này có thể mất tới một phút. | Stopping the session. This can take up to a minute. |
| `conn.phase.idle` | Chưa kết nối | Not connected |
| `conn.phase.connecting` | Đang kết nối | Connecting |
| `conn.phase.open` | Đã kết nối | Connected |
| `conn.phase.reconnecting` | Đang nối lại | Reconnecting |
| `conn.phase.failed` | Kết nối thất bại | Connection failed |
| `conn.failure.unauthorized` | Engine từ chối mã phiên. Hãy mở lại giao diện bằng địa chỉ mới do engine in ra. | The engine refused the session code. Open the interface again with the new address the engine prints. |
| `conn.failure.unreachable` | Không kết nối được tới engine sau nhiều lần thử. | Could not reach the engine after several tries. |
| `conn.failure.contract_violation` | Engine trả về dữ liệu không đúng hợp đồng. Đây là lỗi phần mềm. | The engine returned data that breaks the contract. This is a software error. |
| `conn.failure.server_error` | Engine báo lỗi nội bộ khi kiểm tra kết nối. | The engine reported an internal error while checking the connection. |
| `conn.failure.replaced` | Một cửa sổ khác đang dùng cùng kết nối. | Another window is using the same connection. |
| `conn.failure.engine_stopped` | Engine đã tắt. Hãy mở lại ứng dụng Live Translate; engine mở lại sẽ có địa chỉ mới nên trang này không tự tìm được. | The engine has shut down. Open Live Translate again; a restarted engine has a new address, so this page cannot find it by itself. |
| `conn.engine_stopping` | Engine đã tắt. | The engine has shut down. |
| `conn.session.active` | Có phiên đang chạy | A session is running |
| `conn.session.inactive` | Chưa có phiên | No session |
| `conn.session.unknown` | Chưa rõ | Unknown |
| `conn.error.validation` | Engine không chấp nhận yêu cầu vì sai định dạng. | The engine rejected the request because of its format. |
| `conn.error.internal` | Engine báo lỗi nội bộ. | The engine reported an internal error. |
| `conn.page.title` | Kết nối tới engine | Connection to the engine |
| `conn.page.starting` | Đang khởi tạo… | Starting… |
| `conn.fact.client_id` | Mã giao diện (client_id) | Interface code (client_id) |
| `conn.fact.frames` | Số khung đã nhận | Frames received |
| `conn.fact.last_seq` | Số thứ tự cuối (seq) | Last sequence number (seq) |
| `conn.fact.clock_offset` | Độ lệch đồng hồ (giao diện trừ engine) | Clock offset (interface minus engine) |
| `conn.fact.round_trip` | Độ trễ khứ hồi | Round-trip delay |
| `conn.fact.session` | Phiên dịch | Session |
| `conn.fact.violations` | Khung sai hợp đồng | Frames that break the contract |
| `conn.action.connect` | Kết nối lại | Reconnect |
| `conn.action.disconnect` | Ngắt kết nối | Disconnect |
| `diag.explain.contents` | Gói gồm nhật ký hoạt động của engine và các cài đặt của bạn. | The bundle holds the engine's activity log and your settings. |
| `diag.explain.no_audio` | Gói không có âm thanh. | The bundle has no audio. |
| `diag.explain.no_text` | Nhật ký trong gói không có chữ nhận dạng hay bản dịch: engine đã xóa chúng khi đóng gói. | The log in the bundle has no recognised text or translation: the engine removed them when it made the bundle. |
| `diag.explain.local` | Gói nằm trên máy này cho tới khi bạn tự gửi nó đi. | The bundle stays on this computer until you send it yourself. |
| `diag.files` | {count} tệp | {count} files |
| `diag.page.title` | Chẩn đoán | Diagnostics |
| `diag.page.what` | Gói chẩn đoán gồm gì | What the diagnostic bundle holds |
| `diag.create` | Tạo gói chẩn đoán | Make a diagnostic bundle |
| `diag.created` | Đã tạo gói chẩn đoán. | The diagnostic bundle is ready. |
| `diag.fact.file` | Tên tệp | File name |
| `diag.fact.size` | Kích thước | Size |
| `diag.fact.files` | Số tệp trong gói | Files in the bundle |
| `diag.download` | Tải về máy | Download |
| `diag.retry.download` | Tải lại | Download again |
| `diag.retry.create` | Tạo lại gói | Make the bundle again |
| `packs.kind.vad` | Phát hiện giọng nói | Speech detection |
| `packs.kind.asr` | Nhận dạng giọng nói | Speech recognition |
| `packs.kind.mt` | Dịch | Translation |
| `packs.integrity.ok` | Toàn vẹn | Intact |
| `packs.integrity.not_verified` | Chưa kiểm | Not checked |
| `packs.integrity.failed` | Hỏng | Damaged |
| `packs.origin.bundled` | Có sẵn trong bộ cài | Included with the installer |
| `packs.origin.imported` | Đã nhập thêm | Added later |
| `packs.no_language` | Không có | None |
| `packs.empty` | Chưa có gói ngôn ngữ nào. Hãy thêm gói bằng nút “Thêm gói”. | There are no language packs yet. Add one with the “Add a pack” button. |
| `packs.remove.confirm` | Gỡ gói {name}? Các chiều dịch dùng gói này sẽ không còn cho tới khi bạn thêm lại. | Remove the pack {name}? The translations that use it will not be available until you add it again. |
| `packs.upload.uploading` | Đang tải lên | Uploading |
| `packs.upload.installing` | Đang kiểm và cài gói… | Checking and installing the pack… |
| `packs.upload.installed` | Đã cài gói {pack} bản {version}. | Installed the pack {pack}, version {version}. |
| `packs.upload.replaced` |  Thay cho bản {version}. |  It replaces version {version}. |
| `packs.upload.busy` | Đang tải một gói lên. Hãy đợi tới khi xong. | A pack is being uploaded. Wait until it is done. |
| `packs.remove.done` | Đã gỡ gói {name}. | Removed the pack {name}. |
| `packs.verify.pack_ok` | Toàn vẹn ({checked} tệp đã kiểm). | Intact ({checked} files checked). |
| `packs.verify.pack_failed` | Hỏng: {failed} tệp không khớp. | Damaged: {failed} files do not match. |
| `packs.verify.all_ok` | Mọi gói đều toàn vẹn. | All packs are intact. |
| `packs.verify.some_failed` | {count} gói bị hỏng. Hãy gỡ rồi thêm lại gói đó. | {count} packs are damaged. Remove them and add them again. |
| `packs.verify.none` | Chưa có gói nào để kiểm. | There are no packs to check. |
| `packs.error.upload_validation` | Engine không nhận tệp này (sai khuôn tải lên hoặc tệp quá lớn). | The engine did not accept this file (wrong upload format or the file is too large). |
| `packs.error.pack_invalid` | Tệp này không phải gói ngôn ngữ hợp lệ hoặc gói bị hỏng. Hãy lấy lại tệp gói. | This file is not a valid language pack, or the pack is damaged. Get the pack file again. |
| `packs.error.in_use_add` | Gói này đang được dùng trong phiên dịch. Dừng phiên rồi thử lại. | This pack is in use by a session. Stop the session and try again. |
| `packs.error.import_validation` | Engine không nhận đường dẫn tệp này. | The engine did not accept this file path. |
| `packs.error.import_not_found` | Không tìm thấy tệp đã chọn. Hãy chọn lại tệp gói. | The chosen file was not found. Choose the pack file again. |
| `packs.error.remove_validation` | Engine không chấp nhận tên gói này. | The engine did not accept this pack name. |
| `packs.error.remove_not_found` | Gói này không còn trên máy. Danh sách đã được đọc lại. | This pack is no longer on this computer. The list has been read again. |
| `packs.error.in_use_remove` | Gói đang được dùng trong phiên. Hãy dừng phiên trước khi gỡ gói. | The pack is in use by a session. Stop the session before removing it. |
| `packs.page.title` | Gói ngôn ngữ | Language packs |
| `packs.page.intro` | Mỗi gói là một mô hình chạy trên máy này (nhận dạng giọng nói, dịch). Thêm gói bằng tệp .zip; các chiều dịch ở trang Mở phiên suy ra từ những gói đã cài. | Each pack is a model that runs on this computer (speech recognition, translation). Add a pack as a .zip file; the languages on the Open session page come from the packs installed. |
| `packs.table.caption` | Các gói ngôn ngữ đã cài | Installed language packs |
| `packs.col.pack` | Gói | Pack |
| `packs.col.kind` | Loại | Type |
| `packs.col.scope` | Ngôn ngữ và chiều dịch | Languages and directions |
| `packs.col.size` | Dung lượng | Size |
| `packs.col.status` | Tình trạng | Status |
| `packs.col.license` | Giấy phép | License |
| `packs.col.origin` | Nguồn | Source |
| `packs.col.actions` | Thao tác | Actions |
| `packs.col.result` | Kết quả | Result |
| `packs.remove` | Gỡ | Remove |
| `packs.remove.aria` | Gỡ gói {pack} {version} | Remove the pack {pack} {version} |
| `packs.loading` | Đang đọc danh sách gói… | Reading the list of packs… |
| `packs.retry.list` | Đọc danh sách lại | Read the list again |
| `packs.verify.caption` | Kết quả kiểm tra gói | Result of the pack check |
| `packs.retry.verify` | Kiểm tra lại | Check again |
| `packs.licenses.loading` | Đang đọc giấy phép… | Reading the licenses… |
| `packs.licenses.none` | Chưa có giấy phép nào để hiện. | There are no licenses to show yet. |
| `packs.licenses.summary` | {component} ({license}), gói {pack} | {component} ({license}), pack {pack} |
| `packs.licenses.source` | Nguồn: {url} | Source: {url} |
| `packs.licenses.full` | Toàn văn giấy phép của {component} | Full license text of {component} |
| `packs.retry.licenses` | Đọc giấy phép lại | Read the licenses again |
| `packs.add` | Thêm gói | Add a pack |
| `packs.verify.button` | Kiểm tra gói | Check the packs |
| `packs.progress.label` | Tiến trình thêm gói | Progress of adding a pack |
| `packs.confirm.title` | Gỡ gói ngôn ngữ? | Remove this language pack? |
| `packs.confirm.yes` | Gỡ gói | Remove the pack |
| `packs.confirm.no` | Giữ lại | Keep it |
| `packs.licenses.heading` | Giấy phép | Licenses |
| `settings.advanced` | Nâng cao | Advanced |

## Kiểm trong Chromium thật (Playwright) với engine giả

Kịch bản `results/ui/u007b_browser_check.mjs` chạy với `results/ui/u007b_fake_engine.mjs` (mở rộng từ `u007a_fake_engine.mjs`: hai làn, `lane_ready` trễ 2,5 s, `POST /session/lane` 200/400/404/409, `lane_switched`, `stream_ms` tính từ đầu phiên, phát bản tin theo thứ tự tùy ý, cắt WebSocket). **Không phải engine sản phẩm.** Ảnh 1100×900:

1. `u007b_01_conversation_locked_vi.png`: hội thoại vừa bắt đầu; "Tiếng Anh" khóa kèm vòng quay; "Đang nghe: Tiếng Việt." Phím `2` và Space trong lúc khóa: **0** lời gọi `POST /session/lane`. Sau `lane_ready` nút mở.
2. `u007b_02_timeline_read_vi.png`: bản tin gửi lộn xộn (chữ tạm làn 1 lúc 1000 ms, chữ tạm làn 2 lúc 3000 ms, câu chốt làn 1 đến sau lúc 3500 ms): thứ tự trên màn hình "Xin chào, tôi là An." → "How are you today?" → "Tôi khỏe, cảm ơn." (câu chốt muộn về đúng chỗ).
3. `u007b_03_space_english_heard_vi.png`: Space → `{lane_id: 2}`; phím `2` (đang nghe) → `{lane_id: null}` và "Không nghe"; phím `1` → `{lane_id: 1}`.
4. `u007b_04_read_english_vi.png`: chọn đọc tiếng Anh → "Hello, I am An." / "How are you today?" / câu chưa dịch kèm dấu chờ `…`; Sao chép → `[00:00:01] Tiếng Việt: Hello, I am An.` + `[00:00:03] Tiếng Anh: How are you today?` + `[00:00:07] Tiếng Việt: Tôi khỏe, cảm ơn.` (cách nhau một dòng trống).
5. `u007b_05_after_drop_vi.png`: cắt WebSocket giữa phiên: trang nối lại, **nút giữ đúng trạng thái** (Việt đang nghe), 4 dòng còn nguyên, không lỗi console.
6. 409 do engine giả ép: một câu "Ngôn ngữ này chưa sẵn sàng…", trạng thái nút không đổi.
7. `u007b_06_settings_advanced_en.png`: Settings → Advanced (English): "Language packs", bảng gói, "Licenses"; `u007b_07_conversation_locked_en.png`, `u007b_08_conversation_running_en.png`: cùng màn hội thoại bằng English ("Listen to English", "Listening: English.", "Read subtitles in").

Quan sát: không có `localStorage`; không lỗi console (trừ `favicon` 404 của engine giả).

## `check_scope`

Chưa chụp `snapshot` ở đầu phiên (prompt không yêu cầu; phiên cloud không có `check_scope.py` với cây này). Thay bằng `git diff --name-only 98fe167 HEAD` (77 tệp):

```
results/ui/u007b_01_conversation_locked_vi.png
results/ui/u007b_02_timeline_read_vi.png
results/ui/u007b_03_space_english_heard_vi.png
results/ui/u007b_04_read_english_vi.png
results/ui/u007b_05_after_drop_vi.png
results/ui/u007b_06_settings_advanced_en.png
results/ui/u007b_07_conversation_locked_en.png
results/ui/u007b_08_conversation_running_en.png
results/ui/u007b_browser_check.mjs
results/ui/u007b_fake_engine.mjs
results/ui/u007b_mutate.py
results/ui/u007b_mutate_results.json
ui/src/kit/components/ChoiceToggles/ChoiceToggles.module.css
ui/src/kit/components/ChoiceToggles/ChoiceToggles.tsx
ui/src/kit/components/Disclosure/Disclosure.tsx
ui/src/kit/components/PageKeys/PageKeys.tsx
ui/src/kit/components/SubtitleLine/SubtitleLine.module.css
ui/src/kit/components/SubtitleLine/SubtitleLine.tsx
ui/src/kit/index.ts
ui/src/logic/shared/i18n/texts_en.ts
ui/src/logic/shared/i18n/texts_vi.ts
ui/src/logic/shared/results.ts
ui/src/logic/workflows/choose_session/adapters.ts
ui/src/logic/workflows/choose_session/configs.ts
ui/src/logic/workflows/choose_session/entities.ts
ui/src/logic/workflows/choose_session/routers.ts
ui/src/logic/workflows/choose_session/services.ts
ui/src/logic/workflows/choose_session/tests/adapters.test.ts
ui/src/logic/workflows/choose_session/tests/contract_conformance.test.ts
ui/src/logic/workflows/choose_session/tests/lane_switch.test.ts
ui/src/logic/workflows/choose_session/tests/services.test.ts
ui/src/logic/workflows/choose_session/tests/support.ts
ui/src/logic/workflows/connect_engine/configs.ts
ui/src/logic/workflows/connect_engine/services.ts
ui/src/logic/workflows/connect_engine/tests/retry_now.test.ts
ui/src/logic/workflows/connect_engine/tests/services.test.ts
ui/src/logic/workflows/connect_engine/tests/transcript.test.ts
ui/src/logic/workflows/export_diagnostics_ui/configs.ts
ui/src/logic/workflows/export_diagnostics_ui/services.ts
ui/src/logic/workflows/export_diagnostics_ui/tests/diagnostics.test.ts
ui/src/logic/workflows/manage_packs_ui/configs.ts
ui/src/logic/workflows/manage_packs_ui/services.ts
ui/src/logic/workflows/manage_packs_ui/tests/import_dialog.test.ts
ui/src/logic/workflows/manage_packs_ui/tests/services_routers.test.ts
ui/src/logic/workflows/manage_settings_ui/entities.ts
ui/src/logic/workflows/manage_settings_ui/routers.ts
ui/src/logic/workflows/manage_settings_ui/services.ts
ui/src/logic/workflows/manage_settings_ui/tests/read_language.test.ts
ui/src/logic/workflows/manage_settings_ui/tests/services_routers.test.ts
ui/src/logic/workflows/show_subtitles/configs.ts
ui/src/logic/workflows/show_subtitles/entities.ts
ui/src/logic/workflows/show_subtitles/routers.ts
ui/src/logic/workflows/show_subtitles/services.ts
ui/src/logic/workflows/show_subtitles/tests/show_subtitles.test.ts
ui/src/logic/workflows/show_subtitles/tests/timeline_read.test.ts
ui/src/main.tsx
ui/src/screens/pages/connection_status/ConnectionStatusPage.tsx
ui/src/screens/pages/diagnostics/DiagnosticsPage.tsx
ui/src/screens/pages/packs/PacksPage.tsx
ui/src/screens/pages/session/SessionPage.tsx
ui/src/screens/pages/session/listen_keys.ts
ui/src/screens/pages/session/tests/listen_keys.test.ts
ui/src/screens/pages/session/tests/page.test.tsx
ui/src/screens/pages/session/tests/support.tsx
ui/src/screens/pages/session/tests/u007a.test.tsx
ui/src/screens/pages/session/tests/u007b_listen.test.tsx
ui/src/screens/pages/session/tests/u007b_read.test.tsx
ui/src/screens/pages/session/use_listen.ts
ui/src/screens/pages/session/use_read_language.ts
ui/src/screens/pages/settings/SettingsPage.tsx
ui/src/screens/pages/settings/tests/advanced.test.tsx
ui/src/screens/pages/settings/tests/page.test.tsx
ui/src/screens/shared/SubtitleBoard.tsx
ui/src/screens/shared/tests/subtitle_board.test.tsx
ui/src/tests/i18n_source_scan.test.ts
ui/src/tests/kit_components_u007b.test.tsx
ui/src/tests/main_u007b.test.tsx
```

Không có tệp nào ngoài `ui/**` và `results/ui/u007b_*`; không đụng `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/`, không sửa tệp `results/` cũ, không thêm thư viện, không đổi `package*.json`.

## Chưa kiểm

- **Engine thật:** `POST /session/lane`, `lane_ready`, `lane_switched`, chữ `detail` thật (`lane=<id>` / `lane=none`), hạn xả 60 s thật, `stream_ms` thật của chữ tạm (điều kiện của D4), độ trễ đổi làn. Mọi thứ trên chạy với engine **giả** đúng hợp đồng.
- Micro thật, máy yếu thật, nhiều giọng, Windows, WebView2 (chế độ desktop), `native_dialogs` trong Cài đặt → Nâng cao (chỉ test jsdom có sẵn của trang Gói).
- Đọc màn hình thật (NVDA/Narrator) cho nhóm nút làn và Space/phím số; chỉ kiểm vai trò ARIA và văn bản bằng test.
- Hiệu năng hiển thị 3000 khối **trong trình duyệt** (chỉ có phép đo tầng logic và số lần vẽ trong jsdom).
- Hạn dừng 75 s trong trình duyệt (chỉ test logic với giao vận giả hết hạn; chờ thật 75 s không làm trên cloud).
- Bản English chưa ai rà (xem bảng chuỗi).
