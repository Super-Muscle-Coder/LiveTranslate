# Plan phiên 020 — engine (E-013: thăm dò "hai làn trong một phiên", chưa viết mã sản phẩm)

Mã trong roadmap: E-013 · Soạn: Orchestrator, 02/11/2026 · Bản 1.0 · Trạng thái: chính thức
Đợt 23, một làn. Ước 4-6 giờ, một phiên. Hợp đồng **1.3.0, không đổi**. **Phiên thăm dò: không sửa mã sản phẩm**, chỉ viết công cụ đo và báo cáo. Kết quả quyết định hợp đồng 1.4.0 (`.plans/v2_scope.md` mục 3).

## Vì sao cần phiên này

Chủ dự án muốn hội thoại mặt đối mặt hai chiều trong một phiên: đổi người nói bằng **một** cú nhấp thay cho Dừng → đổi chiều → Bắt đầu. Orchestrator đề nghị "một phiên, hai làn": một micro, một làn nghe tại một lúc, làn kia tạm dừng nhưng vẫn hoàn tất câu đang dở. Trước khi đổi hợp đồng cần **số đo thật** về những chỗ mã hiện tại cản đường (Orchestrator đã đọc, kiểm lại bằng mắt):

- `translate_live/services.py` `_open`: một `_current`; `_begin` chạy `begin_translation` → `begin_recognition` → `start_capture`. Dừng đi ngược lại (EXP-002): `stop_capture` → `end_recognition` (xả câu cuối) → chờ hàng đợi dịch xả → `end_translation`.
- `recognize_speech/services.py`: **một `_run` một lúc** (`RecognitionConflict` nếu `begin` khi đang chạy); `accept` ném `RecognitionConflict` khi không có run. Mô hình nhận dạng có bộ nhớ đệm `model_cache_max = 2`, khóa gồm `(pack_id, version, files_dir, asr_threads)`; VAD tạo mới mỗi `begin`.
- `translate_text/services.py`: cũng một `_run`; bộ đệm mô hình `model_cache_max = 2`. envit5 là **một gói cho cả hai chiều**.
- `capture_audio/services.py` `_deliver`: chunk bị `chunk_sink` từ chối (ví dụ lúc không có run nhận dạng) bị đếm là **rơi** và sinh thông báo `audio_dropped`; micro vẫn chạy độc lập với nhận dạng.
- `results/engine/e009g_attribution.md` (đã có): RAM khi **cả hai** nhận dạng đã nạp ≈ 3,55 GB private, 1,33 GB working set; đỉnh 4,13 GB commit / 1,92 GB working set nằm đúng lúc **lần đầu** đổi sang en→vi (nạp Parakeet +680 MB). Vì vậy RAM của "hai làn nạp sẵn" **đã biết**; câu hỏi còn lại là đỉnh và cơ chế đổi.

## Việc 0 — Đọc

`CLAUDE.md` (2, 4, 5, 6, 8); plan này; `.plans/v2_scope.md`; hợp đồng 1.3.0 (`translate_live`, `recognize_speech`, `translate_text`, `capture_audio`); skill WCA (`04`, `05`, `07`); mã ba workflow trên; `results/engine/e009g_attribution.md`, `e009c_calibration_report.md`; công cụ đo có sẵn: `engine/tests/memprobe/`, `engine/tests/assess_machine/calibration_experiment.py`, `engine/tests/e2e/machine_support.py`, và cách S-001b/E-009 giới hạn nhân (tìm trong `scripts/` và `engine/tests/`). Chạy pytest mốc đầu, dán tổng kết (mốc: 2197 passed, 38 skipped).

## Việc 1 — Đo cách hiện tại (mốc so sánh)

Với gói thật (`LT_PACKS_DIR`, `LT_MODELS_DIR`), đường mà người dùng đang đi: dừng phiên rồi bắt đầu phiên chiều ngược lại, **bộ đệm mô hình đã ấm** (đã chạy mỗi chiều một lần).
- **M1.** Thời gian phía engine từ lúc `stop_session` bắt đầu tới lúc `start_session` trả xong (vi→en rồi en→vi, 10 lần xen kẽ), tách: dừng (xả + chờ dịch), `begin_translation`, `begin_recognition` (VAD tạo mới), `start_capture` (mở lại micro/nguồn). Ghi phân vị. Lần **đầu** (bộ đệm lạnh) đo riêng một lần.
- **M2.** Bộ đệm có thực sự trúng ở lần đổi thứ hai? Đếm sự kiện `pack_loaded` mỗi lần; xác nhận khóa `asr_threads` hai chiều bằng nhau trong tuning thật (nếu khác thì bộ đệm nhân đôi: nêu rõ).

## Việc 2 — Nguyên mẫu đổi làn (chỉ trong công cụ đo, không sửa mã sản phẩm)

Viết công cụ ở `engine/tests/spikes/` (thư mục mới; tên tệp **không** bắt đầu bằng `test_` để pytest không gom). Nó ráp các workflow thật qua Routers/ports như `machine_support.py`, thay/bọc **chỉ trong công cụ** khi cần. Hai nguyên mẫu:

- **P1 — đổi tại chỗ:** micro/nguồn chạy liên tục; khi "đổi làn": `end_recognition` làn cũ (xả câu cuối) → chờ hàng đợi dịch cũ xả → `end_translation` → `begin_translation` + `begin_recognition` làn mới. Đo khoảng hở và chữ rơi.
- **P2 — hai run có cổng:** hai `RecognizeSpeechService` (và hai `TranslateTextService`) cùng sống, **dùng chung** một bộ đệm mô hình bọc ngoài (không nạp bản sao, khóa bộ đệm gồm cùng `asr_threads`); một bộ định tuyến chunk chỉ đưa âm thanh cho làn đang chọn; làn kia ngừng nhận nhưng được `flush` để hoàn tất câu đang dở trong khi làn mới đã nhận. Đo như P1.

