# Plan phiên 022 — engine, CLOUD (E-014b-code: N làn trong translate_live, đổi làn, language_support, nợ audit E-014a)

Mã: E-014b-code · Soạn: Orchestrator, 05/11/2026 · Bản 1.0 · Hợp đồng **2.0.0** (làm rõ 05/11, cùng số phiên bản) · Quy tắc cloud: `.plans/cloud_run.md` · Ước 6-8 giờ. Chạy song song với U-007b và B-006 (`.plans/lanes/wave25c.toml`, làn E-014b).
Nguồn: roadmap v2 (E-014b), `audit_engine_session021c.md` (C2-C4), `audit_review_r001.md` (R1-01, R1-03), `audit_ui_session011c.md` (C2). **Không có G0, không đo, không gói thật** (chuyển sang E-014b-G0 trên máy, khi chủ dự án có usage trở lại).

## Điểm quan trọng khi chạy cloud

Credits cloud hết hạn **14:59 (GMT+7) 05/11**. Sau **mỗi Việc** (1-6): chạy pytest toàn bộ, commit (`CAC: E-014b step N ...`) và `git push origin cloud/e014b-code` (kể cả nhánh `claude/...` do môi trường giao). Việc nào chưa xong khi hết giờ vẫn còn trên nhánh, báo cáo ghi rõ làm tới đâu. Thứ tự việc đã xếp theo ưu tiên: **không bỏ Việc 1-3**.

## Đọc trước

`CLAUDE.md` (2, 4, 5, 6, 9); `.plans/cloud_run.md`; plan này và `session021_plan.md` (nền E-014a); hợp đồng 2.0.0: changelog, luật "Nhiều làn trong một phiên", "Thứ tự và định danh", "Tương thích cài đặt", kiểu `lane_*`, `language_support`, `translate_live.set_active_lane`, `manage_packs.get_language_support`, `session_started`, `user_settings`, notice `lane_ready`/`lane_switched`, log event `lane_switched`, `shared_values.max_lanes`; `results/engine/e013_report.md` và `e014a_code_report.md`; skill WCA (`04`-`07`). Baseline: pytest toàn bộ trước khi sửa, dán dòng tổng (kỳ vọng 17 đỏ, tất cả test hợp đồng cần phiên này làm xanh).

## Việc 1 — Nợ audit E-014a (nhỏ, làm đầu)

1. **C2:** bỏ cầu nối `allocate_segment_id` (Main trao cho recognize_speech; translate_live không còn giữ bộ đếm segment_id). `recognize_speech` dùng bộ đếm **một cho cả phiên, mọi làn** (đã có `_own_segment_id`; bỏ tham số `segment_id_source` nếu không còn dùng, giữ test dùng chung giữa làn). Sửa test tương ứng (hình dạng/thiết lập, không đổi khẳng định về hành vi: `segment_id` duy nhất toàn phiên).
2. **C4/R1-03:** `RecognizeSpeechService.end` khi luồng nền còn sống sau `end_join_timeout_ms`: **không** để `_evict` bỏ mô hình mà luồng ấy còn dùng (giữ khóa mô hình trong tập "đang dùng" tới khi luồng thực sự kết thúc), và `begin` cho phiên sau không được lấy mô hình đó trong lúc luồng cũ còn chạy trừ khi mô hình có khóa giải mã (đã có `_GuardedModel`: ghi rõ lựa chọn). Test bằng mô hình giả chặn.
3. **R1-01:** luồng thu micro chết do ngoại lệ ngoài dự kiến (`capture_audio`, `mic_lost` + `internal_error`) → phiên phải **kết thúc có báo lỗi** (cùng đường kết thúc như `recognition_failed`/`translation_failed`, `ended_reason` đã có trong hợp đồng), không để phiên "đang chạy" im lặng. **Không** thêm nhãn/mã lỗi/notice mới. Tái hiện bằng `Harness` của `engine/tests/capture_audio` (xem phụ lục A.5 của `results/review/r001_report.md`): trước sửa phiên vẫn chạy, sau sửa phiên kết thúc `error`; phép cắn ngược lại.

