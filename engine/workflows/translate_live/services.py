# ===WCA-CHECKPOINT-START===
# workflow: translate_live
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: translate_live-EXP-001
#     content: >
#       Không bao giờ dừng phiên trên luồng đang được gọi từ capture_audio hay recognize_speech: end_recognition và
#       stop_capture chờ (join) chính luồng đó nên dừng đồng bộ sẽ treo. Mọi lần dừng tự động (source_ended, lỗi nhận
#       dạng, lỗi dịch) đi qua _spawn_stop (luồng daemon riêng, tên translate-live-stop-<mã phiên>). Test khóa bằng luồng
#       nhận dạng giả mà end_recognition giả chờ nó, và khẳng định stop_capture/end_recognition chạy trên luồng khác.
#   - id: translate_live-EXP-002
#     content: >
#       Thứ tự dừng: stop_capture -> end_recognition (xả câu cuối, các câu chốt vẫn vào hàng đợi dịch) -> accepting=False
#       -> chờ luồng dịch xả (tối đa drain_timeout_ms) -> end_translation -> session_end -> end_session. Sau
#       end_recognition chữ nhận dạng bị từ chối (409) nhưng thông báo thu âm còn nhận tới khi phiên ENDED.
#   - id: translate_live-EXP-003
#     content: >
#       Dừng idempotent: stop_lock cho mỗi phiên, người đến sau nhận lại tóm tắt của người đến trước. _stop chờ session.ready
#       (bắt đầu xong hoặc hoàn tác xong) nên source_ended tới giữa lúc start_capture vẫn dừng sau khi bắt đầu xong. Cờ
#       failing (lỗi dịch/nhận dạng) thắng mọi lý do dừng khác: ended_reason luôn là 'error' kèm ERR_INTERNAL.
#   - id: translate_live-EXP-004
#     content: >
#       Vòng chờ phiên tệp dùng done.wait(wait_poll_ms) theo nhịp chứ không wait() không hạn: trên Windows chờ vô hạn không
#       bị Ctrl+C ngắt. KeyboardInterrupt trong vòng chờ dừng phiên (user_stop, đúng thứ tự) rồi ném lại cho Main in
#       ERR_INTERNAL "interrupted".
#   - id: translate_live-EXP-005
#     content: >
#       Hiệu chuẩn (run_calibration, E-008) dùng lại chính chuỗi phiên nhưng KHÔNG phải phiên: không begin_session/session_start/
#       session_end, không phát phụ đề, không ghi chữ. Một _ClipRun cho mỗi đoạn (mã phiên riêng, nhận sự kiện của recognize_speech và
#       capture_audio qua các đầu on_*), loại trừ với phiên dịch bằng cờ _calibrating trong CÙNG khóa với _current (start_session và
#       run_calibration đều kiểm hai thứ cùng lúc dưới _lock). Luồng dịch riêng (tên translate-live-cal-<mã>) để nhận dạng và dịch chạy
#       cùng lúc như phiên thật; sau end_recognition cờ accepting tắt nên chữ muộn bị từ chối 409 và không được dịch.
#   - id: translate_live-EXP-006
#     content: >
#       Định nghĩa số đo hiệu chuẩn (README_dev, mục "Hiệu chuẩn", sửa ở E-009 K1-K3): finalize_ms = GIÁ TRỊ LỚN NHẤT (lúc câu chốt tới - lúc thu bắt đầu - end_stream_ms),
#       translate_ms = giá trị lớn nhất thời gian translate_sentence (với <= 19 mẫu, max = p95 của Bảng 7.2; E-008 dùng trung vị nên dễ dãi hơn p95). Trước khi thu mỗi
#       đoạn có MỘT lần translate_sentence khởi động (calibration_warmup_text theo ngôn ngữ đoạn, trên luồng gọi, bỏ kết quả, không đo, không ghi chữ). Đoạn có
#       < calibration_min_sentences (3) câu chốt có chữ -> ClipInvalid -> 422 ERR_PACK_INVALID. Số đo làm tròn bỏ nhiễu dấu phẩy động (ROUND_DIGITS) rồi mới lên. asr_rtf = giây CPU cả tiến trình lúc thu / giây âm thanh (cận trên của CPU nhận dạng).
#       (asr_rtf giữ định nghĩa cũ, backlog 1.2.0 mục 14.) Test luồng dịch của đồng hồ giả dùng đồng hồ riêng theo luồng (tránh đua giữa luồng giao hàng và luồng dịch); thứ tự lời gọi
#       translate_sentence so với stop_capture/end_recognition KHÔNG xác định (chạy đồng thời) nên test chỉ ràng buộc nó nằm giữa start_capture
#       và end_translation (một lần chạy thật 1/100 từng đỏ vì khẳng định thứ tự cứng).
#   - id: translate_live-EXP-007
#     content: >
#       E-009c: hiệu chuẩn đo calibration_passes (3) lượt, lượt-chính-trước (vi, en, vi, en, ...); mỗi đoạn gộp bằng _merge_passes (G2): finalize_ms/translate_ms =
#       trung vị của giá trị lớn nhất từng lượt, asr_rtf = CPU mọi lượt / giây âm thanh mọi lượt. Lần dịch khởi động chỉ ở lượt đầu; calibration_min_sentences áp từng
#       lượt. Lý do: một lượt dao động theo trạng thái máy (results/engine/e009c_calibration_report.md: G0 khớp mức chuẩn 88 %, G2 100 %; không thiết lập tiến trình nào
#       qua L1). Thời gian đo máy ~84 s. Các test cũ của calibrate đặt calibration_passes=1 trong Rig để mô tả một lượt.
#
#   - id: translate_live-EXP-E014a
#     content: >
#       E-014a (lúc viết; E-014b đã thêm N làn và lane_id): phiên vẫn một làn: lane_id = SINGLE_LANE_ID = 1 dựng từ direction; sau begin_recognition gọi set_lane_gate(active_lane_id = 1) rồi mới start_capture.
#       segment_id toàn phiên do translate_live cấp (allocate_segment_id, một bộ đếm mỗi phiên, dọn khi phiên/đoạn hiệu chuẩn kết thúc); Main trao hàm này cho
#       recognize_speech làm đối số có tên. translate_sentence trả list[translated_segment] (một phần tử mỗi đích); display_item CHƯA có lane_id (thuộc E-014b).
#   - id: translate_live-EXP-E014b
#     content: >
#       E-014b: phiên có N làn (session_request.lanes, 1..max_lanes từ shared_values). _plan_lanes hỏi manage_packs đường dịch cho MỌI đích của MỌI làn trước khi mở nhật ký hay nạp gì (thiếu gói: 404 ngay). Làn 1 nạp đồng bộ rồi set_lane_gate(1) rồi start_capture; các làn còn lại nạp ở luồng nền (translate-live-lane-<mã>-<n>), xong thì ready=true và notice lane_ready (detail 'lane=N'). Làn nền nạp lỗi: KHÔNG có nhãn hợp đồng riêng nên làn ở lại ready=false, chỉ ghi session_error (detail 'lane_load_failed=N:<mã>') và cảnh báo stderr; phiên và làn 1 không bị ảnh hưởng. Mỗi làn có đích dịch có hàng đợi và luồng dịch riêng; segment_id do recognize_speech cấp (một bộ đếm cả phiên), translate_live KHÔNG cấp số (đã bỏ allocate_segment_id, EXP-E014a cũ không còn đúng ở điểm này). set_active_lane giữ lane_lock: 404 phiên/làn không có, 409 phiên không chạy hoặc làn chưa ready hoặc recognize_speech từ chối cổng; cùng làn đang nghe thì 200 im lặng; đổi được thì set_lane_gate, notice lane_switched, log session.lane_switched (value_ms = đồng hồ đơn điệu từ lúc nhận lệnh tới lúc cổng đổi). Dừng: stop_capture -> chờ luồng nạp nền -> end_recognition theo thứ tự làn (mỗi cái chốt nốt câu dở) -> accepting=False -> xả hàng dịch theo thứ tự làn -> end_translation theo thứ tự làn. R1-01: capture_audio báo mic_lost kèm detail 'internal_error' (luồng thu chết) thì _fail(announce=False): phiên kết thúc error/ERR_INTERNAL, không thêm nhãn mới.
#   - id: translate_live-EXP-E018
#     content: >
#       E-018 (hợp đồng 2.1.0): run_text (engine translate-text) dịch chữ có sẵn qua đúng đường dịch của phiên thật: resolve_route -> begin_translation (lane 1, một đích, log_text false)
#       -> translate_sentence từng câu theo thứ tự (segment_id từ 1, mỗi câu độc lập) -> end_translation (luôn gọi, trong finally) -> ghi tệp NGUYÊN TỬ (tệp tạm cùng thư mục + os.replace)
#       chỉ khi mọi câu xong. Không nhật ký phiên, không capture/nhận dạng/phát phụ đề (các cổng đó không nối ở Main). Phiên thật KHÔNG có warm-up nên câu đầu tính như thật.
#       Router kiểm đơn (400) trước mọi cổng: đúng bốn khóa, hai ngôn ngữ khác nhau, mt_threads nguyên >= MIN_MT_THREADS (1, sàn của translate_text), câu không rỗng/không toàn khoảng trắng,
#       output_path tuyệt đối + thư mục cha có + không phải thư mục. Nhãn 404/422 chuyển nguyên từ cổng; lỗi khác 500. pack_ids = gói dịch theo thứ tự chặng, bỏ trùng. translate_ms/load_ms: ceil(làm tròn ROUND_DIGITS) của đồng hồ đơn điệu.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       E-009c: G2 (3 lượt, trung vị) cho cùng một mức ở 8/8 lần đo máy thật (default), mỗi lần ~80 s.
#     how: >
#       engine\.venv\Scripts\python engine\tests\assess_machine\calibration_experiment.py --conditions default --runs 8 --label confirm --out results\engine\e009c_calibration_confirm.jsonl
#     result: >
#       8/8 recommended (i5-12450HX, cắm sạc); cả bộ engine 2029 passed + 32 skipped x3; 3/3 phép cắn (quay về max, khởi động mọi lượt, bỏ kiểm số câu lượt sau) bị bắt.
#     recorded_at: 2026-10-30T14:30:00+07:00
#   - claim: >
#       Test của làn translate_live xanh, ổn định, và 21 phép cắn đều bị bắt.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\translate_live engine\tests\publish_subtitles engine\tests\main
#       engine\tests\contract\test_translate_live_contract.py engine\tests\contract\test_publish_subtitles_contract.py -q
#     result: >
#       192 passed, 3 lần liên tiếp (23/10/2026). Phép cắn (kịch bản mutate.py trong scratchpad): dịch trên luồng nhận dạng,
#       đảo thứ tự dừng (hai kiểu), không chờ xả hàng đợi dịch, begin_translation ở chế độ chỉ phụ đề, thiếu engine_version=,
#       dừng đồng bộ trong on_recognition_failure, không ghi session_end, rollback không đóng nhật ký, đếm câu rỗng, nhận sự
#       kiện phiên khác, source_ended không dừng, không giữ tóm tắt, vẫn nhận chữ sau end_recognition, lỗi dịch không dừng:
#       đều đỏ (phép "vẫn nhận chữ sau end_recognition" sống sót lần đầu nên đã thêm test).
#     recorded_at: 2026-10-23T18:32:00+07:00
#   - claim: >
#       Đầu-cuối thật qua engine replay (4 phép, gói thật vad-silero, asr-vi-zipformer, asr-en-parakeet, mt-envit5): vi->en,
#       vi->vi (chỉ phụ đề), log_text=false, en->vi.
#     how: >
#       $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e -m e2e -s -q
#     result: >
#       4 passed (~60 s). vi->en: 3 câu chốt đúng chữ, 3 bản dịch, source_ended, 0 khối rơi, audio 14700 ms. vi->vi: 0 bản
#       dịch, không sự kiện khâu mt. log_text=false: mọi text null. en->vi (Parakeet 0.wav): 2 câu chốt, 2 bản dịch.
#     recorded_at: 2026-10-23T18:25:00+07:00
#   - claim: >
#       run_calibration (E-008) chạy thật với gói vad-silero, asr-vi-zipformer, asr-en-parakeet, mt-envit5 trên hai đoạn cắt 10 s đầu từ test_wavs
#       (tiếng Việt: 0.wav+1.wav ghép lặng; tiếng Anh: Parakeet 0.wav), theo thời gian thực, tuning asr 1 / dịch 2 / chữ tạm 500-1500 ms.
#     how: >
#       $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_calibration.py -m e2e -s -q
#     result: >
#       Máy: i5-12450HX 8 nhân/12 luồng, 31,7 GB (2 thanh), Windows 11 (bản dựng 26300), Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4, không giới hạn nhân (KHÔNG phải số giả lập), máy yên. calibration_result: vi {audio_ms 10020, asr_rtf 0.1731, finalize_ms 498, translate_ms 125};
#       en {audio_ms 10020, asr_rtf 0.4475, finalize_ms 890, translate_ms 117}; thời gian tường 27,4 s. 2 passed (51,7 s gồm nạp gói).
#       Lần chạy sau qua POST /machine/assess (tests/e2e/test_e2e_web.py): measurements {asr_rtf 0.4397, finalize_ms 897, translate_ms 142}.
#     recorded_at: 2026-10-24T20:00:00+07:00
#   - claim: >
#       Test làn translate_live (gồm 31 test hiệu chuẩn) xanh, ổn định; 28 phép cắn của E-008 (6 trong translate_live: khóa loại trừ hai chiều,
#       finalize trung vị, chữ muộn, hệ số thời gian thực, làm tròn lên) đều bị bắt (một phép sống lần đầu: nhận chữ sau khi xong -> thêm test).
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\inspect_hardware engine\tests\assess_machine engine\tests\translate_live engine\tests\web
#       engine\tests\main engine\tests\publish_subtitles engine\tests\manage_settings engine\tests\contract\test_*_contract.py (6 tệp của làn) -q  (x3)
#     result: >
#       Xem báo cáo E-008 (số ba lần ghi ở đó).
#     recorded_at: 2026-10-24T20:30:00+07:00
#   - claim: >
#       E-009 C1: hiệu chuẩn thật theo phép gộp mới (max + lần dịch khởi động + tối thiểu 3 câu/đoạn) chạy ổn trên Windows; phép gộp cũ (trung vị) cho số nhỏ hơn
#       trên cùng máy, cùng đoạn mẫu. Cắn thử: quay về trung vị (cả hai số, từng số), bỏ lần dịch khởi động, khởi động sau start_capture, bỏ ngưỡng 3 câu,
#       khởi động dùng nhầm ngôn ngữ, mic_lost dừng phiên: đều đỏ.
#     how: >
#       $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_calibration.py -m e2e -s -q   (đoạn mẫu ghép từ test_wavs, 14,7 s vi / 15 s en)
#     result: >
#       Máy i5-12450HX 8 nhân/12 luồng, 31,7 GB, Windows 11, không giới hạn nhân, Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3. Mã MỚI, hai lần:
#       (1) vi {asr_rtf 0.248, finalize_ms 655, translate_ms 188}, en {asr_rtf 0.694, finalize_ms 2165, translate_ms 250}; (2) vi {0.223, 624, 172}, en {0.775, 2451, 250}.
#       Mã CŨ (HEAD, trung vị, không khởi động) trên cùng đoạn: vi {0.208, 511, 125}, en {0.707, 1654, 204}. Qua POST assess: mới {rtf 0.625, 1435, 250} mức minimum;
#       cũ {0.686, 1530, 220}. Dao động giữa các lần chạy của asr_rtf (0,62-0,78) lớn hơn khác biệt do phép gộp; mức máy ở biên là nhạy (xem NOTES).
#     recorded_at: 2026-10-25T01:30:00+07:00
#   - claim: >
#       Test translate_live (e009b) khóa: session_stopped đúng thứ tự và chỉ khi user_stop; get_packs_in_use gồm VAD, ASR, mọi chặng
#       MT, cả lúc hiệu chuẩn; hồ sơ mới áp dụng từ phiên sau; câu chốt rỗng không tính trong hiệu chuẩn; giữ chỗ phiên, 503, linger,
#       stop giữa chừng của replay-web.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\translate_live -q
#     result: >
#       translate_live 213 passed; 18 phép cắn trong plan: tất cả bị test bắt; cả bộ engine 2024 passed + 32 skipped x3.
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
#       E-026: cờ sentence_assembly (mặc định false ở E-026; từ E-030 engine.toml đặt true, mã from_values vẫn mặc định False): tắt thì begin_recognition.punct_pack luôn null (cả đường hiệu chuẩn); bật thì chuyển punct_pack
#       của pack_route của từng làn.
#     how: >
#       tests/translate_live/test_translate_live_sentence_assembly.py (8 test); phép cắn: gửi punct_pack khi cờ tắt làm test đỏ.
#     result: >
#       sáu thư mục (manage_packs, translate_text, recognize_speech, translate_live, contract, main) với LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5
#       và LT_MODELS_DIR=E:\LiveTranslate_models: 1174 passed, 8 skipped, 0 failed, ba lần liên tiếp (47:25, 16:57, 17:45), 22/11/2026; log
#       results/engine/e026_pytest_20261122_090424.log
#     recorded_at: 2026-11-22T12:00:00+07:00
#
# NOTES:
#   - content: >
#       L1-L11 của plan hiện thực. Điểm lệch/chọn thêm: (a) plan nói file_session_request 5 khóa và machine_profile 8 khóa;
#       hợp đồng (đứng trên plan) có 4 và 7 khóa, làm theo hợp đồng (test hợp đồng khóa số khóa). (b) Mọi lời gọi workflow
#       khác nằm ở adapters.Pipeline (nhãn khác 200 -> PortFailure; thân trả về chỉ giữ khóa của hợp đồng; pack_route chỉ giữ
#       khóa pack_runtime_info khi chuyển tiếp). (c) session_ready phát SAU start_capture (đúng chữ plan) nên có thể đứng sau
#       source_ended nếu tệp rất ngắn và nhanh; _stop chờ ready nên thứ tự dừng vẫn đúng. (d) Phiên tệp có tier=none trong
#       session_start.detail và session_started=None (get_session_state: active true, current null). (e) Bản dịch rỗng sau
#       bỏ khoảng trắng không phát và không đếm. (f) Bắt đầu thất bại sau begin_session ghi session_error (detail = mã lỗi)
#       rồi end_session; không ghi session_end. (g) Drain quá hạn: ghi session_error detail=drain_timeout, đặt cancel cho
#       luồng dịch (bản dịch tới muộn bị bỏ). (h) Chữ ký Router: TranslateLiveRouter(config, event_log, ports, *, clock,
#       id_source); ports là PipelinePorts hoặc đối tượng cùng thuộc tính (mỗi cái trả (nhãn, thân)).
#     written_at: 2026-10-23
#   - content: >
#       Số tham khảo (KHÔNG phải số đo chính thức: i5-12450HX 8 nhân/12 luồng, 31,7 GB, Windows 11, không giới hạn nhân, không
#       tải nền, asr_threads=1, mt_threads=2, realtime_factor=1.0, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4,
#       Python 3.11.9; vi->en trên ba câu test_wavs, một lần chạy): final_emitted.value_ms trung vị 500, lớn nhất 547;
#       translate_done.value_ms trung vị 94, lớn nhất 125; dứt câu -> bản dịch trong engine (mono_ms message_sent bản dịch
#       trừ mono_ms final_emitted cộng final_emitted.value_ms) trung vị 594, lớn nhất 672 ms (ba giá trị: 672, 594, 579).
#     written_at: 2026-10-23
#   - content: >
#       Cần từ Orchestrator: (1) [run_calibration đã xong ở E-008] và các điểm http/WebSocket (E-007: GET /session/current, POST
#       /session/start, POST /session/stop bọc Router này; subtitle_stream bọc publish_subtitles.subscribe); (2)
#       user_settings.glossary_enabled không tới translate_text (mục backlog hợp đồng 1.2); (3) gói dịch dự phòng (mt_fallback_active)
#       chưa có điểm hợp đồng; (4) Parakeet 0.wav có hai câu nên phép en->vi của plan ("một câu chốt") đo ra hai câu chốt, hai
#       bản dịch; (5) start_session chạy begin_* đồng bộ trên luồng gọi (nạp mô hình vài giây): E-007 nên gọi nó trong luồng
#       riêng của máy chủ.
#     written_at: 2026-10-23
#   - content: >
#       E-008 NOTES: (a) calibration_clips_dir là giá trị ranh giới (environment_config, from_values nhận tham số thứ năm, mặc định rỗng cho
#       test cũ); hai đoạn cal_vi.wav, cal_en.wav và hệ số 1.0 ở configs.toml. (b) 404 ERR_PACK_MISSING cho đoạn hiệu chuẩn thiếu: hợp đồng chưa
#       có mã riêng cho tài nguyên đi kèm bộ cài (đề xuất backlog 1.2.0). (c) Đoạn không nhận dạng được câu nào -> 422 ERR_PACK_INVALID (không
#       bịa số 0). (d) Lỗi nhận dạng/dịch trong lúc đo và quá thời gian (độ dài đoạn + calibration_wait_margin_s) -> 500, đã dọn đủ
#       (stop_capture, end_recognition, end_translation). (e) Hiệu chuẩn một đoạn bị bỏ khi không có đường dịch (cảnh báo stderr); không còn đoạn
#       nào trả lỗi cổng 404 cuối. (f) test_translate_live_contract.py (ngoài allow của plan) được sửa tối thiểu: run_calibration không còn 'chưa làm'.
#     written_at: 2026-10-24
#   - content: >
#       E-009 NOTES: (a) Warm-up dùng segment_id 1 (translate_text đòi >= 1) trên luồng gọi, giữa begin_recognition và khởi động luồng dịch; lỗi warm-up thành 500 sau khi dọn đủ.
#       (b) K3: test_wavs không có đoạn 10 s đủ 3 câu; đoạn thử dài 15 s (CLIP_SAMPLES 240 000), tiếng Anh = Parakeet 0.wav (hai câu) + moonshine-base 0.wav (lời tiếng Anh thật của
#       nhà phát hành khác; Parakeet chỉ có 0.wav), ngưỡng 3 câu KHÔNG đổi. Đoạn cắt giữa câu thứ ba (en) làm finalize_ms lớn (2-2,5 s): đoạn thật nên có câu dứt rõ. (c) CalibrationClips
#       nhận sample_rate_hz, channels (audio_pcm_format) và từ chối WAV khác 16 kHz/1 kênh/16 bit bằng ClipInvalid. (d) M1: lỗi micro tới giao diện đúng thứ tự, mức, hình session_notice
#       và mic_lost không dừng phiên; KHÔNG phải sửa mã (tests/web/test_mic_notices_ws.py). capture_notice.stream_ms là integer >= 0 (không null) nên Router từ chối null.
#       (e) Tiền đề cũ hết hiệu lực nên đổi: test_translate_live_calibration (kịch bản 1 câu -> 3 câu, trung vị -> max).
#     written_at: 2026-10-25
#   - content: >
#       E-009b: (1) session_stopped: _announce_stopped trong _stop, SAU _drain/end_translation (mọi bản dịch đã xả) và TRƯỚC
#       session_end, chỉ khi reason còn là user_stop (sau khi failing đổi thành error thì không phát); stream_ms =
#       (chunks_total-1)*chunk_ms, null nếu 0 khối. (2) get_packs_in_use: session.pack_ids đặt ngay sau khi parse tuyến trong _begin;
#       lần hiệu chuẩn đặt _calibration_pack_ids sau _plan_clips. (3) run_web_file (engine replay-web): cờ _reserved giữ chỗ ngay
#       (start/run_calibration/_open đều kiểm), get_state trả active true, current null khi đang giữ chỗ không có phiên; chờ
#       wait_for_subscriber (503 thành UiNotConnected, 503 ERR_NOT_READY), _open(reserved=True), phiên chạy bằng đúng đường mã
#       run_file, _linger (đồng hồ tiêm được: clock.sleep) giữ chỗ thêm ui_linger_ms. start() kiểm chỗ TRƯỚC hồ sơ máy nên 409 thắng
#       503. (4) session_started mang log_text. (5) CalibrationClips(directory, max_channels): WAV PCM 16 bit, 1-2 kênh, mọi tần số
#       (capture_audio đã đổi tần số và trộn kênh khi phát, adapter chỉ kiểm và đọc độ dài; không cần soxr thêm ở đây).
#     written_at: 2026-10-27
#   - content: >
#       Router: OrderParser (lớp cha) chứa các hàm kiểm đơn bắt đầu phiên để Main kiểm web_replay_order TRƯỚC khi mở máy chủ qua hàm
#       cấp module parse_web_replay_order mà không thêm phương thức công khai ngoài hợp đồng. Miền ui_wait_ms/ui_linger_ms ở
#       configs.toml. Test cũ đổi: test_translate_live_flow.py::test_start_order_and_session_started_shape (khóa log_text mới);
#       test_translate_live_clips.py (spec 'chỉ 16 kHz mono' đổi theo C3); test_translate_live_contract.py (hợp đồng 1.2.0: hai điểm
#       mới, khóa kiểu mới).
#     written_at: 2026-10-27
#   - content: >
#       E-014a-code. Không thêm set_active_lane, language_support, session_request.lanes, display_item.lane_id, HTTP: thuộc E-014b. allocate_segment_id là phương thức của Router
#       nhưng KHÔNG phải điểm giao tiếp của hợp đồng (Main nối trực tiếp), cần Orchestrator xem lại khi mở E-014b. Test hợp đồng của translate_live còn đỏ có chủ đích (6) (lúc E-014a; xanh từ E-014b).
#     written_at: 2026-11-04
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
#   - content: >
#       E-026: TranslateLiveConfig.from_values nhận sentence_assembly (keyword, mặc định False, phải bool); Main đọc
#       environment_config.sentence_assembly và biến môi trường ghi đè rồi trao. parse_pack_route đòi khóa punct_pack (hợp đồng 2.6.0).
#       _Lane.punct_pack = route đầu của làn nếu cờ bật, session.pack_ids gồm cả gói punct đang dùng (để remove_pack trả 409). QUYẾT ĐỊNH CHO
#       ORCHESTRATOR: plan đòi khóa punct=<pack_id|none> ở cuối detail session_start, nhưng hợp đồng 2.6.0 (data_schema, chú thích
#       session.session_start) KHÔNG khai khóa này và test hợp đồng khóa thứ tự khóa theo chú thích; vì hợp đồng đứng trên plan nên KHÔNG ghi khóa.
#       Cần mở lại Điều khoản nếu muốn có.
#     written_at: 2026-11-22
#   - content: >
#       E-031 (hợp đồng 2.8.0): KHÔNG đổi mã. Gói punct nạp lỗi thì recognize_speech tự chạy làn như punct_pack null (đường 4.0.x) và vẫn trả 200 cho begin_recognition; translate_live chỉ chuyển punct_pack xuống rồi nhận khung partial/final, nên làn đó được xử lý đúng như làn không có gói punct (test_lane_whose_punct_pack_fell_back_is_handled_exactly_like_a_null_punct_pack). lane.punct_pack và session.pack_ids vẫn gồm gói punct (remove_pack vẫn 409 trong phiên) dù làn đã lùi về 4.0.x. Chưa kiểm: phiên đầy đủ translate_live + recognize_speech thật với gói punct hỏng (chỉ kiểm bằng cổng giả và harness recognize_speech).
#     written_at: 2026-11-24
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): hai câu của E-014a (một làn, hợp đồng còn đỏ) ghi rõ là lúc viết.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import math
import queue
import statistics
import sys
import threading

