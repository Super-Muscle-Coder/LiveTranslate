# E-013 — Thăm dò "hai làn trong một phiên"

Phiên E-013, 02-03/11/2026. Hợp đồng 1.3.0, **không đổi**; **không sửa mã sản phẩm**. Công cụ: `engine/tests/spikes/` (`lane_spike.py`, `spike_env.py`, `e013_summary.py`). Số thô: `results/engine/e013_runs.jsonl` (38 dòng, chỉ số đếm/thời gian, không chữ). `e013_runs_aborted_not_quiet.jsonl` là phần đo dở lúc máy không yên: **không dùng**.

## Kết luận một dòng

P2 (hai run có cổng, mô hình dùng chung) đạt mọi mức Orchestrator đề nghị ở cả hai cấu hình (đổi làn ~31 ms, 0 câu mất ở mọi khoảng im, đỉnh commit ~3,76 GB); P1 (đổi tại chỗ) làm mất chữ khi khoảng im ≤ 800 ms; P1b (P1 + giữ chunk) không mất chữ nhưng đổi làn p50 ~240 ms, p95 ~1,6-1,9 s.

## Điều kiện đo

- Máy: i5-12450HX, 12 luồng logic, RAM 32 476 MB, Windows 11 (10.0.26300), Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4. Chạy **trong một tiến trình công cụ** (không có web/giao diện), `process_qos` bật như Main, `OPENBLAS_NUM_THREADS=1` (do import `main`).
- Hai cấu hình: `full` (12 luồng) và `sim4` (**GIẢ LẬP**: `SetProcessAffinityMask`, 4 luồng logic đầu; không phải máy 4 nhân thật).
- CPU cả máy rảnh trước mỗi lần chạy hội thoại: full min 88 %, trung vị 96 %; sim4 min 81 %, trung vị 92 %. Máy tương đối yên, không phải phòng yên tuyệt đối.
- Tuning: asr 1 luồng, dịch 2 luồng, chữ tạm bật 500-1500 ms. OS thread của tiến trình lúc đổi: P1 ~9-12, P2 ~12-14.
- Âm thanh: tệp thật từ `test_wavs` (3 tệp vi; 5 tệp en: Parakeet 0, moonshine-base 0/1, moonshine-tiny 0/1), ghép luân phiên vi/en, **12 lượt = 11 lần đổi mỗi ô**, phát thời gian thực qua `capture_audio` thật. Lệnh đổi phát ra **đúng lúc câu cũ dứt** (trường hợp xấu nhất). Chữ tham chiếu = nhận dạng từng tệp một mình bằng cùng chuỗi, chỉ trong bộ nhớ; câu được chấm `ok` (giống ≥ 0,9), `giảm` (0,5-0,9), `mất` (< 0,5).
- Số mẫu: mỗi ô 11 lần đổi (hai ô M3 có 10), nên **p95 gần bằng max**; ngoài ra 50 lần đổi cho bộ nhớ. Bộ đệm HĐH luôn ấm (không làm lạnh được nếu không có quyền quản trị).

## Mô tả nguyên mẫu

- **Cách hiện tại**: `TranslateLiveRouter` thật qua `main.build_pipeline_routers`, cổng bọc để đo từng khâu; `stop_session` rồi `start_session` ngược chiều. Nguồn là **tệp** (mở lại tệp ≈ 0 ms), **không phải micro thật**.
- **P1**: micro/nguồn chạy liên tục; bộ định tuyến chunk (trừ gốc `stream_ms` theo chunk đầu của mỗi run). Khi đổi: `end_recognition` làn cũ (xả) → chờ dịch xả → `end_translation` → `begin_translation` + `begin_recognition` làn mới. Chunk tới lúc không có đích bị **rơi** (409 → capture đếm, phát `audio_dropped`).
- **P1b**: như P1 nhưng giữ chunk trong lúc đổi rồi phát lại cho làn mới.
- **P2**: hai bộ Router (mỗi làn một), `model_factory` bọc để mô hình nhận dạng/dịch **dùng chung** (không nạp bản sao; 2 mô hình nhận dạng + 1 mô hình dịch). Mỗi làn có một run "chờ" đã `begin`; đổi = đảo cổng (dưới khóa); làn cũ được `end_recognition` (xả) + xả dịch + `end_translation` **ở nền**, rồi dựng lại run chờ.

