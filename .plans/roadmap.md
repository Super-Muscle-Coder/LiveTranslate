# Roadmap — Live Translate

Phiên bản 1.4 · 26/10/2026 · Orchestrator · Chính thức. Sửa khi một cổng đổi, một phiên đổi phạm vi, hoặc hợp đồng đổi phiên bản.

> **Thay đổi 1.1 (22/10, chủ dự án ủy quyền Orchestrator quyết định):** tách Cổng chặng 0 thành **0a (kỹ thuật)** và **0b (mô hình)**. Code engine bắt đầu ngay sau 0a với bộ mô hình tạm (Zipformer-vi, envit5, Parakeet, Silero VAD) vì mô hình là dữ liệu của gói, không phải code (quy ước 5); nếu O-3 đổi mô hình thì chỉ dựng lại gói (B-001), không sửa engine. Thêm S-003 (công cụ thu dữ liệu), O-5 (kịch bản dữ liệu thử), O-6 (khung vận hành song song); D-1 chia D-1a (đủ cho S-002) và D-1b (bổ sung trước chặng 3).

> **Thay đổi 1.2 (23/10, chủ dự án ủy quyền):** soạn trước plan và prompt cho cả chặng 1 trong lúc chờ D-1a (thu 25/10), chia thành **ba đợt song song engine ∥ bench** (mục "Lịch các đợt"); plan viết trước có trạng thái "chính thức, rà lại sau audit phiên trước" — ngoại lệ có chủ đích với quy tắc "phụ thuộc là điều kiện để viết plan". Hợp đồng lên **1.1.0** (mở rộng: bố cục tệp gói `pack_file_layouts`, `ct2_options`, định dạng `glossary_file`, `recognition_failure` + `translate_live.on_recognition_failure`; `validate_dataset` coi người nói ở cả hai phần là cảnh báo).

> **Thay đổi 1.3 (25/10):** đợt 6 xong. Đợt 7 là U-003 ∥ S-002. Phần B-004 dời sang đợt 8, vì đo độ trễ tới màn hình cần hợp đồng 1.2.0 cho phép bench chạy engine web cùng một giao diện thật (backlog mục 18). Orchestrator soạn 1.2.0 (O-7) trong lúc đợt 7 chạy.

> **Thay đổi 1.6 (31/10, chủ dự án quyết định):** (1) bỏ D-1b người nói thứ hai (không có người hợp tác): chỉ một giọng, thu thêm cùng giọng trong nhiều điều kiện micro/xa/ồn; kết luận O-3 và bài đo cuối ghi rõ giới hạn một người nói. (2) Máy thử là máy công ty, chỉ rảnh ngoài giờ hành chính, không cài được Python/thư viện → thêm **P-001a** (bản `.exe` web-mode chạy thử, kéo từ P-001 lên sớm); máy thử dùng phát lại tệp (`engine replay`) cho phần đo, micro thật chỉ cho phép kiểm cuối. Thứ tự: O-3 và hợp đồng 1.3.0 → đợt 12 → P-001a → thử trên máy công ty → B-005.
> **Thay đổi 1.7 (31/10, chủ dự án quyết định):** bỏ Cổng chặng 2 dạng kịch bản đo trên máy thử. Máy thử là máy người dùng thật (người ngành IT, tự nguyện dùng thử): ta giao bản cài/zip, họ dùng tự do, lỗi phát sinh thì ghi nhận và sửa; không thu số đo theo kịch bản. Kiểm tay trước khi giao rút còn `manual_checks_dev.md` (bản tinh gọn). Ngưỡng Bảng 7.2 trên máy tối thiểu thật ghi là **chưa kiểm**, không ghi đạt.
> **Thay đổi 1.8 (31/10, chủ dự án chốt):** **ưu tiên bộ cài exe** (người dùng lạ thích cài bằng exe hơn zip; không mua chứng chỉ ký số, máy thử do ITM cài nên chấp nhận cảnh báo SmartScreen). Thứ tự mới: **E-010** (chế độ `desktop`, không cmd) ∥ **P-001b** (đợt 15) → **U-005** ∥ **P-002** (bộ cài Inno Setup) ∥ E-009g (đợt 16) → giao máy thử. E-010/P-002 không còn chờ "Cổng chặng 3"; U-006 (chuốt UI) xuống sau khi bộ cài chạy. Zip chỉ còn là bản nội bộ.
> **Thay đổi 1.5 (30/10):** đợt 8 xong và audit (E-009b Đạt, U-004 Đạt, B-004 Đạt, tích hợp **Đạt có điều kiện**: C1 `.gitignore` 1.2 + 5 tệp mã chưa từng vào git, làm ngay; C2 phép đo máy không ổn định, làm trước Cổng chặng 2). Thêm **E-009c** (đo máy bền, F1-F2 của E-009b) và **U-006** (chuốt UI/UX theo góp ý chủ dự án 30/10). Chủ dự án chốt 30/10: **giao diện đóng băng** tới khi chức năng cốt lõi xong (Cổng chặng 3); U-006 là việc cuối trước chặng 4. D-1a đủ manifest: S-002 mở được.

> **Thay đổi 1.4 (26/10, chủ dự án ủy quyền):** O-7 xong bản nháp hợp đồng **1.2.0** (`.plans/contract_1_2/`, chờ duyệt). Đợt 8 thành **ba làn: E-009b ∥ U-004 ∥ B-004**, vì 1.2.0 đổi đối chiếu hợp đồng của cả engine, ui và bench (thiếu một layer thì layer đó đỏ suốt đợt). Phiên engine của đợt 8 mang mã **E-009b** (E-010 vẫn là chế độ desktop ở chặng 4). 1.2.0 chỉ chép vào `.contracts/` sau khi chủ dự án duyệt **và** đợt 7 đã commit.

Căn cứ: hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0 (đã duyệt, đã khóa); lịch 11 tuần ở Bảng 2.1 tài liệu 03 (bản 1.1). **Thứ tự lớn: chuỗi xử lý → ứng dụng web chạy trên trình duyệt → độ bền → đóng gói thành ứng dụng và phát hành sau cùng.**

