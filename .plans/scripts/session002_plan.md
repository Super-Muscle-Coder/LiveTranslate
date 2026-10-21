# Plan phiên 002 — scripts (khảo sát phần 1b-1: công cụ đo, kiểm tùy chọn tắt chờ bận, quét luồng nhận dạng)

Mã trong roadmap: S-001b-1 (phần 1/3 của S-001b) · Soạn: Orchestrator, 21/10/2026 · Bản 1.1 (chia thành 3 phiên) · Trạng thái: chính thức (căn cứ: hợp đồng 1.0.0, roadmap, biên bản audit S-001 bản 2 điểm D1)

## Chia phiên (bản 1.1)

Chủ dự án chỉ để máy yên được khoảng 1-1,5 giờ mỗi lần, nên S-001b chia thành ba phiên chạy **tuần tự** (không bao giờ song song: hai phép đo cùng lúc làm sai nhau):

| Phiên | Mã | Việc | Máy phải yên | Đầu vào cần có |
|---|---|---|---|---|
| **002 (phiên này)** | S-001b-1 | Việc 1 (công cụ thời gian CPU), Việc 2 (kiểm tùy chọn tắt chờ bận), Việc 3 (quét luồng nhận dạng) | khoảng 70-100 phút | — |
| 003 | S-001b-2 | Việc 4 (quét luồng dịch) | khoảng 45-60 phút | `s001b_common.py`, `s001b_spin_api_check.json` |
| 004 | S-001b-3 | Việc 5 (đồng thời), Việc 6 (báo cáo) | khoảng 55 phút đo + 20 phút báo cáo | `s001b_mt_threads.jsonl` |

**Phiên này chỉ làm Việc 1, 2, 3.** Mô tả Việc 4-6 vẫn nằm trong tệp này để phiên 003, 004 dùng chung, nhưng bạn không làm và không viết mã cho chúng.

**Cách làm để chủ dự án để máy yên đúng lúc:**

- Trước mỗi đợt đo dài (hơn 10 phút), gửi một thông báo ngắn trong cuộc trò chuyện: "ĐO BẮT ĐẦU HH:MM, N cấu hình, dự kiến M phút, xin để máy yên"; khi xong gửi "ĐO XONG HH:MM, có thể dùng máy". Giờ lấy từ đồng hồ máy bằng lệnh.
- Giai đoạn viết mã (Việc 1, 2) máy dùng bình thường được; trong lúc đó không chạy phép đo thật, chỉ thử nghiệm ngắn.
- Chủ dự án có thể dừng bất cứ lúc nào (đóng phiên, tắt máy). Cơ chế bỏ qua cấu hình đã ghi (mục Ràng buộc) lo phần còn lại; khi được bảo "tiếp tục", chạy lại đúng lệnh cũ.
- Người vận hành xem tiến độ qua `results/survey/_s001b_run.log`, không bấm vào cửa sổ lệnh (bấm vào làm treo tiến trình).

## Bối cảnh và phạm vi

**Vì sao có phiên này.** Phiên S-001 để lại một phát hiện chưa giải thích được và ảnh hưởng thẳng tới thiết kế engine:

- Trên bộ 4 nhân giả lập, tăng luồng từ 2 lên 3-4 làm nhận dạng **chậm đi**: Zipformer-vi E4 2 luồng RTF 0,036 `[s001_asr_speed.jsonl dòng 9]`, 4 luồng 0,126 `[25]`; P4 0,015 `[41]` và 0,046 `[57]`.
- Chạy đồng thời nhận dạng + dịch: tổng 4 luồng thì dịch một câu mất 0,635 s (E4 3+1, `s001_concurrent.jsonl` dòng 2); tổng 5 luồng mất 7,075 s (dòng 3), chậm gấp 11 lần trong khi chia CPU công bằng chỉ cho chậm khoảng 1,25 lần. Bộ `full` (12 luồng logic) không bị.
- Giả thuyết cần kiểm: các luồng chờ bận (spin-wait) của ONNX Runtime (sherpa-onnx) và/hoặc OpenMP (CTranslate2) giành nhân khi số luồng vượt số nhân khả dụng, nên công việc có ích chậm lại mà CPU vẫn đầy.

