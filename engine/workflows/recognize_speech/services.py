# ===WCA-CHECKPOINT-START===
# workflow: recognize_speech
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E034
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: recognize_speech-EXP-001
#     content: >
#       Luôn truyền model_type="" khi gọi OfflineRecognizer.from_transducer (hằng AUTO_MODEL_TYPE ở adapters):
#       mặc định 'transducer' của thư viện làm mô hình NeMo hủy cả tiến trình ở C++, không bắt được. Có hai test
#       khóa đối số (adapter gọi trực tiếp và đường mặc định qua Router với sherpa-onnx giả).
#   - id: recognize_speech-EXP-002
#     content: >
#       Vị trí là mẫu tuyệt đối = stream_ms * 16. Luồng nền đặt khối theo stream_ms: khoảng trống (khối rơi ở
#       capture_audio) được chèn số 0 cho cả bộ đệm riêng lẫn VAD; khối có vị trí lùi hoặc lặp bị bỏ. Mẫu đưa vào
#       mô hình luôn lấy từ SampleBuffer theo ranh giới, VAD chỉ cho ranh giới (front.start, front.start+len).
#   - id: recognize_speech-EXP-003
#     content: >
#       Với VAD thật, is_speech_detected() thành False cùng bước với lúc front xuất hiện, nên mỗi bước xử lý
#       lấy các đoạn hoàn tất trước rồi mới xét is_speech. VAD thật báo đang nói khoảng 0,3 s sau điểm bắt đầu
#       và current_segment.start là điểm bắt đầu thật; max_speech_duration không cắt cứng nên cắt cưỡng bức là của workflow.
#   - id: recognize_speech-EXP-E034
#     content: >
#       F1 (D19): làn đóng cổng giữ bộ đệm vòng khối nguyên tối đa pre_roll_ms (600, chọn bằng quét 0/600/800/1000 x Δ 100-1200,
#       results/engine/e034_d19_preroll.json), chỉ luồng nền chạm tới; khi cổng mở nạp lại qua _process theo đúng thứ tự, gốc stream_ms
#       là khối đầu của bộ đệm (không âm, không số 0). Trung vị từ mất vi/en <= 5 % cho Δ <= 600 (trước: vi 38 % ở 500). G1 full/sim4: 0 mất, 0 lẫn làn.
#   - id: recognize_speech-EXP-E034b
#     content: >
#       Quyết định Orchestrator 28/11: ba test cũ của test_lanes.py ghim hành vi "làn đóng bỏ âm thanh" nên được ghim pre_roll_ms = 0
#       (cơ chế cổng), kèm ba test đối chiếu pre_roll_ms = 600 với kỳ vọng chính xác (1800, 7200, 600 ms đệm rồi khối sau lệnh) và ba phép cắn
#       (chạy lại với 0 thì phải khác). Test mới đặt tên *_with_pre_roll_* và test_bite_*_counterpart_*.
#   - id: recognize_speech-EXP-004
#     content: >
#       Khoảng chữ tạm tính theo thời gian âm thanh (mẫu đã nhận), không theo đồng hồ tường: next_due = mẫu hiện tại +
#       kẹp(2 x thời gian giải mã, min, max). Test dùng đồng hồ giả chỉ chạy khi mô hình giả "giải mã" nên mọi khoảng
#       cách đều xác định (300, 420, 810 ms với khối 30 ms).
#
#   - id: recognize_speech-EXP-005
#     content: >
#       Mọi vị trí bên trong một lần chạy (SampleBuffer, VAD, _Open) là mẫu CỤC BỘ tính từ khối đầu tiên của lần chạy; _origin là vị trí trong dòng của phiên
#       ứng với mẫu cục bộ 0 và mọi đầu ra đổi về stream_ms của phiên qua _stream_ms. Khối đầu tiên đặt gốc, nên bắt đầu giữa dòng không đệm số 0 quãng đã trôi qua
#       (E-013: 0,14 s ở 30 s ... 2,3 s ở 10 phút). Khoảng trống GIỮA CHỪNG (khối rơi ở capture_audio) vẫn được lấp số 0 như EXP-002.
#   - id: recognize_speech-EXP-006
#     content: >
#       Cổng làn đi qua CHÍNH hàng đợi khối của từng lần chạy dưới dạng mục điều khiển (_Gate, vượt trần hàng đợi), và accept đưa khối cho MỌI lần chạy của phiên:
#       làn đóng cổng bỏ khối khi xử lý. Nhờ vậy khối vào hàng trước lệnh đổi cổng được làn cũ xử lý hết, khối sau đó làn cũ bỏ, không cần khóa lúc xử lý
#       và không rơi chunk (không audio_dropped). Làn bị đóng cổng chốt nốt đoạn dở bằng im lặng nội bộ (pause_settle_silence_ms, rồi xả nếu VAD chưa dứt), sau đó
#       dựng VAD và bộ đệm mới và đặt lại gốc ở khối đầu sau khi mở cổng lại (quãng tạm dừng không bị đệm số 0).
#   - id: recognize_speech-EXP-007
#     content: >
#       Nạp mô hình chạy dưới _load_lock, KHÔNG dưới _lock của bảng lần chạy: nếu không, nạp làn hai (vài giây) chặn accept của làn một và capture_audio rơi chunk.
#       Bộ nhớ đệm không bỏ bản mô hình đang có lần chạy giữ (bỏ rồi nạp lại sẽ thành hai bản sao). VAD giữ trạng thái luồng nên mỗi lần chạy có bộ riêng;
#       phần dùng chung là mô hình nhận dạng. Mỗi mô hình bọc _GuardedModel (khóa giải mã theo mô hình).
#   - id: recognize_speech-EXP-E016
#     content: >
#       E-016: giả thuyết 'đóng cổng sát cuối tiếng nói làm mất câu' SAI. Quét d = 0..300 ms bằng VAD và nhận dạng thật: câu luôn được chốt đúng một lần. Cái 'mất' ở G1 là câu chốt có end_stream_ms
#       nằm sau âm thanh thật tới ~0,75 s (im lặng nội bộ của _settle nằm trong end), nên harness gán nhầm sang lượt kế. Sửa: trong _settle, _commit giải mã đúng đoạn VAD như cũ nhưng kẹp end BÁO RA vào _real_end (mẫu cuối của âm thanh thật).
#   - id: recognize_speech-EXP-E014b
#     content: >
#       E-014b: bỏ segment_id_source: bộ đếm segment_id MỘT cho cả phiên, mọi làn, do chính workflow giữ (_own_ids, dọn khi lần chạy cuối của phiên end). C4/R1-03: lần chạy đã end mà luồng nền còn sống sau end_join_timeout_ms được xếp vào _lingering; _evict coi mô hình của nó là đang dùng tới khi luồng thật sự dừng. Phiên sau có thể dùng chung mô hình đó vì mọi mô hình trong bộ nhớ đệm là _GuardedModel (khóa giải mã riêng).
#   - id: recognize_speech-EXP-E027
#     content: >
#       E-027 (ghép câu theo nghĩa, chỉ khi recognition_begin.punct_pack khác null): logic thuần ở entities (SentenceAssembler: sổ từ, bốn quy tắc S-024b nghĩa/lặng có mô hình xác nhận/độ dài/xả;
#       ledger_words bỏ dấu và chữ hoa như nhau cho mọi ngôn ngữ), điều phối ở _Run, mô hình ở adapters.OnnxPunctuator.predict (bọc _GuardedPunct, một khóa mỗi mô hình). Nguồn chữ S: từ nằm trong
#       tiền tố ổn định (stable_prefix_length của hai chữ tạm liên tiếp) + chữ chốt của đoạn ASR (thay các từ của đoạn trong sổ theo chỉ số). Đồng hồ của sổ là ms âm thanh đã nhận (mẫu cục bộ),
#       Y_max và phép kiểm lặng chạy theo đồng hồ dòng ở mỗi khối (_advance), không theo đồng hồ tường. Cờ tắt: _asm là None, mọi nhánh mới bị bỏ qua (golden 4.0.x).
#   - id: recognize_speech-EXP-E027-ids
#     content: >
#       Khung ra không đổi hình dạng. MỖI CÂU (không phải mỗi đoạn ASR) nhận một segment_id từ bộ đếm sẵn có ở lần chữ tạm đầu tiên của câu và giữ qua nhiều đoạn ASR; câu chốt dùng đúng id đó, câu chưa
#       từng hiện chữ tạm (final_only, partials tắt) nhận id lúc chốt. update_index đếm liên tục trong đời câu (không đặt lại khi sang đoạn ASR mới); stable_prefix_chars = stable_prefix_length của HAI CHỮ HIỂN THỊ
#       liên tiếp của câu (chữ hiển thị = từ trong sổ chưa chốt + đuôi chưa ổn định của đoạn ASR đang mở; hoa chữ đầu, không dấu). Sau một lần chốt, phần còn lại của sổ mở câu mới (id mới) ngay trong cùng bước.
#       Mốc thời gian câu là ƯỚC LƯỢNG nội suy theo số ký tự trong đoạn ASR; đầu câu giữ đúng giá trị đã báo ở chữ tạm đầu tiên, không lùi trước cuối câu trước; trong _settle mốc không vượt âm thanh thật (E-016).
#       final_emitted của câu: stream_ms = end_stream_ms, value_ms = từ từ cuối tới lúc chốt, detail 'decode_ms=<tổng giải mã ASR kể từ câu trước>;lane=<n>' (đúng định dạng bench).
#
# UNSOLVED_PROBLEMS:
#   - id: recognize_speech-UNS-E034
#     content: >
#       Làn cũ (A) khi chuyển A->B giữa câu vẫn nhận phần đầu câu của người nói mới và chốt thành chữ sai ngôn ngữ
#       (đo E-034: vi 2-3 từ ở Δ 500-800 ms, en 1-2 từ ở Δ 800 ms; bằng nhau ở mọi pre_roll_ms). F1 không đụng làn A. Chưa sửa.
#
# EVIDENCE:
#   - claim: >
#       Test không cần mô hình của recognize_speech xanh, ổn định qua ba lần chạy liên tiếp (gồm test hợp đồng và
#       test_contract_config sau khi cập nhật shared_values.toml 1.1.0).
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech engine\tests\contract\test_recognize_speech_contract.py
#       engine\tests\contract\test_contract_config.py -q
#     result: >
#       96 passed, 5 skipped (5 test mô hình thật bị bỏ qua khi thiếu LT_MODELS_DIR), 3 lần liên tiếp, 23/10/2026.
#     recorded_at: 2026-10-23T15:20:00+07:00
#   - claim: >
#       Với mô hình thật (Silero VAD + gói nhận dạng tiếng Việt + gói tiếng Anh kiểu NeMo qua sherpa-onnx 1.13.8, numpy 1.26.4, Windows 11, CPU):
#       ghép ba tệp test_wavs của gói tiếng Việt cách nhau 1 s lặng cho đúng 3 câu chốt đúng chữ; gói NeMo nạp được xen kẽ
#       gói Việt -> gói NeMo -> gói Việt trong một tiến trình mà không bị hủy.
#     how: >
#       $env:LT_MODELS_DIR="E:\LiveTranslate_models"; engine\.venv\Scripts\python -m pytest
#       engine\tests\recognize_speech\test_real_models.py -m models -s -q
#     result: >
#       5 passed trong 35 s. Gói Việt: (1, 70-3678 ms, "Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia."),
#       (2, 5030-6942, "Những nơi đã khống chế được căn bệnh."), (3, 8294-9822, "Âm lượng tivi giảm."). Gói NeMo: hai câu,
#       câu đầu "Well, I don't wish to see it any more, observed Phoebe, turning away her eyes." (518-4478 ms).
#       Chữ tạm 12 lần trên câu dài nhất, chữ tạm cuối khớp câu chốt.
#     recorded_at: 2026-10-23T15:25:00+07:00
#   - claim: >
#       Mười phép cắn (8 của plan + 2 thêm) đều bị test bắt.
#     how: >
#       Sửa tạm một dòng trong workflow, chạy engine\tests\recognize_speech và test hợp đồng với -x, khôi phục tệp, chạy lại xanh.
#     result: >
#       M1 bỏ model_type="" đỏ; M2 start lấy lúc VAD báo đỏ; M3 không chèn số 0 đỏ; M4a bỏ kẹp đỏ; M4b "<=" thay "<" ở
#       lịch chữ tạm đỏ; M5 giải mã trong accept_audio đỏ; M6 ghi text khi log_text=false đỏ; M7 cắt ở cuối cửa sổ đỏ;
#       X1 end lấy lúc VAD báo đỏ; X2 không bỏ khối lặp đỏ. Sau khôi phục: 96 passed, 5 skipped.
#     recorded_at: 2026-10-23T15:28:00+07:00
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
#   - claim: >
#       Mười hai phép cắn (a)-(k) của plan 021c, tất cả bị test bắt.
#     how: >
#       Sửa tạm một dòng, chạy tests/recognize_speech tests/translate_text test_translate_live_lane và hai test hợp đồng, khôi phục tệp.
#     result: >
#       (a) đệm số 0 quãng trước: 8 đỏ; (b) stream_ms theo gốc cục bộ: 6 đỏ; (c) làn tạm dừng không chốt nốt: 6 đỏ; (d) làn tạm dừng vẫn mở đoạn: 5 đỏ;
#       (e) bản sao thừa mô hình: 4 đỏ, (e2) bỏ bản mô hình đang được giữ: 1 đỏ; (f) end làn này kết thúc làn kia: 2 đỏ; (g) khóa toàn dịch vụ: 3 đỏ;
#       (h) trung gian dịch hai lần: 1 đỏ; (i) bỏ đích: 3 đỏ; (j) bộ đếm segment_id ở recognize_speech: 1 đỏ; (k) translate_model_lock mặc định none: 2 đỏ.
#     recorded_at: 2026-11-04T18:00:00+07:00
#
#   - claim: >
#       E-026: recognition_begin.punct_pack được kiểm hình dạng, nạp bằng OnnxPunctuator (onnxruntime + tokenizers, bộ nhớ đệm punct_model_cache_max,
#       intra_op_num_threads = recommended_threads), ghi pack_loaded; đầu ra nhận dạng không đổi; lỗi nạp không do gói hỏng -> 500 + pack_load_failed (lúc E-026; từ E-031 (hợp đồng 2.8.0) lỗi nạp punct không còn 500, làn lùi về punct_pack null, xem EVIDENCE E-031).
#     how: >
#       tests\recognize_speech\test_punct_pack.py (15 test, mô hình giả) và test_real_punct_pack.py (3 test, gói và onnxruntime thật); phép cắn: bọc lỗi
#       nạp thành PackInvalid làm test đỏ.
#     result: >
#       sáu thư mục (manage_packs, translate_text, recognize_speech, translate_live, contract, main) với LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5
#       và LT_MODELS_DIR=E:\LiveTranslate_models: 1174 passed, 8 skipped, 0 failed, ba lần liên tiếp (47:25, 16:57, 17:45), 22/11/2026; log
#       results/engine/e026_pytest_20261122_090424.log
#     recorded_at: 2026-11-22T12:00:00+07:00
#   - claim: >
#       E-027: cờ tắt (punct_pack null) cho đầu ra và nhật ký y hệt 4.0.x; sổ từ và dịch vụ ghép câu đúng các quy tắc S-024b; bốn quy tắc của sổ trùng mô phỏng S-024b trên dữ liệu thật.
#     how: >
#       tests\recognize_speech\test_flag_off_equivalence.py (golden sinh bằng capture_flag_off_golden.py trên git archive của commit trước E-027, 5 kịch bản giả, so từng khung partial/final và từng sự kiện nhật ký);
#       test_assembler.py (29), test_sentence_assembly.py (24); test_assembler_vs_simulation.py (-m models, mô hình dấu câu thật, clip vi-dev-001 và en clip đầu của v5dev-*-longform-v3 qua s024_data.load_set);
#       tests\e2e\test_replay_sentence_assembly.py (-m e2e): engine replay thật vi->en trên vi-dev-001 (88 s), LT_SENTENCE_ASSEMBLY=0 rồi 1.
#     result: >
#       Cờ tắt: 6 test xanh. Đối chiếu mô phỏng: vi clip 0 14/14 và en clip 0 9/9 ranh giới trùng (từ cuối, số từ, lý do, thời điểm), độ lệch 0; OnnxPunctuator.predict khớp HorizonProbRunner (dấu và p_end, abs 1e-6).
#       Replay thật: cờ tắt 24 câu chốt ASR, cờ bật 14 câu (4 model, 10 pause), từ mỗi câu trung vị 17 (10-42), punct_applied n=118 p50 16 ms p95 46 ms. Chi tiết và số kiểm thử toàn bộ: results/engine/e027_report.md.
#     recorded_at: 2026-11-22T12:40:00+07:00
#   - claim: >
#       E-027: 13 phép cắn của sổ từ và ghép câu đều bị test bắt.
#     how: >
#       Sửa tạm một dòng, chạy test_assembler.py và test_sentence_assembly.py với -x, khôi phục tệp (script bite.py của phiên).
#     result: >
#       M1 tin ngay từ cuối không cần K đỏ; M2 bỏ điều kiện theta đỏ; M3a không xả khi đóng làn đỏ; M3b không xả khi end đỏ; M4 quên bỏ dấu ASR đỏ; M5 từ mới không huỷ phép kiểm lặng đỏ; M6 không kẹp end vào _real_end đỏ;
#       M7 forced_cut luôn false đỏ; M8 kết quả mô hình cũ khi cửa sổ đổi đỏ; M9 không lùi chỉ số cửa sổ sau mỗi lần chốt đỏ; M10 mỗi đoạn ASR một segment_id đỏ; M11 stable_prefix_chars luôn 0 đỏ; M12 không thêm dấu kết câu khi mô hình xác nhận đỏ.
#     recorded_at: 2026-11-22T12:40:00+07:00
#   - claim: >
#       E-031 (hợp đồng 2.8.0): gói punct nạp lỗi (model.onnx hỏng, thiếu tệp, onnxruntime import lỗi, tạo phiên lỗi, lỗi lần chạy đầu) KHÔNG chặn begin: ghi pack_load_failed, làn chạy như punct_pack null (đầu ra trùng golden cờ tắt).
#     how: >
#       tests/recognize_speech/test_punct_load_fallback.py (13 test: 5 tiêm lỗi qua OnnxPunctuator.load_checked, 5 golden, 2 phân biệt ASR/VAD 422-500 và gói lành, 1 không nhớ lỗi); 4 phép cắn: B1 raise lại (15 đỏ), B2 bỏ pack_load_failed (15 đỏ), B3 lỗi vẫn ghép câu (10 đỏ), B4 bỏ bắt lỗi lúc chạy (1 đỏ).
#     result: >
#       Xem results/engine/e031_report.md (số test toàn bộ và log).
#     recorded_at: 2026-11-24T12:00:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định R1-R15 của plan đã hiện thực nguyên văn. Điểm chọn thêm: R7 "common prefix" của partial_revised.count
#       tính theo tiền tố chung thô (len(trước) - tiền tố chung), không theo tiền tố đã lùi về khoảng trắng; R9 điểm cắt là
#       ĐẦU khung 30 ms năng lượng thấp nhất (khung đầu tiên nếu bằng nhau), cửa sổ không nhỏ hơn đầu đoạn; R5 chỉ số mẫu
#       tính theo stream_ms (không theo seq) nên khối có seq nhảy nhưng stream_ms nhất quán vẫn khớp.
#     written_at: 2026-10-23
#   - content: >
#       Quyết định ngoài R1-R15: (a) RecognizeSpeechRouter nhận thêm đối số từ khóa vad_factory (cạnh model_factory và
#       clock) để test thay VAD giả; chữ ký factory: model_factory(pack, required_files, num_threads, config),
#       vad_factory(pack, required_files, config). (b) Hằng có tên mới ở configs.toml: queue_poll_ms, vad_threshold,
#       vad_window_size, vad_buffer_seconds, partial_interval_factor (2.0), min_decode_ms (100, đoạn ngắn hơn không đưa vào
#       mô hình), forced_cut_frame_ms, sentence_final_marks, decoding_method, session_id_pattern. (c) Nếu VAD báo hết nói
#       mà không có đoạn hoàn tất (đoạn bị VAD bỏ), đoạn mở được chốt tại cuối âm thanh đã nhận. (d) Lỗi ghi nhật ký hoặc
#       ngoại lệ từ đầu nhận được bắt, cảnh báo stderr một lần mỗi loại, không làm chết luồng. (e) Chữ tạm trùng hệt
#       chữ tạm trước vẫn được phát (update_index tăng); bên nhận tự gộp nếu cần. (f) Phạm vi lỗi ValueError của Routers
#       gồm cả enum sai của pack_runtime_info; 422 chỉ cho nghĩa (kind/engine_type/commit_mode/ngôn ngữ/tệp/nạp mô hình).
#       (g) tests/recognize_speech/conftest.py đăng ký marker "models"; test hợp đồng chèn tests/recognize_speech vào
#       sys.path để dùng rs_support (không sửa pytest.ini).
#     written_at: 2026-10-23
#   - content: >
#       Số tham khảo (KHÔNG phải số đo chính thức: không giới hạn nhân, không tải nền, 2 luồng, máy phát triển): thời gian
#       giải mã trung vị mỗi câu chốt trên máy này, gói Việt 78 ms (3 câu 1,5-3,7 s), gói NeMo 500 ms (2 câu 2-4 s).
#       Nạp gói Việt ~3,8 s lần đầu (thăm dò). sherpa-onnx 1.13.8 + sherpa-onnx-core 1.13.8 + numpy 1.26.4 cùng sounddevice
#       0.5.6 và soxr 1.1.0 import được trên Windows 11 / Python 3.11; hành vi VAD trên Windows khớp Sự thật 6 của plan.
#     written_at: 2026-10-23
#   - content: >
#       Cần từ làn khác (E-006, Main): ráp recognize_speech trong engine/main.py: trao event_log, ba đầu nhận
#       (TranslateLiveRouter.on_partial_segment, on_final_segment, on_recognition_failure), config dựng bằng
#       RecognizeSpeechConfig.from_values(audio_pcm_format, pack_file_layouts, read_workflow_configs()) từ
#       shared_values.toml; capture_audio.chunk_sink = RecognizeSpeechRouter.accept_audio (bọc để gỡ nhãn); mã 409 từ
#       accept_audio là "khối rơi" ở phía capture. Chặn: việc ráp end-to-end (E-006). Giới hạn lúc viết (v1): một lần nhận dạng một lúc (từ hợp đồng 2.0.0 mỗi làn một lần chạy);
#       sherpa_streaming chưa có adapter (422); tệp WAV thật chỉ kiểm bằng test_wavs của nhà phát hành (một giọng).
#     written_at: 2026-10-23
#   - content: >
#       E-014a-code. Điểm chọn thêm: (a) làn đầu tiên của phiên là làn mở cổng mặc định (một làn chạy được không cần set_lane_gate; làn begin sau khi đã có cổng bắt đầu đóng);
#       (b) một phiên tại một thời điểm: begin của phiên khác khi còn lần chạy là 409 như trước, begin trùng (session, lane) là 409; (c) set_lane_gate: phiên/làn lạ 404,
#       làn đang lỗi hoặc đang end 409; (d) RecognizeSpeechRouter nhận segment_id_source(session_id, lane_id) làm đối số có tên (Main trao translate_live.allocate_segment_id);
#       không trao thì dùng một bộ đếm riêng cho mỗi phiên; (e) detail của final_emitted là 'decode_ms=<x.y>;lane=<lane_id>' đúng hợp đồng 2.0.0; (f) hằng mới
#       pause_settle_silence_ms = 700 (> vad_min_silence_ms); (g) số luồng OS: mỗi lần chạy một luồng nền, hai làn = hai luồng (test_two_lanes_use_two_background_threads);
#       asr_threads do tuning của phiên quyết định, không đổi ở đây (chưa đo luồng OS với mô hình thật).
#     written_at: 2026-11-04
#   - content: >
#       Chưa kiểm: gói/mô hình thật (VAD Silero thật có chốt đoạn bằng im lặng đệm như FakeVad không), micro thật, Windows thật, an toàn luồng sherpa-onnx khi hai
#       lần chạy dùng chung CÙNG một mô hình (v2 không xảy ra; đã tuần tự hóa bằng _GuardedModel), số luồng OS với mô hình thật, bench: decode_ms_pattern của bench
#       (khớp chặt '^decode_ms=(\d+\.\d)$') sẽ từ chối detail có ';lane=' nên bench cần cập nhật cùng hợp đồng 2.0.0 (ngoài làn này).
#     written_at: 2026-11-04
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
#   - content: >
#       E-026 (lúc viết chưa có ghép câu; E-027 đã làm). _load_punct nạp dưới _load_lock, khóa bộ nhớ đệm = (pack_id, version, files_dir, threads), tối đa
#       punct_model_cache_max (configs.toml, 2) bản, một bản dùng chung mọi làn. PackInvalid đi thẳng (422); lỗi khác ghi pack_load_failed detail
#       "<pack_id>@<version>;<tên lỗi>" rồi ném tiếp (router trả 500; từ E-031 _try_load_punct nuốt lỗi, xem NOTE E-031). Thiếu tệp bắt buộc của layout onnx_token_classifier -> 422 trước khi nạp.
#       Router nhận punct_factory (mặc định OnnxPunctuator.load). Chưa kiểm: RAM và thời gian nạp trong một phiên thật với ba làn; hai onnxruntime.dll
#       (sherpa-onnx-core và wheel onnxruntime) trong gói PyInstaller (việc của đóng gói).
#     written_at: 2026-11-22
#   - content: >
#       E-027: pack_load_failed của recognize_speech đúng định dạng đã làm rõ '<pack_id>@<version>;attempt=1/1;<Loại lỗi>: <thông điệp>' cắt ở load_detail_max_chars (200, configs.toml); recognize_speech không thử lại nên luôn 1/1.
#       Tham số ghép câu ở configs.toml (assembly_*): K 2, theta 0,7, Y_max 3000 ms, N 60, W 64 (khóa A2 22/11/2026). Chưa làm: cộng thời gian chạy mô hình vào next_due của chữ tạm (E-025 mục A) và biến thể A' (luồng riêng cho mô hình):
#       p95 punct_applied 46 ms trong replay thật, chưa thấy chặn luồng làn.
#     written_at: 2026-11-22
#   - content: >
#       E-027 chưa kiểm: số đo cổng A2 (G1-G10, việc của B-019); phiên nhiều làn với gói punct thật (khóa _GuardedPunct giữa các làn chỉ kiểm bằng mô hình giả); RAM đỉnh ba làn; thời gian chạy mô hình khi engine bị đẩy sang lõi E (D-7);
#       hai onnxruntime.dll trong bản dựng PyInstaller; ngôn ngữ ru, en, en-l2vi với engine thật (chỉ vi thật; en qua mô phỏng); độ chính xác của mốc thời gian nội suy (chưa so với mốc đáp án).
#     written_at: 2026-11-22
#   - content: >
#       E-029 (S-026 V2 + V4, sau cờ sentence_assembly, configs.toml: assembly_forced_cut_confirm = true, assembly_min_meaning_words = 4). V2: đoạn ASR dứt vì cắt cưỡng bức
#       (_commit forced=True, không phải VAD) -> add_final(closed_by_forced_cut) hẹn phép kiểm lặng có mô hình xác nhận tại t (p_end từ cuối >= theta thì chốt hết, thêm dấu kết câu),
#       KHÔNG hẹn Y_max (người nói vẫn đang nói). reason ghi là 'pause' (hợp đồng chỉ có model|pause|cap|flush; S-026 gọi là forcedconf nhưng đếm vào nhóm lặng có mô hình xác nhận).
#       V4: quy tắc nghĩa bỏ qua dấu kết câu khi câu (từ đầu sổ tới dấu) < M từ; các từ ở lại sổ và nhập câu sau; lặng, V2, độ dài, xả không bị M chặn. Cờ tắt: không đổi (golden xanh).
#       Đối chiếu s026 (V2 + V4 M=4) trên vi-dev-001 và en clip đầu: 0 ranh giới lệch, 0 ms lệch thời điểm; chỉ en có một lần V2 (forcedconf=1). Test cũ của test_sentence_assembly.py chạy với V2 tắt và M=0 (helper make) để giữ nguyên ý nghĩa E-027.
#       Chưa kiểm: số đo cổng (B-019b); en/ru/en-l2vi với engine thật; vi-dev-001 không có lần V2 nào (forcedconf=0).
#     written_at: 2026-11-23
#   - content: >
#       E-031: _try_load_punct nuốt mọi Exception của _load_punct (đã ghi pack_load_failed '<id>@<ver>;attempt=1/1;<Loại>: <thông điệp>'), trả None -> _Run không dựng SentenceAssembler. Thiếu tệp punct kiểm trong _load_punct (không còn 422 ở _check_packs; sai kind/engine_type/ngôn ngữ vẫn 422).
#       Lỗi KHÔNG được nhớ: phiên sau thử nạp lại. Router mặc định dùng OnnxPunctuator.load_checked (nạp + chạy thử PUNCT_WARMUP_WORDS) để lỗi lần chạy đầu lộ lúc begin. Lỗi lúc ĐANG chạy (sau khi nạp): _predict_punct ghi pack_load_failed một lần, ngừng gọi mô hình, trả kết quả trung tính (p_end 0, không dấu) -> sổ chỉ chốt theo lặng/Y_max/độ dài/xả, làn không sập.
#       Chưa kiểm: onnxruntime/gói hỏng thật trên máy khác; bản dựng PyInstaller.
#     written_at: 2026-11-24
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): đường dẫn test trong EVIDENCE E-026 sửa; ba câu E-026 (500, chưa ghép câu, ném tiếp) và một giới hạn v1 ghi rõ là lúc viết và đã bị E-027, E-031, hợp đồng 2.0.0 thay thế.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import queue
import sys
import threading
import traceback
from collections import OrderedDict, deque
from dataclasses import dataclass, field