## Quy tắc đọc roadmap

- Mỗi phiên = một coding agent, một layer, một plan (`.plans/<layer>/session<NNN>_plan.md`) và một prompt mở đầu. Sau mỗi phiên Orchestrator audit (tự chạy lại phép đo ít nhất 3 lần) rồi mới viết plan phiên kế.
- Cột "Phụ thuộc" là điều kiện để **viết** plan phiên đó, không chỉ để chạy.
- Cổng là điều kiện cứng để sang chặng sau. Chưa đạt thì không sang, trừ khi chủ dự án quyết định cắt theo danh sách cắt ở cuối tệp.
- Hai phiên chỉ chạy song song khi ghi vào hai thư mục khác nhau, không phụ thuộc nhau và không phiên nào cần máy yên để đo; mặc định chạy tuần tự. Từ E-002 trở đi, chạy song song theo khung O-6.
- Mã phiên: `S` khảo sát (`scripts/`), `E` engine, `B` bench, `U` ui, `P` đóng gói, `O` việc của Orchestrator, `D` việc của chủ dự án.

## Chặng 0 — Thiết kế và khảo sát (tuần 1-2)

| Mã | Việc | Layer | Phụ thuộc | Trạng thái |
|---|---|---|---|---|
| O-1 | Tài liệu 01-04, hợp đồng, CLAUDE.md, roadmap | Orchestrator | — | Xong (20/10) |
| O-2 | Hợp đồng 1.0.0 duyệt và khóa | Chủ dự án + Orchestrator | O-1 | Xong (20/10) |
| D-0 | Đổi `Backend/` thành `engine/`; bổ sung `.gitignore` | Chủ dự án + Orchestrator | — | Xong (21/10): `engine/` và `.reviews/*/engine` đã đổi tên; `.gitignore` 1.1; `.venv/` đã gỡ khỏi git và lịch sử GitHub; di sản GPU đã dọn |
| S-001 | Khảo sát phần 1: nạp và chạy thử mô hình mặc định và thay thế, đo tốc độ, bộ nhớ, thời gian nạp, chạy đồng thời; bản chụp giấy phép gốc | `scripts/survey` | CLAUDE.md, plan S-001 | Agent xong 20/10; audit bản cuối 21/10: **Đạt có điều kiện** (giấy phép Zipformer-vi, envit5: chấp nhận theo thẻ model card, 22/10) |
| S-001b-1 | Khảo sát 1b-1: công cụ thời gian CPU (`cpu_over_wall`), kiểm tùy chọn tắt chờ bận, quét luồng nhận dạng trên 5 bộ nhân giả lập (Zipformer-vi rồi Parakeet) | `scripts/survey` | S-001 audit xong (đạt 21/10) | Xong 21/10; audit nhẹ đạt (`audit_lite_s001b_part1.md`) |
| S-001b-2 | Khảo sát 1b-2: quét luồng dịch envit5 (vi-en) và biến thể tắt chờ bận | `scripts/survey` | S-001b-1 xong + audit nhẹ (đạt) | Xong 21/10; audit nhẹ đạt (`audit_lite_s001b_part2.md`) |
| S-001b-3 | Khảo sát 1b-3: đo đồng thời ASR + MT, báo cáo, bảng "đề xuất quy tắc chia luồng" cho Configs của engine | `scripts/survey` | S-001b-2 xong + audit nhẹ (đạt) | Xong 21/10; audit cuối 22/10: Đạt có điều kiện (`audit_scripts_s001b.md`) |
| O-5 | Soạn kịch bản dữ liệu thử: 100 câu tiếng Việt, 100 câu tiếng Anh nhiều thể loại, 50 thuật ngữ nằm trong câu, bản dịch tham chiếu; chủ dự án đọc duyệt và sửa | Orchestrator + chủ dự án | Kế hoạch D-1 | Xong 22/10: 200 câu, 50 thuật ngữ; chủ dự án duyệt toàn bộ 16:09 (`.plans/owner/d001_script.jsonl`) |
| S-003 | Công cụ thu dữ liệu thử: đọc kịch bản, thu từng câu theo người nói, nghe lại, ghi lại câu thực nói, dựng `dataset_manifest`; chế độ thu im lặng/nhiễu; chặn thu khi chưa có phiếu đồng ý | `scripts/dataset_tools` | Kế hoạch D-1 | Xong 22/10, audit Đạt có điều kiện (`audit_scripts_session005.md`: micro phải thu được tiếng khi nói) |
| S-004 | Công cụ thu: chia phần kiểm tra theo câu (`split-sentences`, `build-manifest --split-file`), chọn tập con câu cho các bộ thử khó (`pick-stress`), nhãn điều kiện đọc (`record --condition`); một người nói nhiều bộ | `scripts/dataset_tools` | S-003 audit, quyết định D-1 mục 11 | Xong 23/10, audit Đạt (`audit_scripts_session006.md`); mã ghi vào cây cục bộ, chờ chủ dự án commit `CAC:` |
| D-1a | Thu phần đủ cho S-002: câu theo kịch bản (một người nói, nhiều sắc thái; quyết định 22/10, xem kế hoạch D-1 mục 11), thuật ngữ, im lặng và nhiễu, hai đoạn hiệu chuẩn (kế hoạch `.plans/owner/d001_data_collection.md`) | Chủ dự án | O-5, S-003, S-004, `level-check` đạt | **Đang thu (25/10):** `ds-clean` 200 câu, `ds-terms` 50, `ds-calibration` 2 xong và Orchestrator đã kiểm hình dạng (`validate_dataset` ok). Micro laptop, ngồi cách 30 cm, âm lượng thu 85%. Còn 6 bộ thử khó, `ds-silence`, và hai đoạn hiệu chuẩn của engine (`cal_vi.wav`/`cal_en.wav`, 16 kHz) |
| D-1b | Thu phần bổ sung: micro khác nhau, lời nói tự nhiên 30 phút có bản chép | Chủ dự án | D-1a | Chờ (trước chặng 3) |
| S-002 | Khảo sát phần 2: chất lượng (WER, chrF++, COMET) trên dữ liệu thật (phần chọn lựa), tốc độ trên máy thử nếu có | `scripts/survey` | S-001 audit xong, D-1a; máy thử nếu có (không thì giả lập, ghi rõ) | **Plan và prompt xong 23/10**, bổ sung 25/10 (`.plans/scripts/session007_plan.md`); **đợt 7** ∥ U-003, mở khi các bộ thử khó có manifest |
| O-3 | Chốt mô hình mặc định từng mức máy theo quy tắc 7.1; ghi quyết định; sửa tài liệu 02 (Bảng 4.2, bảng chia luồng theo R1-R6) | Orchestrator + chủ dự án | S-001, S-001b, S-002 | — |
| O-6 | Khung vận hành song song: `.plans/ownership.md`, `.plans/lanes.md`, `check_scope.py`, khung plan/prompt/audit bản 2, mục "Vận hành song song" trong CLAUDE.md | Orchestrator | — | Xong 23/10 (`lanes.md`, `lanes.toml`, `ownership.md`, `check_scope.py`, khung v2, CLAUDE.md mục 4b) |

