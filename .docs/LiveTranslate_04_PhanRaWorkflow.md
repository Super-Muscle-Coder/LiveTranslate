# Tài liệu 04: Phân rã workflow và hợp đồng — Live Translate

Bổ sung 13/11/2026: Phần 7 (hợp đồng 2.1.0, 2.2.0); bổ sung 30/11/2026: Phần 8 (hợp đồng 2.3.0–2.8.0). · Phiên bản 2.0 · 04/11/2026 · Orchestrator · Đi kèm hợp đồng `data_schema` 2.0.0 và `api_contract` 2.0.0 (đã duyệt, đã khóa). Bản 1.0 giữ trong lịch sử git; Phần 6 (mới) ghi thay đổi 2.0.0.

Tài liệu này ghi đầu ra của Giai đoạn 1 (phân rã), lý do của Giai đoạn 2 (hợp đồng) và kết quả Giai đoạn 3 (phân loại) theo skill WCA. Nó không thay thế hợp đồng: khi hai bên khác nhau, hợp đồng thắng.

---

## Phần 1. Ba layer và ranh giới

| Layer | Điều khoản | Trong WCA? | Cách gọi nhau |
|---|---|---|---|
| engine | `clause_b_engine` | Có, 13 workflow (1 nền tảng, 12 nghiệp vụ) | Gọi hàm cùng tiến trình (`in_process`); ui gọi vào qua `http`, `http_upload`, `http_download`, `websocket`, `ws_message` |
| bench | `clause_c_bench` | Có, 5 workflow nghiệp vụ | Dòng lệnh (`cli`); gọi engine bằng tiến trình con |
| ui | Không có | Không, là bên gọi `external`; nội bộ theo iWCA | Chỉ qua máy chủ cục bộ của engine |

Kích thước hợp đồng (2.0.0): 18 workflow, 61 điểm giao tiếp, 111 kiểu có tên, 1 thành phần hạ tầng cắt ngang (bản 1.0.0: 52 điểm, 95 kiểu; 1.1.0-1.3.0 thêm `engine replay-web`, `get_transcript`…). Bộ kiểm `.contracts/tools/check_contract.py` báo 0 lỗi; bộ kiểm đã được thử với lỗi cố ý và bắt được.

### 1.1. Sản phẩm tổng quát, không gắn tình huống

Hợp đồng không có trường, mã lỗi hay nhánh nào dành riêng cho một tình huống (họp, lớp học, phát trực tiếp...). Tính tổng quát nằm ở bốn chỗ:

- **Ngôn ngữ là dữ liệu.** `language_code` là chuỗi; tập ngôn ngữ và chiều dịch do gói đang cài quyết định.
- **Chế độ chỉ phụ đề.** Chiều có `source_lang` trùng `target_lang` thì không dịch (phụ đề hỗ trợ tiếp cận, ghi chép lời nói).
- **Nhiều giao diện cùng nhận phụ đề.** Mỗi giao diện có `client_id`; `publish_subtitles` gửi tới tất cả (thẻ thứ hai, màn hình chiếu, lớp phủ phát trực tiếp).
- **Nguồn âm thanh có loại.** `audio_source.kind` hiện có `microphone` và `file`; thêm âm thanh hệ thống sau này là thêm một giá trị (thay đổi mở rộng có kiểm soát).

### 1.2. Ba chế độ chạy của engine

| Chế độ | Khi nào có | Main làm gì | Điểm giao tiếp dùng |
|---|---|---|---|
| `web` (mặc định) | Từ chặng ứng dụng web | Chạy máy chủ cục bộ, phục vụ trang ui đã biên dịch, mở trình duyệt mặc định kèm token | Mọi điểm giao tiếp của ui; tệp đi qua `http_upload`/`http_download` |
| `desktop` | Chặng đóng gói (sau cùng) | Như `web`, nhưng mở trang trong cửa sổ pywebview và bật `native_dialogs` | Như `web` + 3 lối vào `js_bridge` |
| `cli` | Từ chặng chuỗi xử lý | Không máy chủ, không giao diện | `engine replay`, `engine import-pack` |

