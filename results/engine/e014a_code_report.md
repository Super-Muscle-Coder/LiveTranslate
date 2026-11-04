# Báo cáo E-014a-code (cloud) — nền nhiều làn ở `recognize_speech`, `translate_text`, `translate_live` một làn

Ngày 04/11/2026 · Plan: `.plans/engine/session021c_plan.md` (+ `session021_plan.md` Việc 2-6) · Hợp đồng 2.0.0.
**Đây không phải báo cáo số đo.** Không đo hiệu năng, không có Cổng G0, không có gói/mô hình thật (quy ước 8; `.plans/cloud_run.md`).

## Kết luận

Việc 2, 3, 4, 5 và 6.1, 6.2, 6.5 xong trên cloud: `stream_ms` có gốc theo từng lần chạy; nhiều lần chạy nhận dạng (mỗi làn một) với cổng làn và làn tạm dừng chốt nốt câu dở; `translate_text` dịch một câu sang mọi đích, dùng chung trung gian, khóa theo mô hình; `translate_live` dựng một làn. pytest toàn bộ ×3 giống hệt nhau: **17 đỏ** (mốc đầu 24), toàn là test đối chiếu hợp đồng của phần E-014b. **Chưa kiểm:** G0, mọi số đo, e2e gói thật, Windows thật (xem cuối).

## Nhánh và hash

- Nhánh: `cloud/e014a-code` (theo prompt) và `claude/vibrant-cannon-pohwny` (nhánh do môi trường chỉ định), cùng một commit.
- Hash commit: ghi ở tin cuối của phiên (một commit không tự chứa hash của chính nó).
- Cách chạy: `cd engine && .venv/bin/python -m pytest -q`.

## Môi trường

Linux, Python **3.13.18** (plan nêu >= 3.11; không có 3.11 trên cloud), CPU Intel Xeon 2,1 GHz, 4 nhân, RAM 16 GB. Thư viện (venv `engine/.venv`, ghim theo `engine/requirements.txt` **trừ** `pywebview`, `pythonnet`, `clr_loader`, `proxy_tools`, `bottle`, `colorama`): ctranslate2 4.8.3, sherpa-onnx 1.13.8 (+core), numpy 1.26.4, soxr 1.1.0, sounddevice 0.5.6, fastapi 0.143.0, pytest 9.1.1. Cài được hết, không dừng ở thư viện nào. `torch` không có trong venv và không bị nạp khi import ba Router (kiểm: `'torch' in sys.modules` là `False`).

## Việc 0 — ba nhóm kết quả ở mốc đầu (cây sạch)

Dòng tổng kết mốc đầu: `24 failed, 2163 passed, 48 skipped` (72,8 s).

| Nhóm | Số | Nội dung |
|---|---|---|
| (i) hỏng do nền tảng Linux | **0** hỏng; 13 skip tự nhiên | 13 test Windows-only tự bỏ qua (API bộ nhớ tiến trình 5, mutex 2, đường dẫn có dấu 2, `creationflags` 1, `normcase` 1, chế độ desktop 1, "Windows only" 1). Không test nào đỏ vì Linux; không sửa test nào để chạy trên Linux |
| (ii) cần gói thật (skip) | 35 skip | `LT_PACKS_DIR`/`LT_MODELS_DIR` (33), micro thật (2) |
| (iii) hỏng thật | **0** | — |
| (iv) test đối chiếu hợp đồng đỏ có chủ đích | 24 | test_contract_config 1, export_diagnostics 1, manage_packs 3, manage_settings 2, publish_subtitles 3, recognize_speech 4, translate_live 6, translate_text 3, web/contract_coverage 1 |

## pytest

| Mốc | Kết quả |
|---|---|
| Đầu (trước khi sửa) | 24 failed, 2163 passed, 48 skipped |
| Cuối, lần 1 / 2 / 3 | 17 failed, 2224 passed, 48 skipped (73,7 s / 73,7 s / 74,6 s), **tập test đỏ giống hệt** nhau và giống bản chạy ×3 trước khi ghi checkpoint |