**Cổng chặng 0a (kỹ thuật) — đạt 22/10:** hợp đồng đã duyệt; quy tắc chia luồng CPU có số đo (S-001b, R1-R6 ở `audit_scripts_s001b.md` mục 5); giấy phép thành phần mặc định đã xử lý (chấp nhận theo thẻ model card, tài liệu 04 Phần 5 số 13). Mở: E-001..E-006, B-001 với bộ mô hình tạm.

**Cổng chặng 0b (mô hình):** O-3 đã chốt mô hình mặc định từng mức máy. Là điều kiện cho kết luận của B-002/B-003 và cho Cổng chặng 1; không chặn việc viết code engine.

## Chặng 1 — Chuỗi xử lý, chạy không giao diện (tuần 3-5)

Engine chạy ở chế độ `cli`; bench đo bằng phát lại. Số luồng mặc định (`session_tuning`) đặt trong Configs theo R1-R6 (audit S-001b mục 5) cho tới khi E-008 hiệu chuẩn theo máy; R1-R6 đo ở tải bão hòa nên E-006 phải đo lại ở nhịp thời gian thực trước khi nới.

| Mã | Việc | Layer | Phụ thuộc |
|---|---|---|---|
| E-001 | Khung engine: Main (chế độ `cli` trước), `prepare_runtime`, cấu hình, kiểm tra cấm PyTorch, môi trường ảo sạch, khung kiểm thử | engine | Cổng 0a (đạt 22/10) — **xong 22/10, audit Đạt** (`audit_engine_session001.md`; F1-F2 sang E-002, F3 sang B-001) |
| E-002 | (song song với E-003 theo O-6) `manage_packs`: đọc `pack_manifest`, kiểm SHA-256, nhập zip nguyên tử (đường dẫn và nội dung tải lên), gỡ, chọn đường dịch kể cả chế độ chỉ phụ đề; lệnh `engine import-pack`; kèm F1-F2 của E-001 | engine | E-001 — **xong 23/10, audit Đạt có điều kiện** (`audit_engine_session002.md`), điều kiện đóng ở E-002b |
| E-002b | Sửa F1 (gói đã gỡ sống lại) và F2 (zip có mục thư mục) của `manage_packs`; test khóa phép cắn sống sót (symlink, casefold, xả hàng đợi khi mất thiết bị) | engine | E-002, E-003 — **xong 23/10, audit Đạt** (`audit_engine_session002b.md`); F1-F2 đóng |
| B-001 | Khung bench; `build_pack` tạo gói đúng `pack_manifest` từ bộ mô hình tạm (dựng lại sau O-3 nếu đổi) | bench | E-002 — **xong 23/10, audit Đạt** (`audit_bench_session001.md`); bốn gói tạm ở `E:\LiveTranslate_models\packs` |
| E-003 | (song song với E-002 theo O-6) `capture_audio` (micro và tệp) + `inspect_audio_input` + thư viện chạy `sounddevice`/`soxr`/`numpy` | engine | E-001 — **xong 23/10, audit Đạt** (`audit_engine_session003.md`; tích hợp: `audit_engine_integration_e002_e003.md`) |
| E-004 | `recognize_speech`: VAD, nhận dạng, chữ tạm, chốt câu, dấu câu | engine | E-002, E-003 (gói dựng từ mô hình gốc trong test, không chờ B-001) — **xong 23/10, audit Đạt** (`audit_engine_session004.md`; tích hợp `audit_engine_integration_wave1.md`) |
| E-005 | `translate_text` + `manage_glossary` | engine | E-002, gói `mt-envit5` từ B-001 — **xong và audit Đạt 23/10** (`session005_plan.md`, `audit_engine_session005.md`), đợt 2 ∥ B-002 |
| E-006 | `translate_live` (phiên tệp, `engine replay`) + `publish_subtitles` ở mức trong tiến trình | engine | E-003..E-005 — **xong và audit Đạt 23/10** (`session006_plan.md`, `audit_engine_session006.md`), đợt 3 ∥ B-003 |
| B-002 | `validate_dataset`, `run_replay` | bench | B-001 (kiểm `run_replay` bằng engine giả; với engine thật sau E-006, với dữ liệu thật sau D-1a) — **xong và audit Đạt 23/10** (`.plans/bench/session002_plan.md`, `audit_bench_session002.md`), đợt 2 ∥ E-005 |
| B-003 | `score_run`, `summarize_runs` | bench | B-002 — **xong và audit Đạt 23/10** (`.plans/bench/session003_plan.md`, `audit_bench_session003.md`), đợt 3 ∥ E-006 |
| B-003b | Sửa sau audit B-003: `run_manifest.engine_version` cắt ở `;` (lỗi ranh giới do plan B-002), test khóa COMET chỉ CPU, cảnh báo "không rõ người nói" | bench | B-003 — **xong và audit Đạt 24/10** (`.plans/bench/session003b_plan.md`, `audit_bench_session003b.md`); đã xong trước khi đo bench thật trên `ds-clean` |
| P-000 | Dựng thử PyInstaller một lần (spike, không phải sản phẩm): biết sớm thư viện native nào khó đóng gói; ghi kết quả, không giữ code | (đóng gói) | E-006 — **plan và prompt xong 23/10** (`.plans/packaging/p000_plan.md`) |