from .adapters import CalibrationClips, PortFailure, ResultFile
from .entities import (
    CAPTURE_NOTICE_LEVELS,
    ENDED_ERROR,
    ENDED_SOURCE,
    ENDED_USER_STOP,
    ERROR_CODE_INTERNAL,
    KIND_FINAL,
    KIND_PARTIAL,
    KIND_TRANSLATION,
    LANE_DETAIL_NONE,
    LaneNotFound,
    LaneNotReady,
    LaneRequest,
    NOTICE_LANE_READY,
    NOTICE_LANE_SWITCHED,
    LEVEL_ERROR,
    LEVEL_INFO,
    LEVEL_WARN,
    CAPTURE_THREAD_DEAD_CODE,
    CAPTURE_THREAD_DEAD_DETAIL,
    SINGLE_LANE_ID,
    TEXT_TRANSLATION_ITEM_KEYS,
    TIER_NONE,
    RouteInvalid,
    TextTranslationOrder,
    UiNotConnected,
    MachineProfile,
    NotReady,
    ClipInvalid,
    SessionConflict,
    SessionNotFound,
    SessionStartRequest,
    SessionTuning,
    TranslateLiveConfig,
    CalibrationClip,
    make_display_item,
    make_lane_info,
    make_session_notice,
    make_session_started,
    make_session_summary,
    parse_pack_route,
)