+61 pass = 54 test mới (22 + 25 + 7) + 7 test hợp đồng của `recognize_speech`/`translate_text` đã xanh lại (sau khi cập nhật theo 2.0.0).

**17 đỏ còn lại (nhóm iv, thuộc phần E-014b/hợp đồng chưa làm, không sửa):** `test_contract_config::test_shared_values_toml_matches_contract_verbatim` (shared_values chưa có `max_lanes`, `engine/configs/` không thuộc làn này); `test_export_diagnostics_contract::test_entity_keys...`; `test_manage_packs_contract` ×3; `test_manage_settings_contract` ×2; `test_publish_subtitles_contract` ×3; `test_translate_live_contract` ×6; `web/test_contract_coverage::test_every_network_endpoint_is_done_or_deferred_exactly_once`.

## Việc 2-5 — đã làm gì

- **Việc 2 (`stream_ms`)**: `_Run` giữ `_origin` = vị trí trong dòng của phiên ứng với mẫu cục bộ 0; khối đầu tiên của lần chạy đặt gốc; buffer/VAD/đoạn nói đều cục bộ; mọi đầu ra (`partial/final`, `speech_start/end`, `forced_cut`, `final_emitted`, `recognition_failure`) đổi về `stream_ms` của phiên qua `_stream_ms`. Khoảng trống GIỮA CHỪNG vẫn lấp số 0 như cũ (có test).
- **Việc 3 (`recognize_speech`)**: nhiều lần chạy theo `(session_id, lane_id)`; `begin` trùng làn 409, phiên khác 409; `end_recognition` theo `lane_id`; `set_lane_gate` (404 phiên/làn lạ, 409 làn đang lỗi/đang end); mọi lần chạy nhận mọi khối, làn đóng cổng bỏ khối khi xử lý; cổng đi qua chính hàng đợi khối dưới dạng mục điều khiển (thứ tự đúng, không rơi chunk, không `audio_dropped`); làn bị đóng cổng chốt nốt câu dở bằng im lặng nội bộ `pause_settle_silence_ms` (rồi xả nếu VAD chưa dứt), sau đó VAD/buffer mới và gốc đặt lại khi mở cổng lại; mô hình dùng chung (một bản mỗi `(pack_id, version, files_dir, asr_threads)`, không bỏ bản đang có lần chạy giữ, mỗi mô hình bọc khóa giải mã); nạp mô hình ngoài khóa bảng lần chạy; `segment_id_source` làm đối số có tên của Router; `partial/final` mang `lane_id`; `final_emitted.detail = decode_ms=<x.y>;lane=<n>`.
- **Việc 4 (`translate_text`)**: `begin_translation` nhận `lane_id` + `targets`; `translate_sentence` trả `list[translated_segment]`; trung gian dùng chung giữa các đích (khóa `(mô hình, chiều, chuỗi vào chặng)`); `end_translation` theo `lane_id`; khóa dịch cấu hình `translate_model_lock`.
- **Việc 5 (`translate_live`)**: một làn `lane_id = 1`, `targets` gồm một đích, gọi `set_lane_gate(1)` sau `begin_recognition` và trước `start_capture`, cấp `segment_id` toàn phiên (`allocate_segment_id`, dọn khi kết thúc), đọc `list[translated_segment]`. Không thêm `set_active_lane`, `language_support`, `session_request.lanes`, `display_item.lane_id`, HTTP.
- **Main**: `segment_id_source` và `set_lane_gate` được nối dây (hai dòng).

## Lựa chọn khóa dịch và cách bật `"none"`

`translate_model_lock` ở `engine/workflows/translate_text/configs.toml`, hai giá trị hợp lệ `"per_model"` và `"none"`, **mặc định `"per_model"`** (G0 chưa đo): mỗi mô hình một khóa; hai làn khác mô hình dịch song song (test dùng hàng rào, tuần tự thì hỏng), hai làn dùng chung một mô hình dịch tuần tự trên mô hình đó. Bật `"none"`: sửa dòng đó thành `translate_model_lock = "none"` **chỉ sau khi G0 đạt** (plan 021g); giá trị khác là `ValueError` lúc dựng cấu hình. Không có khóa toàn dịch vụ nào: khóa bảng lần chạy chỉ giữ rất ngắn, không giữ khi nạp mô hình hay khi dịch.