**Cổng chặng 1:** Cổng 0b đạt; chạy đầu-cuối bằng phát lại trên máy mức tối thiểu; thời gian chốt câu gốc và thời gian dịch (đo trong engine, bench tính) đạt ngưỡng mức tối thiểu ở Bảng 7.2 tài liệu 02; kết quả P-000 đã ghi.

## Chặng 2 — Ứng dụng web (tuần 6-7)

Engine chạy ở chế độ `web`: máy chủ cục bộ, mở trình duyệt. Giao diện theo iWCA (giai đoạn I1 làm một lần ở đầu chặng).

| Mã | Việc | Layer | Phụ thuộc |
|---|---|---|---|
| E-007a | Main chế độ `web`: máy chủ cục bộ (FastAPI/uvicorn, 127.0.0.1, cổng, token, kiểm Host/Origin/Sec-Fetch-Site), trang tĩnh, mở trình duyệt, tắt êm; 15 điểm HTTP của `translate_live`, `manage_packs` (kể cả tải lên), `manage_glossary`, `inspect_audio_input`; workflow `manage_settings`; khóa hai test còn thiếu của E-006 (C5, C6) | engine | E-006 — **xong 24/10, audit Đạt** (`audit_engine_session007.md`: làn 610 ×3, cả bộ 1348 + 20 ×3; máy chủ thật và Chromium thật thăm dò; 28/33 phép cắn, 5 sống đã phân loại) |
| E-007b | `publish_subtitles` qua mạng: `WS /ws/subtitles`, `WS-MSG render_ack`, `POST /clock/probe`; nhiều giao diện (`client_id`), nối lại bằng `last_seq`; đo khóa toàn cục (F4) | engine | E-007a — **xong 24/10, audit Đạt** (`audit_engine_session008.md`: làn 768 ×3, cả bộ 1475 + 21 ×3; WS thật + Chromium thật; 22/26 phép cắn bị bắt, 4 sống đã phân loại; F1 README hỏng, F2 test nén → E-008) |
| U-001 | iWCA I1-I2: phân rã giao diện, khung layer ui, kết nối engine (token và địa chỉ API từ **fragment** `#api=…&token=…` của URL rồi xóa bằng `history.replaceState`, phiên hiện hành, WebSocket) | ui | E-007a (HTTP, token); E-007b (WebSocket). Phần khung và phân rã có thể mở sau E-007a; màn hình phụ đề thật cần E-007b và E-008 (hồ sơ máy: tới lúc đó `POST /session/start` trả 503) | E-007a, E-007b — **xong 24/10, audit Đạt** (`audit_ui_session001.md`: `npm run check` ×3, 166 test; 13/15 phép cắn bị bắt; F1-F3 nhẹ → U-002) |
| U-002 | Màn hình phụ đề (một giao diện và giao diện chỉ phụ đề cho màn hình phụ/lớp phủ), chọn micro, chọn chiều kể cả chỉ phụ đề | ui | U-001 — **xong 25/10, audit Đạt** (`audit_ui_session002.md`: `npm run check` ×3, 507 test; 15/18 phép cắn của Orchestrator bị bắt (3 phép sống → U-003 D1-D3); phần micro trên Windows chờ đoạn hiệu chuẩn) |
| U-003 | Màn hình gói ngôn ngữ (tải zip lên, gỡ, giấy phép), cài đặt, thuật ngữ | ui | U-001 — **plan và prompt xong 25/10** (`.plans/ui/session003_plan.md`), đợt 7 ∥ S-002 — **xong 26/10, audit Đạt** (`audit_ui_session003.md`: 785 test ×3; 22/22 phép cắn; chạy thật trong Chromium với hộp chọn tệp thật; F1 phía engine: gỡ được gói đang dùng → 1.2.0 mục 20, E-009b A11) |
| O-7 | Hợp đồng 1.2.0: quyết 19 mục backlog (phát lại có giao diện thật, `session_stopped`, mã đóng WebSocket, dải cỡ chữ, `glossary_enabled`, 422 khi kiểm tra máy, `diagnostics_exported`…) | Orchestrator + chủ dự án | Đợt 6 audit | **Bản nháp xong 26/10** (`.plans/contract_1_2/`: hai YAML, `decisions.md`, `check_contract.py` thêm một luật); `check_contract` 0 lỗi, 57 điểm, 102 kiểu (mục 20, 21 thêm sau audit U-003); **chủ dự án duyệt 26/10 13:06, đã kích hoạt** (`.contracts/` 1.2.0) |
| B-004 | `bench run-ui`: gọi `engine replay-web`, mở giao diện chỉ phụ đề bằng Edge tự động (Playwright), độ trễ theo mốc `ui_rendered` của đúng một giao diện; `unassigned_segments`, `finalize_decode_ms` | bench | U-002; hợp đồng 1.2.0 — **xong 27/10, audit Đạt 30/10** (`audit_bench_session004.md`: 606 + 12 ×3; 11/13 phép cắn; Bảng U tự tính trùng bench trên Edge/Windows và Chromium/Linux) |

**Cổng chặng 2:** chạy đầu-cuối với micro thật qua trình duyệt trên máy mức tối thiểu; ba đại lượng độ trễ (tới lúc giao diện vẽ) đạt ngưỡng mức tối thiểu; phép kiểm tra W1-W4 ở Bảng 6.1 tài liệu 03 đạt.

## Chặng 3 — Độ bền, vẫn ở chế độ web (tuần 8-9)