**Phiên này không viết code sản phẩm, không chọn mô hình.** Mục tiêu: có **số đo** để Orchestrator đặt quy tắc chia luồng cho cấu hình (Configs) của engine ở các plan E-001, E-004, E-005, và để biết có cách tắt chờ bận hay không.

**Được ghi (tệp mới, không sửa tệp cũ):**
- `scripts/survey/`: các tệp **mới** tên bắt đầu bằng `s001b_` (code, `README_s001b.md`). Dùng lại mã S-001 bằng `import`; **không sửa** bất kỳ tệp S-001 nào (`survey_common.py`, `bench_*.py`, `cpu_topology.py`, `survey_main.py`… là sản phẩm đã audit).
- `results/survey/`: các tệp **mới** tên bắt đầu bằng `s001b_`.
- Venv `scripts/survey/.venv` dùng nguyên, không cài gói mới nếu không cần; nếu cần thì chỉ cài vào venv đó và cập nhật bằng tệp mới `requirements-s001b-extra.txt`.
- Mô hình đã có sẵn ở `E:\LiveTranslate_models\`. Không tải mô hình mới.

**Không được ghi:** mọi thư mục/tệp khác, kể cả mọi tệp S-001 đã có, `engine/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`.

## Thông tin đã chốt (không hỏi lại, không tự đoán)

Máy và điều kiện đo **giống hệt phiên S-001** (xem mục "Thông tin đã chốt" của `.plans/scripts/session001_plan.md`, bản 1.1): Lenovo 83GS, i5-12450HX (4P có siêu phân luồng + 4E), 2×16 GB DDR5, Windows 11 10.0.26300, Python 3.11.9 gọi bằng `py -3.11`, Avast/AVG chạy và **không tắt**, cắm sạc, Power mode = Best performance, đã đóng Edge/Visual Studio, tạm dừng OneDrive. Thư mục mô hình `E:\LiveTranslate_models\`, kết quả `results/survey/`. Số phiên trong ngày: `001`. `last_updated_by`: `coding-agent@<ngày từ đồng hồ>#001`.

**Điều kiện bắt đầu:** audit S-001 đã xong (21/10, "Đạt có điều kiện"); không chạy hai bộ đo cùng lúc, kể cả ở phiên khác. Không cần agent kiểm.

### Các bộ nhân (đặt tên cố định, chỉ số nhân logic)

| `affinity_set` | Nhân logic | Mô phỏng | Ghi chú |
|---|---|---|---|
| `P2` | 0, 2 | 2 nhân, không siêu phân luồng | Chặn dưới mô phỏng |
| `P2HT` | 0, 1, 2, 3 | 2 nhân 4 luồng (giống máy i3 thế hệ 11 mà dự án nhắm tới) | Dùng cả hai luồng của nhân |
| `P4` | 0, 2, 4, 6 | 4 nhân, không siêu phân luồng | Đã dùng ở S-001 |
| `P4HT` | 0..7 | 4 nhân 8 luồng | Mô phỏng i5 4 nhân có siêu phân luồng |
| `E4` | 8, 9, 10, 11 | 4 nhân E | Đã dùng ở S-001 |

Xác minh bằng `cpu_topology.read_topology()` của S-001: các luồng logic trong mỗi bộ phải thuộc đúng loại nhân (P hay E) và `P2`/`P4` mỗi nhân vật lý đúng một luồng, `P2HT`/`P4HT` đủ cả cặp luồng của nhân. Lệch bảng thì dùng giá trị đo được và ghi lệch vào báo cáo. Mọi dòng kết quả mang `core_limit_simulated: true`, `affinity_set`, `affinity_cpus`.

### Quy tắc quyết định thay cho câu hỏi