## Số luồng OS

Mỗi lần chạy nhận dạng một luồng nền: hai làn = **2** luồng, `end` trả về đúng số cũ (test `test_two_lanes_use_two_background_threads_and_end_releases_them`, đếm bằng `threading.active_count()` với bộ giả). Không đo với mô hình thật; `asr_threads` do tuning của phiên quyết định và không đổi.

## Bảng phép cắn (a)-(k)

Cách làm: sửa tạm một dòng, chạy `tests/recognize_speech tests/translate_text test_translate_live_lane` và hai test hợp đồng, khôi phục tệp. Mọi phép đều đỏ.

| # | Phép cắn | Đỏ | Test bắt (ví dụ) |
|---|---|---|---|
| a | đệm số 0 quãng trước | 8 | `test_run_starting_mid_stream_has_its_own_origin...[30000/120000/600000]` |
| b | `stream_ms` đầu ra theo gốc cục bộ | 6 | cùng test + `test_partials_and_forced_cut_use_stream_positions...` |
| c | làn tạm dừng bị cắt, không chốt nốt | 6 | `test_pause_closes_the_open_sentence...`, `test_pause_flushes...` |
| d | làn tạm dừng vẫn mở đoạn mới | 5 | `test_paused_lane_gets_no_more_audio_and_opens_no_new_segment` |
| e | hai làn nạp bản sao thừa | 4 | `test_both_lanes_share_one_model_instance...` (+ `e2` bỏ bản đang giữ: 1 đỏ) |
| f | `end` làn này kết thúc làn kia | 2 | `test_end_one_lane_does_not_end_the_other` |
| g | khóa toàn dịch vụ chặn làn khác | 3 | `test_lanes_on_different_models_translate_in_parallel` |
| h | trung gian tiếng Anh dịch hai lần | 1 | `test_the_english_intermediate_is_translated_once...` |
| i | `translate_sentence` bỏ đích | 3 | `test_one_sentence_goes_to_every_target_in_order...` |
| j | bộ đếm `segment_id` ở recognize_speech | 1 | `test_segment_ids_come_from_the_injected_source...` |
| k | `translate_model_lock` mặc định thành `none` | 2 | `test_default_lock_is_per_model`, `test_per_model_lock_serializes...` |

Một phép cắn sống sót ở lần đầu: không có (không phải thêm test sau cắn).

## Test cũ đã sửa — cần Orchestrator rà

Các sửa dưới đây là **đổi hình dạng payload theo hợp đồng 2.0.0**, không đổi khẳng định về hành vi, không nới ngưỡng, không xóa test; không có test cũ nào bị sửa để chạy trên Linux. Do hợp đồng buộc đổi nên tôi tự làm; xin rà lại:

- `recognize_speech`: `rs_support.py` (`lane_id` ở `begin_payload`, `end`), `test_router_lifecycle.py` (payload `end_recognition` có `lane_id`; thêm hai biến thể sai), `test_segmentation.py` (`lane_id` trong `final`; `detail == "decode_ms=200.0;lane=1"`), `test_real_models.py` (payload, đang skip).
- `translate_text`: `tt_support.py` (`target()`, `begin_payload` có `lane_id`/`targets`, `request_payload` có `lane_id`, `unwrap` bóc phần tử duy nhất của list, `Harness.say_all`), `test_translate_text_service.py` (`"targets": "none"`, bốn payload `end_translation`, hai khẳng định hình dạng `translated_segment` có `lane_id`), `test_translate_text_real_models.py` (skip).
- `translate_live`: `tl_support.py` (cổng `set_lane_gate`; `translate_sentence` trả list; các override cũ trả một dict được bọc thành list có `lane_id`; `partial/final` có `lane_id`), `test_translate_live_flow.py` (hai thứ tự cổng thêm `set_lane_gate`; hình dạng `begin_translation/begin_recognition`), `test_translate_live_calibration.py` (thứ tự cổng; `targets[0]["hops"]`), `test_translate_live_router.py` (`targets[0]["hops"]`).
- Test hợp đồng: `test_recognize_speech_contract.py` (thêm `set_lane_gate`, nhãn `{200,404,409}`, payload `end`), `test_translate_text_contract.py` (`list[translated_segment]`), `test_log_event_semantics.py` (`decode_ms=<x.y>;lane=1`).