| Mã | Việc | Layer | Phụ thuộc |
|---|---|---|---|
| E-008 | `inspect_hardware` + `assess_machine` (hiệu chuẩn, chọn mức, lời khuyên RAM) + `translate_live.run_calibration` | engine | E-007 | E-007 — **xong 24/10, audit Đạt có điều kiện** (`audit_engine_session009.md`: làn 1080 ×1, cả bộ 1703 + 25 ×3; 26/27 phép cắn; điều kiện C1: gộp số đo hiệu chuẩn theo p95 → E-009); tích hợp đợt 5 **Đạt** (`audit_engine_integration_wave5.md`: phiên thật qua giao diện thật trong Chromium, 23 khung = 23 `ui_rendered`) |
| E-009 | Lỗi micro và cắm rút (thông báo, tự thu lại), `export_diagnostics` (tải về) | engine | E-008 — **xong 25/10, audit Đạt** (`audit_engine_session010.md`: cả bộ 1852 + 27; 19/22 phép cắn; C1 của E-008 đóng: gộp bằng giá trị lớn nhất, kiểm trên mô hình thật); tích hợp đợt 6 **Đạt** (`audit_engine_integration_wave6.md`: hai thẻ trong Chromium thật, 23/23 `ui_rendered` mỗi thẻ, ack sau khi vẽ 22-51 ms) |
| E-009b | Engine lên hợp đồng 1.2.0 (`glossary_enabled`, 422 khi kiểm tra máy, `diagnostics_exported`, `session_stopped`, mã đóng và dải cỡ chữ từ `shared_values`, lọc danh sách micro, test khóa ý nghĩa `detail`); lệnh `engine replay-web` (cho B-004); dọn F1-F3, N3 của audit E-009 (đoạn hiệu chuẩn nhận mọi tần số) | engine | E-009, hợp đồng 1.2.0 — **xong 27/10, audit Đạt 30/10** (`audit_engine_session011.md`: 2021 + 34 ×3 trên Linux, e2e mô hình thật 21/21, 17/18 phép cắn, 1 tương đương; tích hợp `audit_engine_integration_wave8.md` **Đạt có điều kiện**) |
| E-009c | Phép đo máy bền (R2 của audit tích hợp đợt 8: thí nghiệm điều tiết năng lượng, số luồng, gộp p95 trên ≥ 20 mẫu); F1 (test assess trên Linux), F2 (403/1013) của E-009b | engine | Đợt 8 commit — **plan và prompt xong 30/10** (`.plans/engine/session012_plan.md`), đợt 9; điều kiện C2, trước Cổng chặng 2 |
| E-009d | Engine không bị Windows hạ tốc độ khi cửa sổ bị che (R2 tái hiện bằng tay 30/10: cmd bị che → nhận dạng en chậm 4-5 lần, `below_minimum`): dựng điều kiện thật (Windows Terminal, console cổ điển, bị che/thu nhỏ), thử M1-M3 theo bảng chốt sẵn, `process_qos`, xác nhận bằng phiên thật, đánh giá lại phép gộp (G2 → G0/G1 nếu đủ) | engine | E-009c (Đạt có điều kiện) — **plan và prompt xong 30/10** (`.plans/engine/session013_plan.md`), đợt 10 — **xong 30/10, audit Đạt (dừng đúng plan)** (`audit_engine_session013.md`: Pha A không tái hiện; chủ dự án tái hiện bằng tay: cmd bị che → chậm 6/7; tắt điều tiết bằng script `apply_m1.py` → 3/3 nhanh) |
| E-009e | `process_qos`: engine tự tắt điều tiết thực thi của chính nó lúc khởi động (M1), kèm test, 7 phép cắn; chủ dự án xác nhận tay cmd bị che | engine | E-009d — **Xong 30/10, audit Đạt** (`audit_engine_session014.md`); thử tay 8/8 `recommended`; chờ commit |
| U-004 | Màn hình kiểm tra máy, chẩn đoán, thông báo lỗi dễ hiểu, hướng dẫn quyền micro của Windows; ui lên hợp đồng 1.2.0 (`session_stopped`, mã đóng WebSocket, dải cỡ chữ, `glossary_enabled`) | ui | E-008, E-009, hợp đồng 1.2.0 — **plan và prompt xong 26/10** (`.plans/ui/session004_plan.md`; rà lại sau audit U-003), đợt 8 — **xong 27/10, audit Đạt 30/10** (`audit_ui_session004.md`: 944 ×3, 13/14 phép cắn, chạy thật trong Chromium với engine thật) |
| U-006 | Chuốt UI/UX trước khi đóng gói: bố cục co giãn, hai tầng thông tin, câu lỗi nói rõ thiếu gì (`.plans/ui_ux_polish_backlog.md`) | ui | **Cổng chặng 3** (chủ dự án chốt 30/10: việc cuối cùng trước chặng 4; tới lúc đó giao diện giữ nguyên, chỉ sửa khi một phiên chức năng bắt buộc); chủ dự án đánh dấu màn hình — **chưa soạn plan** Tiền đề (chốt 31/10): nâng hợp đồng gộp mục 22-24 backlog (chú thích) và sửa hằng số phiên bản của ui |
| B-005 | Chạy liên tục 3 giờ, bài thử im lặng và nhiễu, bài thử hai thanh RAM | bench | **31/10, chủ dự án quyết:** **phần 3 giờ XONG 31/10, audit Đạt** (`audit_b005_soak_run.md`: p95 ×1,05, RSS ×1,04, 0 chunk mất); còn lại: bài thử nhiễu, hai thanh RAM, 3 giờ ở chế độ web hai chiều (tùy chọn). Phần 3 giờ chạy trên máy phát triển, giới hạn 4 nhân giả lập (máy công ty: chưa kiểm, rủi ro chấp nhận); cách A, không đổi hợp đồng: công cụ S-007 dựng bộ dữ liệu dài và phân tích đầu/cuối phiên; chủ dự án chạy lượt 3 giờ sau S-007. Bộ nhớ đỉnh đo tay 31/10: 1894 MB (< 2048), giữ chỗ 4094 MB; E-009g chưa mở. U-004 Nhắc: `asr_rtf` có hai nghĩa (engine = tải CPU/giây âm thanh ~0,75; bench `asr_rtf_median` = giải mã câu chốt/độ dài câu ~0,04); plan B-005 phải nêu rõ dùng cái nào. Nếu B-005 đổi hình dạng hợp đồng → 1.3.0, gộp mục 22-24 |

