# ===WCA-CHECKPOINT-START===
# workflow: main
# clause: clause_b_engine
# component: main
# last_updated_by: coding-agent@2026-11-22#E027
# last_updated_at: 2026-11-22T12:40:00+07:00
#
# EXPERIENCES:
#   - id: main-EXP-E014b
#     content: >
#       E-014b: Main đọc max_lanes từ shared_values (TranslateLiveConfig.from_values(..., max_lanes=)), đọc ngôn ngữ hiển thị hệ điều hành bằng detect_system_locale() (GetUserDefaultLocaleName trên Windows, locale.getlocale() nơi khác; lỗi -> None) rồi trao cho ManageSettingsConfig.system_locale. Không còn trao segment_id_source cho recognize_speech.
#   - id: main-EXP-E015
#     content: >
#       E-015: detect_system_locale() trên Windows đọc NGÔN NGỮ GIAO DIỆN (GetUserDefaultUILanguage -> LCIDToLocaleName), không còn locale định dạng vùng (GetUserDefaultLocaleName của E-014b). Đường tiêm reader giữ nguyên; giá trị đã lưu trong cài đặt vẫn thắng.
#   - id: main-EXP-E018
#     content: >
#       E-018: lệnh con cli translate-text (--input <text_translation_order.json>) đăng ký trong CLI_COMMANDS. build_text_translation_router dựng RIÊNG (không gọi build_pipeline_routers): manage_packs, manage_glossary,
#       manage_settings, translate_text, translate_live; các cổng thu âm/nhận dạng/phát phụ đề của PipelinePorts là _port_not_wired (gọi nhầm -> lỗi rõ). Import muộn: không nạp sounddevice/sherpa_onnx/soxr (có test).
#       web/desktop từ chối lệnh con như replay (mã thoát 2).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       E-015: ngôn ngữ giao diện mặc định theo ngôn ngữ giao diện Windows; reader tiêm cho vi-VN, en-US, vi, fr-FR, rỗng, lỗi ra vi/en/vi/en/vi/vi.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\main\test_main_system_locale.py -q; phép cắn: nhân GetUserDefaultUILanguage() với 0; pytest toàn bộ ×3
#     result: >
#       20 passed; phép cắn: 1 failed; toàn bộ ×3: 2424 passed, 3 skipped mỗi lần. Chưa thử trên máy có ngôn ngữ giao diện khác ngôn ngữ vùng.
#     recorded_at: 2026-11-06T18:00:00+07:00
#   - claim: >
#       Chế độ cli in đúng một dòng error_body và mã thoát đúng; module cấm bị từ chối; web/desktop thoát 1.
#     how: >
#       engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm>  (không lệnh con, và
#       import-pack); thêm thư mục tạm chứa torch\__init__.py vào PYTHONPATH; không --mode.
#     result: >
#       {"code":"ERR_VALIDATION","message":"missing subcommand","details":null} exit 2;
#       {"code":"ERR_VALIDATION","message":"unknown subcommand: import-pack","details":null} exit 2;
#       {"code":"ERR_INTERNAL","message":"forbidden module importable: torch","details":null} exit 1;
#       không --mode: stdout rỗng, exit 1.
#     recorded_at: 2026-10-22T16:10:00+07:00
#   - claim: >
#       engine replay chạy thật qua Main với bốn gói thật trên test_wavs của nhà phát hành; import-pack không nạp thư viện âm
#       thanh/mô hình; bảng lệnh con đúng {import-pack, replay}.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\main -q (47 test); và với LT_PACKS_DIR, LT_MODELS_DIR đặt:
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e -m e2e -s -q
#     result: >
#       47 passed; e2e 4 passed: mã thoát 0, session_summary source_ended, final_segment_count 3, translated_segment_count 3
#       (vi->en), 0 bản dịch (vi->vi), mọi text null khi log_text=false, en->vi 2 câu chốt 2 bản dịch.
#     recorded_at: 2026-10-23T18:25:00+07:00
#   - claim: >
#       Chế độ web chạy thật qua Main: tiến trình engine in đúng một dòng `listening:` (token ở đó và không nơi nào khác), 401 không token,
#       200 với token, dừng bằng Ctrl+Break trên Windows thoát 0, cài đặt còn nguyên sau khi khởi động lại; test_main_web.py xanh.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\main -q  và  (không cần mô hình)
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_web.py -m e2e -s -q  với LT_PACKS_DIR, LT_MODELS_DIR đặt
#     result: >
#       tests\main nằm trong 610 passed x3 của làn E-007a; e2e web 4 passed (44 s). Khởi động `--mode web` tới dòng listening: 1,33 s.
#     recorded_at: 2026-10-24T09:45:00+07:00
#   - claim: >
#       engine replay-web chạy thật: máy chủ web thật + Router phát phụ đề thật, tiến trình cli, mô hình thật vi->en và vi->vi; giao
#       diện giả (WebSocket + render_ack dồn) nhận đủ phụ đề, ui_rendered đúng client_id, đóng 1001 trước khi stdout in một dòng, tệp
#       sẵn sàng bị xóa, token không ở stdout/stderr/nhật ký; không giao diện: 503 mã thoát 8.
#     how: >
#       $env:LT_PACKS_DIR='E:\LiveTranslate_models\packs'; $env:LT_MODELS_DIR='E:\LiveTranslate_models'; engine\.venv\Scripts\python
#       -m pytest engine\tests\e2e\test_e2e_replay_web.py -m e2e -q (và tests\main\test_main_replay_web.py không cần mô hình)
#     result: >
#       e2e 6 passed (84 s); tests\main\test_main_replay_web.py 35 passed. Chạy tay: giao diện thật (ui\dist trong trình duyệt của
#       ứng dụng, view=subtitles_only) hiện 3 câu vi và 3 bản dịch en, summary source_ended final 3 translated 3, 11 dòng
#       ui_rendered, thoát 0.
#     recorded_at: 2026-10-27T09:34:00+07:00
#
#   - claim: >
#       E-014a-code (cloud, Linux, Python 3.13.18, ctranslate2 4.8.3, sherpa-onnx 1.13.8, numpy 1.26.4, pytest 9.1.1): pytest toàn bộ ba lần liên tiếp cho cùng kết quả;
#       phần đỏ chỉ gồm test đối chiếu hợp đồng của phần E-014b. KHÔNG phải số đo hiệu năng (không đo gì).
#     how: >
#       cd engine && .venv/bin/python -m pytest -q   (x3)
#     result: >
#       Mốc đầu (trước khi sửa): 24 failed, 2163 passed, 48 skipped. Sau: 17 failed, 2224 passed, 48 skipped, ba lần như nhau. 17 đỏ = test hợp đồng của
#       translate_live (6), publish_subtitles (3), manage_packs (3), manage_settings (2), export_diagnostics (1), contract_config (1), web/contract_coverage (1).
#     recorded_at: 2026-11-04T18:00:00+07:00
#
#   - claim: >
#       E-026: Main đọc environment_config.sentence_assembly (+ biến môi trường ghi đè) qua resolve_sentence_assembly và trao cho TranslateLiveConfig
#       ở cả ba chỗ dựng (build_pipeline_routers, build_text_translation_router, replay-web).
#     how: >
#       tests\main est_main_sentence_assembly.py (14 test).
#     result: >
#       sáu thư mục (manage_packs, translate_text, recognize_speech, translate_live, contract, main) với LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5
#       và LT_MODELS_DIR=E:\LiveTranslate_models: 1174 passed, 8 skipped, 0 failed, ba lần liên tiếp (47:25, 16:57, 17:45), 22/11/2026; log
#       results/engine/e026_pytest_20261122_090424.log
#     recorded_at: 2026-11-22T12:00:00+07:00
#   - claim: >
#       E-027: Main KHÔNG đổi mã; cờ sentence_assembly (E-026) vẫn là công tắc duy nhất: bật thì translate_live trao punct_pack và recognize_speech ghép câu, tắt thì y hệt 4.0.x.
#     how: >
#       engine replay thật vi->en trên vi-dev-001 với LT_SENTENCE_ASSEMBLY=0 và =1 (tests/e2e/test_replay_sentence_assembly.py, -m e2e).
#     result: >
#       Cờ tắt: không có sentence_committed/punct_applied, 24 câu chốt ASR; cờ bật: 14 câu chốt, mọi câu dịch xong (final_segment_count = translated_segment_count), chunks_dropped 0. 22/11/2026.
#     recorded_at: 2026-11-22T12:40:00+07:00
#
# NOTES:
#   - content: >
#       Đăng ký lệnh con cli: thêm vào CLI_COMMANDS (từ điển tên lệnh -> hàm) ngay dưới định nghĩa nó. Hàm
#       nhận (args: list[str], context: EngineContext) và trả (nhãn: int, thân: dict); nhãn là nhãn kết quả
#       của api_contract (200, 400...), thân là đối tượng kiểu được ref hoặc error_body. Main in thân bằng
#       đúng một lần gọi print_result và thoát bằng cli_exit_codes[nhãn]. Hàm lệnh con không tự print.
#       Bảng hiện có import-pack (E-002) và replay (E-006).
#     written_at: 2026-10-22
#   - content: >
#       Nhận event_log: Main tạo một đối tượng duy nhất (prepare_runtime) và trao qua EngineContext.event_log
#       cho Adapters/Services của workflow cần nó (hợp đồng: consumed_by). Workflow không import mã của
#       prepare_runtime. Mở rộng environment_config: thêm khóa vào configs/engine.toml, thêm trường vào
#       EngineConfig và build_config; cổng, token, origin phát triển thuộc E-007.
#     written_at: 2026-10-22
#   - content: >
#       Thứ tự thực tế: đọc engine.toml TRƯỚC khi phân tích tham số (cần bảng mã thoát và danh sách module
#       cấm để báo lỗi tham số ở chế độ cli); sau đó phân tích tham số, kiểm cấm module, rồi mới đọc
#       shared_values.toml và ráp nối. Lỗi phân tích tham số ở chế độ cli (--mode cli) -> ERR_VALIDATION,
#       mã thoát 2. stdout của chế độ cli chỉ có một dòng JSON ASCII (ensure_ascii) để không phụ thuộc
#       bảng mã của bảng điều khiển; thông báo người đọc ra stderr (đã reconfigure UTF-8).
#     written_at: 2026-10-22
#   - content: >
#       import-pack (E-002): Main chỉ ánh xạ đối số (--input <json> hoặc --archive_path <đường dẫn>, loại trừ
#       nhau; cả hai hay không cái nào, hoặc tệp JSON không đọc được/không phải đối tượng -> nhãn 400) thành
#       import_order rồi gọi ManagePacksRouter.import_pack_cli; mọi kiểm tra còn lại ở Routers. Workflow
#       manage_packs được ráp theo ngày giờ gọi lệnh (lazy import) với EngineConfig.packs_dir, engine_version và
#       event_log của Main. Chưa ráp capture_audio và inspect_audio_input (E-003, thuộc E-004/E-006).
#     written_at: 2026-10-23
#   - content: >
#       replay (E-006): --input <tệp JSON file_session_request> (bắt buộc; thiếu, không đọc được, không phải đối tượng, cờ lạ
#       -> nhãn 400). build_session_router chỉ nối dây, theo thứ tự: manage_packs, manage_glossary, translate_text (glossary_lookup
#       = ManageGlossaryRouter.get_glossary_local), publish_subtitles, recognize_speech (ba đầu nhận = phương thức của
#       TranslateLiveRouter qua _LateBound vì translate_live dựng sau), capture_audio (chunk_sink = RecognizeSpeechRouter.accept_audio,
#       trả (nhãn, thân) nên capture đếm khối rơi theo nhãn; notice_sink qua _LateBound), cuối cùng translate_live với PipelinePorts.
#       Import muộn trong hàm: import-pack không nạp sounddevice/sherpa-onnx/ctranslate2 (có test). Cấu hình mỗi workflow đọc
#       bằng read_workflow_configs của chính nó; shared_values.toml cấp audio_pcm_format và pack_file_layouts; engine_version và
#       app_version từ EngineConfig. Ctrl+C: run_file_session dừng phiên rồi ném lại KeyboardInterrupt, run() in ERR_INTERNAL
#       "interrupted" (mã thoát 1).
#     written_at: 2026-10-23
#   - content: >
#       Chế độ web (E-007a): Main chỉ ráp. web_command đọc bảng [web] của engine.toml thành WebConfig (ui_dist_dir tương đối với gốc kho =
#       cha của engine\), dựng build_web_routers (năm Router: translate_live, manage_packs, manage_glossary, manage_settings,
#       inspect_audio_input; manage_packs và manage_glossary là đúng một đối tượng dùng chung với chuỗi phiên, vì build_session_router
#       nay là build_pipeline_routers(...)["translate_live"]), sinh token secrets.token_urlsafe(32) và trao cho launcher.run_web; token
#       chỉ ở bộ nhớ và đúng một dòng stderr `listening:`. Kiểm token/Host/Origin, bảng tuyến, trang tĩnh nằm ở cross_cutting/web_server/,
#       không ở Main. on_shutdown = launcher.stop_active_session(translate_live) (dừng phiên đang chạy, rồi finally của run() đóng
#       event_log). Tham số mới --port (int) và --no-browser; dùng với --mode cli là ERR_VALIDATION (mã thoát 2). Chế độ web không có lệnh
#       con (đưa vào: ERR_VALIDATION ra stderr, mã thoát 2). Import nặng (fastapi, uvicorn, sherpa-onnx...) chỉ trong web_command và
#       build_*_routers: chế độ cli vẫn không nạp gì ngoài thư viện chuẩn. Không có đường vòng nạp hồ sơ máy: ở E-007a POST
#       /session/start trả 503 ERR_NOT_READY cho tới khi E-008 gọi apply_profile.
#     written_at: 2026-10-24
#   - content: >
#       Test cũ đổi vì tiền đề cũ ("chế độ web chưa có") hết hiệu lực, hành vi được bảo vệ giữ nguyên: test_default_mode_is_web_and_not_available
#       (bỏ; thay bằng tests/main/test_main_web.py), test_decoy_local_appdata_untouched (chạy --mode desktop thay cho mặc định), và
#       test_replay_is_cli_only (từ chối lệnh con ở chế độ web: mã thoát 2 thay cho 1, vẫn stdout rỗng, không khởi động máy chủ).
#     written_at: 2026-10-24
#   - content: >
#       Còn lại cho E-008: run_calibration và assess_machine (hồ sơ máy -> TranslateLiveRouter.apply_profile). E-009: diagnostics (http_download
#       dùng token query, guard đã hỗ trợ).
#     written_at: 2026-10-24
#   - content: >
#       E-007b: build_web_routers có sáu Router; publish_subtitles là CÙNG đối tượng với chuỗi phiên (test_web_routers_reuse_the_pipeline_...), nên
#       WebSocket, /clock/probe và translate_live dùng một seq và một lịch sử. Bảng [web] có thêm ws_max_clients, ws_max_message_bytes,
#       ws_send_timeout_s, ws_poll_interval_s.
#     written_at: 2026-10-24
#   - content: >
#       E-008: build_web_routers có tám Router. inspect_hardware (EngineConfig.data_root để đo ổ đĩa) và assess_machine (profile_file) dựng ở đây; assess_machine nhận Router
#       (không phải Services) của inspect_hardware, manage_packs, translate_live — đúng các đối tượng dùng chung với chuỗi phiên. build_pipeline_routers truyền
#       EngineConfig.calibration_clips_dir (engine\calibration\, cố định theo vị trí main.py, không theo --data-root) cho TranslateLiveConfig. Main KHÔNG gọi assess lúc khởi động:
#       giao diện gọi POST /machine/assess một lần mỗi lần mở (hồ sơ còn hợp lệ thì chỉ áp dụng lại, không hiệu chuẩn). Chế độ cli không đổi (hai workflow chỉ có điểm
#       http/in_process, không lệnh con). Còn lại cho E-009: diagnostics.
#     written_at: 2026-10-24
#   - content: >
#       E-009: build_web_routers có chín Router; export_diagnostics nhận log_dir, exports_dir (EngineConfig), cờ accept_target_path (tham số
#       từ khóa của build_web_routers, False ở web; E-010 truyền True ở desktop) và settings.get_settings_local của CHÍNH Router manage_settings
#       đang phục vụ GET/PUT /settings. Workflow đọc nhật ký từ đĩa (event_log chỉ ghi), nên không nhận event_log. Chế độ cli không đổi.
#     written_at: 2026-10-25
#   - content: >
#       E-009b: build_pipeline_routers dựng thêm ManageSettingsRouter (cho engine replay cũng có cờ glossary_enabled):
#       TranslateTextRouter nhận settings.get_settings_local làm settings_lookup, build_web_routers dùng lại ĐÚNG đối tượng đó (không
#       có hai bản cài đặt). Main nối translate_live.get_packs_in_use vào ManagePacksService qua _LateBound.call (không đối số) để
#       gỡ/nhập đè gói đang dùng là 409; build_manage_packs_router nhận packs_in_use (None = cli import-pack, luôn rỗng).
#       PipelinePorts có thêm wait_for_subscriber (publish_subtitles). ManageSettingsConfig.from_values nhận
#       subtitle_font_scale_range của shared_values; WebConfig.from_values nhận subtitle_stream_close_codes.
#     written_at: 2026-10-27
#   - content: >
#       engine replay-web (E-009b R1-R7): replay_web_command(args, context, routers_factory=None) đăng ký trong CLI_COMMANDS. Thứ tự:
#       parse_replay_web_args (hai cờ bắt buộc, --ready-file tuyệt đối, cha có sẵn, chưa tồn tại) -> kiểm đơn bằng
#       parse_web_replay_order của translate_live.routers (TRƯỚC khi mở máy chủ) -> build_web_routers ->
#       launcher.start_background_server (không in địa chỉ, chờ started VÀ một kết nối TCP) -> write_ready_file (tệp tạm +
#       os.replace) -> routers['translate_live'].run_web_file_session -> finally: server.stop, xóa tệp. run() in một dòng JSON sau
#       khi handler trả (máy chủ đã tắt). Hạn nằm ở engine.toml [replay_web] (server_start_timeout_s 30, server_stop_timeout_s 10,
#       ready_file_temp_suffix). Token chỉ đi qua tệp sẵn sàng.
#     written_at: 2026-10-27
#   - content: >
#       Test cũ đổi theo hợp đồng 1.2.0 / thay đổi mới (điều cấm 11, không nới ngưỡng): tests/main/test_main_import_pack.py,
#       test_main_replay.py, test_main_web.py (bảng lệnh con nay có replay-web);
#       test_main_web.py::test_web_routers_reuse_the_pipeline_... (marker có manage_settings vì build_pipeline_routers dựng nó).
#       tests/web/web_support.py make_config thêm ws_close_codes.
#     written_at: 2026-10-27
#   - content: >
#       E-009e: run() đọc [process_qos] của engine.toml (ProcessQosConfig.from_values; thiếu/sai kiểu -> ValueError, in ERR_INTERNAL) và gọi
#       cross_cutting.process_qos.apply_process_qos đúng MỘT lần, sau kiểm module cấm và TRƯỚC build_config/event_log/Router/luồng nặng, ở
#       cli, web và desktop. enabled = false thì hàm không làm gì. Lỗi API Windows chỉ thành một dòng stderr, không sập.
#     written_at: 2026-10-30
#   - content: >
#       P-001a: ENGINE_DIR và REPO_ROOT qua resolve_base_dirs. Bản đóng băng (sys.frozen): ENGINE_DIR = sys._MEIPASS (_internal), REPO_ROOT = thư
#       mục chứa engine.exe (nơi đặt ui\dist và data); thiếu _MEIPASS -> RuntimeError. Không đóng băng: như cũ (cha của main.py).
#     written_at: 2026-10-31
#   - content: >
#       E-010: chế độ desktop. desktop_command(args, context, engine_toml, routers_factory=None, ports=None) chỉ nối dây: DesktopConfig/[desktop], build_web_routers
#       với accept_target_path=True (functools.partial; Router dựng muộn, sau mutex), launcher.start_background_server (luồng nền) cho cửa sổ ở luồng chính,
#       NativeDialogsBridge (js_api) với [native_dialogs], launcher.run_web làm lối lùi về web với CÙNG Router. Vòng đời, mutex, lùi, canh máy chủ nằm ở
#       cross_cutting/desktop_shell; hộp thoại ở cross_cutting/native_dialogs. Lệnh con ở desktop: ERR_VALIDATION, mã 2 (như web). Mọi ghi chữ qua
#       cross_cutting/safe_io (stdout/stderr có thể là None khi đóng băng không cmd). process_qos vẫn gọi đúng một lần cho cả ba chế độ.
#     written_at: 2026-10-31
#   - content: >
#       Test cũ đổi vì tiền đề "desktop chưa có" hết hiệu lực (điều cấm 11 không vi phạm, hành vi được bảo vệ giữ): tests/main/test_main_cli.py
#       test_desktop_mode_not_available -> test_desktop_mode_rejects_a_subcommand_without_opening_a_window; test_decoy_local_appdata_untouched
#       không chạy --mode desktop nữa (nó sẽ mở cửa sổ thật; phần data_root của desktop do tests/desktop và e2e phủ).
#     written_at: 2026-10-31
#   - content: >
#       E-014a-code: recognize_speech nhận segment_id_source = translate_live.allocate_segment_id (qua live.target, ràng muộn) và PipelinePorts có set_lane_gate = recognize.set_lane_gate.
#     written_at: 2026-11-04
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
#   - content: >
#       E-026: engine.toml thêm sentence_assembly = false và sentence_assembly_env_var = "LT_SENTENCE_ASSEMBLY"; giá trị biến: 1/true/yes/on hoặc
#       0/false/no/off/rỗng, giá trị khác ném ValueError (không đoán). Khóa mới nằm trong tệp engine.toml, KHÔNG thêm vào EngineConfig của
#       prepare_runtime (Main đọc thẳng tệp). shared_values.toml đã đồng bộ nguyên văn 2.6.0.
#     written_at: 2026-11-22
#   - content: >
#       E-030: sentence_assembly mặc định TRUE ở engine.toml (chủ dự án chọn 24/11/2026); LT_SENTENCE_ASSEMBLY=0 tắt. Thiếu gói punct thì route gửi punct_pack = null và engine chạy;
#       gói punct có mặt nhưng nạp lỗi thì begin_recognition ném (500 + pack_load_failed), phiên không mở. G10 (3 làn, 694 s): đỉnh working set +220 MB, một phiên punct dùng chung.
#       D-7 không tái hiện (p95 punct_applied 32 ms cả hai trạng thái; process_qos đã tắt giảm tốc từ E-009e). Chi tiết: results/engine/e030_report.md.
#     written_at: 2026-11-24
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import tomllib
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