STAGE_SESSION = "session"
STATE_STARTING = "starting"
STATE_RUNNING = "running"
STATE_STOPPING = "stopping"
STATE_ENDED = "ended"
DETAIL_SEPARATOR = ";"
MS_PER_SECOND = 1000.0


def _warn(message: str) -> None:
    print(f"translate_live: {message}", file=sys.stderr)


def _pack_label(pack: dict) -> str:
    return f"{pack['pack_id']}@{pack['version']}"


def _error_detail(exc: BaseException) -> str:
    if isinstance(exc, PortFailure):
        return str(exc.body.get("code") or exc.label)
    return type(exc).__name__


def fit_detail(parts: list[str], limit: int) -> str:
    """Ghép các cặp khóa=giá_trị; giữ phần đầu vừa giới hạn (phần đầu luôn có, kể cả khi dài hơn giới hạn)."""
    kept = [parts[0]]
    for part in parts[1:]:
        if len(DETAIL_SEPARATOR.join(kept + [part])) > limit:
            break
        kept.append(part)
    return DETAIL_SEPARATOR.join(kept)


class _Lane:
    """Một làn của phiên: ngôn ngữ nghe, các đích, đường gói từng đích, hàng đợi dịch riêng (không giới hạn, L5) và luồng dịch riêng."""

    def __init__(self, lane_id: int, request: LaneRequest) -> None:
        self.lane_id = lane_id
        self.source_lang = request.source_lang
        self.target_langs = request.target_langs
        self.routes: list = []
        self.vad_pack: dict = {}
        self.asr_pack: dict = {}
        self.punct_pack: dict | None = None  # chỉ khác null khi cờ sentence_assembly bật và có gói punct cho ngôn ngữ nghe
        self.targets: list = []  # translation_target của các đích có chặng dịch (đích trùng nguồn chỉ phụ đề nên không có)
        self.pivot_used = False
        self.ready = False
        self.failed = False
        self.recognition_open = False
        self.translation_open = False
        self.loader: threading.Thread | None = None
        self.translator: threading.Thread | None = None
        self.queue: queue.Queue = queue.Queue()

    def info(self) -> dict:
        return make_lane_info(self.lane_id, self.source_lang, self.target_langs, self.pivot_used, self.ready)