**Cổng chặng 3:** phép kiểm tra 5-8, 11, 12 ở Bảng 6.1 tài liệu 03 đạt ở chế độ web; chạy liên tục 3 giờ đạt.

## Chặng 4 — Đóng gói thành ứng dụng và phát hành (tuần 10-11, sau cùng)

| Mã | Việc | Layer | Phụ thuộc |
|---|---|---|---|
| E-010 | Main chế độ `desktop`: cửa sổ pywebview, `native_dialogs`, khóa điều hướng, chuyển sang chế độ web khi thiếu WebView2, một bản chạy cùng lúc | engine | **Ưu tiên 1 (31/10)**; plan `.plans/engine/session016_plan.md` soạn 31/10 (đợt 15) |
| U-005 | Dùng `native_dialogs` khi có (chọn tệp, nơi lưu, mở trang quyền micro) | ui | E-010; đợt 16 (chưa soạn plan) |
| P-001a | **Bản chạy thử trên máy thật, kéo lên sớm (chủ dự án quyết 31/10):** PyInstaller onedir chế độ `web` từ môi trường ảo sạch, giao diện đã biên dịch đi kèm, chạy bấm đúp, không cài đặt; sửa nhỏ ở engine để chạy khi đóng băng (`sys.frozen`, đường dẫn `ui\dist`, gốc dữ liệu); dùng cho Cổng chặng 2/3 trên máy công ty (máy admin, cấp quyền `.exe`). Không `--onefile`, không UPX. P-001 sau này chỉ thêm chế độ `desktop` | engine + (đóng gói) | E-009e xong — **xong 31/10, audit Đạt** (`audit_packaging_p001a.md`): zip 59 MB, kiểm khói 18/18 hai nơi. Trước khi mang đi: commit rồi dựng lại từ cây sạch (F2). Phát hiện F1 (dịch hỏng khi thư mục dữ liệu có dấu) → E-009f |
| E-009f | Sửa F1 của audit P-001a: `translate_text` nạp SentencePiece bằng `model_proto` (bytes) thay cho đường dẫn, vì `sentencepiece 0.2.2` không mở được đường dẫn không ASCII trên Windows (tài khoản có dấu không dịch được, Bảng 6.1 số 2); test cả chuỗi với `data_root` có dấu trên Windows | engine | P-001a — **xong 31/10, audit Đạt** (`audit_engine_session015.md`): e2e dưới đường dẫn có dấu; F1 thấp (test in tiếng Việt trên console cp1258) |
| S-005 | Công cụ `scripts/log_tools/latency_from_log.py` (chỉ thư viện chuẩn): ba đại lượng độ trễ tới lúc giao diện vẽ từ nhật ký engine mang về từ máy thử; thuật toán chép từ bench `score_run`, phải khớp bench trên dữ liệu B-004 (≤ 1 ms) | `scripts/log_tools` | P-001a — **xong 31/10, audit Đạt** (`audit_scripts_session008.md`): trùng bảng bench B-004; ở máy thử ≥ 20 câu mỗi phiên, ghi tay chiều dịch |
| S-006 | Chẩn đoán WER tiếng Anh (O-3 Q1 = (a)): Parakeet trên LibriSpeech test-clean (OpenSLR SLR12, CC BY 4.0) đúng cách S-002; phần lỗi do dạng rút gọn trên D-1a. Quy tắc chốt trước: test-clean ≤ 3% thì 14,2% do giọng/điều kiện | `scripts/survey` | O-3 — **xong 31/10, audit Đạt** (`audit_scripts_session009.md`): test-clean 1,93 % (công bố 1,69 %); dạng rút gọn −1,2 điểm; 14,2 % do dữ liệu D-1a, không do chuỗi chấm |
| E-009g | Bộ nhớ engine: đỉnh RAM đo tay 31/10 là 1894 MB (< 2048, dư ~7%), giữ chỗ (commit) 4094 MB. Không bắt buộc; ưu tiên thấp, trước P-002: tìm phần giữ chỗ (onnxruntime/CTranslate2) và giảm nếu được; xem lại sau B-005 | engine | Số đo 31/10 xong — **plan 017 soạn 31/10, dời sang đợt 16**: đo từng mốc vòng đời, quy trách nhiệm private/commit, giảm chỉ nếu an toàn; "giải thích, không đổi" là kết quả hợp lệ |
| P-001b | Làm chắc script dựng (F3 `--clean` an toàn, F4 giữ lịch sử BUILD_INFO theo tên zip + `index.jsonl`, F5 PATH tối thiểu + nguồn DLL VC++ từ `COLLECT-00.toc`, N3 `npm run build` trong script). Không N2 (chờ quyết định) | packaging | Plan `.plans/packaging/p001b_plan.md` soạn 31/10 (đợt 15) |
| S-007 | Công cụ cho B-005 ở `scripts/soak/` (chỉ thư viện chuẩn): dựng bộ dữ liệu dài từ đoạn `selection` tiếng Việt (lặp N lần, chép nguyên âm thanh, không phần `test`) và `replay_order` mức tối thiểu 4 nhân; phân tích đầu/cuối phiên theo quy tắc chốt trước R1-R4 (Bảng 6.1 số 11); chạy thử ngắn | `scripts/soak` | Đợt 13 — **xong 31/10, audit Đạt** (`audit_scripts_session010.md`); lượt 3 giờ B-005 do chủ dự án chạy (đang chạy/chờ kết quả) |
| P-001 | PyInstaller onedir từ môi trường ảo sạch; DLL Visual C++ cạnh tệp chạy; bản zip chạy trực tiếp | (đóng gói) | E-010 |
| P-002 | Inno Setup cài theo người dùng (không admin, không ký số); `engine.spec` ẩn import pywebview + tệp chạy cửa sổ `console=False`; WebView2 độc lập hoặc kiểm và cài lại; `THIRD_PARTY_NOTICES`; gỡ cài đặt (hỏi giữ hay xóa `data`); README ngắn cho người dùng lạ | (đóng gói) | E-010, P-001b; **ưu tiên 1**, đợt 16 (chưa soạn plan) |
| O-4 | Đo chất lượng cuối trên phần kiểm tra (40%, dùng một lần); tài liệu cài đặt có hình; điền Phần 9 tài liệu 03; danh sách phát hành Bảng 8.1 | Orchestrator + chủ dự án | P-002 |