## Việc 2 — `manage_packs.get_language_support` + HTTP

`GET /packs/languages` → `language_support { speech_languages, reachable }`: `speech_languages` = các ngôn ngữ có gói nhận dạng đã cài; `reachable` = mọi `direction` có `pack_route` (trực tiếp hoặc qua tiếng Anh), kể cả chiều qua tiếng Anh; không chứa cặp trùng nguồn-đích. Dữ liệu từ `manifest` của gói đã cài (quy ước 5), không ghi cứng ngôn ngữ. Router + `web/routes.py` + Guard (token/Host/Origin) + test hợp đồng + `test_contract_coverage`.

## Việc 3 — `translate_live` N làn

1. `session_request.lanes` (HTTP `POST /session/start`): kiểm theo hợp đồng (1..`max_lanes`, `source_lang` đôi một khác nhau, `target_langs` không rỗng/không trùng, mỗi cặp có `pack_route` trừ đích trùng nguồn: sai cấu trúc 400, thiếu gói 404 `ERR_PACK_MISSING`), `lane_id` = thứ tự trong `lanes`. `max_lanes` đọc từ `shared_values` (không ghi cứng 2); thêm vào `engine/configs/shared_values.toml` đúng nguyên văn hợp đồng cùng các mã notice/tên log mới (`lane_ready`, `lane_switched`) → test `test_shared_values_toml_matches_contract_verbatim` xanh.
2. Dựng làn: làn 1 nạp trước và là `active_lane_id` ngay khi `ready`; các làn còn lại nạp **ở nền**, xong thì phát notice `lane_ready` và đặt `lane_info.ready = true`. `session_started`/`GET /session/current` mang `lanes` (list[lane_info]) và `active_lane_id`. Mỗi làn một lần chạy nhận dạng + một lần dịch (nhiều đích, `translation_target`); mô hình dùng chung (E-014a).
3. `set_active_lane` (`POST /session/lane`, `lane_switch_request {session_id, lane_id|null}` → `lane_switch_result {active_lane_id}`): 400 sai định dạng; 404 phiên hoặc làn không có; **409 `ERR_CONFLICT` khi làn chưa `ready`** hoặc phiên không đang chạy. Thành công: gọi `recognize_speech.set_lane_gate` (làn cũ chốt nốt câu dở, làn mới mở cổng), phát notice `lane_switched` và sự kiện nhật ký `lane_switched` kèm `value_ms` (đồng hồ đơn điệu, từ lúc nhận lệnh đến lúc cổng đổi). `lane_id = null` = không làn nào nghe. Chuyển sang chính làn đang nghe: 200, không phát thông báo.
4. Mọi `display_item` (`source_partial`, `source_final`, `translation`) mang `lane_id`; mọi bản dịch của cùng câu chốt cùng `segment_id` và `lane_id`, khác `language`; `publish_subtitles` (`stream_message`) giữ nguyên hình dạng 2.0.0; nhật ký (`log_event`) dùng đuôi `;lane=N` ở `final_emitted` (đã làm ở E-014a).
5. Dừng phiên: dừng mọi làn, **xả câu dở theo thứ tự làn** rồi mới đóng; `session_summary` đúng hợp đồng; phiên tệp (`engine replay` / `replay-web`) dựng một làn từ `direction` như E-014a (bench không đổi).
6. Test với bộ giả (`FakePorts` + hai làn): chuyển làn giữa lúc nói (câu cũ vẫn chốt và dịch đủ trước/sau thông báo `lane_switched`), 409 khi làn chưa `ready`, `null`, hai lần dừng, làn nền nạp lỗi (phiên tiếp tục với làn 1, làn lỗi báo notice theo hợp đồng nếu có nhãn; nếu hợp đồng không có nhãn cho trường hợp này thì dừng và báo Orchestrator). **N = 3 bằng bộ giả** (cấu hình `max_lanes` tăng trong test): dựng được 3 làn, xoay vòng cổng, chứng minh thiết kế tổng quát; ghi rõ "chưa kiểm bằng gói thật".