# E-009g: OpenBLAS của numpy cấp sẵn một đệm 32 MB cho MỖI luồng logic (11-12 khối, ~350 MB commit chưa chạm) ngay lúc import numpy; engine chỉ dùng
# numpy cho việc nhẹ. Phải đặt TRƯỚC mọi import kéo numpy. setdefault: người vận hành vẫn ghi đè được bằng biến môi trường.
OPENBLAS_THREADS_ENV, OPENBLAS_THREADS_VALUE = "OPENBLAS_NUM_THREADS", "1"
os.environ.setdefault(OPENBLAS_THREADS_ENV, OPENBLAS_THREADS_VALUE)

from cross_cutting import process_qos
from cross_cutting.safe_io import write_stderr, write_stdout



def resolve_base_dirs(frozen: bool, meipass: str | None, executable: str, module_file: str) -> tuple[Path, Path]:
    """(ENGINE_DIR, REPO_ROOT). Bản đóng băng (PyInstaller onedir): ENGINE_DIR = _internal (sys._MEIPASS), REPO_ROOT = thư mục
    chứa engine.exe; không dựa vào __file__ giả lập của PyInstaller. Thiếu _MEIPASS khi frozen: lỗi rõ ràng, không đoán."""
    if frozen:
        if not meipass:
            raise RuntimeError("frozen build without sys._MEIPASS")
        return Path(meipass).resolve(), Path(executable).resolve().parent
    engine_dir = Path(module_file).resolve().parent
    return engine_dir, engine_dir.parent