**Cổng chặng 4 (phát hành 1.0.0):** phép kiểm tra 1-4, 9, 10 đạt trên Windows 10 và 11 sạch; phép kiểm tra 5, 6, 11 chạy lại ở chế độ ứng dụng; toàn bộ Bảng 8.1 tài liệu 03.

## Lịch các đợt (soạn 23/10)

| Đợt | Phiên song song | Mở khi | Ghi chú |
|---|---|---|---|
| 1 | B-001 ∥ E-004 | Ngay (23/10), sau commit `OAC:` hợp đồng 1.1.0 | E-004 cập nhật `shared_values.toml` (một test hợp đồng đỏ tới lúc đó) |
| 2 | E-005 ∥ B-002 | Đợt 1 audit + commit | **Xong 23/10, cả hai Đạt** (audit tích hợp Đạt). E-005 dùng gói `mt-envit5` của B-001 |
| 3 | E-006 ∥ B-003 | Đợt 2 audit + commit; Orchestrator rà lại plan E-006 (**đã rà 23/10, không đổi**) | **Xong 23/10, audit Đạt cả hai + tích hợp** (`audit_engine_integration_wave3.md`). `engine replay` chạy đầu-cuối; chuỗi bench → engine thật chạy lần đầu |
| — | D-1a (chủ dự án) | `level-check` đạt; 25/10 | Song song với đợt 2/3 (không cần máy yên) |
| 3b | B-003b (~1 giờ) ∥ E-007a (~6-8 giờ) | Đợt 3 commit | `--lanes-file .plans\lanes\wave3b.toml` (hai làn; chụp snapshot một lần). **P-000 nên chạy sau E-007a** để bản dựng thử gom luôn FastAPI/uvicorn/pydantic-core và bước `--mode web` (Orchestrator thêm hai dòng vào plan P-000 sau audit E-007a); S-002 không phụ thuộc, chạy khi D-1a có manifest |
| 4a | E-007b (một làn, ~5-6 giờ) | E-007a commit | `--lanes-file .plans\lanes\wave4a.toml` (một làn). Có thể chạy cùng lúc với S-002/P-000 vì ba phiên ghi vùng khác nhau (E-007b ghi `engine/`; S-002/P-000 không) — nhưng P-000 nên chờ E-007b xong để gom luôn `wsproto` |
| 5 | E-008 ∥ U-001 (engine ~6-8 giờ, ui ~4-6 giờ) | Đợt 4a commit | `--lanes-file .plans\lanes\wave5.toml` (hai làn; chụp snapshot một lần). E-008 cần 2 đoạn hiệu chuẩn 10 s (vi, en) của chủ dự án trong `engine\calibration\` (`cal_vi.wav`, `cal_en.wav`) để đo thật; thiếu thì phần đo thật bỏ qua. P-000 chạy được sau đợt 4a |
| 6 | E-009 ∥ U-002 (engine ~4-6 giờ, ui ~5-7 giờ) | Đợt 5 commit | `--lanes-file .plans\lanes\wave6.toml` (hai làn; snapshot một lần). U-002 chạy engine thật (gói thật, micro thật, Edge/Chrome) nhưng không sửa `engine/`; hai phiên tránh đo hiệu chuẩn cùng lúc. **Xong và audit 25/10** |
| 7 | U-003 (ui, ~5-7 giờ) ∥ S-002 (scripts, ~4-6 giờ, mở khi các bộ thử khó của D-1a có manifest) | Đợt 6 commit | `--lanes-file .plans\lanes\wave7.toml` (snapshot một lần trước phiên mở đầu tiên; `results/survey/s002_*` thuộc làn S-002). Cùng lúc: Orchestrator soạn **hợp đồng 1.2.0** (O-7, backlog mục 1-19; chủ dự án duyệt), điều kiện của B-004 và U-004 |
| 8 | **E-009b** (engine, ~7-9 giờ) ∥ **U-004** (ui, ~5-7 giờ) ∥ **B-004** (bench, ~5-7 giờ) | 1.2.0 duyệt **và** đã chép vào `.contracts/` (commit `OAC:`); U-003 commit (S-002 không chặn: làn S-002 có trong `wave8.toml`) | `--lanes-file .plans\lanes\wave8.toml` (snapshot một lần, sau commit `OAC:` của 1.2.0). Có thể mở lệch giờ: E-009b và U-004 trước, B-004 khi máy đỡ bận. Phần chạy thật của U-004 (bước 4-5) và B-004 (Việc 4) cần E-009b xong trước. Orchestrator chạy chuỗi thật engine + giao diện + trình duyệt + bench ở audit tích hợp |
| 9 | **E-009c** (engine, ~5-7 giờ; mở trước, một mình, ~1 giờ máy yên) → rồi **S-002** (scripts, ~4-6 giờ) ∥ **P-000** (đóng gói thử, ~2-4 giờ) | Đợt 8 commit (30/10) | `--lanes-file .plans\lanes\wave9.toml` (snapshot một lần trước khi mở E-009c). S-002 và P-000 mở sau dòng `CỔNG YÊN LẶNG: XONG` của E-009c. Chủ dự án chọn 30/10: kiểm cổng trên máy giả lập (giới hạn nhân) trước, máy phổ thông thật sau cùng. **Xong 30/10:** E-009c Đạt có điều kiện (G2, ~80 s; C1, C2), S-002 Đạt, P-000 Đạt |
| 10 | **E-009d** (engine, ~6-8 giờ, một làn; ~2,5 giờ máy yên và màn hình bị phủ) | Đợt 9 commit; chủ dự án kiểm C2 của E-009c (làm được ngay) | `--lanes-file .plans\lanes\wave10.toml` (snapshot một lần). Chạy một mình. Sau đó: O-3, B-005 (gồm đo `default` nhiều lần rải nhiều giờ), U-006 (thêm "thời gian đo máy") |
| 11 | **E-009e** (engine, ~2-4 giờ, một làn, không cần máy yên) | Đợt 10 commit | `--lanes-file .plans\lanes\wave11.toml` (snapshot một lần). Xong → chủ dự án xác nhận tay (Việc 3 của plan) → Orchestrator audit |
| 12 | **P-001a** (đóng gói + engine `sys.frozen`, ~3-5 giờ, một làn, không cần máy yên) | Đợt 11 commit (xong 31/10); commit plan này | `--lanes-file .plans\lanes\wave12.toml` (snapshot một lần). Xong → Orchestrator audit → chủ dự án mang zip sang máy công ty |
| 13 | **E-009f** (engine, ~2-3 giờ) ∥ **S-005** (scripts/log_tools, ~3-4 giờ) ∥ **S-006** (scripts/survey, ~2-4 giờ) | Đợt 12 commit; commit plan đợt 13 | `--lanes-file .plans\lanes\wave13.toml` (snapshot một lần). E-009f chạy e2e trước, S-006 chạy bước nặng khi chủ dự án gõ `chạy`. Không làn nào đụng bộ nhớ (chờ số đo → E-009g) |
| 14 | **S-007** (scripts/soak, ~2-3 giờ, một làn), sau đó **B-005 lượt 3 giờ** do chủ dự án chạy (máy để yên) | Đợt 13 commit; commit plan đợt 14 | `--lanes-file .plans\lanes\wave14.toml` (snapshot một lần). Không phiên nào khác chạy trong lượt 3 giờ |
| 15 | **E-010** (engine, ~4-6 giờ) ∥ **P-001b** (packaging, ~2-4 giờ) | Đợt 14 commit (xong 31/10); commit plan đợt 15 | `--lanes-file .plans\lanes\wave15.toml` (snapshot một lần). Hai làn rời nhau; P-001b đọc `engine/**` khi dựng nên zip đợt này `dirty_tree: true`, không phải bản giao |
| 16 | **U-005** (ui) ∥ **P-002** (packaging, bộ cài) ∥ **E-009g** (engine, ưu tiên thấp) | Đợt 15 audit và commit | `wave16.toml` (chưa soạn); ba làn rời nhau. Sau đó: giao bản cài cho máy thử; U-006 |
| 4 | S-002 ∥ P-000 | D-1a có manifest; E-006 audit | Cả hai không ghi `engine/`/`bench/`; cả hai ghi `results/` (cấm trong `lanes.toml`) nên đợt này **không** dùng `check_scope.py`: kiểm phạm vi bằng `git status --short` theo danh sách tệp trong plan |
| — | Đo bench thật trên `ds-clean` (`bench run` + `bench summarize`) rồi O-3 | B-003b audit, S-002 audit | Chủ dự án chạy lệnh, Orchestrator đọc số và tự chạy lại |

Mỗi đợt: `git status --short` trống → `check_scope.py --lanes-file .plans\lanes\wave<N>.toml snapshot` → hai cửa sổ, hai prompt → báo cáo → audit từng làn + tích hợp → hai `CAC:` + một `OAC:`.

## Rủi ro lịch cần theo dõi

| Rủi ro | Dấu hiệu | Hành động |
|---|---|---|
| Dữ liệu thử thật chưa có | D-1a chưa xong khi E-006 xong | S-002, B-002 bị chặn; chủ dự án ưu tiên D-1a; công cụ S-003 giảm thời gian thu |
| Dữ liệu D-1a chỉ một giọng | Kết luận O-3 chỉ chắc cho giọng chủ dự án; xếp hạng mô hình có thể đổi với giọng/vùng miền khác | Tách phần theo câu; điều kiện khó báo riêng; D-1b thu ≥ 2 người khác và kiểm lại xếp hạng trước phát hành; mọi báo cáo ghi "một người nói" |
| Quy tắc chia luồng sai ở tải thật | E-006 đo nhịp thời gian thực khác xa R1-R6 | Sửa Configs theo số đo mới, ghi vào audit; không đổi hợp đồng |
| Máy thử chưa có | Chưa có ba máy ở tuần 2 | Giả lập bằng giới hạn nhân, ghi rõ là giả lập; không thay được phép đo trên máy thật trước phát hành |
| Đóng gói dồn cuối nên lỗi lộ muộn | P-000 thấy thư viện native khó gom | Xử lý ngay ở chặng 1; nếu chặng 4 trễ, phát hành bản zip chạy trực tiếp trước, bộ cài sau |
| `translate_live` phình | Plan E-006 hoặc E-008 vượt một phiên | Tách hiệu chuẩn thành workflow riêng (thay đổi mở rộng, mở Điều khoản theo quy trình) |
| Chất lượng tiếng Việt thấp | WER Zipformer vượt 15% | Chuyển PhoWhisper-small theo Bảng 4.2 tài liệu 02 |

## Danh sách cắt khi trễ

Cắt theo thứ tự: (1) gói nhận dạng nhiều ngôn ngữ cho ngôn ngữ thứ ba → (2) chữ tạm trên máy mức tối thiểu → (3) cấu hình riêng mức khuyến nghị → (4) bộ thuật ngữ người dùng nhập (`manage_glossary`) → (5) bộ cài Inno Setup (phát hành bản zip chạy trực tiếp).

**Không được cắt:** chạy được trên máy sạch không cần quyền admin, kiểm tra micro và báo lỗi dễ hiểu, hiệu chuẩn chọn mức máy, màn hình giấy phép và tệp thông báo giấy phép, chạy liên tục 3 giờ, bảo vệ máy chủ cục bộ (token, Host, Origin).