## M1/M2 — Cách hiện tại (n = 20 lần đổi xen kẽ vi↔en, bộ đệm ấm; ms, p50 / p95 / max)

| | full | sim4 (giả lập) |
|---|---|---|
| M1 tổng (stop bắt đầu → start trả xong) | 226,5 / 344 / 344 | 234,5 / 345 / 360 |
| dừng: `end_recognition` (xả) | 148 / 266 / 266 | 149 / 250 / 250 |
| dừng: chờ hàng đợi dịch xả | 63 / 79 / 79 | 78 / 80 / 94 |
| bắt đầu: `begin_recognition` (VAD mới) | 15 / 16 / 16 | 15 / 16 / 16 |
| `begin_translation`, `resolve_route`, `start_capture`(tệp) | ~0 | ~0 |

- **Lần đầu (bộ đệm lạnh, tiến trình mới)**: vi→en 2,69 s (full) / 2,63 s (sim4); en→vi 3,55 s / 3,47 s (nạp Parakeet).
- **M2**: bộ đệm trúng ở **mọi** lần đổi ấm (`pack_loaded` = 0 trong 20/20 lần, cả hai cấu hình). `asr_threads` hai chiều bằng nhau (1 và 1) nên khóa bộ đệm không nhân đôi.
- Chưa kiểm: mở lại **micro thật** (WASAPI) — số thật sẽ lớn hơn cột `start_capture` ở trên.

## M3-M5 — Đổi làn (11 lần đổi mỗi ô; M3 ms p50 / p95 / max)

| cấu hình | mô hình | khoảng im | M3 | chunk rơi (M5) | `audio_dropped` | câu cuối cũ mất/giảm/ok | câu đầu mới mất/giảm/ok |
|---|---|---|---|---|---|---|---|
| full | P1 | 0 | 212 / 1508 / 1782 | 223 | 6 | 2/4/5 | 2/3/6 |
| full | P1 | 300 | 235 / 1641 / 1718 | 214 | 6 | 2/2/7 | 2/2/7 |
| full | P1 | 800 | 234 / 1790 / 1813 | 231 | 6 | 2/1/8 | 2/1/8 |
| full | P1 | 1500 | 266 / 1532 / 1594 | 226 | 7 | 0/0/11 | 0/0/11 |
| full | P1b | 0 | 235 / 1586 / 1656 | 0 | 0 | 0/0/11 | 0/0/11 |
| full | P1b | 300 | 250 / 1649 / 1844 | 0 | 0 | 0/0/11 | 0/0/11 |
| full | P1b | 800 | 235 / 1571 / 1656 | 0 | 0 | 0/0/11 | 0/0/11 |
| full | P1b | 1500 | 235 / 1640 / 1812 | 0 | 0 | 0/1/10 | 0/0/11 |
| full | **P2** | 0 | **31 / 32 / 32** | 0 | 0 | 0/0/11 | 0/0/11 |
| full | **P2** | 300 | 31 / 32 / 32 | 0 | 0 | 0/0/11 | 0/0/11 |
| full | **P2** | 800 | 31 / 32 / 32 | 0 | 0 | 0/0/11 | 0/0/11 |
| full | **P2** | 1500 | 31 / 32 / 32 | 0 | 0 | 0/1/10 | 0/0/11 |
| sim4 | P1 | 0 | 243 / 1476 / 1750 | 228 | 6 | 2/4/5 | 2/3/6 |
| sim4 | P1 | 300 | 375 / 1389 / 1656 | 244 | 6 | 2/3/6 | 2/2/7 |
| sim4 | P1 | 800 | 266 / 1758 / 2062 | 238 | 6 | 1/3/7 | 1/3/7 |
| sim4 | P1 | 1500 | 282 / 1680 / 1719 | 251 | 7 | 0/0/11 | 0/0/11 |
| sim4 | P1b | 0 | 344 / 1719 / 1765 | 0 | 0 | 0/0/11 | 0/0/11 |
| sim4 | P1b | 300 | 281 / 1852 / 1907 | 0 | 0 | 0/0/11 | 0/0/11 |
| sim4 | P1b | 800 | 250 / 1672 / 1703 | 0 | 0 | 0/0/11 | 0/0/11 |
| sim4 | P1b | 1500 | 235 / 1883 / 1891 | 0 | 0 | 0/1/10 | 0/0/11 |
| sim4 | **P2** | 0 | 31 / 32 / 32 | 0 | 0 | 0/0/11 | 0/0/11 |
| sim4 | **P2** | 300 | 31 / **336 / 609** | 0 | 0 | 0/0/11 | 0/0/11 |
| sim4 | **P2** | 800 | 31 / 40 / 47 | 0 | 0 | 0/0/11 | 0/0/11 |
| sim4 | **P2** | 1500 | 31 / 55 / 62 | 0 | 0 | 0/1/10 | 0/0/11 |