ENGINE_DIR, REPO_ROOT = resolve_base_dirs(
    bool(getattr(sys, "frozen", False)), getattr(sys, "_MEIPASS", None), sys.executable, __file__
)
ENGINE_TOML = ENGINE_DIR / "configs" / "engine.toml"
SHARED_VALUES_TOML = ENGINE_DIR / "configs" / "shared_values.toml"
PREPARE_RUNTIME_TOML = ENGINE_DIR / "workflows" / "prepare_runtime" / "configs.toml"
MANAGE_PACKS_TOML = ENGINE_DIR / "workflows" / "manage_packs" / "configs.toml"

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_INTERNAL = 500
ERR_VALIDATION = "ERR_VALIDATION"
ERR_INTERNAL = "ERR_INTERNAL"
MODES = ("cli", "web", "desktop")
DEFAULT_MODE = "web"
MODE_WEB = "web"
MODE_DESKTOP = "desktop"
MODE_CLI = "cli"
WEB_ONLY_OPTIONS = ("--port", "--no-browser")
TOKEN_BYTES = 32


@dataclass(frozen=True)
class EngineConfig:
    data_root: str
    log_dir: str
    log_max_total_mb: int
    packs_dir: str
    profile_file: str
    settings_file: str
    glossary_file: str
    exports_dir: str
    engine_version: str
    app_version: str
    calibration_clips_dir: str