## Việc 4 — `manage_settings`: trường mới và mặc định ngôn ngữ giao diện

1. `user_settings` 12 trường (hợp đồng 2.0.0): thêm `session_mode`, `conversation_languages`, `read_language`; tệp cài đặt cũ (thiếu trường mới) **vẫn hợp lệ**, nhận mặc định (`'one_way'`, `[]`, `null`), không ghi đè tệp cho tới khi người dùng lưu. Từ chối trường thừa, đủ nhãn 400/200 theo hợp đồng.
2. **Mặc định `ui_language`** (audit ui C2): khi **chưa có tệp cài đặt**, `GET /settings` trả `ui_language` theo ngôn ngữ hiển thị của Windows (`vi*` → `vi`, khác → `en`); đọc ở Main (qua `GetUserDefaultLocaleName` hoặc `locale`; lỗi/không xác định → `vi`, giá trị cũ), truyền xuống Configs như một giá trị môi trường có tên; **không** thêm trường hay điểm giao tiếp. Giá trị đã lưu luôn thắng. Test bằng nguồn ngôn ngữ giả (`vi-VN`, `en-US`, `ru-RU`, lỗi).

## Việc 5 — Bộ test hợp đồng và độ phủ

Sau Việc 2-4 các test hợp đồng đỏ của E-014a (translate_live 6, publish_subtitles 3, manage_packs 3, manage_settings 2, export_diagnostics 1, contract_config 1, web/contract_coverage 1) phải **xanh bằng cách làm mã đúng hợp đồng, không sửa test hay danh sách hoãn để qua**. Test nào không thể xanh vì hợp đồng mâu thuẫn mã: dừng và báo.

## Việc 6 — Phép cắn, báo cáo

Phép cắn (mỗi phép đỏ ≥ một test, khôi phục sau): (a) `lane_id` bị bỏ khỏi `display_item`; (b) `set_active_lane` cho phép làn chưa ready; (c) chuyển làn không gọi `set_lane_gate`; (d) làn nền nạp sai làm hỏng làn 1; (e) `ended_reason` im lặng khi luồng thu chết; (f) `languages` liệt kê cặp chưa có `pack_route`; (g) `max_lanes` ghi cứng 2; (h) mặc định `ui_language` ghi đè giá trị đã lưu; (i) tệp cài đặt cũ bị báo lỗi; (j) `segment_id` trùng giữa hai làn; (k) dừng phiên không xả làn dở theo thứ tự. 
Giao: `results/engine/e014b_code_report.md`: một dòng; tiến độ từng Việc; pytest mốc và cuối (kỳ vọng **0 đỏ** nếu xong hết; khác thì nêu từng test); bảng phép cắn; **chưa kiểm** (G0, phép đo, e2e gói thật, Windows, VAD thật); phần cần Orchestrator. Nhánh `cloud/e014b-code`.

## Điều không làm

Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`, `engine/tests/spikes/**`, tệp `results/` cũ. Không thêm thư viện. Không thêm trường/mã lỗi/notice/điểm giao tiếp ngoài hợp đồng. Không đặt `translate_model_lock = "none"` (thuộc G0). Không sửa test hay ngưỡng cho qua. Số đo cloud không đưa vào báo cáo như số đo.

## Dừng và báo khi

Hợp đồng mâu thuẫn với mã theo cách không làm được; cần trường/mã/điểm giao tiếp ngoài hợp đồng; test cũ cần đổi khẳng định về hành vi (không chỉ hình dạng); nhóm đỏ không thuộc danh sách 17 xuất hiện ở baseline.