class _Session:
    """Một phiên: trạng thái, các làn, làn đang nghe, bộ đếm."""

    def __init__(self, session_id: str, request: SessionStartRequest, tuning: SessionTuning, tier: str) -> None:
        self.session_id = session_id
        self.request = request
        self.tuning = tuning
        self.tier = tier
        self.state = STATE_STARTING
        self.accepting = True
        self.mt_enabled = False
        self.log_path = ""
        self.pack_ids: tuple = ()
        self.lanes: list[_Lane] = []
        self.lane_by_id: dict[int, _Lane] = {}
        self.active_lane_id: int | None = None
        self.lane_lock = threading.Lock()  # giữ khi đổi làn nghe và khi một làn trở thành ready
        self.summary: dict | None = None
        self.failing = False
        self.final_count = 0
        self.translated_count = 0
        self.lock = threading.Lock()
        self.stop_lock = threading.Lock()
        self.ready = threading.Event()
        self.done = threading.Event()
        self.cancel = threading.Event()


STAGE_MACHINE = "machine"
EVENT_CALIBRATION_RUN = "calibration_run"
CALIBRATION_FILE_KIND = "file"
CALIBRATION_WARMUP_SEGMENT_ID = 1
ROUND_DIGITS = 6  # bỏ nhiễu dấu phẩy động trước khi làm tròn lên