import numpy as np

from .adapters import missing_files
from .entities import (
    ENGINE_ONNX_TOKEN_CLASSIFIER,
    ENGINE_SILERO_VAD,
    KIND_ASR,
    KIND_PUNCT,
    KIND_VAD,
    MODE_FINAL_ONLY,
    MODE_SEGMENT_REDECODE,
    SUPPORTED_ASR_ENGINES,
    AssemblyParams,
    LaneGate,
    PackInvalid,
    PackRuntimeInfo,
    PunctResult,
    RecognitionBegin,
    RecognitionConflict,
    RecognitionNotFound,
    RecognizeSpeechConfig,
    SampleBuffer,
    SentenceAssembler,
    clamp,
    common_prefix_length,
    find_cut_point,
    interpolate_position,
    ledger_words,
    make_failure,
    make_final,
    make_partial,
    normalize_text,
    render_sentence,
    stable_prefix_length,
)

STAGE_PACK = "pack"
STAGE_VAD = "vad"
STAGE_ASR = "asr"
STAGE_COMMIT = "commit"
PCM_DTYPE = "<i2"
PCM_FULL_SCALE = 32768.0
MS_PER_SECOND = 1000.0

_PCM_BYTES = np.dtype(PCM_DTYPE).itemsize


def _warn(message: str) -> None:
    print(f"recognize_speech: {message}", file=sys.stderr)