Workflow giống hệt nhau ở cả ba chế độ. Chế độ chỉ ảnh hưởng Main và hạ tầng cắt ngang, nên làm web trước rồi đóng gói sau **không** đòi sửa hợp đồng.

---

## Phần 2. Workflow của engine

Chuỗi xử lý thời gian thực chia thành ba workflow độc lập (thu âm, nhận dạng, dịch) và một workflow điều phối phiên. Lý do không gộp: mỗi khâu có quy tắc riêng và thay được công nghệ bên trong mà không đụng khâu khác.

**Bảng 2.1. Workflow engine**

| Workflow | Loại | Làm gì | Nhận từ | Trả cho |
|---|---|---|---|---|
| `prepare_runtime` | Nền tảng | Mở bộ ghi nhật ký JSONL, giới hạn dung lượng, dọn cũ | Cấu hình | `event_log` (9 workflow dùng) |
| `inspect_hardware` | Nghiệp vụ | Đọc thông số máy | — | `assess_machine`, ui |
| `inspect_audio_input` | Nghiệp vụ | Liệt kê thiết bị, thu thử phát hiện micro tắt | ui | ui |
| `assess_machine` | Nghiệp vụ | Chọn mức máy và số luồng; hiệu chuẩn khi cần | `inspect_hardware`, `manage_packs`, `translate_live`, ui | `translate_live`, ui |
| `manage_packs` | Nghiệp vụ | Kho gói: liệt kê, kiểm, nhập zip (theo đường dẫn hoặc tải lên), gỡ, chọn đường dịch, giấy phép | ui, `translate_live`, bench | `translate_live`, `assess_machine`, bench, ui |
| `manage_settings` | Nghiệp vụ | Lưu cài đặt giao diện phía engine | ui | ui, `export_diagnostics` |
| `manage_glossary` | Nghiệp vụ | Lưu bộ thuật ngữ của người dùng | ui, `translate_text` | `translate_text`, ui |
| `export_diagnostics` | Nghiệp vụ | Gói chẩn đoán zip; tải về ở chế độ web | ui, nhật ký | ui |
| `capture_audio` | Nghiệp vụ | Thu âm, chuẩn hóa 16 kHz, cắt khối 30 ms | `translate_live` | `recognize_speech`, `translate_live` |
| `recognize_speech` | Nghiệp vụ | VAD, nhận dạng, chữ tạm, chốt câu, dấu câu | `capture_audio`, `translate_live` | `translate_live` |
| `translate_text` | Nghiệp vụ | Thuật ngữ giữ chỗ, dịch, trả thuật ngữ | `translate_live`, `manage_glossary` | `translate_live` |
| `translate_live` | Nghiệp vụ | Điều phối phiên, phiên hiện hành, định tuyến sự kiện, hiệu chuẩn | ui, bench, nhiều workflow | nhiều workflow, ui |
| `publish_subtitles` | Nghiệp vụ | Đánh số, hàng đợi, WebSocket tới mọi giao diện, xác nhận vẽ, hỏi đáp đồng hồ | `translate_live`, ui | ui |

### 2.1. Các quyết định gom và tách

- **Thu âm streaming tách khỏi liệt kê/thu thử thiết bị**: khác bên tiêu thụ (chuỗi xử lý và người dùng), khác vòng đời (chạy liên tục và một lần).
- **VAD gộp với nhận dạng**: VAD quyết định ranh giới câu mà chính khâu nhận dạng dùng để chốt; tách ra chỉ thêm một đường đẩy 33 lần mỗi giây.
- **Dấu câu gộp vào `recognize_speech`**: câu gốc hiện trên màn hình và câu đưa sang dịch phải là cùng một văn bản.
- **Thuật ngữ**: áp dụng trong `translate_text`, lưu của người dùng trong `manage_glossary`, bộ mặc định đi theo gói dịch. Tách riêng nên cắt được (danh sách cắt số 4) mà không đụng `translate_text`.
- **`translate_live` là trung tâm**: workflow duy nhất gom dữ liệu từ nhiều workflow ở mỗi lượt. Tín hiệu cảnh báo của mục 7 lý thuyết WCA được chấp nhận có chủ đích vì "phiên" là khái niệm nghiệp vụ thật. Nếu phình, tách phần hiệu chuẩn ra (thay đổi mở rộng).
- **Hiệu chuẩn không gọi vòng**: `assess_machine` gọi `translate_live.run_calibration` và đẩy hồ sơ qua `apply_profile`; `translate_live` không gọi ngược `assess_machine`.

