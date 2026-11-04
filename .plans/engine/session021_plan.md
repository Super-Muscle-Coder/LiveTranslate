# Plan phiên 021 — engine (E-014a: Cổng G0, nền nhiều làn ở nhận dạng và dịch)

Mã trong roadmap v2: E-014a · Soạn: Orchestrator, 04/11/2026 · Bản 1.0 · Trạng thái: chính thức
**Hợp đồng 2.0.0** (phá vỡ so với 1.3.0). Chạy **song song** với U-007a (đợt 24, `.plans/lanes/wave24.toml`, làn E-014a). Ước 6-8 giờ, một phiên. Roadmap: `.plans/roadmap_v2.md`.

## Nguồn và quyết định

| # | Quyết định | Nguồn |
|---|---|---|
| Q1 | Một phiên có N làn; v2 `max_lanes = 2`; một làn nghe tại một thời điểm; làn bị tạm dừng chốt nốt câu dở; mô hình dùng chung | chủ dự án 04/11 |
| Q2 | Phương án **P2** của E-013 (hai run có cổng, dùng chung mô hình): chuyển làn ≈31 ms, 0 câu mất | `results/engine/e013_report.md`, `audit_engine_session020.md` |
| Q3 | Phiên này chỉ làm **nền**: `recognize_speech`, `translate_text`, và `translate_live` vừa đủ để chạy **một** làn. Phần N làn của `translate_live` + endpoint đổi làn là E-014b | roadmap v2 |

Đọc nguyên văn hợp đồng 2.0.0 (changelog 2.0.0; luật "Nhiều làn trong một phiên"; "Thứ tự và định danh"; kiểu `lane_*`, `translation_target`, `lane_gate`; `recognize_speech.set_lane_gate`; `translate_text.translate_sentence`). Đừng tin bản tóm tắt này.

## Hiện trạng (đã đọc mã, kiểm lại)

- `recognize_speech`: một `_run` tại một thời điểm (`RecognitionConflict`); `_process` đệm số 0 cả quãng `position - fed` khi nhận dạng bắt đầu giữa dòng (E-013: 0,14 s ở 30 s … 2,3 s ở 10 phút, kèm tràn đệm vòng VAD). Cache mô hình `model_cache_max = 2` khóa `(pack_id, version, files_dir, asr_threads)`.
- `translate_text`: một `_run`, khóa `_lock` toàn dịch vụ; dịch một chuỗi gói cho một đích.
- E-013 chưa kiểm: an toàn luồng khi hai run dùng chung một mô hình CT2; nguyên nhân một câu "giảm" ở im lặng 1500 ms (giống nhau ở P1b và P2).

## Việc 0 — Đọc và đo mốc

`CLAUDE.md` (2, 4, 5, 6); plan này; hợp đồng 2.0.0; `results/engine/e013_report.md`; skill WCA (`04`, `05`, `06`, `07`); mã `recognize_speech/`, `translate_text/`, `translate_live/` (chỗ gọi hai workflow), `engine/tests/spikes/lane_spike.py` (P2). Chạy **toàn bộ pytest trước khi sửa**, dán dòng tổng kết. Test đối chiếu hợp đồng đỏ **có chủ đích** ở phần của E-014b tới khi E-014b xong; ghi danh sách test đỏ trong báo cáo.

## Việc 1 — Cổng G0 (làm trước, chặn)

1. **An toàn luồng CT2:** với gói `mt-envit5` thật, hai luồng dịch đồng thời trên **cùng một** mô hình đã nạp, ≥ 2 000 câu mỗi luồng (hai chiều vi→en, en→vi xen kẽ), so từng bản dịch với kết quả chạy tuần tự: phải **y hệt**; không treo, không lỗi. Chạy ở `full` và giả lập 4 nhân (affinity, ghi là giả lập). Ghi kết quả vào `results/engine/e014a_g0.jsonl` (tệp mới).
2. **Câu "giảm" ở im lặng 1500 ms:** tái hiện bằng công cụ E-013 (đọc, không sửa `engine/tests/spikes/`; bản sao dùng cần nằm ở `engine/tests/` mới), nêu nguyên nhân hoặc ghi "chưa rõ" kèm bằng chứng (đoạn âm thanh, văn bản nhận dạng, chạy một mình vs trong phiên).
3. **Không đạt mục 1 → DỪNG**: không viết mã sản phẩm, nộp báo cáo G0 và đề xuất phương án dự phòng (một hàng đợi dịch tuần tự có khóa theo mô hình). Orchestrator quyết.