class _ClipRun:
    """Một đoạn hiệu chuẩn đang chạy: thu thời điểm đến (đồng hồ đơn điệu) của các câu chốt. Chữ chỉ để dịch một lần, không ghi ra đâu (quy ước 6)."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.accepting = True
        self.started = 0.0
        self.finals: list[tuple[float, int]] = []  # (giây tới so với lúc thu bắt đầu, end_stream_ms)
        self.translate_ms: list[float] = []
        self.failure: str | None = None
        self.ended = threading.Event()
        self.queue: queue.Queue = queue.Queue()
        self.lock = threading.Lock()


class TranslateLiveService:
    def __init__(self, config: TranslateLiveConfig, event_log, pipeline, clock, id_source, clips=None, results=None) -> None:
        self._config = config
        self._events = event_log
        self._pipe = pipeline
        self._clock = clock
        self._ids = id_source
        self._clips = clips or CalibrationClips(config.calibration_clips_dir, config.calibration_clip_max_channels)
        self._results = results or ResultFile()
        self._lock = threading.Lock()
        self._calibrating = False
        self._calibration_pack_ids: tuple = ()
        self._reserved = False  # engine replay-web: phiên được giữ chỗ từ lúc lệnh bắt đầu tới lúc trả
        self._clip: _ClipRun | None = None
        self._profile: MachineProfile | None = None
        self._current: _Session | None = None
        self._last_summary: dict | None = None
        self._warned: set[str] = set()

    # ---- điểm giao tiếp (L9, L10) ----

    def apply_profile(self, profile: MachineProfile) -> None:
        with self._lock:
            self._profile = profile

    def get_state(self) -> dict:
        with self._lock:
            session, reserved = self._current, self._reserved
        if session is None or session.state not in (STATE_RUNNING, STATE_STOPPING):
            return {"active": reserved, "current": None}
        return {"active": True, "current": self._started_of(session)}

    def _started_of(self, session: _Session) -> dict | None:
        """session_started dựng tại chỗ từ trạng thái các làn hiện tại (ready đổi khi làn nền nạp xong). Phiên tệp (tier none) không có."""
        if session.tier == TIER_NONE:
            return None
        with session.lane_lock:
            lanes, active = [lane.info() for lane in session.lanes], session.active_lane_id
        return make_session_started(
            session.session_id, lanes, active, session.tuning.partials_enabled, session.tier, session.log_path, session.request.log_text,
        )

    def get_packs_in_use(self) -> dict:
        """pack_id của mọi gói mà phiên đang chạy (kể cả đang khởi động/dừng) hay lần hiệu chuẩn đang chạy dùng; rỗng khi không có."""
        with self._lock:
            session, calibration = self._current, self._calibration_pack_ids
        ids = set(calibration)
        if session is not None:
            ids.update(session.pack_ids)
        return {"pack_ids": sorted(ids)}

    def start(self, request: SessionStartRequest) -> dict:
        with self._lock:
            if self._current is not None or self._calibrating or self._reserved:
                # Chỗ phiên (kể cả chỗ giữ của replay-web) thắng "chưa có hồ sơ máy": 409 trước 503.
                raise SessionConflict("a session or a calibration is already active")
            profile = self._profile
        if profile is None:
            raise NotReady("no machine profile")
        session = self._open(request, profile.tuning, profile.tier)
        return self._started_of(session)

    def stop(self, session_id: str) -> dict:
        with self._lock:
            session, last = self._current, self._last_summary
        if session is not None and session.session_id == session_id:
            summary = self._stop(session, ENDED_USER_STOP, None)
            if summary is None:
                raise SessionNotFound("session did not start")
        elif last is not None and last["session_id"] == session_id:
            summary = last
        else:
            raise SessionNotFound("no such session")
        with self._lock:
            if self._last_summary is summary:
                self._last_summary = None
        return summary

    def run_file(self, request: SessionStartRequest) -> dict:
        session = self._open(request, request.tuning, TIER_NONE)
        try:
            while not session.done.wait(self._config.wait_poll_ms / MS_PER_SECOND):
                pass
        except KeyboardInterrupt:
            self._stop(session, ENDED_USER_STOP, None)
            raise
        with self._lock:
            if self._last_summary is session.summary:
                self._last_summary = None
        return session.summary

    def run_web_file(self, session_request: SessionStartRequest, ui_wait_ms: int, ui_linger_ms: int) -> dict:
        """engine replay-web (R4): giữ chỗ ngay, chờ một giao diện, phát phiên tệp như run_file, giữ chỗ thêm ui_linger_ms rồi trả tóm tắt."""
        with self._lock:
            if self._current is not None or self._calibrating or self._reserved:
                raise SessionConflict("a session or a calibration is already active")
            self._reserved = True
        try:
            try:
                self._pipe.wait_for_subscriber(ui_wait_ms)
            except PortFailure as exc:
                if exc.label == 503:
                    raise UiNotConnected("no UI connected within ui_wait_ms") from exc
                raise
            session = self._open(session_request, session_request.tuning, TIER_NONE, reserved=True)
            try:
                while not session.done.wait(self._config.wait_poll_ms / MS_PER_SECOND):
                    pass
            except KeyboardInterrupt:
                self._stop(session, ENDED_USER_STOP, None)
                raise
            self._linger(ui_linger_ms)
            with self._lock:
                if self._last_summary is session.summary:
                    self._last_summary = None
            return session.summary
        finally:
            with self._lock:
                self._reserved = False

    def _linger(self, linger_ms: int) -> None:
        """Giữ máy chủ thêm để các xác nhận đã vẽ cuối cùng kịp tới. Chia nhỏ theo wait_poll_ms để Ctrl+C ngắt được."""
        deadline = self._clock.monotonic() + linger_ms / MS_PER_SECOND
        while True:
            remaining = deadline - self._clock.monotonic()
            if remaining <= 0:
                return
            self._clock.sleep(min(remaining, self._config.wait_poll_ms / MS_PER_SECOND))

    def run_text(self, order: TextTranslationOrder) -> dict:
        """engine translate-text (E-018): dịch chữ có sẵn qua đúng đường dịch của một làn một chiều; không thu âm, không nhận dạng, không phát phụ đề,
        không mở nhật ký phiên. Mỗi câu độc lập (không ngữ cảnh), segment_id từ 1, thứ tự đúng đơn. Không có warm-up (phiên thật không có): câu đầu bị
        tính như thật. Tệp kết quả chỉ ghi khi mọi câu đã dịch xong, nguyên tử."""
        route = parse_pack_route(self._pipe.resolve_route(order.direction.as_dict()))
        if not route.mt_hops:
            raise RouteInvalid("route has no translation hop")
        sid = self._ids.new()
        fixed = self._config.text_translation_tuning
        tuning = {
            "asr_threads": fixed["asr_threads"], "mt_threads": order.mt_threads, "partials_enabled": fixed["partials_enabled"],
            "partial_interval_min_ms": fixed["partial_interval_min_ms"], "partial_interval_max_ms": fixed["partial_interval_max_ms"],
        }
        started = self._clock.monotonic()
        self._pipe.begin_translation({
            "session_id": sid, "lane_id": SINGLE_LANE_ID, "targets": [self._target(route.mt_hops)], "tuning": tuning, "log_text": False,
        })
        items = []
        try:
            load_ms = self._elapsed_ms(started)
            for index, sentence in enumerate(order.sentences):
                began = self._clock.monotonic()
                answer = self._pipe.translate_sentence({
                    "session_id": sid, "lane_id": SINGLE_LANE_ID, "segment_id": index + 1, "text": sentence,
                })
                translate_ms = self._elapsed_ms(began)
                if len(answer) != 1:
                    raise PortFailure(500, None)
                items.append(dict(zip(TEXT_TRANSLATION_ITEM_KEYS, (index, sentence, answer[0]["text"], translate_ms))))
        finally:
            try:
                self._pipe.end_translation({"session_id": sid, "lane_id": SINGLE_LANE_ID})
            except Exception as exc:
                _warn(f"text translation end failed ({_error_detail(exc)})")
        pack_ids = list(dict.fromkeys(hop["pack"]["pack_id"] for hop in route.mt_hops))
        engine_version = self._config.engine_version
        self._results.write_json(order.output_path, {"items": items, "engine_version": engine_version, "pack_ids": pack_ids, "load_ms": load_ms})
        return {
            "output_path": order.output_path, "sentence_count": len(items), "engine_version": engine_version,
            "pack_ids": pack_ids, "load_ms": load_ms,
        }

    def _elapsed_ms(self, since: float) -> int:
        return math.ceil(round((self._clock.monotonic() - since) * MS_PER_SECOND, ROUND_DIGITS))

    # ---- đầu nhận từ workflow khác (L7, L8); False = nhãn 409 ----

    def on_partial(self, segment: dict) -> bool:
        clip = self._clip_for(segment["session_id"])
        if clip is not None:
            return clip.accepting
        session = self._event_session(segment["session_id"], recognition=True)
        if session is None:
            return False
        if segment["lane_id"] not in session.lane_by_id:
            return False
        self._pipe.publish_item(make_display_item(
            session.session_id, segment["lane_id"], KIND_PARTIAL, segment["segment_id"], segment["language"], segment["text"],
            segment["stable_prefix_chars"], segment["start_stream_ms"],
        ))
        return True

    def on_final(self, segment: dict) -> bool:
        clip = self._clip_for(segment["session_id"])
        if clip is not None:
            return self._clip_final(clip, segment)
        session = self._event_session(segment["session_id"], recognition=True)
        if session is None:
            return False
        lane = session.lane_by_id.get(segment["lane_id"])
        if lane is None:
            return False
        self._pipe.publish_item(make_display_item(
            session.session_id, lane.lane_id, KIND_FINAL, segment["segment_id"], segment["language"], segment["text"],
            None, segment["end_stream_ms"],
        ))
        if segment["text"].strip():
            with session.lock:
                session.final_count += 1
            if lane.targets:
                lane.queue.put((segment["segment_id"], segment["text"], segment["end_stream_ms"]))
        return True

    def on_capture_notice(self, notice: dict) -> bool:
        clip = self._clip_for(notice["session_id"])
        if clip is not None:
            if notice["code"] == "source_ended":
                clip.ended.set()
            return True
        session = self._event_session(notice["session_id"], recognition=False)
        if session is None:
            return False
        level = CAPTURE_NOTICE_LEVELS.get(notice["code"], LEVEL_WARN)
        self._pipe.publish_notice(make_session_notice(
            session.session_id, level, notice["code"], notice["detail"], notice["stream_ms"],
        ))
        if notice["code"] == "source_ended" and session.state in (STATE_STARTING, STATE_RUNNING):
            self._spawn_stop(session, ENDED_SOURCE, None)
        elif notice["code"] == CAPTURE_THREAD_DEAD_CODE and notice["detail"] == CAPTURE_THREAD_DEAD_DETAIL:
            # R1-01: luồng thu micro chết vì ngoại lệ ngoài dự kiến thì không còn âm thanh nào tới: phiên kết thúc có báo lỗi, không để chạy im lặng.
            # Thông báo mic_lost đã phát ở trên; không thêm nhãn mới. (mic_lost không kèm detail là mất thiết bị, tự phục hồi: không dừng.)
            self._fail(session, notice["code"], notice["detail"], notice["stream_ms"], announce=False)
        return True

    def on_recognition_failure(self, failure: dict) -> bool:
        clip = self._clip_for(failure["session_id"])
        if clip is not None:
            clip.failure = "recognition_failed"
            clip.ended.set()
            return True
        session = self._event_session(failure["session_id"], recognition=True)
        if session is None:
            return False
        self._fail(session, "recognition_failed", failure["detail"], failure["stream_ms"])
        return True

    # ---- hiệu chuẩn (C1-C3) ----

    def run_calibration(self, tuning: SessionTuning) -> dict:
        """Chạy chuỗi thật (thu theo thời gian thực, nhận dạng và dịch cùng lúc) trên từng đoạn mẫu; không phát phụ đề."""
        with self._lock:
            if self._current is not None or self._calibrating or self._reserved:
                raise SessionConflict("a session or a calibration is already active")
            self._calibrating = True
        started = self._clock.monotonic()
        try:
            plans = self._plan_clips()
            with self._lock:
                self._calibration_pack_ids = tuple(sorted({
                    pack["pack_id"] for _clip, _path, _ms, route in plans
                    for pack in (route.vad_pack, route.asr_pack, *(hop["pack"] for hop in route.mt_hops))
                }))
            passes = [
                [self._measure_clip(plan, tuning, warm_up=pass_index == 0) for plan in plans]
                for pass_index in range(self._config.calibration_passes)
            ]
            results = [self._merge_passes([one_pass[index] for one_pass in passes]) for index in range(len(plans))]
        finally:
            with self._lock:
                self._calibrating = False
                self._calibration_pack_ids = ()
                self._clip = None
        self._log_calibration(tuning, results, (self._clock.monotonic() - started) * MS_PER_SECOND)
        return {"tuning": tuning.as_dict(), "clips": results}

    @staticmethod
    def _merge_passes(clip_passes: list) -> dict:
        """G2 (E-009c): finalize_ms, translate_ms = trung vị của giá trị lớn nhất từng lượt (làm tròn lên); asr_rtf = CPU mọi lượt / giây âm thanh mọi lượt."""
        audio_ms = clip_passes[0]["audio_ms"]
        cpu = sum(p["asr_rtf"] * p["audio_ms"] for p in clip_passes)
        total_audio = sum(p["audio_ms"] for p in clip_passes)
        return {
            "language": clip_passes[0]["language"], "audio_ms": audio_ms, "asr_rtf": cpu / total_audio,
            "finalize_ms": math.ceil(statistics.median(p["finalize_ms"] for p in clip_passes)),
            "translate_ms": math.ceil(statistics.median(p["translate_ms"] for p in clip_passes)),
        }

    @staticmethod
    def _target(mt_hops) -> dict:
        """translation_target của một làn một đích: ngôn ngữ đích là đích của chặng cuối, hops là toàn bộ đường dịch."""
        return {"target_lang": mt_hops[-1]["hop_direction"]["target_lang"], "hops": list(mt_hops)}

    def _plan_clips(self) -> list:
        """Mỗi đoạn dịch sang ngôn ngữ của đoạn kế (vòng). Đoạn không có đường dịch bị bỏ (cảnh báo); không còn đoạn nào -> lỗi cổng cuối."""
        clips = self._config.calibration_clips
        paths = [self._clips.path_of(clip.file) for clip in clips]
        durations = [self._clips.duration_ms(path) for path in paths]
        plans, last_failure = [], None
        for index, clip in enumerate(clips):
            target = clips[(index + 1) % len(clips)].language
            direction = {"source_lang": clip.language, "target_lang": target}
            try:
                route = parse_pack_route(self._pipe.resolve_route(direction))
            except PortFailure as exc:
                if exc.label != 404:
                    raise
                last_failure = exc
                _warn(f"calibration clip '{clip.language}' skipped: no pack route to '{target}'")
                continue
            if not route.mt_hops:
                _warn(f"calibration clip '{clip.language}' skipped: route has no translation hop")
                continue
            plans.append((clip, paths[index], durations[index], route))
        if not plans:
            raise last_failure or PortFailure(404, None)
        return plans

    def _measure_clip(self, plan, tuning: SessionTuning, *, warm_up: bool = True) -> dict:
        clip, path, duration_ms, route = plan
        sid = self._ids.new()
        run = _ClipRun(sid)
        with self._lock:
            self._clip = run
        translator = None
        undo: list = []
        try:
            self._pipe.begin_translation({
                "session_id": sid, "lane_id": SINGLE_LANE_ID, "targets": [self._target(route.mt_hops)],
                "tuning": tuning.as_dict(), "log_text": False,
            })
            undo.append(lambda: self._pipe.end_translation({"session_id": sid, "lane_id": SINGLE_LANE_ID}))
            self._pipe.begin_recognition({
                "session_id": sid, "lane_id": SINGLE_LANE_ID, "language": clip.language, "vad_pack": route.vad_pack,
                "asr_pack": route.asr_pack, "punct_pack": None, "tuning": tuning.as_dict(), "log_text": False,
            })
            undo.append(lambda: self._pipe.end_recognition({"session_id": sid, "lane_id": SINGLE_LANE_ID}))
            self._pipe.set_lane_gate({"session_id": sid, "active_lane_id": SINGLE_LANE_ID})
            # K2: một lần dịch khởi động, bỏ kết quả, không đo (mô hình dịch còn nguội); không ghi chữ ra đâu.
            if warm_up:  # chỉ ở lượt đầu (E-009c S2): mô hình dịch đã nóng từ lượt hai
                self._pipe.translate_sentence({
                    "session_id": sid, "lane_id": SINGLE_LANE_ID, "segment_id": CALIBRATION_WARMUP_SEGMENT_ID,
                    "text": self._config.calibration_warmup_text[clip.language],
                })
            translator = threading.Thread(target=self._clip_translate_loop, args=(run,), name=f"translate-live-cal-{sid}", daemon=True)
            translator.start()
            source = {
                "kind": CALIBRATION_FILE_KIND, "device_name": None, "host_api": None, "file_path": path,
                "realtime_factor": self._config.calibration_realtime_factor,
            }
            cpu_before = self._clock.process_cpu()
            run.started = self._clock.monotonic()
            undo.append(lambda: self._pipe.stop_capture({"session_id": sid}))
            self._pipe.start_capture({"session_id": sid, "source": source})
            limit = duration_ms / MS_PER_SECOND / self._config.calibration_realtime_factor + self._config.calibration_wait_margin_s
            if not run.ended.wait(limit):
                raise TimeoutError("calibration clip did not finish")
            report = self._pipe.stop_capture({"session_id": sid})
            undo.pop()
            self._pipe.end_recognition({"session_id": sid, "lane_id": SINGLE_LANE_ID})
            undo.pop()
            run.accepting = False
            run.queue.put(None)
            translator.join(self._config.drain_timeout_ms / MS_PER_SECOND)
            cpu_after = self._clock.process_cpu()
            self._pipe.end_translation({"session_id": sid, "lane_id": SINGLE_LANE_ID})
            undo.pop()
        except BaseException:
            run.accepting = False
            run.queue.put(None)
            for action in reversed(undo):
                try:
                    action()
                except Exception as undo_exc:
                    _warn(f"calibration rollback step failed ({type(undo_exc).__name__})")
            raise
        if run.failure is not None:
            raise RuntimeError(run.failure)
        return self._clip_result(clip, run, report["chunks_total"] * self._config.chunk_ms, cpu_after - cpu_before)

    def _clip_final(self, run: _ClipRun, segment: dict) -> bool:
        if not run.accepting:
            return False
        arrived = self._clock.monotonic()
        text = segment["text"]
        if text.strip():
            with run.lock:
                run.finals.append((arrived - run.started, segment["end_stream_ms"]))
            run.queue.put(text)
        return True

    def _clip_translate_loop(self, run: _ClipRun) -> None:
        count = 0
        while True:
            text = run.queue.get()
            if text is None:
                return
            count += 1
            began = self._clock.monotonic()
            try:
                self._pipe.translate_sentence({"session_id": run.session_id, "lane_id": SINGLE_LANE_ID, "segment_id": count, "text": text})
            except Exception as exc:
                run.failure = "translation_failed"
                _warn(f"calibration translation failed ({_error_detail(exc)})")
                return
            with run.lock:
                run.translate_ms.append((self._clock.monotonic() - began) * MS_PER_SECOND)

    def _clip_result(self, clip: CalibrationClip, run: _ClipRun, audio_ms: int, cpu_seconds: float) -> dict:
        """Định nghĩa đo (K1): finalize_ms = GIÁ TRỊ LỚN NHẤT của (lúc câu chốt tới - lúc thu bắt đầu - end_stream_ms), không âm;
        translate_ms = giá trị lớn nhất thời gian một lần translate_sentence (không tính lần khởi động); với <= 19 mẫu max = p95 của
        Bảng 7.2. asr_rtf = giây CPU của cả tiến trình trong lúc thu / giây âm thanh (cận trên của CPU nhận dạng: gồm VAD, thu và dịch)."""
        with run.lock:
            finals, translate = list(run.finals), list(run.translate_ms)
        if len(finals) < self._config.calibration_min_sentences or not translate or audio_ms <= 0:
            raise ClipInvalid(
                f"calibration clip '{clip.language}' needs at least {self._config.calibration_min_sentences} sentences "
                f"(got {len(finals)}); đoạn mẫu cần ít nhất {self._config.calibration_min_sentences} câu",
            )
        finalize = [max(0.0, arrived * MS_PER_SECOND - end_ms) for arrived, end_ms in finals]
        return {
            "language": clip.language, "audio_ms": audio_ms, "asr_rtf": max(0.0, cpu_seconds) / (audio_ms / MS_PER_SECOND),
            "finalize_ms": math.ceil(round(max(finalize), ROUND_DIGITS)), "translate_ms": math.ceil(round(max(translate), ROUND_DIGITS)),
        }

    def _clip_for(self, session_id: str) -> _ClipRun | None:
        with self._lock:
            clip = self._clip
        return clip if clip is not None and clip.session_id == session_id else None

    def _log_calibration(self, tuning: SessionTuning, results: list, elapsed_ms: float) -> None:
        detail = DETAIL_SEPARATOR.join([
            "clips=" + ",".join(r["language"] for r in results),
            f"asr_threads={tuning.asr_threads}", f"mt_threads={tuning.mt_threads}", f"partials={int(tuning.partials_enabled)}",
        ])
        try:
            self._events.emit(STAGE_MACHINE, EVENT_CALIBRATION_RUN, value_ms=elapsed_ms, count=len(results), detail=detail)
        except Exception as exc:
            self._warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    # ---- bắt đầu (L3) ----

    def _open(self, request: SessionStartRequest, tuning: SessionTuning, tier: str, *, reserved: bool = False) -> _Session:
        with self._lock:
            if self._current is not None or self._calibrating or (self._reserved and not reserved):
                raise SessionConflict("a session or a calibration is already active")
            self._last_summary = None
            session = _Session(self._ids.new(), request, tuning, tier)
            self._current = session
        try:
            self._begin(session)
        except BaseException:
            session.accepting = False
            session.state = STATE_ENDED
            with self._lock:
                if self._current is session:
                    self._current = None
            session.ready.set()
            raise
        return session

    def _plan_lanes(self, session: _Session) -> None:
        """Hỏi manage_packs đường dịch cho MỌI đích của MỌI làn trước khi nạp gì (thiếu gói thì 404 ngay, chưa mở nhật ký hay mô hình)."""
        for index, lane_request in enumerate(session.request.lanes, start=1):
            lane = _Lane(index, lane_request)
            for target in lane_request.target_langs:
                route = parse_pack_route(self._pipe.resolve_route({"source_lang": lane_request.source_lang, "target_lang": target}))
                lane.routes.append(route)
            first = lane.routes[0]
            lane.vad_pack, lane.asr_pack = first.vad_pack, first.asr_pack
            lane.punct_pack = first.punct_pack if self._config.sentence_assembly else None
            lane.targets = [self._target(route.mt_hops) for route in lane.routes if route.mt_hops]
            lane.pivot_used = any(route.pivot_used for route in lane.routes)
            session.lanes.append(lane)
            session.lane_by_id[lane.lane_id] = lane
        session.pack_ids = tuple(sorted({
            pack["pack_id"] for lane in session.lanes for route in lane.routes
            for pack in (route.vad_pack, route.asr_pack, *(hop["pack"] for hop in route.mt_hops))
        } | {lane.punct_pack["pack_id"] for lane in session.lanes if lane.punct_pack is not None}))
        session.mt_enabled = any(lane.targets for lane in session.lanes)

    def _begin_lane(self, session: _Session, lane: _Lane, undo: list) -> None:
        """Nạp một làn: begin_translation (nếu có đích dịch), begin_recognition, luồng dịch của làn. Việc hoàn tác của từng bước xếp vào undo."""
        sid, request, tuning = session.session_id, session.request, session.tuning
        if lane.targets:
            self._pipe.begin_translation({
                "session_id": sid, "lane_id": lane.lane_id, "targets": lane.targets,
                "tuning": tuning.as_dict(), "log_text": request.log_text,
            })
            lane.translation_open = True
            undo.append(lambda: self._close_translation(session, lane))
        self._pipe.begin_recognition({
            "session_id": sid, "lane_id": lane.lane_id, "language": lane.source_lang,
            "vad_pack": lane.vad_pack, "asr_pack": lane.asr_pack, "punct_pack": lane.punct_pack, "tuning": tuning.as_dict(), "log_text": request.log_text,
        })
        lane.recognition_open = True
        undo.append(lambda: self._close_recognition(session, lane))
        if lane.targets:
            self._start_translator(session, lane)
            undo.append(lambda: self._join_translator(session, lane))

    def _close_recognition(self, session: _Session, lane: _Lane) -> None:
        if lane.recognition_open:
            lane.recognition_open = False
            self._pipe.end_recognition({"session_id": session.session_id, "lane_id": lane.lane_id})

    def _close_translation(self, session: _Session, lane: _Lane) -> None:
        if lane.translation_open:
            lane.translation_open = False
            self._pipe.end_translation({"session_id": session.session_id, "lane_id": lane.lane_id})

    def _begin(self, session: _Session) -> None:
        request, sid = session.request, session.session_id
        self._plan_lanes(session)
        first = session.lanes[0]
        undo: list = []
        session.log_path = self._events.begin_session(sid, request.log_text)
        undo.append(self._events.end_session)
        try:
            self._log(session, "session_start", detail=self._start_detail(session))
            self._begin_lane(session, first, undo)
            first.ready = True
            self._pipe.set_lane_gate({"session_id": sid, "active_lane_id": first.lane_id})
            session.active_lane_id = first.lane_id
            self._pipe.start_capture({"session_id": sid, "source": request.source.as_dict()})
        except BaseException as exc:
            session.accepting = False
            self._log(session, "session_error", detail=_error_detail(exc))
            for action in reversed(undo):
                try:
                    action()
                except Exception as undo_exc:
                    _warn(f"rollback step failed ({type(undo_exc).__name__})")
            raise
        session.state = STATE_RUNNING
        self._pipe.publish_notice(make_session_notice(sid, LEVEL_INFO, "session_ready", None, None))
        # Các làn còn lại nạp ở nền; _stop chờ các luồng này trước khi đóng. Thông báo lane_ready đến sau session_ready.
        for lane in session.lanes[1:]:
            lane.loader = threading.Thread(
                target=self._load_lane, args=(session, lane), name=f"translate-live-lane-{sid}-{lane.lane_id}", daemon=True,
            )
        for lane in session.lanes[1:]:
            lane.loader.start()
        session.ready.set()

    def _load_lane(self, session: _Session, lane: _Lane) -> None:
        undo: list = []
        try:
            self._begin_lane(session, lane, undo)
        except BaseException as exc:
            # Hợp đồng không có nhãn riêng cho "làn nền nạp lỗi" (không thêm nhãn mới): làn ở lại ready=false, không bao giờ chọn được;
            # phiên và làn đang nghe không bị ảnh hưởng. Ghi nhật ký session_error (chỉ mã lỗi, không chữ) và cảnh báo.
            lane.failed = True
            for action in reversed(undo):
                try:
                    action()
                except Exception as undo_exc:
                    _warn(f"lane {lane.lane_id} rollback step failed ({type(undo_exc).__name__})")
            self._log(session, "session_error", detail=f"lane_load_failed={lane.lane_id}:{_error_detail(exc)}")
            _warn(f"lane {lane.lane_id} could not be loaded ({_error_detail(exc)}); the session continues with the other lanes")
            return
        with session.lane_lock:
            lane.ready = True
        self._pipe.publish_notice(make_session_notice(
            session.session_id, LEVEL_INFO, NOTICE_LANE_READY, f"lane={lane.lane_id}", None,
        ))

    def _start_detail(self, session: _Session) -> str:
        def labels(packs) -> str:
            seen = []
            for pack in packs:
                label = _pack_label(pack)
                if label not in seen:
                    seen.append(label)
            return ",".join(seen)

        routes = [route for lane in session.lanes for route in lane.routes]
        mt = labels(hop["pack"] for route in routes for hop in route.mt_hops) or "none"
        parts = [
            f"engine_version={self._config.engine_version}",
            f"app_version={self._config.app_version}",
            f"tier={session.tier}",
            f"vad={labels(lane.vad_pack for lane in session.lanes)}",
            f"asr={labels(lane.asr_pack for lane in session.lanes)}",
            f"mt={mt}",
            f"asr_threads={session.tuning.asr_threads}",
            f"mt_threads={session.tuning.mt_threads}",
            f"partials={int(session.tuning.partials_enabled)}",
        ]
        return fit_detail(parts, self._config.detail_max_chars)

    # ---- đổi làn nghe (set_active_lane) ----

    def set_active_lane(self, session_id: str, lane_id: int | None) -> dict:
        received = self._clock.monotonic()
        with self._lock:
            session = self._current
        if session is None or session.session_id != session_id or session.state == STATE_ENDED:
            raise SessionNotFound("no such session")
        if session.state != STATE_RUNNING:
            raise SessionConflict("the session is not running")
        lane = None
        if lane_id is not None:
            lane = session.lane_by_id.get(lane_id)
            if lane is None:
                raise LaneNotFound(f"no lane {lane_id}")
        with session.lane_lock:
            if session.state != STATE_RUNNING:
                raise SessionConflict("the session is not running")
            if lane is not None and not lane.ready:
                raise LaneNotReady(f"lane {lane_id} is not ready")
            previous = session.active_lane_id
            if lane_id == previous:
                return {"active_lane_id": previous}
            self._pipe.set_lane_gate({"session_id": session_id, "active_lane_id": lane_id})
            session.active_lane_id = lane_id
            elapsed_ms = (self._clock.monotonic() - received) * MS_PER_SECOND
        self._pipe.publish_notice(make_session_notice(
            session_id, LEVEL_INFO, NOTICE_LANE_SWITCHED, f"lane={LANE_DETAIL_NONE if lane_id is None else lane_id}", None,
        ))
        try:
            self._events.emit(
                STAGE_SESSION, "lane_switched", session_id=session_id, value_ms=elapsed_ms,
                detail=f"from={LANE_DETAIL_NONE if previous is None else previous};to={LANE_DETAIL_NONE if lane_id is None else lane_id}",
            )
        except Exception as exc:
            self._warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")
        return {"active_lane_id": lane_id}

    # ---- dừng (L4) ----

    def _spawn_stop(self, session: _Session, reason: str, error_code: str | None) -> None:
        # Không bao giờ dừng trên luồng của capture_audio/recognize_speech: chúng sẽ chờ chính luồng đang gọi.
        threading.Thread(
            target=self._stop, args=(session, reason, error_code), name=f"translate-live-stop-{session.session_id}", daemon=True,
        ).start()

    def _stop(self, session: _Session, reason: str, error_code: str | None) -> dict | None:
        session.ready.wait()
        with session.stop_lock:
            if session.summary is not None:
                return session.summary
            if session.state == STATE_ENDED:
                return None
            session.state = STATE_STOPPING
            sid = session.session_id
            report = {"chunks_total": 0, "chunks_dropped": 0}
            report = self._attempt("stop_capture", lambda: self._pipe.stop_capture({"session_id": sid}), report)
            # Làn còn đang nạp ở nền xong (hoặc lỗi) rồi mới đóng, để mọi làn ở trạng thái rõ ràng.
            for lane in session.lanes:
                if lane.loader is not None:
                    lane.loader.join()
            # Xả câu dở theo thứ tự làn: mỗi end_recognition chốt nốt câu của làn đó (câu chốt vẫn vào hàng dịch của làn).
            for lane in session.lanes:
                self._attempt("end_recognition", lambda lane=lane: self._close_recognition(session, lane), None)
            session.accepting = False
            self._drain(session)
            for lane in session.lanes:
                self._attempt("end_translation", lambda lane=lane: self._close_translation(session, lane), None)
            if session.failing:
                reason, error_code = ENDED_ERROR, ERROR_CODE_INTERNAL
            if reason == ENDED_USER_STOP:
                self._announce_stopped(session, report["chunks_total"])
            self._log(session, "session_end", detail=f"ended_reason={reason}")
            with session.lock:
                finals, translated = session.final_count, session.translated_count
            summary = make_session_summary(
                sid, reason, error_code, report["chunks_total"] * self._config.chunk_ms, finals, translated,
                report["chunks_dropped"], session.log_path,
            )
            self._events.end_session()
            session.summary = summary
            session.state = STATE_ENDED
            with self._lock:
                if self._current is session:
                    self._current = None
                self._last_summary = summary
            session.done.set()
            return summary

    def _announce_stopped(self, session: _Session, chunks_total: int) -> None:
        """Thông báo session_stopped (1.2.0): một lần, sau mọi bản tin phụ đề của phiên (bản dịch đã xả) và trước khi stop_session trả.
        stream_ms = vị trí đầu của khối âm thanh cuối đã xử lý, null nếu chưa có khối nào."""
        stream_ms = (chunks_total - 1) * self._config.chunk_ms if chunks_total > 0 else None
        notice = make_session_notice(session.session_id, LEVEL_INFO, "session_stopped", None, stream_ms)
        self._attempt("publish_notice", lambda: self._pipe.publish_notice(notice), None)

    def _drain(self, session: _Session) -> None:
        """Xả hàng đợi dịch của từng làn theo thứ tự làn; quá hạn thì huỷ (bản dịch tới muộn bị bỏ)."""
        for lane in session.lanes:
            thread = lane.translator
            if thread is None:
                continue
            lane.queue.put(None)
            thread.join(self._config.drain_timeout_ms / MS_PER_SECOND)
            if thread.is_alive():
                session.cancel.set()
                self._log(session, "session_error", detail="drain_timeout")
                _warn("translation queue did not drain within drain_timeout_ms")

    def _attempt(self, what: str, action, default):
        try:
            return action()
        except Exception as exc:
            self._warn_once(what, f"{what} failed ({_error_detail(exc)}); continuing to stop")
            return default

    # ---- luồng dịch (L5): mỗi làn có đích dịch một luồng, hàng đợi không giới hạn ----

    def _start_translator(self, session: _Session, lane: _Lane) -> None:
        lane.translator = threading.Thread(
            target=self._translate_loop, args=(session, lane), name=f"translate-live-mt-{session.session_id}-{lane.lane_id}", daemon=True,
        )
        lane.translator.start()

    def _join_translator(self, session: _Session, lane: _Lane) -> None:
        thread = lane.translator
        if thread is not None:
            lane.queue.put(None)
            thread.join(self._config.drain_timeout_ms / MS_PER_SECOND)

    def _translate_loop(self, session: _Session, lane: _Lane) -> None:
        sid = session.session_id
        while True:
            item = lane.queue.get()
            if item is None or session.cancel.is_set():
                return
            segment_id, text, stream_ms = item
            try:
                translated = self._pipe.translate_sentence({
                    "session_id": sid, "lane_id": lane.lane_id, "segment_id": segment_id, "text": text,
                })
            except Exception as exc:
                self._fail(session, "translation_failed", _error_detail(exc), stream_ms)
                return
            if session.cancel.is_set():
                return
            for result in translated:  # mỗi đích của làn một bản dịch, cùng segment_id và lane_id, khác language
                if not result["text"].strip():
                    continue
                self._pipe.publish_item(make_display_item(
                    sid, lane.lane_id, KIND_TRANSLATION, segment_id, result["target_lang"], result["text"], None, stream_ms,
                ))
                with session.lock:
                    session.translated_count += 1

    # ---- lỗi (L8) ----

    def _fail(self, session: _Session, code: str, detail: str | None, stream_ms: int | None, *, announce: bool = True) -> None:
        with session.lock:
            if session.failing:
                return
            session.failing = True
        if announce:
            self._pipe.publish_notice(make_session_notice(session.session_id, LEVEL_ERROR, code, detail, stream_ms))
        self._log(session, "session_error", detail=code)
        self._spawn_stop(session, ENDED_ERROR, ERROR_CODE_INTERNAL)

    # ---- tiện ích ----

    def _event_session(self, session_id: str, *, recognition: bool) -> _Session | None:
        """Phiên nhận sự kiện: đúng mã và còn nhận. Chữ nhận dạng dừng nhận sau end_recognition; thông báo nhận tới khi phiên kết thúc."""
        with self._lock:
            session = self._current
        if session is None or session.session_id != session_id:
            return None
        if recognition and not session.accepting:
            return None
        if session.state == STATE_ENDED:
            return None
        return session

    def _log(self, session: _Session, event: str, *, detail: str | None) -> None:
        try:
            self._events.emit(STAGE_SESSION, event, session_id=session.session_id, detail=detail)
        except Exception as exc:
            self._warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def _warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)