### 2.2. Hạ tầng cắt ngang

Chỉ một thành phần: `native_dialogs` (chọn tệp zip gói, chọn nơi lưu tệp chẩn đoán, mở trang quyền micro của Windows), **chỉ có ở chế độ `desktop`**. Ở chế độ web, ui dùng tải lên/tải về và một liên kết `ms-settings:` cho trang quyền micro.

Không có `background_jobs`: engine không có việc chạy theo giờ. Lấy mẫu CPU/RAM để đo do bench làm từ bên ngoài tiến trình engine.

### 2.3. Luồng dữ liệu chính (một phiên)

1. Giao diện mở trang, gọi `GET /session/current` để biết có phiên đang chạy không, rồi mở `WS /ws/subtitles` với `client_id`.
2. ui gọi `translate_live.start_session` (nguồn âm thanh và chiều).
3. `translate_live` hỏi `manage_packs.resolve_route`, rồi lần lượt gọi `translate_text.begin_translation` (bỏ qua ở chế độ chỉ phụ đề), `recognize_speech.begin_recognition`, `capture_audio.start_capture`.
4. `capture_audio` đẩy khối âm thanh cho `recognize_speech`; `recognize_speech` đẩy chữ tạm và câu chốt cho `translate_live`.
5. `translate_live` gọi `translate_text.translate_sentence` cho câu chốt, rồi đẩy chữ tạm, câu gốc, bản dịch, thông báo cho `publish_subtitles`.
6. `publish_subtitles` gửi `stream_message` tới mọi giao diện; giao diện gửi `render_ack` kèm `client_id` để engine ghi mốc `ui_rendered`.
7. Giao diện bất kỳ gọi `stop_session`; `translate_live` dừng theo thứ tự thu âm, nhận dạng (xả câu cuối), dịch, rồi trả `session_summary`.

---

## Phần 3. Workflow của bench

| Workflow | Làm gì | Gọi/được gọi |
|---|---|---|
| `validate_dataset` | Kiểm thư mục bộ dữ liệu thử | Dòng lệnh |
| `build_pack` | Tạo gói zip từ mô hình nguồn (kể cả chuyển envit5 sang CTranslate2 int8) | Dòng lệnh |
| `run_replay` | Chạy engine ở chế độ `cli` trên bộ dữ liệu, lấy mẫu CPU/RAM, ghi `run_manifest` | Dòng lệnh; gọi `engine import-pack`, `engine replay` |
| `score_run` | WER/CER, chrF++, COMET, thuật ngữ, độ trễ, nhấp nháy, phụ đề tự sinh | Được `summarize_runs` gọi; đọc `run_replay.read_run` |
| `summarize_runs` | Gom lần chạy, bootstrap ghép cặp, báo cáo, đề xuất theo quy tắc 7.1 bước 3-5 | Dòng lệnh |

Bench không có workflow nền tảng. Quan hệ bench ↔ engine chỉ qua `engine import-pack` và `engine replay`; định dạng nhật ký (`log_event`) và gói (`pack_manifest`) là hai kiểu dùng chung ở Điều khoản A.

Độ trễ tới màn hình (mốc `ui_rendered`) chỉ đo được khi có giao diện, tức từ chặng ứng dụng web. Ở chặng chuỗi xử lý, bench đo các đại lượng nằm trong engine: thời gian chốt câu, thời gian dịch, tốc độ nhận dạng.