## Việc 2 — Sửa gốc `stream_ms` (R2)

1. Khi một lần chạy nhận dạng bắt đầu giữa dòng âm thanh, nó ghi **gốc riêng** (stream_ms của khối đầu tiên nó nhận) và **không** đệm số 0 cho quãng trước đó; bộ đệm vòng VAD không tràn vì quãng đó.
2. `stream_ms` trong mọi đầu ra (`partial_segment`, `final_segment`, sự kiện nhật ký) vẫn là **vị trí trong dòng của phiên** (gốc + vị trí cục bộ): hợp đồng không đổi hình dạng.
3. Test: bắt đầu lần chạy tại 30 s, 120 s, 10 phút của dòng; số mẫu được đẩy vào VAD bằng số mẫu thật nhận (không cộng quãng trước); `stream_ms` đầu ra đúng; dòng bắt đầu tại 0 giữ hành vi cũ (hồi quy).

## Việc 3 — `recognize_speech` nhiều lần chạy

1. Nhiều lần chạy cùng lúc, định danh bằng `(session_id, lane_id)`; `begin_recognition` trùng làn trong phiên → 409; `end_recognition` theo `lane_id`.
2. Mô hình (VAD, ASR) **dùng chung**: nạp một lần mỗi `(pack_id, version, files_dir, asr_threads)`; hai làn cùng ngôn ngữ không xảy ra ở v2, nhưng không được nạp bản sao thừa. Cache vẫn có trần có tên.
3. `accept_audio_chunk` đưa khối cho mọi lần chạy đang mở; chỉ lần chạy của **làn đang mở cổng** nhận âm thanh để bắt đầu/nối đoạn nói; lần chạy khác **không** mở đoạn mới nhưng **chốt nốt đoạn đang dở** (đệm im lặng nội bộ đủ để VAD đóng đoạn, theo cách E-013 P2 đã đo) rồi yên. `set_lane_gate` (`lane_gate`): đổi làn mở cổng; `active_lane_id = null` đóng mọi cổng; làn lạ/phiên lạ → 404.
4. Mọi `partial_segment`/`final_segment` mang `lane_id`; `segment_id` do **translate_live** cấp (xem Việc 5); `recognize_speech` nhận cách cấp qua Config/đối số có tên, không tự đếm toàn phiên.
5. Luồng nền: lỗi của một làn báo `recognition_failure` như hiện nay (phiên dừng); lần chạy khác không bị kẹt.
6. Chia luồng (R1-R6): khi hai lần chạy cùng chốt câu, `asr_threads` của mỗi lần giữ 1; ghi số luồng OS đo được ở báo cáo.

## Việc 4 — `translate_text` theo làn, nhiều đích

1. `begin_translation` nhận `lane_id` và `targets: list[translation_target]` (`hops` đã gồm gói từng chặng); `end_translation` theo `lane_id`; nhiều làn mở cùng lúc.
2. Thay khóa toàn dịch vụ bằng khóa theo **mô hình** (hoặc theo làn) sao cho hai làn dịch song song không chặn nhau khi không dùng chung mô hình, và an toàn khi dùng chung (kết luận của G0 quyết định có cần khóa theo mô hình hay không; ghi lựa chọn và bằng chứng).
3. `translate_sentence` dịch câu sang **mọi đích** của làn và trả `list[translated_segment]` (mỗi phần tử `lane_id`, `segment_id`, `target_lang`, `text`). Đường qua tiếng Anh: kết quả trung gian của cùng một câu **dùng chung** giữa các đích (dịch ra tiếng Anh một lần). Đích trùng nguồn không nằm trong `targets`.
4. Bộ thuật ngữ theo chiều từng chặng như cũ; `glossary_enabled` giữ hành vi.

## Việc 5 — `translate_live` vừa đủ cho một làn