Giải thích:
- **P1** mất chữ vì chunk rơi suốt khoảng đổi (xả làn cũ + dựng run). Nút thắt là `end_recognition`: p50 ~110-150 ms nhưng **p95 ~1,3-1,8 s** khi câu cuối là câu tiếng Anh dài (Parakeet giải mã ~1,4 s lúc xả). Mất chữ ≤ 800 ms im; hết mất ở 1500 ms.
- **P1b** hết mất chữ nhưng làn mới chỉ nghe sau M3 (p50 ~240 ms, p95 ~1,6-1,9 s), vì vẫn phải chờ xả xong mới `begin_translation` được (translate_text chỉ có một run).
- **P2**: M3 = nhịp chunk (30 ms), không phụ thuộc xả. Ngoại lệ **sim4, khoảng im 300 ms**: p95 336 / max 609 ms vì run chờ của làn kia chưa dựng xong (làn cũ xả + dựng lại mất đến ~0,5-2,1 s ở 4 luồng) trong lúc đã có lệnh đổi mới → `waited_standby_ms` tới 594 ms. Là giới hạn thật của "run chờ" khi hai lệnh đổi cách nhau ngắn.
- Một câu `giảm` ở khoảng im 1500 ms xuất hiện **giống hệt** ở P1b và P2, cả hai cấu hình (P1 thì không): cùng một câu, **chưa phân tích nguyên nhân** (nghi do xả đóng đoạn sớm hơn điểm VAD tự dứt).
- Không có câu sai ngôn ngữ (`wrong_lang` = 0) và không có câu lạc (`stray`) ở bất kỳ ô nào.

## M6 — Hai khâu chồng nhau

- Tỷ lệ `decode_ms` của câu đầu làn mới / khi nhận dạng một mình: p50 0,9-1,1; max 1,0-1,5 (không đáng kể). Trong luồng tự nhiên **gần như không có chồng lấn ở mức câu chốt** (n = 0 ở 23/24 ô, n = 1 ở sim4 P2 300 ms, tỷ lệ 1,0), vì xả làn cũ xong (~0,1-0,4 s) trước khi câu đầu làn mới chốt (≥ 1,5 s).
- **Xấu nhất về CPU** (kịch bản `overlap`: hai làn cùng nhận dạng, tệp thật, thời gian thực, 12 cặp): tỷ lệ `decode_ms` lớn nhất cùng lúc / một mình — full: en 1,0 / vi 1,0-1,2; **sim4: en 1,0, vi p95 1,9, max 2,0** (vi chậm gấp đôi khi en cùng chạy trên 4 luồng; vi vẫn chỉ ~60-130 ms).
- `finalize_ms` của câu đầu làn mới (ra do VAD, không do xả): ~1,2-1,9 s ở hầu hết ô, trong đó ~450 ms là điểm dứt của VAD và phần còn lại là giải mã câu dài; **không khác biệt có ý nghĩa giữa P1b, P2 và cách chạy một mình** (n nhỏ: mỗi ô chỉ ~1-2 câu thỏa điều kiện "ra do VAD"; số này yếu).

## M7/M8 — Bộ nhớ (MB, **tiến trình công cụ đo**, không gồm máy chủ web/giao diện)