Nguồn âm: **tệp thật** (ba tệp `test_wavs` tiếng Việt và các tệp Parakeet tiếng Anh đã dùng ở E-009/E-012; không bịa âm thanh, điều cấm 4), ghép thành hội thoại luân phiên vi/en với khoảng im giữa các lượt **0, 300, 800, 1500 ms**; phát theo thời gian thực. Quy ước 6: không ghi chữ ra đĩa ngoài báo cáo số liệu; báo cáo không chép nguyên văn câu, chỉ đếm.

Số cần đo cho **P1 và P2** (mỗi ô ≥ 10 lượt, ghi phân vị):
- **M3.** Thời gian đổi làn: từ lệnh đổi tới lúc làn mới nhận được chunk đầu (phía engine).
- **M4.** Chữ có mất không: số câu chốt đúng ngôn ngữ / số câu kỳ vọng, riêng **câu cuối của làn cũ** và **câu đầu của làn mới**, theo từng khoảng im 0/300/800/1500 ms (đổi làn đúng lúc câu cũ vừa dứt là trường hợp xấu nhất).
- **M5.** Chunk rơi và thông báo `audio_dropped` sinh ra trong lúc đổi (số chunk, số thông báo).
- **M6.** `finalize_ms` của **câu đầu làn mới** khi làn cũ còn đang xả nhận dạng/dịch (hai khâu chồng nhau); theo quy tắc luồng R1-R6, ghi số luồng thật mỗi khâu.
- **M7.** Bộ nhớ (cách của `memprobe`): lúc nạp sẵn cả hai làn ở đầu phiên, đỉnh khi nạp làn hai **trong nền** sau khi làn một đã chạy, và sau **50 lần đổi** (kiểm rò). Ghi private, working set, commit.
- **M8.** Thời gian tới "sẵn sàng đổi tức thì": từ lúc phiên chạy tới khi làn hai nạp xong ở nền, và ảnh hưởng lên `finalize_ms` của làn một trong lúc nạp.

Chạy mỗi phép đo **hai cấu hình**: đủ nhân của máy, và **giả lập** 4 nhân logic (giới hạn nhân; ghi "giả lập", quy ước 8). Ghi máy, phiên bản thư viện, số nhân, máy yên hay không. Cửa sổ chạy để ở phía trước và nhắc chủ dự án đừng chuyển cửa sổ khi đang đo (bài học E-009d/e).

## Việc 3 — Báo cáo và khuyến nghị

`results/engine/e013_report.md`: bảng M1-M8 cho cách hiện tại, P1, P2 (cùng cột); mô tả ngắn nguyên mẫu; **những điều mã sản phẩm phải đổi** nếu chọn P1 hoặc P2 (liệt kê theo workflow: `translate_live`, `recognize_speech`, `translate_text`, `capture_audio`, hợp đồng) và **chưa kiểm**; và một mục "Khuyến nghị của agent" ghi rõ là ý kiến. Số liệu thô vào `results/engine/e013_runs.jsonl` (tệp mới).

Mức Orchestrator **đề nghị** để chọn (không phải Bảng 7.2, không phải ngưỡng cũ bị nới; agent chỉ báo số, Orchestrator quyết): đổi làn ≤ 300 ms phía engine; 0 chữ mất ở khoảng im ≥ 800 ms và ≤ 1 câu mất ở 0-300 ms; không rò bộ nhớ sau 50 lần đổi; đỉnh commit ≤ mức E-009g (≈ 4,1 GB).

## Điểm dễ sai

1. Sửa mã sản phẩm "cho nguyên mẫu chạy": **cấm**. Cần thì bọc/thay trong công cụ; nếu không thể, **dừng và báo** điều cần đổi.
2. Đo lúc bộ đệm lạnh rồi kết luận về đổi làn (M1 lạnh và ấm phải tách).
3. Nhân đôi mô hình ở P2 (khóa bộ đệm khác `asr_threads`): làm RAM phình giả.
4. Âm thanh mô phỏng hoặc câu bịa thay dữ liệu thật; chép nguyên văn câu vào báo cáo.
5. Số đo trên máy mạnh không đủ nhân giả lập, hoặc cửa sổ bị che lúc đo.
6. Báo "đạt" cho P1/P2 khi chỉ có số trung vị: phải có p95 và số lần mất chữ.

## Ràng buộc nối tiếp

Chỉ ghi `engine/tests/spikes/**` và `results/engine/e013_*`. Không tiến trình nền ngoài repo; dừng **đúng PID**; cấm `taskkill /IM`; không tệp tạm ngoài repo. Không `git add/commit/push`.

## Dừng và báo khi

Muốn sửa mã sản phẩm hoặc hợp đồng; gói thật không có; hai nguyên mẫu không thể ráp được mà không sửa mã sản phẩm.

## Tiêu chí hoàn tất

- Báo cáo có đủ M1-M8 cho cách hiện tại, P1, P2, hai cấu hình, kèm máy và phiên bản.
- Danh sách thay đổi mã sản phẩm cần cho từng phương án.
- pytest toàn bộ vẫn 2197 passed + 38 skipped (không đổi), `check_scope` ok.
- **Chưa kiểm, ghi thẳng:** máy yếu thật; giọng ngoài các tệp đã dùng; bản đóng gói.