| Tình huống | Làm gì |
|---|---|
| Bộ chỉ số nhân đo được khác bảng | Dùng giá trị đo được, ghi `deviations` |
| Biến thể tắt chờ bận không áp dụng được (ví dụ runtime OpenMP không đọc biến đó) | Ghi `variant_applicable: false` kèm lý do, bỏ biến thể, làm tiếp |
| sherpa-onnx không có tùy chọn tắt chờ bận | Ghi vào `s001b_spin_api_check.json`, bỏ phần C, làm tiếp A, B, D |
| Một cấu hình đo lỗi hai lần | Ghi `status: "failed"` kèm thông điệp, làm tiếp cấu hình khác |
| Chuyện plan chưa nêu | Chọn phương án an toàn nhất, ghi lý do vào NOTES của checkpoint, làm tiếp |
| Tải nền > 10% | **Khác S-001** (audit bản 2: tải nền 11-12% đã làm ô đồng thời chậm 18% so với 4%): chờ tối đa 120 s cho tới khi ≤ 10%; vẫn > 10% thì chạy tiếp với `noisy_baseline: true`. Ngưỡng 10% đặt trong `s001b_*`, không sửa `survey_common.py` của S-001 |

## Ràng buộc

Điều cấm CLAUDE.md mục 6 áp dụng nguyên văn, cộng ràng buộc của S-001 mục "Ràng buộc" (chỉ CPU; `pip` chỉ trong venv; không bịa số đo; âm thanh chỉ là `test_wavs` của nhà phát hành, `audio_source: vendor_test_wavs`; câu dịch lấy từ `sentences.py` của S-001, `text_source: agent_written_speed_only`; không gửi dữ liệu ra ngoài; tiến trình đo không import `torch`, `torch_imported` ghi ở mọi dòng). Riêng phiên này:

- **Không đổi cài đặt máy** (nguồn, diệt virus, tường lửa, ưu tiên tiến trình toàn hệ thống). Biến môi trường chỉ đặt cho tiến trình con của phép đo, qua tham số `env` của `subprocess`, không dùng `setx`.
- Không sửa tệp S-001; không xóa hay sửa dòng nào trong `s001_*.jsonl` cũ.
- Mỗi cấu hình ở **một tiến trình con riêng**; ghi mỗi cấu hình ngay khi xong; bỏ qua cấu hình đã ghi `status: "ok"` khi chạy lại (để tắt máy giữa chừng không mất dữ liệu và không sinh dòng trùng).
- Quy tắc đo của S-001 giữ nguyên: bỏ 1 lượt làm nóng, 10 lượt đo, tải nền trước mỗi cấu hình, nghỉ 30 s giữa cấu hình (60 s sau Parakeet).

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md`.
2. `.plans/scripts/session001_plan.md` (chỉ mục "Thông tin đã chốt" và "Điểm dễ sai").
3. `.reviews/audits/scripts/audit_scripts_session001.md`, **chỉ mục 5, điểm D1** (agent phiên này **được** đọc mục này vì nó là đầu vào của phiên; không đọc phần khác của biên bản).
4. `scripts/survey/README_survey.md`, `survey_common.py`, `bench_asr.py`, `bench_mt.py`, `bench_concurrent.py`, `cpu_topology.py` (để dùng lại).
5. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ khuôn checkpoint).

Ghi vào NOTES của checkpoint: hợp đồng ở `1.0.0` (`approved`), phiên không phụ thuộc nó. Không cần chờ xác nhận.

## Việc cần làm, theo thứ tự

### Việc 1 — Số liệu mới trong mỗi dòng: thời gian CPU

Viết `scripts/survey/s001b_common.py`: các hàm dùng lại `survey_common` (import) và thêm:

- `cpu_times_snapshot()` dùng `psutil.Process().cpu_times()` (user + system) và đồng hồ đơn điệu;
- tính `cpu_seconds_total`, `wall_seconds_total`, `cpu_over_wall = cpu / wall` cho khoảng thời gian của các lượt **đo** (không tính lượt làm nóng và không tính nạp mô hình);
- `extra_sets`: năm bộ nhân ở bảng trên, kiểm bằng `cpu_topology`;
- hàm chạy tiến trình con có tham số `env` (đặt biến môi trường cho biến thể).

`cpu_over_wall` là phép đo phân biệt: nếu tăng luồng làm `cpu_over_wall` tăng mà thời gian giải mã không giảm hoặc tăng lên, đó là dấu hiệu của chờ bận hoặc tranh chấp.

**Xong khi:** `s001b_common.py` chạy được; một thử nghiệm ngắn ghi ra dòng có đủ `cpu_seconds_total`, `wall_seconds_total`, `cpu_over_wall`.

### Việc 2 (phần C) — Kiểm tùy chọn tắt chờ bận

Viết `scripts/survey/s001b_spin_check.py`, kết quả `results/survey/s001b_spin_api_check.json`:

- Liệt kê tham số của `sherpa_onnx.OfflineRecognizer.from_transducer`, `from_moonshine` và các tham số cấu hình session mà gói Python của sherpa-onnx 1.13.8 phơi ra; tìm chuỗi `spin` trong gói Python đã cài.
- Ghi sherpa-onnx dùng ONNX Runtime bản nào (phiên bản DLL/`sherpa-onnx-core`) và DLL đó có chứa khóa cấu hình `session.intra_op.allow_spinning` hay không (tìm chuỗi trong tệp nhị phân, chỉ đọc).
- Ghi runtime OpenMP mà `ctranslate2` nạp (sau khi tạo một `ctranslate2.Translator` nhỏ: liệt kê DLL đã nạp trong tiến trình, ví dụ `libiomp5md.dll` hay `vcomp140.dll`, bằng `psutil.Process().memory_maps()`).
- Kết luận trong JSON: `sherpa_spin_option_reachable_from_python` (true/false), `ct2_openmp_runtime` (tên DLL), `ct2_env_variants_applicable` (danh sách biến có tác dụng với runtime đó: `OMP_WAIT_POLICY` áp dụng cho nhiều runtime OpenMP kể cả libgomp/iomp; `KMP_BLOCKTIME` chỉ cho Intel OpenMP). Dựa trên tài liệu của runtime, **ghi nguồn đã tra**, không suy đoán.
- **Không** cài `onnxruntime` Python riêng để thay sherpa-onnx trong phiên này.

**Xong khi:** `s001b_spin_api_check.json` tồn tại, mỗi khẳng định kèm lệnh hoặc đường dẫn tài liệu đã dùng để kiểm.

### Việc 3 (phần A) — Quét số luồng, nhận dạng

Viết `scripts/survey/s001b_asr_threads.py` (dùng lại `bench_asr.build` và `decode_fn`; vòng đo có thêm `cpu_times`). Kết quả: `results/survey/s001b_asr_threads.jsonl`.

Mô hình: `zipformer_vi` (đoạn 10 s, giải mã cả đoạn, như S-001) và `parakeet_tdt_0.6b_v2` (đoạn 10 s).

| Mô hình | Bộ nhân → số luồng `num_threads` |
|---|---|
| zipformer_vi | `P2`: 1, 2, 3, 4 · `P2HT`: 1, 2, 3, 4, 6 · `P4`: 1, 2, 3, 4, 5, 6 · `P4HT`: 1, 2, 4, 6, 8, 10 · `E4`: 1, 2, 3, 4, 5, 6 |
| parakeet_tdt_0.6b_v2 | `P4`: 1, 2, 3, 4, 6 · `E4`: 1, 2, 3, 4, 6 |

(zipformer 27 cấu hình, parakeet 10 cấu hình.) Mỗi dòng: các trường chung của S-001 (`common_fields`), `num_threads`, `logical_cpus_available = len(affinity_cpus)`, `physical_cores_in_set`, `rtf_stats`, `decode_seconds_stats`, `cpu_seconds_total`, `wall_seconds_total`, `cpu_over_wall`, RSS đỉnh.

Nếu Việc 2 cho `sherpa_spin_option_reachable_from_python: true`, chạy lại `zipformer_vi` trên `P4` và `E4` với `num_threads` 2, 3, 4, 6 và tùy chọn tắt chờ bận bật (trường `spin_disabled: true`; 8 cấu hình).

**Thứ tự chạy (cố định):** (i) `zipformer_vi` mặc định, 27 cấu hình; (ii) `zipformer_vi` tắt chờ bận, nếu áp dụng, 8 cấu hình; (iii) `parakeet_tdt_0.6b_v2`, 10 cấu hình, **chạy cuối**. Nếu chủ dự án báo hết giờ khi đang ở (iii), dừng, ghi cấu hình Parakeet chưa đo vào NOTES; phần còn lại không chặn phiên 003, 004.

**Xong khi:** đủ cấu hình (trừ Parakeet nếu hết giờ, có ghi chú); mỗi dòng có `torch_imported: false`, `cpu_over_wall`; không dòng nào thiếu trường.

### Việc 4 (phần B) — Quét số luồng, dịch  **[phiên 003 làm; phiên 002 KHÔNG làm]**

Viết `scripts/survey/s001b_mt_threads.py`. Kết quả: `results/survey/s001b_mt_threads.jsonl`.

Mô hình: `envit5` vi-en (greedy, 30 câu × 10 lượt như S-001), bộ nhân `P2HT`, `P4`, `E4`.

- Biến thể `default` (không đặt biến môi trường): `num_threads` 1, 2, 3, 4, 6 trên mỗi bộ (15 cấu hình).
- Biến thể tắt chờ bận: các biến mà Việc 2 liệt kê trong `ct2_env_variants_applicable` (dự kiến `OMP_WAIT_POLICY=PASSIVE` và/hoặc `KMP_BLOCKTIME=0`), với `num_threads` 2, 4, 6 trên mỗi bộ. Mỗi biến thể là một giá trị `env_variant` riêng trong dòng kết quả.

Mỗi dòng: trường chung, `env_variant`, `variant_applicable`, thời gian dịch một câu (trung vị, p95, max), `cpu_seconds_total`, `wall_seconds_total`, `cpu_over_wall`, RSS đỉnh, số câu lỗi/rỗng.

**Xong khi:** mọi cấu hình có dòng; dòng của biến thể nào không áp dụng ghi `variant_applicable: false`.

### Việc 5 (phần D) — Chạy đồng thời, các cách chia luồng  **[phiên 004 làm; phiên 002 KHÔNG làm]**

Viết `scripts/survey/s001b_concurrent_threads.py` (dùng lại `bench_concurrent.child`, bổ sung bộ nhân bằng cách cập nhật `survey_common.SETS` **trong tiến trình con**, không sửa tệp). Kết quả: `results/survey/s001b_concurrent_threads.jsonl`.

- ASR Zipformer-vi + MT envit5 cùng tiến trình như S-001, mỗi cấu hình 60 s.
- Bộ nhân: `P2HT`, `P4`, `E4`. Cặp (luồng ASR, luồng MT): (2,1), (3,1), (2,2), (3,2), (4,2).
- Biến thể MT: `default` và `best_variant` (biến thể có thời gian dịch p95 thấp nhất ở Việc 4 trên cùng bộ nhân với 2 luồng; nếu không có biến thể áp dụng được thì chỉ chạy `default`). Tổng 15 + (đến 15) cấu hình.
- Ghi thêm trường: `total_threads`, `logical_cpus_available`, `cpu_over_wall` của cả tiến trình.

**Xong khi:** mọi cấu hình có dòng; `torch_imported: false`.

### Việc 6 — Báo cáo  **[phiên 004 làm; phiên 002 KHÔNG làm]**

Viết `results/survey/s001b_report.md` (tiếng Việt, thuật ngữ kỹ thuật tiếng Anh) và bảng sinh tự động bằng `scripts/survey/s001b_make_report.py` (`results/survey/s001b_report_tables.md`). Mọi số truy được tới `tệp:dòng`.

1. **Đầu báo cáo:** cấu hình lỗi; lệch so với thông tin đã chốt; số dòng `noisy_baseline`.
2. **Bảng A:** theo mô hình và bộ nhân — `num_threads`, RTF trung vị/max, `cpu_over_wall`. Tô rõ điểm số luồng mà RTF bắt đầu xấu đi.
3. **Bảng B:** thời gian dịch theo `num_threads` và `env_variant`.
4. **Bảng D:** thời gian dịch một câu và RTF nhận dạng theo (a, m), bộ nhân, biến thể.
5. **Quan sát có số** (không suy diễn): với mỗi bộ nhân, số luồng lớn nhất mà không làm xấu đi; so với `logical_cpus_available` và `physical_cores_in_set`; mối quan hệ giữa `cpu_over_wall` và thời gian giải mã.
6. **Mục "Đề xuất quy tắc chia luồng"**: một bảng ứng viên quy tắc, mỗi dòng kèm bằng chứng `tệp:dòng` (ví dụ "số luồng ASR + số luồng MT ≤ số nhân vật lý khả dụng" nếu dữ liệu ủng hộ). **Chỉ là đề xuất**; Orchestrator quyết định và ghi vào plan engine.
7. **Chưa kết luận được:** những gì cần máy 4-6 nhân thật; ảnh hưởng của các tiến trình nền thật.
8. **Kết quả kiểm tùy chọn tắt chờ bận** (từ Việc 2) và biến thể có tác dụng hay không.

- **Không** viết kết luận chọn mô hình; **không** sửa Bảng 7.2.
- **Xong khi:** mọi con số truy được tới dòng JSONL.

## Điểm dễ sai

| Bẫy | Nguồn |
|---|---|
| Biến môi trường đặt ở tiến trình cha **không** tác dụng nếu runtime đã nạp trước đó; đặt qua `env` của tiến trình con trước khi `import ctranslate2` | OpenMP đọc biến lúc khởi tạo |
| `cpu_percent` của `psutil` tính theo 1 nhân; dùng `cpu_times` (user+system) và thời gian đồng hồ đơn điệu cho `cpu_over_wall` | S-001 `process_cpu_pct_of_one_core` |
| Hai bộ `P2`/`P4` bỏ luồng chị em của siêu phân luồng; `P2HT`/`P4HT` gồm cả hai luồng. Đặt sai danh sách làm kết luận sai về "số nhân" | Bảng bộ nhân |
| Chạy với số luồng lớn hơn bộ nhân là **cố ý** (mô phỏng quá tải); không "sửa" cho khớp | Mục tiêu phiên |
| `import transformers` kéo `torch` vào tiến trình; chỉ phép đo mới cần tránh, và phép đo ở phiên này không dùng `transformers` | S-001 EXP-002 |
| Máy nóng làm các cấu hình sau chậm hơn: giữ nghỉ 30/60 s; tắt máy giữa chừng thì chạy lại, cơ chế bỏ qua cấu hình đã ghi lo phần còn lại | S-001 EXP-005 |
| Không có tệp S-001 nào được sửa — kể cả "chỉ thêm một dòng" vào `survey_common.py` | Ràng buộc |

## Dừng và báo khi

- Không tạo được tiến trình con có `env` riêng, hoặc `psutil.cpu_times` không trả số hợp lý (ví dụ `cpu_over_wall` > số luồng khả dụng + 1 hoặc < 0,1) trong lần thử đầu.
- Mô hình ở `E:\LiveTranslate_models\` thiếu hoặc `verify_models.py` báo lệch hash trước khi bắt đầu.
- Máy không cắm sạc sau 10 phút chờ.
- Cần ghi ngoài phạm vi "Được ghi" hoặc cần sửa một tệp S-001.
- Chủ dự án báo hết giờ: lưu mọi thứ đã đo, ghi checkpoint, dừng; không đo vội để kịp.
- Phát hiện cần sửa hợp đồng, CLAUDE.md hay tài liệu.
- Kết quả mâu thuẫn rõ rệt không giải thích được sau 30 phút (ví dụ cùng cấu hình chạy hai lần lệch hơn 3 lần).

## Tiêu chí hoàn tất (phiên 002)

Orchestrator kiểm toàn vẹn dữ liệu ngay sau phiên (audit nhẹ: đếm dòng, đọc trường, tính lại thống kê từ mảng thô) trước khi cho mở phiên 003. Chạy lại một tập con phép đo (ít nhất 3 lần mỗi ô, chênh lệch trung vị ≤ 15% hoặc giải thích được) làm ở audit cuối sau phiên 004.

- [ ] `s001b_common.py` chạy được; thử nghiệm ngắn ghi ra dòng có `cpu_seconds_total`, `wall_seconds_total`, `cpu_over_wall`.
- [ ] `s001b_spin_api_check.json` có ba mục (sherpa, ORT, runtime OpenMP của CTranslate2), mỗi mục kèm nguồn; có `ct2_env_variants_applicable` (đầu vào của phiên 003).
- [ ] `s001b_asr_threads.jsonl`: đủ 27 cấu hình Zipformer-vi (+ 8 cấu hình tắt chờ bận nếu áp dụng) và 10 cấu hình Parakeet. Parakeet được phép dở dang nếu hết giờ; báo cáo ghi chính xác cấu hình nào chưa đo. Mọi dòng có `torch_imported: false`, `affinity_set`, `affinity_cpus`, `core_limit_simulated`, `cpu_over_wall`, `baseline_cpu_pct`, `noisy_baseline`, `audio_source`.
- [ ] `git status --short -- scripts results` chỉ thấy tệp mới trong `scripts/survey/` (tên `s001b_*`, `README_s001b.md`, tùy chọn `requirements-s001b-extra.txt`) và `results/survey/s001b_*`; `git diff --stat -- scripts/survey` trên các tệp S-001 cũ trống. (Thay đổi ở `.plans/`, `.reviews/`, `CLAUDE.md` là của Orchestrator, không tính.)
- [ ] Khối checkpoint ở đầu `scripts/survey/s001b_main.py` theo "Ghi chú bàn giao".
- [ ] Không có bước nào dùng GPU hay thay đổi cài đặt máy.

## Ghi chú bàn giao

- Khối checkpoint theo khuôn giao thức 07 ở đầu `scripts/survey/s001b_main.py` (tệp điều phối: phiên này viết khung gọi Việc 2-3 qua tham số `--phase`; phiên 003, 004 thêm phase `mt`, `conc`, `report` và cập nhật checkpoint): `workflow: survey`, `clause: none`, `component: main`. Sai lệch có chủ đích so với bảng giá trị mở rộng của giao thức 07 giống S-001, Orchestrator chấp nhận riêng cho phiên khảo sát. `last_updated_by`: `coding-agent@<ngày từ đồng hồ>#001`; `last_updated_at` lấy từ đồng hồ máy bằng lệnh, không ghi tay.
- EXPERIENCES chỉ gồm điều đã đúc kết từ vấn đề đã giải; UNSOLVED_PROBLEMS chỉ thêm lượt thử; EVIDENCE mỗi khẳng định một mục kèm lệnh kiểm; NOTES có `written_at` và ghi rõ: cấu hình nào đã đo / chưa đo, lệnh để chạy tiếp, giờ bắt đầu và kết thúc từng đợt đo.
- Tạo `scripts/survey/README_s001b.md` ngắn: thứ tự chạy, ý nghĩa mỗi tệp đầu ra.
- Ước tính thời gian (phiên này): viết mã khoảng 30-60 phút (máy dùng được); đo khoảng 70-100 phút (Zipformer 27 cấu hình ≈ 45 phút; tắt chờ bận 8 cấu hình ≈ 15 phút; Parakeet 10 cấu hình ≈ 40 phút). Chạy nền; ghi tiến độ từng cấu hình vào `results/survey/_s001b_run.log` (tệp này đã nằm trong `.gitignore`).

## Báo cáo

Agent gửi lại đúng khuôn (ngắn, không kể lại các bước):

1. **Kết luận một dòng:** làm được những việc nào trong Việc 1-3 (phiên này); việc nào chưa; số cấu hình ASR đã đo / chưa đo.
2. **Phát hiện đáng chú ý nhất** (tối đa 5 dòng): số luồng bắt đầu xấu đi ở đâu; biến thể tắt chờ bận có tác dụng không; sherpa-onnx có phơi tùy chọn không.
3. **Bảng đối chiếu tiêu chí hoàn tất:** từng ô kèm lệnh đã chạy và kết quả thật dán nguyên văn.
4. **Câu hỏi và điều chưa chắc.**
5. **Đường dẫn các tệp đã tạo.**
6. **Điều agent đã thử nhưng không thành công.**