@dataclass(frozen=True)
class _Gate:
    """Mục điều khiển trong hàng đợi của một lần chạy: đúng thứ tự so với các khối âm thanh đã vào hàng."""

    open: bool


class _RunQueue(queue.Queue):
    """Hàng đợi khối âm thanh có trần; mục điều khiển (cổng) vượt qua trần để không bao giờ bị kẹt sau khối."""

    def put_control(self, item) -> None:
        with self.mutex:
            self._put(item)
            self.unfinished_tasks += 1
            self.not_empty.notify()


class _GuardedModel:
    """Mô hình nhận dạng dùng chung: giải mã của các lần chạy dùng chung một bản được tuần tự hóa trên bản đó (không giữa các mô hình)."""

    def __init__(self, model):
        self._model = model
        self._lock = threading.Lock()

    def decode(self, samples: np.ndarray) -> str:
        with self._lock:
            return self._model.decode(samples)


class _GuardedPunct:
    """Mô hình dấu câu dùng chung mọi làn: lần chạy của các làn dùng chung một bản được tuần tự hóa (một khóa cho mỗi mô hình)."""

    def __init__(self, model):
        self._model = model
        self._lock = threading.Lock()

    def predict(self, words):
        with self._lock:
            return self._model.predict(words)


@dataclass
class _SessionRuns:
    """Các lần chạy của một phiên (mỗi làn một lần) và làn đang mở cổng."""

    session_id: str
    active_lane_id: int | None
    runs: dict = field(default_factory=dict)
    # Giữ khi đưa khối vào hàng của mọi lần chạy và khi đổi cổng: khối và mục cổng vào hàng theo cùng một thứ tự ở mọi làn.
    order_lock: threading.Lock = field(default_factory=threading.Lock)