---

## Phần 4. Kết quả Giai đoạn 3 — phân loại chính thức

Phép thử: nếu gỡ workflow này, các workflow khác còn **tồn tại** (được Main khởi tạo) không, hay chỉ không **vận hành** đúng?

| Workflow | Loại | Lý do |
|---|---|---|
| `prepare_runtime` | Nền tảng | Gỡ đi thì 9 workflow dùng `event_log` không có tài nguyên để được khởi tạo |
| Mọi workflow còn lại của engine | Nghiệp vụ | Gỡ một workflow chỉ làm workflow khác mất dữ liệu cần dùng (vận hành), không làm chúng mất khả năng được khởi tạo. Kể cả `translate_live` và `manage_packs`: chúng được gọi qua Routers lúc chạy, không trao tài nguyên lúc khởi tạo |
| 5 workflow của bench | Nghiệp vụ | Mỗi workflow là một lệnh độc lập; không có tài nguyên chung trao lúc khởi tạo |

`prepare_runtime` không có Routers nên vắng mặt trong API Contract (có dòng chú thích).

---

## Phần 5. Các quyết định đã chốt

Các câu hỏi mở của bản nháp 0.1 được chốt theo đề xuất mặc định khi chủ dự án yêu cầu chốt hợp đồng (20/10/2026). Muốn đổi quyết định nào thì Orchestrator mở lại Điều khoản liên quan theo quy trình thay đổi của hợp đồng.

| STT | Vấn đề | Quyết định | Việc kèm theo |
|---|---|---|---|
| 1 | Tên thư mục layer | `engine/`, `ui/`, `bench/` ở gốc repo; `Backend/` cũ đã đổi tên thành `engine/` | Xong (20/10) |
| 2 | Định dạng `session_id` | `s` + `yyyymmddThhmmss` (UTC) + `-` + 4 hex | Đã ghi ở `formats.id` |
| 3 | Tải gói qua mạng | Không có trong bản đầu; chỉ nhập từ tệp zip (đường dẫn hoặc tải lên) | Thêm sau là thay đổi mở rộng |
| 4 | Hiệu chuẩn lại khi đổi nguồn điện | Để phiên bản sau (cần một thành phần hạ tầng cắt ngang mới) | — |
| 5 | Tệp nhật ký khi xuất chẩn đoán | `storage_layer`: dữ liệu của bộ ghi chung, không thuộc nghiệp vụ nào | — |
| 6 | Bench đọc kết quả giữa workflow | `score_run` gọi `run_replay.read_run`; tệp nhật ký đọc theo đường dẫn trong `run_manifest` | — |
| 7 | Phiên bản Python | 3.11 cho engine và bench, mỗi nơi một môi trường ảo | — |
| 8 | Kiểm giấy phép gốc | Phiên khảo sát S-001 tải văn bản gốc và lưu bản chụp; chủ dự án đọc và xác nhận | Cổng chặng 0 |
| 9 | Máy thử | Khảo sát chạy trước trên máy phát triển với số nhân giới hạn (ghi rõ là giả lập); đo lại trên máy thử thật khi có | Cổng chặng 0 |
| 10 | Dữ liệu thử thật | Chủ dự án cung cấp; không ai tạo âm thanh giả để thay | Chặn S-002 và B-002 cho tới khi có |
| 11 | Thứ tự làm | Chế độ web trước, đóng gói thành ứng dụng sau cùng | Roadmap, tài liệu 02 mục 4.8 và 4.12, tài liệu 03 Bảng 2.1 |
| 12 | Phạm vi ứng dụng | Tổng quát cho mọi tình huống có người nói; không có nhánh riêng cho tình huống nào | Luật chung cuối cùng trong `mandatory_rules` |
| 13 | Giấy phép Zipformer-vi (kho nguồn `zzasdf/viet_iter3_pseudo_label`) và envit5 (`VietAI/envit5-translation`) | Chủ dự án quyết định (22/10/2026) **không hỏi tác giả**; chấp nhận theo thẻ model card (`apache-2.0`, `openrail`), chưa có văn bản gốc. Rủi ro đã biết: nguồn dữ liệu huấn luyện Zipformer-vi không rõ; danh sách hạn chế sử dụng của envit5 chưa công bố | Xác minh lại trước chặng 4 nếu phát hành cho doanh nghiệp; quy tắc 7.1 bước 1 coi hai thành phần này là hợp lệ ở mức thẻ |