@dataclass(frozen=True)
class EngineContext:
    config: EngineConfig
    event_log: object


CliHandler = Callable[[list[str], EngineContext], tuple[int, dict]]
CLI_COMMANDS: dict[str, CliHandler] = {}


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        raise UsageError(message)


LOCALE_NAME_MAX_LENGTH = 85  # LOCALE_NAME_MAX_LENGTH của Windows (ký tự, gồm ký tự kết thúc)


def _read_os_locale_name() -> str | None:
    if sys.platform == "win32":
        import ctypes

        # E-015: Windows display (UI) language, not the regional-format locale. The UI LANGID is turned into a locale name.
        kernel32 = ctypes.windll.kernel32
        language_id = kernel32.GetUserDefaultUILanguage()
        if not language_id:
            return None
        buffer = ctypes.create_unicode_buffer(LOCALE_NAME_MAX_LENGTH)
        written = kernel32.LCIDToLocaleName(language_id, buffer, LOCALE_NAME_MAX_LENGTH, 0)
        return buffer.value if written > 0 else None
    import locale

    return locale.getlocale()[0]


def detect_system_locale(reader=None) -> str | None:
    """(E-015: trên Windows là GetUserDefaultUILanguage, không còn GetUserDefaultLocaleName.) Tên ngôn ngữ hiển thị của hệ điều hành (ví dụ 'vi-VN') cho ManageSettingsConfig.system_locale; None nếu không xác định hoặc đọc lỗi.
    reader tiêm được để test (E-014b Việc 4)."""
    try:
        name = (reader or _read_os_locale_name)()
    except Exception:
        return None
    return name if isinstance(name, str) and name.strip() else None