class RecognizeSpeechService:
    def __init__(self, config: RecognizeSpeechConfig, event_log, partial_sink, final_sink, failure_sink,
                 model_factory, vad_factory, clock, punct_factory=None):
        self._config = config
        self._event_log = event_log
        self._partial_sink = partial_sink
        self._final_sink = final_sink
        self._failure_sink = failure_sink
        self._model_factory = model_factory
        self._vad_factory = vad_factory
        self._punct_factory = punct_factory
        self._clock = clock
        # _lock chỉ giữ rất ngắn (bảng lần chạy); nạp mô hình chạy dưới _load_lock để không chặn accept của làn khác.
        self._lock = threading.Lock()
        self._load_lock = threading.Lock()
        self._sessions: dict[str, _SessionRuns] = {}
        self._pending: set[tuple[str, int]] = set()
        self._models: OrderedDict = OrderedDict()
        self._punct_models: OrderedDict = OrderedDict()
        self._own_ids: dict[str, int] = {}
        # E-014b (C4, R1-03): lần chạy đã end nhưng luồng nền chưa dừng sau end_join_timeout_ms. Mô hình của nó vẫn "đang dùng" tới khi luồng thực sự dừng.
        self._lingering: list = []
        self._warned: set[str] = set()

    # ---- bốn điểm giao tiếp ----

    def begin(self, request: RecognitionBegin) -> None:
        key = (request.session_id, request.lane_id)
        self._reserve(request, key)
        try:
            self._check_packs(request)
            asr_files = self._config.pack_file_layouts[request.asr_pack.engine_type]["required_files"]
            model_key, model = self._load_model(request, asr_files)
            punct_model = None
            if request.punct_pack is not None:
                # E-026/E-027: nạp (pack_loaded) rồi dùng để ghép câu theo nghĩa. E-031 (hợp đồng 2.8.0): nạp lỗi (gói hỏng, thiếu tệp, lỗi thư viện)
                # đã ghi pack_load_failed và trả None -> làn chạy như punct_pack = null (đường 4.0.x). Lỗi VAD/ASR không đổi.
                punct_model = self._try_load_punct(request)
            vad_files = self._config.pack_file_layouts[ENGINE_SILERO_VAD]["required_files"]
            vad = self._new_vad(request.vad_pack, vad_files)
            run = _Run(self, request, model, model_key, vad,
                       lambda: self._new_vad(request.vad_pack, vad_files), punct_model)
            with self._lock:
                state = self._sessions.get(request.session_id)
                if state is None:
                    # Phiên chưa có cổng nào được đặt: làn đầu tiên của phiên là làn mở cổng (một làn chạy được không cần set_lane_gate).
                    state = _SessionRuns(request.session_id, request.lane_id)
                    self._sessions[request.session_id] = state
                run.init_gate(state.active_lane_id == request.lane_id)
                state.runs[request.lane_id] = run
                self._pending.discard(key)
            run.start()
        except BaseException:
            with self._lock:
                self._pending.discard(key)
            raise

    def accept(self, session_id: str, seq: int, stream_ms: int, pcm: bytes) -> None:
        arrival = self._clock.now()
        with self._lock:
            state = self._sessions.get(session_id)
            runs = list(state.runs.values()) if state is not None else []
        if state is None or not runs:
            raise RecognitionConflict("no active recognition for this session")
        if any(run.failed for run in runs):
            raise RecognitionConflict("recognition has failed")
        live = [run for run in runs if not run.closing]
        if not live:
            raise RecognitionConflict("recognition is ending")
        timeout = self._config.accept_block_timeout_ms / MS_PER_SECOND
        full = False
        with state.order_lock:
            # Mọi lần chạy đều nhận khối; lần chạy của làn đóng cổng bỏ khối khi xử lý (đúng thứ tự so với mục cổng), nên không rơi chunk.
            for run in live:
                try:
                    run.queue.put((seq, stream_ms, pcm, arrival), timeout=timeout)
                except queue.Full:
                    full = True
        if full:
            raise RecognitionConflict("recognition backlog full")

    def end(self, session_id: str, lane_id: int) -> None:
        with self._lock:
            state = self._sessions.get(session_id)
            run = state.runs.get(lane_id) if state is not None else None
            if run is None or run.closing:
                raise RecognitionNotFound("no such recognition")
            run.closing = True
        run.join(self._config.end_join_timeout_ms / MS_PER_SECOND)
        with self._lock:
            if run.is_alive():
                self._lingering.append(run)
            state = self._sessions.get(session_id)
            if state is not None and state.runs.get(lane_id) is run:
                del state.runs[lane_id]
                if not state.runs:
                    del self._sessions[session_id]
                    self._own_ids.pop(session_id, None)

    def set_gate(self, gate: LaneGate) -> None:
        with self._lock:
            state = self._sessions.get(gate.session_id)
            if state is None:
                raise RecognitionNotFound("no such session")
            if gate.active_lane_id is not None:
                target = state.runs.get(gate.active_lane_id)
                if target is None:
                    raise RecognitionNotFound("no such lane")
                if target.failed or target.closing:
                    raise RecognitionConflict("lane is failed or ending")
            runs = list(state.runs.values())
        with state.order_lock:
            state.active_lane_id = gate.active_lane_id
            for run in runs:
                run.set_gate_open(run.lane_id == gate.active_lane_id)

    # ---- nội bộ ----

    def _reserve(self, request: RecognitionBegin, key: tuple[str, int]) -> None:
        with self._lock:
            others = [sid for sid in self._sessions if sid != request.session_id]
            others += [sid for sid, _ in self._pending if sid != request.session_id]
            if others:
                raise RecognitionConflict("a recognition of another session is already active")
            state = self._sessions.get(request.session_id)
            if key in self._pending or (state is not None and request.lane_id in state.runs):
                raise RecognitionConflict("this lane already has a recognition")
            self._pending.add(key)

    def _check_packs(self, request: RecognitionBegin) -> None:
        vad, asr = request.vad_pack, request.asr_pack
        if vad.kind != KIND_VAD or vad.engine_type != ENGINE_SILERO_VAD:
            raise PackInvalid("vad_pack must be a vad pack of a supported engine_type")
        if asr.kind != KIND_ASR:
            raise PackInvalid("asr_pack must be an asr pack")
        if asr.engine_type not in SUPPORTED_ASR_ENGINES:
            raise PackInvalid("engine_type not supported by this engine")
        if asr.commit_mode not in (MODE_SEGMENT_REDECODE, MODE_FINAL_ONLY):
            raise PackInvalid("commit_mode not supported by this engine")
        if request.language not in asr.languages:
            raise PackInvalid("language is not offered by the asr pack")
        punct = request.punct_pack
        if punct is not None:
            if punct.kind != KIND_PUNCT or punct.engine_type != ENGINE_ONNX_TOKEN_CLASSIFIER:
                raise PackInvalid("punct_pack must be a punct pack of a supported engine_type")
            if request.language not in punct.languages:
                raise PackInvalid("language is not offered by the punct pack")
            if self._config.pack_file_layouts.get(punct.engine_type) is None:
                raise PackInvalid("no file layout for engine_type")
            # E-031: tệp thiếu của gói punct KHÔNG còn là 422; _load_punct ghi pack_load_failed và làn chạy đường 4.0.x.
        for pack, engine_type in ((vad, vad.engine_type), (asr, asr.engine_type)):
            layout = self._config.pack_file_layouts.get(engine_type)
            if layout is None:
                raise PackInvalid("no file layout for engine_type")
            missing = missing_files(pack.files_dir, layout["required_files"])
            if missing:
                raise PackInvalid(f"missing file: {missing[0]}")

    def _new_vad(self, pack: PackRuntimeInfo, required_files: list[str]):
        """VAD giữ trạng thái luồng nên mỗi lần chạy có bộ riêng (trọng số Silero nhỏ); mô hình nhận dạng mới là phần dùng chung."""
        try:
            return self._vad_factory(pack, required_files, self._config)
        except PackInvalid:
            raise
        except Exception as exc:
            raise PackInvalid(f"cannot create vad: {type(exc).__name__}") from exc

    def _load_model(self, request: RecognitionBegin, required_files: list[str]):
        pack = request.asr_pack
        threads = request.tuning.asr_threads
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        with self._load_lock:
            if key in self._models:
                self._models.move_to_end(key)
                return key, self._models[key]
            started = self._clock.now()
            try:
                model = _GuardedModel(self._model_factory(pack, required_files, threads, self._config))
            except PackInvalid:
                raise
            except Exception as exc:
                raise PackInvalid(f"cannot load model: {type(exc).__name__}") from exc
            self._models[key] = model
            self._evict(key)
        self.log(request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
                 value_ms=(self._clock.now() - started) * MS_PER_SECOND)
        return key, model

    def _try_load_punct(self, request: RecognitionBegin):
        """E-031: gói punct nạp lỗi không chặn phiên. Phạm vi: lỗi chỉ của lần begin này (không nhớ lỗi), phiên sau thử nạp lại;
        _load_punct đã ghi pack_load_failed. Trả None = làn chạy như punct_pack null."""
        try:
            return self._load_punct(request)
        except Exception:
            return None

    def _load_punct(self, request: RecognitionBegin):
        """Nạp (có bộ nhớ đệm) mô hình dấu câu: một bản dùng chung mọi làn, khóa theo gói và số luồng (recommended_threads của gói)."""
        pack = request.punct_pack
        threads = max(1, pack.recommended_threads)
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        with self._load_lock:
            if key in self._punct_models:
                self._punct_models.move_to_end(key)
                return self._punct_models[key]
            started = self._clock.now()
            required = self._config.pack_file_layouts[pack.engine_type]["required_files"]
            try:
                missing = missing_files(pack.files_dir, required)
                if missing:
                    raise PackInvalid(f"missing file: {missing[0]}")
                model = _GuardedPunct(self._punct_factory(pack, required, threads, self._config))
            except Exception as exc:  # E-031: kể cả PackInvalid (gói hỏng) và lỗi import/tạo phiên/chạy lần đầu
                detail = f"{pack.pack_id}@{pack.version};attempt=1/1;{type(exc).__name__}: {exc}"
                self.log(request.session_id, STAGE_PACK, "pack_load_failed", detail=detail[: self._config.load_detail_max_chars])
                raise
            self._punct_models[key] = model
            while len(self._punct_models) > self._config.punct_model_cache_max:
                self._punct_models.popitem(last=False)
        self.log(request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
                 value_ms=(self._clock.now() - started) * MS_PER_SECOND)
        return model

    def _evict(self, keep) -> None:
        """Vượt trần thì bỏ bản cũ nhất KHÔNG có lần chạy nào đang giữ (bỏ bản đang dùng rồi nạp lại sẽ thành hai bản sao).
        "Đang giữ" gồm cả lần chạy đã end mà luồng nền còn sống (_lingering). Lựa chọn (E-014b): phiên sau CÓ THỂ dùng chung mô hình đó,
        vì mọi mô hình trong bộ nhớ đệm là _GuardedModel (giải mã tuần tự hóa bằng khóa riêng của mô hình), nên không có hai luồng giải mã đồng thời."""
        with self._lock:
            self._lingering = [run for run in self._lingering if run.is_alive()]
            in_use = {run.model_key for state in self._sessions.values() for run in state.runs.values()}
            in_use |= {run.model_key for run in self._lingering}
        for key in list(self._models):
            if len(self._models) <= self._config.model_cache_max:
                break
            if key not in in_use and key != keep:
                del self._models[key]

    def next_segment_id(self, session_id: str, lane_id: int) -> int:
        """Số thứ tự câu kế tiếp của phiên (từ 1): MỘT bộ đếm cho cả phiên, mọi làn (hợp đồng 2.0.0). Không có điểm giao tiếp nào để xin số từ ngoài."""
        with self._lock:
            value = self._own_ids.get(session_id, 0) + 1
            self._own_ids[session_id] = value
            return value

    def log(self, session_id: str, stage: str, event: str, **fields) -> None:
        try:
            self._event_log.emit(stage, event, session_id=session_id, **fields)
        except Exception as exc:
            self.warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def deliver(self, kind: str, sink, payload: dict) -> None:
        try:
            sink(payload)
        except Exception as exc:
            self.warn_once(kind, f"{kind} sink raised {type(exc).__name__}; further errors are silent")

    def warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)

    @property
    def config(self) -> RecognizeSpeechConfig:
        return self._config

    @property
    def clock(self):
        return self._clock

    @property
    def partial_sink(self):
        return self._partial_sink

    @property
    def final_sink(self):
        return self._final_sink

    @property
    def failure_sink(self):
        return self._failure_sink