---

## Phần 6. Thay đổi hợp đồng 2.0.0: nhiều làn trong một phiên

**Phá vỡ có chủ đích** (chủ dự án ủy quyền Orchestrator duyệt 04/11/2026). Số workflow không đổi (18); thêm 3 điểm giao tiếp: `translate_live.set_active_lane` (`POST /session/lane`), `recognize_speech.set_lane_gate`, `manage_packs.get_language_support` (`GET /packs/languages`) và các thay đổi hình dạng sau.

| Chỗ | Trước (1.3.0) | Sau (2.0.0) |
|---|---|---|
| Yêu cầu phiên | `direction` | `lanes: list[lane_request]` (`source_lang`, `target_langs`) |
| Phiên đang chạy | `direction`, `pivot_used` | `lanes: list[lane_info]` (kèm `ready`), `active_lane_id` |
| Mọi bản tin | không có làn | `lane_id` ở `display_item`, `partial/final_segment`, `translated_segment` |
| Nhận dạng, dịch | một run, một đích | một run mỗi làn; `translate_sentence` trả `list[translated_segment]` |
| Cài đặt | `direction` | thêm `session_mode`, `conversation_languages`, `read_language`; tệp cũ vẫn đọc được |
| Bench | `direction` | **giữ nguyên** (`file_session_request`, `run_manifest`); engine dựng một làn từ `direction` |

Luồng phiên (mục 2.3) khác ở bước 3: `translate_live` dựng các làn; làn đầu nạp trước và active; các làn khác nạp ở nền và phát notice `lane_ready`; `set_active_lane` phát `lane_gate` cho `recognize_speech`. `segment_id` duy nhất toàn phiên; mọi bản dịch của một câu mang cùng `segment_id` và `lane_id`.

**Quyết định phát sinh (04/11):** (14) Làn thay cho "cặp chiều ngược nhau", để mở rộng N ngôn ngữ. (15) Bản 2.0 kiểm N = 2; `max_lanes` là hằng số có tên. (16) Giao diện chọn tập ngôn ngữ chỉ gồm các tập mà mọi cặp có đường dịch (`language_support.reachable`). (17) Ngôn ngữ đọc do từng người xem chọn. (18) Thuật ngữ (UI) gỡ; workflow `manage_glossary` giữ nguyên trong hợp đồng.

## Phần 7. Thay đổi hợp đồng 2.1.0 và 2.2.0 (v3, bổ sung 13/11/2026)

Cả hai là mở rộng không phá vỡ, chủ dự án duyệt trước khi chép vào `.contracts/`. Hiện hành: **2.2.0**, 20 workflow, 65 điểm giao tiếp, 124 kiểu.

| Bản | Ngày | Thay đổi | Lý do |
|---|---|---|---|
| 2.1.0 | 09/11 | `translate_live.run_text_translation` (cli `engine translate-text`, bên gọi `run_text_eval`): dịch một tệp câu qua đúng đường gói và `translate_text` của sản phẩm, ghi kết quả ra `output_path`. Workflow bench mới `run_text_eval` (`bench text-eval`); `manage_packs.import_pack_cli` thêm bên gọi `run_text_eval` | Đo dịch trên chữ đúng bằng chính sản phẩm (gồm tiền/hậu xử lý, thuật ngữ), tách khỏi lỗi nhận dạng |
| 2.2.0 | 10/11 | Workflow bench mới `score_text_eval` (`bench text-score`): chrF++, COMET, thuật ngữ đúng, thời gian dịch có/không câu đầu; `run_text_eval.read_manifest` (in_process) | Chấm điểm lần chạy `text-eval` |