def read_toml(path: Path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = _Parser(prog="engine", add_help=False, allow_abbrev=False)
    parser.add_argument("--mode", choices=MODES, default=DEFAULT_MODE)
    parser.add_argument("--data-root", dest="data_root", default=None)
    parser.add_argument("--port", dest="port", type=int, default=None)
    parser.add_argument("--no-browser", dest="no_browser", action="store_true")
    parser.add_argument("command", nargs="?", default=None)
    args, extras = parser.parse_known_args(argv)
    args.rest = extras
    return args


def peek_mode(argv: list[str]) -> str:
    for i, token in enumerate(argv):
        if token == "--mode" and i + 1 < len(argv):
            return argv[i + 1]
        if token.startswith("--mode="):
            return token.split("=", 1)[1]
    return DEFAULT_MODE


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def print_result(payload: dict) -> None:
    write_stdout(json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n")


def find_forbidden_modules(names: list[str]) -> list[str]:
    found = []
    for name in names:
        try:
            if name in sys.modules or importlib.util.find_spec(name) is not None:
                found.append(name)
        except (ImportError, ValueError):
            found.append(name)
    return found


SENTENCE_ASSEMBLY_TRUE = ("1", "true", "yes", "on")
SENTENCE_ASSEMBLY_FALSE = ("0", "false", "no", "off", "")


def resolve_sentence_assembly(engine_toml: dict | None = None) -> bool:
    """Cờ ghép câu theo nghĩa (hợp đồng 2.6.0): environment_config.sentence_assembly (mặc định true từ E-030) do biến môi trường
    environment_config.sentence_assembly_env_var ghi đè khi biến có mặt (bench chạy hai nhánh bằng LT_SENTENCE_ASSEMBLY=0/1 mà không đổi tệp)."""
    env = (engine_toml if engine_toml is not None else read_toml(ENGINE_TOML))["environment_config"]
    value = env["sentence_assembly"]
    if not isinstance(value, bool):
        raise ValueError("environment_config.sentence_assembly must be a boolean")
    raw = os.environ.get(env["sentence_assembly_env_var"])
    if raw is not None:
        text = raw.strip().lower()
        if text in SENTENCE_ASSEMBLY_TRUE:
            return True
        if text in SENTENCE_ASSEMBLY_FALSE:
            return False
        raise ValueError(f"{env['sentence_assembly_env_var']} must be one of {SENTENCE_ASSEMBLY_TRUE + SENTENCE_ASSEMBLY_FALSE}")
    return value


def build_config(engine_toml: dict, data_root_override: str | None) -> EngineConfig:
    env = engine_toml["environment_config"]
    paths = env["paths"]
    if data_root_override is not None:
        data_root = Path(data_root_override).expanduser().absolute()
    else:
        base = os.environ.get(env["data_root_env_var"])
        if not base:
            raise RuntimeError(f"no --data-root and environment variable {env['data_root_env_var']} is not set")
        data_root = Path(base) / env["data_root_subdir"]
    return EngineConfig(
        data_root=str(data_root),
        log_dir=str(data_root / paths["log_dir"]),
        log_max_total_mb=env["log_max_total_mb"],
        packs_dir=str(data_root / paths["packs_dir"]),
        profile_file=str(data_root / paths["profile_file"]),
        settings_file=str(data_root / paths["settings_file"]),
        glossary_file=str(data_root / paths["glossary_file"]),
        exports_dir=str(data_root / paths["exports_dir"]),
        engine_version=env["engine_version"],
        app_version=env["app_version"],
        calibration_clips_dir=str(ENGINE_DIR / paths["calibration_clips_dir"]),
    )


def build_event_log(config: EngineConfig):
    from workflows.prepare_runtime.adapters import LogFiles, SystemClock
    from workflows.prepare_runtime.entities import PrepareRuntimeConfig
    from workflows.prepare_runtime.services import PrepareRuntimeService

    shared = read_toml(SHARED_VALUES_TOML)
    runtime_config = PrepareRuntimeConfig(
        log_dir=config.log_dir,
        log_max_total_mb=config.log_max_total_mb,
        log_schema_version=shared["log_schema_version"],
        log_event_names={stage: tuple(names) for stage, names in shared["log_event_names"].items()},
        **read_toml(PREPARE_RUNTIME_TOML),
    )
    return PrepareRuntimeService(runtime_config, LogFiles(), SystemClock()).prepare()


def build_manage_packs_router(context: EngineContext, packs_in_use=None):
    from workflows.manage_packs.adapters import PackFiles, SystemClock, ZipOpener
    from workflows.manage_packs.entities import ManagePacksConfig
    from workflows.manage_packs.routers import ManagePacksRouter
    from workflows.manage_packs.services import ManagePacksService

    config = ManagePacksConfig.from_toml(
        context.config.packs_dir, context.config.engine_version, read_toml(MANAGE_PACKS_TOML)
    )
    service = ManagePacksService(config, PackFiles(), ZipOpener(), SystemClock(), context.event_log, packs_in_use)
    return ManagePacksRouter(service, config)


def read_input_object(path: str) -> dict:
    try:
        with open(path, encoding="utf-8-sig") as handle:
            order = json.load(handle)
    except (OSError, ValueError) as exc:
        raise UsageError(f"--input cannot be read as JSON: {type(exc).__name__}") from exc
    if not isinstance(order, dict):
        raise UsageError("--input must contain a JSON object")
    return order


def parse_import_pack_args(args: list[str]) -> dict:
    parser = _Parser(prog="engine import-pack", add_help=False, allow_abbrev=False)
    parser.add_argument("--input", dest="input_path", default=None)
    parser.add_argument("--archive_path", dest="archive_path", default=None)
    parsed = parser.parse_args(args)
    if (parsed.input_path is None) == (parsed.archive_path is None):
        raise UsageError("give exactly one of --input and --archive_path")
    if parsed.archive_path is not None:
        return {"archive_path": parsed.archive_path}
    return read_input_object(parsed.input_path)


def parse_replay_args(args: list[str]) -> dict:
    parser = _Parser(prog="engine replay", add_help=False, allow_abbrev=False)
    parser.add_argument("--input", dest="input_path", default=None)
    parsed = parser.parse_args(args)
    if parsed.input_path is None:
        raise UsageError("give --input <file_session_request.json>")
    return read_input_object(parsed.input_path)


class _LateBound:
    """Cắt vòng nối dây: nhận dạng và thu âm gọi translate_live, translate_live gọi lại chúng. Router đích gán sau."""

    def __init__(self) -> None:
        self.target = None

    def sink(self, method: str) -> Callable:
        return lambda payload: getattr(self.target, method)(payload)

    def call(self, method: str) -> Callable:
        """Như sink nhưng cho điểm giao tiếp không có input (get_packs_in_use)."""
        return lambda: getattr(self.target, method)()


def build_pipeline_routers(context: EngineContext) -> dict:
    """Ráp chuỗi xử lý (E-006, L1) và trả mọi Router đã dựng theo tên workflow. Chỉ nối dây: không chọn gói, không tính tuning.
    Import muộn để import-pack không nạp thư viện âm thanh/mô hình."""
    from workflows.capture_audio import adapters as capture_adapters
    from workflows.capture_audio.entities import CaptureAudioConfig
    from workflows.capture_audio.routers import CaptureAudioRouter
    from workflows.manage_glossary import adapters as glossary_adapters
    from workflows.manage_glossary.entities import ManageGlossaryConfig
    from workflows.manage_glossary.routers import ManageGlossaryRouter
    from workflows.manage_settings import adapters as settings_adapters
    from workflows.manage_settings.entities import ManageSettingsConfig
    from workflows.manage_settings.routers import ManageSettingsRouter
    from workflows.publish_subtitles import adapters as publish_adapters
    from workflows.publish_subtitles.entities import PublishSubtitlesConfig
    from workflows.publish_subtitles.routers import PublishSubtitlesRouter
    from workflows.recognize_speech import adapters as recognize_adapters
    from workflows.recognize_speech.entities import RecognizeSpeechConfig
    from workflows.recognize_speech.routers import RecognizeSpeechRouter
    from workflows.translate_live import adapters as live_adapters
    from workflows.translate_live.adapters import PipelinePorts
    from workflows.translate_live.entities import TranslateLiveConfig
    from workflows.translate_live.routers import TranslateLiveRouter
    from workflows.translate_text import adapters as text_adapters
    from workflows.translate_text.entities import TranslateTextConfig
    from workflows.translate_text.routers import TranslateTextRouter

    shared = read_toml(SHARED_VALUES_TOML)
    pcm, layouts, log, env = shared["audio_pcm_format"], shared["pack_file_layouts"], context.event_log, context.config
    live = _LateBound()
    packs = build_manage_packs_router(context, live.call("get_packs_in_use"))
    glossary = ManageGlossaryRouter(ManageGlossaryConfig.from_values(env.glossary_file, glossary_adapters.read_workflow_configs()))
    settings = ManageSettingsRouter(
        ManageSettingsConfig.from_values(
            env.settings_file, shared["subtitle_font_scale_range"], settings_adapters.read_workflow_configs(),
            system_locale=detect_system_locale(),
        )
    )
    translate = TranslateTextRouter(
        TranslateTextConfig.from_values(layouts, text_adapters.read_workflow_configs()), log, glossary.get_glossary_local,
        settings.get_settings_local,
    )
    publish = PublishSubtitlesRouter(PublishSubtitlesConfig.from_values(publish_adapters.read_workflow_configs()), log)
    recognize = RecognizeSpeechRouter(
        RecognizeSpeechConfig.from_values(pcm, layouts, recognize_adapters.read_workflow_configs()), log,
        live.sink("on_partial_segment"), live.sink("on_final_segment"), live.sink("on_recognition_failure"),
    )
    capture = CaptureAudioRouter(
        CaptureAudioConfig.from_values(pcm, capture_adapters.read_workflow_configs()), log,
        recognize.accept_audio, live.sink("on_capture_notice"),
    )
    ports = PipelinePorts(
        resolve_route=packs.resolve_route, start_capture=capture.start_capture, stop_capture=capture.stop_capture,
        begin_recognition=recognize.begin_recognition, end_recognition=recognize.end_recognition,
        set_lane_gate=recognize.set_lane_gate,
        begin_translation=translate.begin_translation, translate_sentence=translate.translate_sentence,
        end_translation=translate.end_translation, publish_item=publish.publish_item, publish_notice=publish.publish_notice,
        wait_for_subscriber=publish.wait_for_subscriber,
    )
    live.target = TranslateLiveRouter(
        TranslateLiveConfig.from_values(
            pcm, env.engine_version, env.app_version, live_adapters.read_workflow_configs(), env.calibration_clips_dir,
            max_lanes=shared["max_lanes"], sentence_assembly=resolve_sentence_assembly(),
        ),
        log, ports,
    )
    return {
        "manage_packs": packs, "manage_glossary": glossary, "manage_settings": settings, "translate_text": translate,
        "publish_subtitles": publish,
        "recognize_speech": recognize, "capture_audio": capture, "translate_live": live.target,
    }


def build_session_router(context: EngineContext):
    return build_pipeline_routers(context)["translate_live"]


def build_web_routers(context: EngineContext, *, accept_target_path: bool = False) -> dict:
    """Chín Router có điểm giao tiếp mạng (E-007a, E-007b, E-008, E-009). Dùng chung đúng một đối tượng manage_packs, manage_glossary, publish_subtitles,
    translate_live với chuỗi phiên; assess_machine nhận Router (không phải Services) của inspect_hardware, manage_packs, translate_live;
    export_diagnostics nhận get_settings_local của CHÍNH Router manage_settings này. accept_target_path: False ở web/cli (E-010 bật ở desktop)."""
    from workflows.assess_machine import adapters as assess_adapters
    from workflows.assess_machine.entities import AssessMachineConfig
    from workflows.assess_machine.routers import AssessMachineRouter
    from workflows.export_diagnostics import adapters as export_adapters
    from workflows.export_diagnostics.entities import ExportDiagnosticsConfig
    from workflows.export_diagnostics.routers import ExportDiagnosticsRouter
    from workflows.inspect_hardware import adapters as hardware_adapters
    from workflows.inspect_hardware.entities import InspectHardwareConfig
    from workflows.inspect_hardware.routers import InspectHardwareRouter
    from workflows.inspect_audio_input import adapters as inspect_adapters
    from workflows.inspect_audio_input.entities import InspectAudioInputConfig
    from workflows.inspect_audio_input.routers import InspectAudioInputRouter

    pipeline = build_pipeline_routers(context)
    settings = pipeline["manage_settings"]
    inspect = InspectAudioInputRouter(InspectAudioInputConfig.from_values(inspect_adapters.read_workflow_configs()))
    env = context.config
    hardware = InspectHardwareRouter(
        InspectHardwareConfig.from_values(env.data_root, hardware_adapters.read_workflow_configs()), context.event_log,
    )
    assess = AssessMachineRouter(
        AssessMachineConfig.from_values(env.profile_file, assess_adapters.read_workflow_configs()), context.event_log,
        hardware, pipeline["manage_packs"], pipeline["translate_live"],
    )
    diagnostics = ExportDiagnosticsRouter(
        ExportDiagnosticsConfig.from_values(
            env.log_dir, env.exports_dir, accept_target_path, export_adapters.read_workflow_configs(),
        ),
        settings.get_settings_local, context.event_log,
    )
    return {
        "translate_live": pipeline["translate_live"], "manage_packs": pipeline["manage_packs"],
        "manage_glossary": pipeline["manage_glossary"], "manage_settings": settings, "inspect_audio_input": inspect,
        "publish_subtitles": pipeline["publish_subtitles"], "inspect_hardware": hardware, "assess_machine": assess,
        "export_diagnostics": diagnostics,
    }


def web_command(args: argparse.Namespace, context: EngineContext, web_values: dict, routers_factory=None) -> int:
    """Chế độ web: dựng Router, trao cho hạ tầng cắt ngang web_server; Main không chứa kiểm token hay bảng tuyến."""
    import secrets

    from cross_cutting.web_server import launcher
    from cross_cutting.web_server.app import create_app
    from cross_cutting.web_server.config import WebConfig

    close_codes = read_toml(SHARED_VALUES_TOML)["subtitle_stream_close_codes"]
    web_config = WebConfig.from_values(web_values, REPO_ROOT, close_codes, port_override=args.port)
    routers = (routers_factory or build_web_routers)(context)
    token = secrets.token_urlsafe(TOKEN_BYTES)
    return launcher.run_web(
        lambda port: create_app(routers, web_config, token, port), web_config, token,
        open_browser=not args.no_browser,
        on_shutdown=lambda: launcher.stop_active_session(routers["translate_live"]),
    )


def desktop_command(args: argparse.Namespace, context: EngineContext, engine_toml: dict, routers_factory=None, ports=None) -> int:
    """Chế độ desktop (E-010): ráp như web (cùng Router, cùng máy chủ nền) nhưng cửa sổ pywebview thay cho trình duyệt. Main chỉ nối dây: vòng đời,
    mutex, lùi về web, cầu nối nằm ở cross_cutting/desktop_shell và native_dialogs. ports chỉ để test thay cổng thật bằng cổng giả."""
    import functools
    import secrets

    from cross_cutting.desktop_shell import adapters as shell_adapters
    from cross_cutting.desktop_shell.config import DesktopConfig
    from cross_cutting.desktop_shell.services import DesktopPorts, run_desktop
    from cross_cutting.native_dialogs.adapters import WebviewDialogBackend
    from cross_cutting.native_dialogs.config import NativeDialogsConfig
    from cross_cutting.native_dialogs.routers import NativeDialogsBridge, origin_of
    from cross_cutting.native_dialogs.services import NativeDialogsService
    from cross_cutting.web_server import launcher
    from cross_cutting.web_server.app import create_app
    from cross_cutting.web_server.config import WebConfig

    desktop = DesktopConfig.from_values(engine_toml["desktop"])
    close_codes = read_toml(SHARED_VALUES_TOML)["subtitle_stream_close_codes"]
    web_config = WebConfig.from_values(engine_toml["web"], REPO_ROOT, close_codes, port_override=args.port)
    token = secrets.token_urlsafe(TOKEN_BYTES)
    built: dict = {}

    def routers() -> dict:  # dựng muộn: bản chạy thứ hai thoát ở mutex trước khi chạm dữ liệu
        if "routers" not in built:
            built["routers"] = (routers_factory or functools.partial(build_web_routers, accept_target_path=True))(context)
        return built["routers"]

    def start_server():
        server = launcher.start_background_server(
            lambda port: create_app(routers(), web_config, token, port), web_config, token,
            start_timeout_s=desktop.server_start_timeout_s,
        )
        built["origin"] = origin_of(server.ui_url)  # nguồn duy nhất cầu nối chấp nhận
        return server

    def window_url():
        window = shell.current_window()
        return None if window is None else window.get_current_url()

    def fallback_to_web() -> int:
        return launcher.run_web(
            lambda port: create_app(routers(), web_config, token, port), web_config, token, open_browser=not args.no_browser,
            on_shutdown=lambda: launcher.stop_active_session(routers()["translate_live"]),
        )

    shell = shell_adapters.PywebviewShell()
    if ports is None:
        bridge = NativeDialogsBridge(
            NativeDialogsService(NativeDialogsConfig.from_values(engine_toml["native_dialogs"]), WebviewDialogBackend(shell.current_window)),
            window_url, lambda: built.get("origin"),
        )
        ports = DesktopPorts(
            shell=shell, lock=shell_adapters.InstanceLock(), webview2_version=lambda: shell_adapters.webview2_version(desktop.webview2_client_id),
            message_box=shell_adapters.message_box, start_server=start_server,
            stop_session=lambda: launcher.stop_active_session(routers()["translate_live"]), fallback_to_web=fallback_to_web, js_api=bridge,
        )
    storage_path = str(Path(context.config.data_root) / desktop.webview_storage_subdir)
    return run_desktop(desktop, ports, data_root=context.config.data_root, storage_path=storage_path)


def import_pack_command(args: list[str], context: EngineContext) -> tuple[int, dict]:
    try:
        order = parse_import_pack_args(args)
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return build_manage_packs_router(context).import_pack_cli(order)


CLI_COMMANDS["import-pack"] = import_pack_command


def replay_command(args: list[str], context: EngineContext) -> tuple[int, dict]:
    try:
        order = parse_replay_args(args)
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return build_session_router(context).run_file_session(order)


CLI_COMMANDS["replay"] = replay_command


def parse_translate_text_args(args: list[str]) -> dict:
    parser = _Parser(prog="engine translate-text", add_help=False, allow_abbrev=False)
    parser.add_argument("--input", dest="input_path", default=None)
    parsed = parser.parse_args(args)
    if parsed.input_path is None:
        raise UsageError("give --input <text_translation_order.json>")
    return read_input_object(parsed.input_path)


def _port_not_wired(_payload):
    raise RuntimeError("this port is not wired for translate-text")


def build_text_translation_router(context: EngineContext):
    """E-018: chỉ các Router mà dịch văn bản cần (manage_packs chọn đường gói, translate_text dịch, translate_live điều khiển). Không dựng thu âm,
    nhận dạng, phát phụ đề; không nạp sounddevice/sherpa-onnx. Các cổng khác của PipelinePorts không nối: gọi nhầm là lỗi rõ ràng."""
    from workflows.manage_glossary import adapters as glossary_adapters
    from workflows.manage_glossary.entities import ManageGlossaryConfig
    from workflows.manage_glossary.routers import ManageGlossaryRouter
    from workflows.manage_settings import adapters as settings_adapters
    from workflows.manage_settings.entities import ManageSettingsConfig
    from workflows.manage_settings.routers import ManageSettingsRouter
    from workflows.translate_live import adapters as live_adapters
    from workflows.translate_live.adapters import PipelinePorts
    from workflows.translate_live.entities import TranslateLiveConfig
    from workflows.translate_live.routers import TranslateLiveRouter
    from workflows.translate_text import adapters as text_adapters
    from workflows.translate_text.entities import TranslateTextConfig
    from workflows.translate_text.routers import TranslateTextRouter

    shared = read_toml(SHARED_VALUES_TOML)
    log, env = context.event_log, context.config
    packs = build_manage_packs_router(context)
    glossary = ManageGlossaryRouter(ManageGlossaryConfig.from_values(env.glossary_file, glossary_adapters.read_workflow_configs()))
    settings = ManageSettingsRouter(
        ManageSettingsConfig.from_values(
            env.settings_file, shared["subtitle_font_scale_range"], settings_adapters.read_workflow_configs(),
            system_locale=detect_system_locale(),
        )
    )
    translate = TranslateTextRouter(
        TranslateTextConfig.from_values(shared["pack_file_layouts"], text_adapters.read_workflow_configs()), log, glossary.get_glossary_local,
        settings.get_settings_local,
    )
    ports = PipelinePorts(
        resolve_route=packs.resolve_route, start_capture=_port_not_wired, stop_capture=_port_not_wired,
        begin_recognition=_port_not_wired, end_recognition=_port_not_wired, set_lane_gate=_port_not_wired,
        begin_translation=translate.begin_translation, translate_sentence=translate.translate_sentence,
        end_translation=translate.end_translation, publish_item=_port_not_wired, publish_notice=_port_not_wired,
    )
    return TranslateLiveRouter(
        TranslateLiveConfig.from_values(
            shared["audio_pcm_format"], env.engine_version, env.app_version, live_adapters.read_workflow_configs(), env.calibration_clips_dir,
            max_lanes=shared["max_lanes"], sentence_assembly=resolve_sentence_assembly(),
        ),
        log, ports,
    )


def translate_text_command(args: list[str], context: EngineContext) -> tuple[int, dict]:
    try:
        order = parse_translate_text_args(args)
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    return build_text_translation_router(context).run_text_translation(order)


CLI_COMMANDS["translate-text"] = translate_text_command


READY_FILE_OPTION = "--ready-file"


def parse_replay_web_args(args: list[str]) -> tuple[dict, str]:
    """R1: đúng hai cờ --input (đường dẫn tệp JSON web_replay_order) và --ready-file (đường dẫn tuyệt đối, thư mục cha có sẵn, tệp chưa có)."""
    parser = _Parser(prog="engine replay-web", add_help=False, allow_abbrev=False)
    parser.add_argument("--input", dest="input_path", default=None)
    parser.add_argument(READY_FILE_OPTION, dest="ready_file", default=None)
    parsed = parser.parse_args(args)
    if parsed.input_path is None:
        raise UsageError("give --input <web_replay_order.json>")
    if parsed.ready_file is None:
        raise UsageError(f"give {READY_FILE_OPTION} <absolute path>")
    ready = Path(parsed.ready_file)
    if not ready.is_absolute():
        raise UsageError(f"{READY_FILE_OPTION} must be an absolute path")
    if not ready.parent.is_dir():
        raise UsageError(f"the folder of {READY_FILE_OPTION} does not exist")
    if ready.exists():
        raise UsageError(f"{READY_FILE_OPTION} already exists; it is never overwritten")
    return read_input_object(parsed.input_path), str(ready)


def write_ready_file(path: str, ui_url: str, temp_suffix: str) -> None:
    """R3 (5)/R6: tệp tạm cùng thư mục rồi os.replace; UTF-8, đúng một khóa ui_url. Chỉ Main ghi."""
    temp = path + temp_suffix
    try:
        with open(temp, "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"ui_url": ui_url}, handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    except BaseException:
        remove_quietly(temp)
        raise


def remove_quietly(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def replay_web_command(args: list[str], context: EngineContext, routers_factory=None) -> tuple[int, dict]:
    """engine replay-web (E-009b R1-R7). Thứ tự: kiểm cờ và đơn; dựng Router như chế độ web; mở máy chủ nền (không in địa chỉ);
    chờ nó nhận kết nối; ghi tệp sẵn sàng; chạy phiên tệp có giao diện trên luồng chính; tắt máy chủ; xóa tệp; trả kết quả cho
    run() in đúng một dòng JSON. Không in URL hay token ra stdout/stderr: địa chỉ chỉ đi qua tệp sẵn sàng."""
    import secrets

    from cross_cutting.web_server import launcher
    from cross_cutting.web_server.app import create_app
    from cross_cutting.web_server.config import WebConfig
    from workflows.translate_live import adapters as live_adapters
    from workflows.translate_live.entities import TranslateLiveConfig
    from workflows.translate_live.routers import parse_web_replay_order

    try:
        order, ready_file = parse_replay_web_args(args)
    except UsageError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))
    engine_toml = read_toml(ENGINE_TOML)
    shared = read_toml(SHARED_VALUES_TOML)
    env = context.config
    live_config = TranslateLiveConfig.from_values(
        shared["audio_pcm_format"], env.engine_version, env.app_version, live_adapters.read_workflow_configs(), env.calibration_clips_dir,
        max_lanes=shared["max_lanes"], sentence_assembly=resolve_sentence_assembly(engine_toml),
    )
    try:
        parse_web_replay_order(live_config, order)
    except ValueError as exc:
        return LABEL_VALIDATION, error_body(ERR_VALIDATION, str(exc))

    values = engine_toml["replay_web"]
    web_config = WebConfig.from_values(engine_toml["web"], REPO_ROOT, shared["subtitle_stream_close_codes"])
    routers = (routers_factory or build_web_routers)(context)
    token = secrets.token_urlsafe(TOKEN_BYTES)
    try:
        server = launcher.start_background_server(
            lambda port: create_app(routers, web_config, token, port), web_config, token,
            start_timeout_s=values["server_start_timeout_s"],
        )
    except launcher.ServerStartError as exc:
        return LABEL_INTERNAL, error_body(ERR_INTERNAL, str(exc))
    try:
        write_ready_file(ready_file, server.ui_url, values["ready_file_temp_suffix"])
        return routers["translate_live"].run_web_file_session(order)
    finally:
        if not server.stop(values["server_stop_timeout_s"]):
            write_stderr("replay-web: the web server did not stop in time\n")
        remove_quietly(ready_file)


CLI_COMMANDS["replay-web"] = replay_web_command


def run(argv: list[str]) -> int:
    exit_codes: dict[str, int] = {}
    cli = peek_mode(argv) == "cli"
    event_log = None

    def fail(label: int, code: str, message: str) -> int:
        if cli:
            print_result(error_body(code, message))
        else:
            write_stderr(f"{code}: {message}\n")
        return exit_codes.get(str(label), 1)

    try:
        engine_toml = read_toml(ENGINE_TOML)
        exit_codes = {str(k): v for k, v in engine_toml["cli_exit_codes"].items()}
        try:
            args = parse_args(argv)
        except UsageError as exc:
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", str(exc))
        cli = args.mode == MODE_CLI
        if cli and (args.port is not None or args.no_browser):
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", "unrecognized arguments: " + ", ".join(WEB_ONLY_OPTIONS))

        forbidden = find_forbidden_modules(engine_toml["runtime_guard"]["forbidden_modules"])
        if forbidden:
            return fail(LABEL_INTERNAL, "ERR_INTERNAL", "forbidden module importable: " + ", ".join(forbidden))

        qos_config = process_qos.ProcessQosConfig.from_values(engine_toml.get("process_qos"))
        process_qos.apply_process_qos(qos_config)  # đúng một lần, mọi chế độ, trước khi dựng Router và luồng nặng (E-009e)

        config = build_config(engine_toml, args.data_root)
        Path(config.data_root).mkdir(parents=True, exist_ok=True)
        Path(config.log_dir).mkdir(parents=True, exist_ok=True)
        event_log = build_event_log(config)
        context = EngineContext(config=config, event_log=event_log)

        if args.mode == MODE_WEB:
            if args.command is not None:
                return fail(LABEL_VALIDATION, "ERR_VALIDATION", f"the web mode has no subcommands: {args.command}")
            return web_command(args, context, engine_toml["web"])
        if args.mode == MODE_DESKTOP:
            if args.command is not None:
                return fail(LABEL_VALIDATION, "ERR_VALIDATION", f"the desktop mode has no subcommands: {args.command}")
            return desktop_command(args, context, engine_toml)
        if args.command is None:
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", "missing subcommand")
        handler = CLI_COMMANDS.get(args.command)
        if handler is None:
            return fail(LABEL_VALIDATION, "ERR_VALIDATION", f"unknown subcommand: {args.command}")
        label, body = handler(args.rest, context)
        print_result(body)
        return exit_codes[str(label)]
    except KeyboardInterrupt:
        return fail(LABEL_INTERNAL, "ERR_INTERNAL", "interrupted")
    except Exception as exc:
        if sys.stderr is not None:
            traceback.print_exc(file=sys.stderr)
        return fail(LABEL_INTERNAL, "ERR_INTERNAL", f"{type(exc).__name__}: {exc}")
    finally:
        if event_log is not None:
            event_log.close()


if __name__ == "__main__":
    if sys.stdout is not None:
        sys.stdout.reconfigure(encoding="utf-8")
    if sys.stderr is not None:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(run(sys.argv[1:]))