class _Open:
    """Đoạn nói đang mở: vị trí đầu (mẫu cục bộ của lần chạy) và trạng thái chữ tạm."""

    def __init__(self, start: int, next_due: int, key: int = 0):
        self.start = start
        self.next_due = next_due
        self.segment_id: int | None = None
        self.update_index = 0
        self.last_text: str | None = None
        # E-027 (chỉ khi ghép câu): khóa đoạn ASR trong sổ từ, độ dài các từ của chữ mới nhất và mẫu cuối mà chữ đó phủ (để ước lượng mốc thời gian từ).
        self.key = key
        self.words: list[str] = []
        self.word_lengths: list[int] = []
        self.known_end: int | None = None

    def set_words(self, words: list[str], known_end: int) -> None:
        self.words = words
        self.word_lengths = [len(w) for w in words]
        self.known_end = known_end


class _Sentence:
    """Câu đang mở của làn (ghép câu): id cấp ở lần chữ tạm đầu tiên, giữ qua nhiều đoạn ASR; update_index đếm liên tục trong đời câu."""

    def __init__(self, segment_id: int, start_ms: int):
        self.segment_id = segment_id
        self.start_ms = start_ms
        self.update_index = 0
        self.last_display: str | None = None


class _Run:
    """Một lần nhận dạng của một làn: hàng đợi, luồng nền, bộ đệm mẫu, VAD, đoạn đang mở.

    Mọi vị trí bên trong (buffer, VAD, _Open) là mẫu CỤC BỘ tính từ mẫu đầu tiên của lần chạy (hoặc từ lúc mở cổng lại);
    `self._origin` là vị trí mẫu trong dòng của phiên ứng với mẫu cục bộ 0. Mọi đầu ra đổi về stream_ms của phiên qua `_stream_ms`.
    """

    def __init__(self, service: RecognizeSpeechService, request: RecognitionBegin, model, model_key, vad, new_vad, punct=None):
        self._svc = service
        self._cfg = service.config
        self._clock = service.clock
        self.session_id = request.session_id
        self.lane_id = request.lane_id
        self.model_key = model_key
        self._language = request.language
        self._needs_punctuation = request.asr_pack.needs_punctuation
        self._log_text = request.log_text
        self._tuning = request.tuning
        self._partials = request.tuning.partials_enabled and request.asr_pack.commit_mode == MODE_SEGMENT_REDECODE
        self._model = model
        self._vad = vad
        self._new_vad = new_vad
        self.queue: _RunQueue = _RunQueue(maxsize=self._cfg.audio_queue_max_chunks)
        self.failed = False
        self.closing = False
        self.gate_open = True  # chỉ luồng nền đổi sau khi chạy; giá trị đầu do init_gate đặt
        self._gate_requested = True
        self._buffer = SampleBuffer(self._cfg.ms_to_samples(self._cfg.audio_buffer_ms))
        self._origin: int | None = None
        # E-034 (D19, hợp đồng 2.8.0 làm rõ 28/11): bộ đệm trước của làn đóng cổng, chỉ trong bộ nhớ, chỉ luồng nền chạm tới
        # (khối và mục cổng đã tuần tự trong hàng đợi, nên không cần khóa). Mỗi mục là khối nguyên (seq, stream_ms, pcm, arrival).
        self._pre_roll: deque = deque()
        self._pre_roll_samples = 0
        self._pre_roll_cap = self._cfg.ms_to_samples(self._cfg.pre_roll_ms)
        self._open: _Open | None = None
        self._last_end_ms: int | None = None
        self._real_end: int | None = None  # chỉ khác None trong _settle: mẫu cục bộ cuối cùng của âm thanh THẬT (trước im lặng nội bộ)
        # E-027: ghép câu theo nghĩa chỉ khi có mô hình dấu câu (punct_pack khác null). None = đường cũ, y hệt 4.0.x.
        self._punct = punct
        self._punct_failed = False
        self._punct_label = f"{request.punct_pack.pack_id}@{request.punct_pack.version}" if request.punct_pack is not None else ""
        self._asm: SentenceAssembler | None = None
        self._sentence: _Sentence | None = None
        self._open_keys = 0
        self._decode_ms_acc = 0.0
        self._prev_end_ms: int | None = None  # end_stream_ms của câu vừa chốt (đầu câu sau không lùi trước nó)
        if punct is not None:
            self._asm = SentenceAssembler(
                AssemblyParams(self._cfg.assembly_min_lookahead_words, self._cfg.assembly_pause_confirm_prob,
                               self._cfg.assembly_pause_max_ms, self._cfg.assembly_max_ledger_words, self._cfg.assembly_window_words,
                               self._cfg.assembly_forced_cut_confirm, self._cfg.assembly_min_meaning_words),
                self._predict_punct)
        self._thread = threading.Thread(target=self._work, name=f"recognize-speech-{self.session_id}-{self.lane_id}", daemon=True)

    def init_gate(self, value: bool) -> None:
        self.gate_open = self._gate_requested = value

    def start(self) -> None:
        self._thread.start()

    def join(self, timeout_s: float) -> None:
        self._thread.join(timeout_s)
        if self._thread.is_alive():
            _warn("recognition thread did not stop within end_join_timeout_ms")

    def is_alive(self) -> bool:
        return self._thread.is_alive()

    def set_gate_open(self, value: bool) -> None:
        """Gọi dưới order_lock của phiên: mục cổng vào hàng đúng sau các khối đã vào hàng, trước các khối sau đó."""
        if value == self._gate_requested:
            return
        self._gate_requested = value
        self.queue.put_control(_Gate(value))

    # ---- luồng nền ----

    def _work(self) -> None:
        poll = self._cfg.queue_poll_ms / MS_PER_SECOND
        try:
            while True:
                try:
                    item = self.queue.get(timeout=poll)
                except queue.Empty:
                    if self.closing:
                        break
                    continue
                if isinstance(item, _Gate):
                    self._on_gate(item.open)
                else:
                    self._process(*item)
            self._flush()
        except Exception as exc:
            self._fail(exc)

    def _fail(self, exc: Exception) -> None:
        self.failed = True
        traceback.print_exc(file=sys.stderr)
        self._svc.deliver("failure", self._svc.failure_sink,
                          make_failure(self.session_id, type(exc).__name__, self._last_end_ms))

    def _stream_ms(self, local_samples: int) -> int:
        """Vị trí trong dòng của phiên (ms) của một mẫu cục bộ."""
        return self._cfg.samples_to_ms((self._origin or 0) + local_samples)

    def _on_gate(self, value: bool) -> None:
        if value == self.gate_open:
            return
        self.gate_open = value
        if not value:
            self._clear_pre_roll()
            self._settle()
        else:
            self._replay_pre_roll()

    def _clear_pre_roll(self) -> None:
        self._pre_roll.clear()
        self._pre_roll_samples = 0

    def _stash_pre_roll(self, item: tuple) -> None:
        """Làn đóng cổng: giữ khối trong bộ đệm vòng tối đa pre_roll_ms (bỏ khối cũ nhất); không đưa vào VAD hay mô hình."""
        if self._pre_roll_cap <= 0:
            return
        self._pre_roll.append(item)
        self._pre_roll_samples += len(item[2]) // _PCM_BYTES
        while self._pre_roll and self._pre_roll_samples > self._pre_roll_cap:
            dropped = self._pre_roll.popleft()
            self._pre_roll_samples -= len(dropped[2]) // _PCM_BYTES

    def _replay_pre_roll(self) -> None:
        """Cổng mở: nạp bộ đệm trước theo đúng thứ tự và stream_ms gốc, trước khối mới (gốc của làn là khối đầu của bộ đệm), rồi xóa."""
        pending = list(self._pre_roll)
        self._clear_pre_roll()
        for item in pending:
            self._process(*item)

    def _settle(self) -> None:
        """Làn bị tạm dừng: chốt nốt đoạn đang dở bằng im lặng nội bộ (không rơi khối, không mở đoạn mới), rồi bắt đầu lại từ đầu.

        Sau đó VAD và bộ đệm là bản mới và gốc dòng được đặt lại ở khối đầu tiên sau khi mở cổng lại, nên quãng đã tạm dừng
        không bị đệm số 0 (cùng cơ chế với lần chạy bắt đầu giữa dòng).
        """
        if self._origin is not None:
            cfg = self._cfg
            self._real_end = self._buffer.total  # E-016: câu chốt trong lúc chốt nốt kết thúc ở âm thanh thật, không ở cuối quãng im lặng nội bộ
            budget = cfg.ms_to_samples(cfg.pause_settle_silence_ms)
            step = cfg.samples_per_chunk
            now = self._clock.now()
            fed = 0
            while (self._open is not None or self._vad.is_speech()) and fed < budget:
                self._feed(np.zeros(step, dtype=np.float32), now)
                fed += step
                self._advance(settling=True)
            if self._open is not None or self._vad.is_speech():
                self._flush()
            self._assembly_flush()  # rule 4: làn tạm dừng chốt nốt câu dở; còn _real_end nên mốc không vượt âm thanh thật
            self._real_end = None
        self._open = None
        self._vad = self._new_vad()
        self._buffer = SampleBuffer(self._cfg.ms_to_samples(self._cfg.audio_buffer_ms))
        self._origin = None

    def _process(self, seq: int, stream_ms: int, pcm: bytes, arrival: float) -> None:
        if not self.gate_open:
            self._stash_pre_roll((seq, stream_ms, pcm, arrival))
            return
        cfg = self._cfg
        position = stream_ms * cfg.samples_per_ms
        if self._origin is None:
            # Lần chạy bắt đầu (hoặc mở cổng lại) giữa dòng: gốc riêng, không đệm số 0 cho quãng đã trôi qua.
            self._origin = position
        local = position - self._origin
        fed = self._buffer.total
        if local < fed:
            self._svc.warn_once("backwards_chunk", "chunk with seq going backwards or repeated was dropped")
            return
        if local > fed:
            self._feed(np.zeros(local - fed, dtype=np.float32), arrival)
        samples = np.frombuffer(pcm, dtype=PCM_DTYPE).astype(np.float32) / PCM_FULL_SCALE
        self._feed(samples, arrival)
        self._last_end_ms = self._stream_ms(self._buffer.total)
        self._advance()

    def _feed(self, samples: np.ndarray, arrival: float) -> None:
        self._buffer.append(samples, arrival)
        self._vad.accept(samples)

    def _advance(self, settling: bool = False) -> None:
        if self._asm is not None:
            self._emit_commits(self._asm.advance(self._now_ms()))  # phép kiểm lặng / Y_max đến hạn theo đồng hồ dòng
        for start, end in self._vad.pop_completed():
            self._on_vad_complete(start, end)
        speaking = self._vad.is_speech()
        if self._open is None and speaking and not settling:
            start = self._vad.current_start()
            if start is None:
                start = max(self._buffer.total - self._cfg.samples_per_chunk, 0)
            self._open_segment(start)
        elif self._open is not None and not speaking:
            self._close_open(self._buffer.total)
        if self._open is not None:
            self._maybe_force_cut()
            if not settling:
                self._maybe_partial()

    def _flush(self) -> None:
        self._vad.flush()
        for start, end in self._vad.pop_completed():
            self._on_vad_complete(start, end)
        if self._open is not None:
            self._close_open(self._buffer.total, by_vad=False)
        self._assembly_flush()

    # ---- đoạn nói ----

    def _first_due(self, start: int) -> int:
        return start + self._cfg.ms_to_samples(self._tuning.partial_interval_min_ms)

    def _new_open(self, start: int) -> _Open:
        self._open_keys += 1
        return _Open(start, self._first_due(start), self._open_keys)

    def _open_segment(self, start: int) -> _Open:
        self._open = self._new_open(start)
        self._svc.log(self.session_id, STAGE_VAD, "speech_start", stream_ms=self._stream_ms(start))
        return self._open

    def _on_vad_complete(self, start: int, end: int) -> None:
        if self._open is None:
            self._open_segment(start)
        self._close_open(end)

    def _close_open(self, end: int, by_vad: bool = True) -> None:
        segment = self._open
        end = max(end, segment.start)
        cfg = self._cfg
        self._svc.log(self.session_id, STAGE_VAD, "speech_end", stream_ms=self._stream_ms(end),
                      value_ms=float(cfg.samples_to_ms(end - segment.start)))
        self._commit(segment, end, forced=False, by_vad=by_vad)
        self._open = None

    def _maybe_force_cut(self) -> None:
        cfg = self._cfg
        segment = self._open
        total = self._buffer.total
        if total - segment.start <= cfg.ms_to_samples(cfg.max_segment_ms):
            return
        window_start = max(segment.start, total - cfg.ms_to_samples(cfg.forced_cut_search_ms))
        cut = find_cut_point(self._buffer.get(window_start, total), window_start, cfg.ms_to_samples(cfg.forced_cut_frame_ms))
        if cut <= segment.start:
            return
        self._svc.log(self.session_id, STAGE_VAD, "forced_cut", stream_ms=self._stream_ms(cut))
        self._commit(segment, cut, forced=True)
        self._open = self._new_open(cut)

    # ---- chữ tạm (R7) ----

    def _maybe_partial(self) -> None:
        cfg = self._cfg
        segment = self._open
        total = self._buffer.total
        if not self._partials or total < segment.next_due:
            return
        if total - segment.start < cfg.ms_to_samples(cfg.min_decode_ms):
            return
        started = self._clock.now()
        raw = self._model.decode(self._buffer.get(segment.start, total))
        decode_s = self._clock.now() - started
        interval_ms = clamp(cfg.partial_interval_factor * decode_s * MS_PER_SECOND,
                            self._tuning.partial_interval_min_ms, self._tuning.partial_interval_max_ms)
        segment.next_due = total + cfg.ms_to_samples(interval_ms)
        text = normalize_text(raw, self._needs_punctuation, cfg.sentence_final_marks, close_sentence=False)
        if not text:
            return
        if self._asm is not None:
            self._assembled_partial(segment, text, total)
            return
        if segment.segment_id is None:
            segment.segment_id = self._allocate_segment_id()
        segment.update_index += 1
        previous = segment.last_text
        stable = stable_prefix_length(previous, text)
        start_ms = self._stream_ms(segment.start)
        self._svc.deliver("partial", self._svc.partial_sink, make_partial(
            self.session_id, self.lane_id, segment.segment_id, self._language, text, stable, start_ms, segment.update_index))
        self._svc.log(self.session_id, STAGE_ASR, "partial_emitted", segment_id=segment.segment_id, stream_ms=start_ms,
                      count=segment.update_index, value_ms=self._latency_ms(segment.start),
                      text=text if self._log_text else None)
        if previous:
            lost = len(previous) - common_prefix_length(previous, text)
            if lost > 0:
                self._svc.log(self.session_id, STAGE_COMMIT, "partial_revised", segment_id=segment.segment_id,
                              stream_ms=start_ms, count=lost)
        segment.last_text = text

    # ---- câu chốt (R8) ----

    def _commit(self, segment: _Open, end: int, *, forced: bool, by_vad: bool = False) -> None:
        if self._asm is not None:
            self._assembled_final(segment, end, by_vad=by_vad, by_forced_cut=forced)
            return
        cfg = self._cfg
        raw = ""
        started = self._clock.now()
        if end - segment.start >= cfg.ms_to_samples(cfg.min_decode_ms):
            raw = self._model.decode(self._buffer.get(segment.start, end))  # giải mã đúng đoạn VAD (cả im lặng cuối) như đường tự nhiên
        if self._real_end is not None:
            end = max(min(end, self._real_end), segment.start)  # chỉ vị trí báo ra bị kẹp
        decode_ms = (self._clock.now() - started) * MS_PER_SECOND
        text = normalize_text(raw, self._needs_punctuation, cfg.sentence_final_marks, close_sentence=True)
        if segment.segment_id is None:
            if not text:
                return
            segment.segment_id = self._allocate_segment_id()
        start_ms, end_ms = self._stream_ms(segment.start), self._stream_ms(end)
        self._svc.deliver("final", self._svc.final_sink, make_final(
            self.session_id, self.lane_id, segment.segment_id, self._language, text, start_ms, end_ms, forced))
        self._svc.log(self.session_id, STAGE_ASR, "final_emitted", segment_id=segment.segment_id, stream_ms=end_ms,
                      value_ms=self._latency_ms(min(end, self._buffer.total - 1)),
                      detail=f"decode_ms={decode_ms:.1f};lane={self.lane_id}",
                      text=text if self._log_text else None)

    def _allocate_segment_id(self) -> int:
        return self._svc.next_segment_id(self.session_id, self.lane_id)

    def _latency_ms(self, position: int) -> float | None:
        arrival = self._buffer.arrival_of(position)
        if arrival is None:
            return None
        return max((self._clock.now() - arrival) * MS_PER_SECOND, 0.0)

    # ---- ghép câu theo nghĩa (E-027) ----

    def _now_ms(self) -> int:
        """Đồng hồ của sổ từ: ms của âm thanh đã nhận (mẫu cục bộ), không phụ thuộc gốc dòng."""
        return self._cfg.samples_to_ms(self._buffer.total)

    def _predict_punct(self, words: tuple):
        started = self._clock.now()
        if self._punct_failed:
            return self._neutral_punct(words)
        try:
            result = self._punct.predict(words)
        except Exception as exc:
            # E-031: mô hình dấu câu lỗi lúc đang chạy (sau khi đã nạp) KHÔNG làm sập làn: ghi pack_load_failed một lần, ngừng gọi mô hình;
            # từ đó sổ không còn xác suất kết câu nên chỉ chốt theo lặng, Y_max, độ dài, xả. Không hoàn tác câu đã chốt.
            self._punct_failed = True
            pack = self._punct_label
            detail = f"{pack};attempt=1/1;{type(exc).__name__}: {exc}"
            self._svc.log(self.session_id, STAGE_PACK, "pack_load_failed", detail=detail[: self._cfg.load_detail_max_chars])
            return self._neutral_punct(words)
        self._svc.log(self.session_id, STAGE_COMMIT, "punct_applied", value_ms=(self._clock.now() - started) * MS_PER_SECOND,
                      count=len(words), detail=f"lane={self.lane_id}")
        return result

    @staticmethod
    def _neutral_punct(words: tuple):
        n = len(words)
        return PunctResult(("",) * n, (0.0,) * n, ("lower",) * n, (".",) * n)

    def _assembled_partial(self, segment: _Open, text: str, total: int) -> None:
        """Chữ tạm khi ghép câu: từ đã ổn định (tiền tố chung của hai chữ tạm liên tiếp) vào sổ; hiển thị = sổ chưa chốt + đuôi chưa ổn định."""
        stable = stable_prefix_length(segment.last_text, text)
        segment.last_text = text
        segment.set_words(ledger_words(text), total)
        self._emit_commits(self._asm.add_partial(self._now_ms(), segment.key, ledger_words(text[:stable]), ref=segment))
        self._emit_sentence_partial(segment)

    def _assembled_final(self, segment: _Open, end: int, *, by_vad: bool, by_forced_cut: bool = False) -> None:
        """Đoạn ASR chốt: chữ chốt thay các từ của đoạn trong sổ; KHÔNG phát final_segment cho đoạn mà cho từng câu do sổ chốt."""
        cfg = self._cfg
        raw = ""
        started = self._clock.now()
        if end - segment.start >= cfg.ms_to_samples(cfg.min_decode_ms):
            raw = self._model.decode(self._buffer.get(segment.start, end))
        if self._real_end is not None:
            end = max(min(end, self._real_end), segment.start)
        self._decode_ms_acc += (self._clock.now() - started) * MS_PER_SECOND
        words = ledger_words(raw)
        segment.set_words(words, end)
        now = self._now_ms()
        commits = self._asm.add_final(now, segment.key, words, ref=segment, closed_by_vad=by_vad,
                                      silence_start_t=cfg.samples_to_ms(end), check_t=now,
                                      closed_by_forced_cut=by_forced_cut and not by_vad)
        self._emit_commits(commits)
        self._emit_sentence_partial(None)

    def _assembly_flush(self) -> None:
        if self._asm is not None:
            self._emit_commits(self._asm.flush(self._now_ms()))

    def _word_position(self, entry, *, upper: bool) -> int:
        """ƯỚC LƯỢNG (nội suy theo số ký tự trong đoạn ASR) vị trí mẫu cục bộ của đầu/cuối một từ trong sổ."""
        segment = entry.ref
        end = segment.known_end if segment.known_end is not None else self._buffer.total
        return interpolate_position(segment.start, end, segment.word_lengths, entry.local, upper=upper)

    def _emit_commits(self, commits: list) -> None:
        for commit in commits:
            self._emit_sentence_final(commit)

    def _emit_sentence_final(self, commit) -> None:
        cfg = self._cfg
        sentence, self._sentence = self._sentence, None
        segment_id = sentence.segment_id if sentence is not None else self._allocate_segment_id()
        start = self._word_position(commit.entries[0], upper=False)
        end = max(self._word_position(commit.entries[-1], upper=True), start)
        text = commit.text()
        # Mốc là ƯỚC LƯỢNG (nội suy theo ký tự). Đầu câu giữ đúng giá trị đã báo ở chữ tạm (dòng không nhảy chỗ); không chồng lên câu trước.
        start_ms = sentence.start_ms if sentence is not None else self._stream_ms(start)
        end_ms = self._stream_ms(end)
        if self._prev_end_ms is not None:
            start_ms = max(start_ms, min(self._prev_end_ms, end_ms))
        end_ms = max(end_ms, start_ms)
        self._prev_end_ms = end_ms
        latency = self._latency_ms(min(end, self._buffer.total - 1))
        self._svc.deliver("final", self._svc.final_sink, make_final(
            self.session_id, self.lane_id, segment_id, self._language, text, start_ms, end_ms, commit.forced_cut))
        mark = commit.final_mark or "none"
        self._svc.log(self.session_id, STAGE_COMMIT, "sentence_committed", segment_id=segment_id, stream_ms=end_ms, value_ms=latency,
                      detail=f"reason={commit.reason};words={len(commit.entries)};segments={commit.segments};lookahead={commit.lookahead};mark={mark}")
        self._svc.log(self.session_id, STAGE_ASR, "final_emitted", segment_id=segment_id, stream_ms=end_ms, value_ms=latency,
                      detail=f"decode_ms={self._decode_ms_acc:.1f};lane={self.lane_id}", text=text if self._log_text else None)
        self._decode_ms_acc = 0.0

    def _emit_sentence_partial(self, segment: _Open | None) -> None:
        """Chữ tạm của câu đang mở = từ trong sổ chưa chốt + đuôi chưa ổn định của đoạn ASR đang mở (nếu có); hoa chữ đầu, không dấu.

        stable_prefix_chars = tiền tố chung (lùi về ranh giới từ) của hai chữ hiển thị liên tiếp của CÂU; update_index đếm liên tục qua mọi đoạn ASR của câu."""
        if not self._partials:
            return
        words = [e.word for e in self._asm.ledger]
        if segment is not None:
            words += segment.words[self._asm_known(segment):]
        display = render_sentence(words, (), (), "")
        if not words:
            return
        if self._sentence is None:
            if self._asm.ledger:
                start = self._word_position(self._asm.ledger[0], upper=False)
            else:
                start = segment.start
            self._sentence = _Sentence(self._allocate_segment_id(), self._stream_ms(start))
        sentence = self._sentence
        sentence.update_index += 1
        previous = sentence.last_display
        stable = stable_prefix_length(previous, display)
        self._svc.deliver("partial", self._svc.partial_sink, make_partial(
            self.session_id, self.lane_id, sentence.segment_id, self._language, display, stable, sentence.start_ms, sentence.update_index))
        self._svc.log(self.session_id, STAGE_ASR, "partial_emitted", segment_id=sentence.segment_id, stream_ms=sentence.start_ms,
                      count=sentence.update_index, value_ms=self._latency_ms(segment.start) if segment is not None else None,
                      text=display if self._log_text else None)
        if previous:
            lost = len(previous) - common_prefix_length(previous, display)
            if lost > 0:
                self._svc.log(self.session_id, STAGE_COMMIT, "partial_revised", segment_id=sentence.segment_id,
                              stream_ms=sentence.start_ms, count=lost)
        sentence.last_display = display

    def _asm_known(self, segment: _Open) -> int:
        """Số từ của đoạn ASR đang mở đã nằm trong sổ hoặc đã chốt (phần còn lại là đuôi chưa ổn định)."""
        return self._asm.known(segment.key)