| Mốc | full | sim4 |
|---|---|---|
| sau dựng môi trường (chưa nạp mô hình) | 38 private | 38 |
| P2 nạp sẵn cả hai làn (M7): private / working set | 3017 / 1191 | 3015 / 1189 |
| thời gian nạp cả hai làn (M8, tiến trình mới, HĐH ấm) | 6,1 s | 5,8 s |
| đỉnh commit tiến trình (nạp sẵn) | 3662 | 3661 |
| P2 nạp làn hai ở nền sau khi làn một chạy (M7/M8): đỉnh lấy mẫu private / working set | 3727 / 1849 | 3734 / 1857 |
| đỉnh commit tiến trình (nạp nền) | 3759 | 3761 |
| thời gian nạp làn hai ở nền | 3,5 s | 3,7 s |
| `finalize_ms` làn một (p50) trước / trong / sau lúc nạp làn hai | 515 / 507 / 520 | 530 / 806 / 536 |
| 50 lần đổi — P1: private đầu 10 → cuối 10 lần đổi (trung vị) | 3271 → 3287 (+15) | 3273 → 3287 (+15) |
| 50 lần đổi — P2: private đầu 10 → cuối 10 | 3278 → 3293 (+15) | 3276 → 3294 (+17) |
| đỉnh commit sau 50 lần đổi (P1 / P2) | 3532 / 3533 | 3533 / 3532 |
| đỉnh working set sau 50 lần đổi | 1708 | 1709 |

- P2 nạp 2 mô hình nhận dạng + 1 mô hình dịch **đúng một lần** (asr = 2, mt = 1 lần nạp thật trong 50 lần đổi): mô hình dùng chung, không nhân đôi.
- Đỉnh commit của P2 (≈ 3,76 GB trong tiến trình đo) **không vượt** mức E-009g (≈ 4,1 GB toàn engine); cộng máy chủ web/giao diện, engine thật sẽ cao hơn số này (không đo ở đây).
- Tăng ~15-17 MB trên 40 lần đổi (≈ 0,4 MB/lần) ở **cả P1 lẫn P2**: không phải rò rỉ rõ ràng, nhưng cũng không chứng minh phẳng; một phần có thể là danh sách kết quả của chính công cụ (không tách được).
- Làm nền: ở **sim4**, nạp làn hai ở nền đẩy `finalize_ms` của làn một lên ~800 ms (từ ~530; n = 2 câu, mẫu rất nhỏ); ở full không thấy ảnh hưởng. Chưa kiểm với nhiều mẫu hơn.

## Phát hiện về mã hiện tại (cần cho mọi phương án)

**Nhận dạng bắt đầu giữa dòng phải trừ gốc `stream_ms`.** `recognize_speech._process` đệm số 0 cho toàn bộ phần đã trôi qua (`position > fed`). Đo (`zeropad_probe`): khối đầu ở 30 s → 141 ms; 120 s → 484 ms; 10 phút → 2,3 s (và VAD của sherpa báo tràn bộ đệm vòng). Bộ định tuyến ở đây trừ gốc nên tránh được; mã sản phẩm hiện không có chỗ làm việc này.

## Thay đổi mã sản phẩm cần cho từng phương án (chưa làm, chưa kiểm)

**Chung (P1b và P2):**
- `recognize_speech`: nhận chunk với gốc `stream_ms` riêng mỗi run (trừ gốc ở nơi định tuyến, hoặc cho `RecognitionBegin` một mốc bắt đầu).
- `translate_text`, `capture_audio`: giữ nguyên với P1b; `capture_audio` chunk_sink không còn đi thẳng vào nhận dạng mà qua bộ định tuyến.

**P1b thêm:** `translate_live`: bộ định tuyến chunk + bộ đệm giữ chunk trong lúc đổi; luồng đổi làn trong một phiên (dừng làn cũ, bắt đầu làn mới) thay cho dừng/bắt đầu cả phiên; thông báo `audio_dropped` không còn phát lúc đổi.