`run_text_translation` đặt ở `translate_live` (như `engine replay`) vì workflow này đã chọn đường gói và điều khiển `translate_text`; `translate_text` không đổi hình dạng. E-020 (12/11) chỉ đổi bên trong `translate_text` (cấu hình và Services), không đổi hợp đồng. Đề xuất 2.3.0 (ngữ cảnh câu trước, beam) không dùng (`.plans/v3/contract_2_3_proposal.md`).

## Phần 8. Thay đổi hợp đồng 2.3.0 đến 2.8.0 (v4, v5; bổ sung 30/11/2026)

Mọi thay đổi dưới đây đều là mở rộng, không phá vỡ hợp đồng, và đều được chủ dự án duyệt trước khi chép vào `.contracts/`. Hợp đồng hiện hành là **2.8.0**: 21 workflow, 66 điểm giao tiếp, 136 kiểu. Workflow thứ 21 là `score_longform` của bench, thêm ở 2.4.0.

| Bản | Ngày | Thay đổi | Lý do |
|---|---|---|---|
| 2.3.0 | 17/11 | `shared_values.max_lanes` 2 → 3; bộ thuật ngữ áp theo từng chặng ở đường dịch hai chặng | Hội thoại ba ngôn ngữ vi, en, ru; vi↔ru đi qua tiếng Anh |
| 2.4.0 | 20/11 | Workflow bench mới `score_longform` (`bench longform-score`). Làm rõ 21/11: `punctuation` null khi đáp án không có dấu câu | Chấm lời nói dài (A0): độ dài câu, F1 ranh giới, F1 dấu câu, độ trễ chốt câu |
| 2.5.0 | 21/11 | `begin_translation` thêm mã 500 `ERR_INTERNAL` | D-6: lỗi nạp mô hình khi máy tải nặng |
| 2.6.0 | 22/11 | Gói `punct` (`onnx_token_classifier`); `punct_pack` trong `pack_route` và `recognition_begin`; sự kiện mới; cờ `sentence_assembly`; `begin_recognition` thêm 500 | A2: ghép câu theo nghĩa và khôi phục dấu câu (phương án A) |
| 2.7.0 | 22/11 | `user_settings.ui_theme` ('light', 'dark', 'system'); có 13 khóa | Giao diện hai chế độ |
| 2.8.0 | 24/11 | `sentence_assembly` mặc định true; gói `punct` nạp lỗi thì làn chạy như `punct_pack = null` và ghi `pack_load_failed` | A2 đã chốt, bật cho người dùng |
| 2.8.0, làm rõ | 28/11 | `recognize_speech`: làn đóng cổng giữ bộ đệm trước `pre_roll_ms` trong bộ nhớ và nạp khi cổng mở | D19: không mất đầu câu khi đổi làn muộn |
| 2.8.0, làm rõ | 30/11 | `score_longform` chuyển sang `đã_hoàn_thiện`; `mandatory_rules` về làn tạm dừng có thêm ghi chú bộ đệm trước | Rà soát sau phát hành 5.0.0 |

**Phân loại không đổi:** `prepare_runtime` vẫn là workflow nền tảng duy nhất, các workflow còn lại là nghiệp vụ. `score_longform` là workflow nghiệp vụ của bench.

**Ghi chú đối chiếu mã 5.0.0 (01/12/2026):** hợp đồng vẫn khai báo ui là bên gọi `manage_glossary` và `assess_machine`, nhưng ui 5.0.0 không còn nối workflow thuật ngữ (`ui/src/main.tsx`, U-007a) và chỉ gọi kiểm tra máy ngầm khi kết nối (`ui/src/screens/use_app_startup.ts`); không có màn hình thuật ngữ hay kiểm tra máy. Điểm giao tiếp vẫn mở ở engine.