## Tệp đổi (đều trong `allow` của làn: `engine/**`, `results/engine/e014a_*`)

Mã: `engine/main.py`; `engine/workflows/recognize_speech/{configs.toml,entities.py,routers.py,services.py}`; `engine/workflows/translate_text/{configs.toml,entities.py,routers.py,services.py}`; `engine/workflows/translate_live/{adapters.py,entities.py,routers.py,services.py}`.
Test mới: `engine/tests/recognize_speech/test_lanes.py` (22), `engine/tests/translate_text/test_translate_text_lanes.py` (25), `engine/tests/translate_live/test_translate_live_lane.py` (7).
Test cũ sửa: như mục trên. Báo cáo: `results/engine/e014a_code_report.md`. Không động `engine/tests/spikes/**`, `engine/engine.py`, `engine/engine.pyproj`, `ui/`, `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md`. Không thêm thư viện.

`check_scope.py snapshot` **không chụp** ở đầu phiên (bỏ sót lúc cây còn sạch), nên không chạy được `check`; thay bằng đối chiếu `git diff --name-only origin/master...HEAD` với `allow` (danh sách ở tin cuối: chỉ `engine/**` và `results/engine/e014a_code_report.md`).

## Cần báo Orchestrator (không tự quyết)

1. **Bench sẽ từ chối nhật ký mới.** `bench/workflows/score_run/configs.toml` khớp chặt `^decode_ms=(\d+\.\d)$` cho `final_emitted.detail`; hợp đồng 2.0.0 quy định `decode_ms=<x.y>;lane=<lane_id>`. Engine phát đúng hợp đồng nên `score_run` sẽ trả 422 trên nhật ký của bản này tới khi bench cập nhật (ngoài làn).
2. **`allocate_segment_id` không nằm trong hợp đồng.** Hợp đồng nói translate_live gán `segment_id` nhưng không khai điểm giao tiếp nào để recognize_speech xin số. Tôi hiện thực theo plan 021 Việc 3.4 ("Config/đối số có tên"): `RecognizeSpeechRouter(..., segment_id_source=...)` và Main nối `TranslateLiveRouter.allocate_segment_id`. Đây là dây nối trong-tiến-trình, không phải endpoint; nên rà khi mở E-014b.
3. Chạy trên Python 3.13, không phải 3.11 của dự án.
4. `glossary_enabled` đọc một lần cho mỗi `begin_translation`, nghĩa là mỗi làn một lần (E-014b nên xác nhận ý này).

## Chưa kiểm (ghi thẳng)

- **Cổng G0**: an toàn luồng CTranslate2 khi hai luồng dùng chung một mô hình (vì thế mặc định `per_model`), câu "giảm" ở im lặng 1500 ms.
- **Mọi phép đo**: 50 lần đổi cổng, RAM, p95 chuyển làn (Việc 6.3) — chuyển sang E-014a-G0.
- **e2e có gói thật** (Việc 6.4): chuyển sang E-014a-G0.
- VAD Silero thật có dứt đoạn bằng im lặng đệm như `FakeVad` không (mọi test pause dùng VAD giả; đường xả dự phòng có test riêng), số luồng OS với mô hình thật, micro thật, Windows thật, máy yếu thật.
- `bench` chạy lại trên nhật ký mới (mục 1 ở trên).