**P2 thêm:**
- `recognize_speech`: cho phép **nhiều run đồng thời** (hiện `_run` đơn, `RecognitionConflict` khi `begin` lúc đang chạy); bộ đệm mô hình dùng chung giữa các run (hiện mỗi Router một bộ đệm, `model_cache_max = 2` đủ cho 2 làn nhưng khóa theo `asr_threads`).
- `translate_text`: nhiều run đồng thời, và **khóa dịch theo run**, không theo cả service (`translate` giữ `_lock` suốt lúc dịch nên hai làn bị tuần tự hóa); kiểm hai luồng dịch cùng một mô hình CTranslate2 (**chưa kiểm** an toàn luồng, công cụ chỉ chạy hai lượt chồng nhẹ).
- `translate_live`: khái niệm phiên hai làn (hai hướng dịch, một dòng thời gian), run chờ + tái dựng nền, chờ khi run chờ chưa sẵn (xem sim4 300 ms), điểm giao tiếp "đổi làn"; mỗi mục hiển thị phải mang làn; `session_started`, tóm tắt phiên, bản ghi phiên, lỗi một làn.
- **Hợp đồng 1.4.0**: điểm "đổi làn", yêu cầu bắt đầu phiên có hai hướng, trường làn trong `display_item`/`session_started`/tóm tắt, mã lỗi khi làn chưa sẵn; `get_packs_in_use` gồm gói của cả hai làn.
- `capture_audio`: không đổi (một nguồn chạy liên tục).

## Khuyến nghị của agent (ý kiến, Orchestrator quyết)

1. **Chọn P2** nếu chấp nhận thay đổi lớn hơn ở `recognize_speech`/`translate_text`: đạt mọi mức đề nghị (≤ 300 ms phía engine, 0 chữ mất ở mọi khoảng im, bộ nhớ không phình, đỉnh commit ≈ 3,76 GB ≤ 4,1 GB) ở cả hai cấu hình, ngoại lệ sim4 + khoảng im 300 ms (p95 336 ms) cần xử lý bằng cách giữ chunk ngắn trong lúc chờ run chờ.
2. **P1b** là phương án rẻ hơn (không cần nhiều run đồng thời): không mất chữ nhưng đổi làn p95 ~1,6-1,9 s (do xả câu tiếng Anh dài) nên **không đạt** mức 300 ms ở p95; chấp nhận được nếu giao diện chỉ cần "đang đổi…" một chút.
3. **Không chọn P1** (không giữ chunk): mất tới 2 câu mỗi 11 lần đổi ở khoảng im ≤ 800 ms.
4. Dù chọn gì: sửa gốc `stream_ms` (mục "Phát hiện").
5. Đo nốt trước hợp đồng 1.4.0: micro thật (mở/đóng WASAPI), máy 4 nhân thật, dịch đồng thời hai luồng, nhiều giọng/tệp hơn.

## Chưa kiểm

- Micro thật (WASAPI); máy yếu thật (sim4 chỉ là giới hạn affinity trên CPU mạnh; bộ nhớ đệm HĐH ấm).
- Giọng ngoài các tệp `test_wavs` đã dùng (chỉ 3 vi + 5 en, các câu lặp lại trong hội thoại 12 lượt).
- An toàn luồng của CTranslate2 khi hai run dịch đồng thời kéo dài; tác động của máy chủ web/giao diện lên bộ nhớ và thời gian.
- Bản đóng gói (`engine.exe`).
- Nguyên nhân câu `giảm` ở khoảng im 1500 ms (P1b/P2); ảnh hưởng nạp nền lên làn một ở sim4 (n = 2).
- Mỗi ô 11 lần đổi: p95 ≈ max, chưa đủ để nói chắc về đuôi phân bố.

## Tái chạy

```
engine\.venv\Scripts\python engine\tests\spikes\lane_spike.py {zeropad|current|suite|mem|overlap} --config {full|sim4} ...
engine\.venv\Scripts\python engine\tests\spikes\e013_summary.py
```
pytest mốc đầu và cuối đều **2197 passed, 38 skipped** (không đổi). `check_scope` (wave23): `ok: true`, 5 tệp trong làn E-013, không ngoài làn, không vùng cấm.