Chỉ để bộ test hiện có và `engine replay` chạy lại xanh: dựng một làn (`lane_id = 1`) từ `direction` của `file_session_request`; cấp `segment_id` toàn phiên ở translate_live (bộ đếm một chỗ, chuẩn bị cho E-014b); gọi `set_lane_gate` mở làn 1; gọi hai workflow bằng hình dạng mới. **Không** thêm `set_active_lane`, `language_support`, `session_request.lanes`: thuộc E-014b. Phần HTTP `POST /session/start` của 1.3.0 chưa đổi trong phiên này; test đối chiếu hợp đồng đỏ ở chỗ đó là đã dự báo.

## Việc 6 — Test, phép cắn, đo, checkpoint

1. Test mới cho Việc 2-4 (hình dạng theo hợp đồng 2.0.0).
2. **Phép cắn** (mỗi phép đỏ ≥ một test): (a) đệm số 0 quãng trước; (b) `stream_ms` đầu ra tính theo gốc cục bộ; (c) làn tạm dừng bị cắt câu dở (không chốt nốt); (d) làn tạm dừng vẫn mở đoạn mới; (e) hai làn dùng chung bản sao mô hình thừa; (f) `end_recognition` làn này kết thúc làn kia; (g) khóa toàn dịch vụ lại chặn làn khác; (h) trung gian tiếng Anh bị dịch hai lần cho hai đích; (i) `translate_sentence` bỏ đích; (j) gốc đếm `segment_id` ở recognize_speech thay vì translate_live.
3. **Đo** (CPU, ghi phiên bản thư viện/CPU/RAM; số giả lập ghi rõ): 50 lần đổi cổng liên tiếp qua hai lần chạy trên gói thật: RAM tiến trình đầu/cuối, không thêm bản sao mô hình; chuyển cổng p95 (kỳ vọng tương đương P2 ≈ 31 ms). Ghi `results/engine/e014a_*`.
4. e2e có gói thật nếu máy có (`LT_PACKS_DIR`, `LT_MODELS_DIR`): một phiên tệp một làn ≥ 5 phút, số câu chốt = số sự kiện `final_emitted`. Không có gói thì ghi "chưa kiểm".
5. Khối checkpoint `last_updated_by: coding-agent@<ngày>#E014a` ở mỗi tệp sửa; pytest toàn bộ **xanh 3 lần liên tiếp** trừ danh sách đỏ hợp đồng đã khai; kiểm cấm PyTorch như các phiên trước.

## Điểm dễ sai

1. Sửa gốc `stream_ms` nhưng đầu ra quay về stream_ms cục bộ (lệch mốc với giao diện và nhật ký).
2. Làn tạm dừng bị cắt câu dở hoặc bị rơi chunk (`audio_dropped`) — E-013 P1 sai đúng chỗ này.
3. Hai làn nạp hai bản sao cùng một mô hình (RAM +2,1 GB cho envit5).
4. Khóa toàn dịch vụ còn sót → "hai làn" thực ra chạy tuần tự.
5. Sửa test hoặc ngưỡng để qua; nới ngưỡng (CLAUDE.md điều cấm 11).
6. Đụng `translate_live` quá xa (đó là E-014b).

## Ràng buộc nối tiếp

Không tiến trình nền ngoài repo; máy chủ thử dừng **đúng PID**; cấm `taskkill /IM`; không tệp tạm ngoài repo; phiên ui chạy song song trên cùng máy: đo hiệu năng lúc máy yên (hỏi chủ dự án nếu U-007a đang chạy test nặng).

## Dừng và báo khi

G0 không đạt; cần thêm trường, mã lỗi, tên sự kiện hay điểm giao tiếp ngoài hợp đồng 2.0.0; hợp đồng mâu thuẫn với mã theo cách không làm được.

## Tiêu chí hoàn tất

- Báo cáo G0 (đạt hoặc dừng); pytest ×3 xanh (mốc đầu và số cuối, danh sách đỏ hợp đồng khai rõ); bảng phép cắn (a)-(j); số đo 50 lần đổi cổng; e2e hoặc "chưa kiểm".
- `check_scope --lanes-file .plans\lanes\wave24.toml check`: làn E-014a chỉ `engine/**` và `results/engine/e014a_*`.
- **Chưa kiểm, ghi thẳng:** micro thật; máy yếu thật; bản đóng gói.
