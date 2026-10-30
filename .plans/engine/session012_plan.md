# Plan phiên 012 — engine (E-009c: phép đo máy bền, dọn sau đợt 8)

Mã trong roadmap: E-009c · Soạn: Orchestrator, 30/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:**
- Audit tích hợp đợt 8, mục R2 (điều kiện C2: phải sửa trước Cổng chặng 2). Agent **không** đọc biên bản: mọi điều cần làm đã chép vào đây.
- Hợp đồng 1.2.0 (không đổi trong phiên này).
- Tài liệu 02 Bảng 7.2 (ngưỡng, **không nới**) và Bảng 4.9 (tuning theo mức).
- `CLAUDE.md`: quy ước 2, 7, 8, 13; điều cấm 3, 4, 7, 11.

## Bối cảnh

Phép đo máy (`POST /machine/assess` → `translate_live.run_calibration` → `assess_machine.choose_tier`) quyết định mức máy, và mức máy quyết định tuning: `below_minimum` **tắt chữ tạm**.

Ngày 28/10, trên máy phát triển (i5-12450HX, 4 nhân P + 4 nhân E, 12 luồng, 31,7 GB, cắm sạc), chủ dự án đo 7 lần liên tiếp với cùng hai đoạn mẫu (`engine\calibration\cal_vi.wav`, `cal_en.wav`, 44,1 kHz, 13 s, 5 câu). Kết quả có đủ cả ba mức: 1 `recommended`, 2 `minimum`, 4 `below_minimum`. Nhật ký cho thấy:

| | Đoạn vi (Zipformer) | Đoạn en (Parakeet) |
|---|---|---|
| `value_ms` của `final_emitted` qua 7 lần | 62-672 ms, ổn định | 266-4625 ms |
| `decode_ms` câu chốt qua 7 lần | 31-188 ms | 203-1672 ms (5-8 lần giữa các lần đo) |

- Lần chậm là **cả đoạn en chậm**: máy tính chậm hơn thật ở lần đo đó, không phải chờ VAD.
- Mở thêm Edge và Visual Studio **không** làm số xấu hơn. Lần 1 (máy đang bận) ra `minimum`; các lần máy rảnh ra `below_minimum`.
- Phép gộp hiện tại (lấy giá trị lớn nhất trên ~10 câu của **một** lần chạy) khuếch đại dao động, nhưng không phải nguồn gốc.

Giả thuyết chưa kiểm:
- (H1) Windows điều tiết năng lượng tiến trình nền (EcoQoS / "chế độ hiệu quả"), hoặc xếp luồng nhận dạng duy nhất (`asr_threads = 1`, quy tắc R1 của S-001b) lên nhân E.
- (H2) Dao động theo trạng thái máy tại thời điểm đo; chỉ gộp nhiều lượt mới đỡ.

Phiên này **đo trước, sửa sau**: Việc 1 là thí nghiệm có tiêu chí chọn chốt sẵn (Việc 2), để kết luận không phụ thuộc lời giải thích của ai.

## Làn và phạm vi ghi

- **Cấu hình làn:** `.plans/lanes/wave9.toml`. Đợt 9 có ba làn: **E-009c** (làn này), **S-002** (`scripts/survey/s002_*`, `results/survey/s002_*`), **P-000** (`results/packaging/p000_*`; dựng ngoài kho).
- **Được ghi:**
  - `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`). Làn này là chủ mọi tệp dùng chung của engine trong đợt.
  - Tệp **mới** `results/engine/e009c_*`.
- L1-L10 của `.plans/lanes.md` áp dụng.

## Cổng yên lặng (quan trọng)

Việc 1 cần máy **yên** khoảng 45-60 phút. S-002 (PhoWhisper, COMET) và P-000 (PyInstaller) đều nặng CPU. Thứ tự bắt buộc:

1. Người vận hành mở **E-009c trước**, một mình.
2. Agent làm Việc 0, viết công cụ thí nghiệm, chạy thử ngắn, rồi chạy Việc 1. Trong lúc đó không phiên nào khác được chạy.
3. Xong Việc 1, agent in rõ một dòng: **`CỔNG YÊN LẶNG: XONG — có thể mở S-002 và P-000`**, rồi làm tiếp Việc 2-5 (không cần máy yên).
4. Người vận hành mới mở S-002 và P-000.

Việc 4 có một lần đo xác nhận ngắn (8 lần đo, khoảng 10 phút) cũng cần máy yên. Agent hỏi người vận hành bằng một dòng **`CẦN MÁY YÊN ~10 PHÚT`** và chờ người vận hành trả lời "ok" trước khi đo. Đây là câu hỏi duy nhất được phép trong phiên.

## Ràng buộc

- **Ngưỡng Bảng 7.2 giữ nguyên** (`assess_machine/configs.toml`: 1000/300 ms cho `recommended`, 1500/500 ms cho `minimum`). Không đổi ngưỡng để mức "đẹp" hơn (điều cấm 11).
- **Không đổi hợp đồng.** Không thêm trường cho `calibration_result`, `machine_profile`; không thêm tên sự kiện nhật ký. Công cụ thí nghiệm đọc dữ liệu từ nhật ký đã có (`final_emitted` với `value_ms` và `detail decode_ms=…`, `translate_done`, `calibration_run`, `tier_chosen`).
- **Không tạo âm thanh** (cấm 4): chỉ dùng hai đoạn mẫu thật của chủ dự án trong `engine\calibration\`. Các tệp này **không vào git** và không chép đi đâu.
- **Không thêm thư viện** vào `engine\requirements.txt`. Đặt ưu tiên, affinity, điều tiết năng lượng bằng `ctypes` (thư viện chuẩn) và API Windows.
- Đo bằng đồng hồ đơn điệu (quy ước 7). Ghi máy đo, số nhân, nguồn điện (cắm sạc hay pin), phiên bản thư viện vào mọi kết quả. Lần đo giới hạn nhân ghi rõ **giả lập** (quy ước 8).
- Không cần quyền admin cho mọi thứ trong phiên.
- **Giao diện đóng băng** (chủ dự án chốt 30/10): không đụng `ui/`. Nếu thời gian đo máy mới vượt 60 s (câu trên giao diện ghi "20-60 giây"), chỉ ghi vào "Cần Orchestrator biết"; Orchestrator đưa vào backlog U-006.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan này (toàn bộ).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2h.
4. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
5. `engine/README_dev.md` mục "Máy và hiệu chuẩn", "`engine replay-web`".
6. Khối checkpoint của `translate_live/services.py`, `assess_machine/services.py`, `main.py`, `cross_cutting/web_server/launcher.py`.
7. `tests/publish_subtitles/measure_f4.py`: mẫu một công cụ đo nằm trong `tests/` nhưng không phải test.

## Việc 1 — Thí nghiệm (máy yên)

Viết `engine/tests/assess_machine/calibration_experiment.py`: công cụ, không phải test, pytest không thu thập. Chạy bằng `engine\.venv\Scripts\python`.

| # | Điểm | Quyết định |
|---|---|---|
| T1 | Dữ liệu | Thư mục dữ liệu tạm **mới** ngoài kho (`%TEMP%\lt-e009c-<thời điểm>`), nhập 4 gói từ `E:\LiveTranslate_models\packs\*-1.0.0.zip` bằng `engine --mode cli import-pack`. Đoạn mẫu: `engine\calibration\` như engine dùng |
| T2 | Một điều kiện | Mỗi điều kiện khởi động **một** tiến trình `engine --mode web --no-browser` (tiến trình con), đọc dòng `listening:` ở stderr (token chỉ giữ trong bộ nhớ, **không ghi ra tệp hay màn hình**). Gọi `POST /machine/assess {"force_recalibration": true}` **8 lần liên tiếp**, nghỉ 10 s giữa hai lần, rồi dừng engine bằng Ctrl+C (CTRL_BREAK) theo PID |
| T3 | Năm điều kiện, theo thứ tự | `default`; `no_throttling`: tắt điều tiết tốc độ thực thi của tiến trình con bằng `SetProcessInformation(…, ProcessPowerThrottling, {Version 1, ControlMask EXECUTION_SPEED, StateMask 0})`; `high_priority`: `HIGH_PRIORITY_CLASS`; `affinity4`: `SetProcessAffinityMask` 4 luồng logic đầu, **giả lập** máy mức tối thiểu (chủ dự án chọn cách b, 30/10); `no_throttling_affinity4`. Mọi thiết lập đặt lên tiến trình con **trước** lần đo đầu. Ghi thiết lập có đặt được không (mã lỗi Win32 nếu không) |
| T4 | Ghi | Mỗi lần đo một dòng vào `results/engine/e009c_calibration_runs.jsonl` (tệp mới; chạy lại thì ghi thêm, không xóa): `condition`, `run_index`, `wall_ms`, `mono_ms`, `tier`, `measurements`, `elapsed_s`, theo từng đoạn (`language`) danh sách `value_ms` và `decode_ms` của mọi `final_emitted`, danh sách `translate_done.value_ms`, `power_source` (`GetSystemPowerStatus`), CPU, số nhân, phiên bản thư viện. Đọc từ `logs\engine-*.jsonl` của thư mục tạm. **Không có chữ, không có token** |
| T5 | Chạy thử | Trước Việc 1 thật: một điều kiện, 2 lần đo, để kiểm công cụ (ghi vào tệp `results/engine/e009c_calibration_dryrun.jsonl` riêng) |
| T6 | Thời lượng | Khoảng 5 × 8 × (35-60 s + 10 s) = 40-60 phút. Đầu công cụ in giờ dự kiến xong |

## Việc 2 — Phân tích và lựa chọn (tiêu chí chốt sẵn)

Viết `engine/tests/assess_machine/calibration_analysis.py`. Đầu vào: tệp của Việc 1. Đầu ra: `results/engine/e009c_calibration_report.md` (tiếng Việt).

Với mỗi điều kiện:
- phân bố mức;
- theo từng lần: `finalize` lớn nhất của đoạn vi, của đoạn en; trung vị `decode_ms` câu chốt của đoạn en;
- **độ dao động** `S` = (lớn nhất ÷ nhỏ nhất) của trung vị `decode_ms` đoạn en qua 8 lần;
- `asr_rtf`, `translate_ms`.

**Mô phỏng phép gộp** trên dữ liệu đã ghi. Mỗi "lượt" là một lần đo trong 8 lần. Ghép các lượt liên tiếp thành một "lần đo máy" giả định:
- **G0** (hiện tại): 1 lượt, lấy lớn nhất của mọi câu.
- **G1**: 2 lượt gộp chung (≥ 20 câu), lấy p95 hạng gần nhất, đúng nghĩa Bảng 7.2.
- **G2**: 3 lượt, mỗi lượt lấy lớn nhất, rồi lấy **trung vị** ba giá trị.

Mức "chuẩn" của một điều kiện = mức tính từ p95 của **mọi** câu trong 8 lượt của điều kiện đó. **Tỷ lệ khớp** của một phép gộp = số lần đo giả định (cửa sổ trượt qua 8 lượt) cho đúng mức chuẩn ÷ tổng số.

**Chọn, theo đúng thứ tự, không thêm điều kiện:**

| Bước | Quy tắc |
|---|---|
| L1 — thiết lập tiến trình | Chọn `no_throttling` nếu `S(no_throttling) ≤ 1,5` **và** `S(default) ≥ 2` **và** cả 8 lượt của `no_throttling` cùng mức. Không đạt thì xét `high_priority` theo đúng điều kiện đó. Cả hai không đạt: không áp thiết lập nào |
| L2 — phép gộp | Trên điều kiện "default + thiết lập đã chọn ở L1" (không chọn thì `default`): chọn phép gộp **rẻ nhất** (G0 < G1 < G2) có tỷ lệ khớp **≥ 90 %** |
| L3 — giới hạn | Phép gộp đã chọn phải cho thời gian đo máy ước tính **≤ 90 s** trên máy này (G1 ≈ 2 lượt, G2 ≈ 3 lượt) |
| Không đạt | Không phép gộp nào qua L2 và L3: **dừng và báo**, kèm báo cáo Việc 2. Không tự chế quy tắc khác |

Báo cáo ghi rõ con số nào là **giả lập** (`affinity4`). Kết quả `affinity4` không dùng để chọn, chỉ là số tham khảo cho Cổng chặng 1-2 (chủ dự án chọn giả lập trước, máy thật sau).

## Việc 3 — Sửa engine theo lựa chọn

| # | Điểm | Quyết định |
|---|---|---|
| S1 | Thiết lập tiến trình (nếu L1 chọn) | Một hạ tầng cắt ngang mới `engine/cross_cutting/process_qos.py`: hàm áp thiết lập cho **chính tiến trình engine**, chỉ trên Windows. Lỗi API thì một dòng stderr không chứa chữ nào khác, không ném. Main gọi đúng một lần lúc khởi động ở **mọi** chế độ (cli, web; desktop sau này), trước khi dựng Router. Tên thiết lập và bật/tắt nằm ở `configs/engine.toml` (mục mới `[process_qos]`), mặc định theo L1. Test: hàm gọi đúng API với đúng cấu trúc (giả `ctypes`); Main gọi đúng một lần; nền khác Windows thì không làm gì |
| S2 | Phép gộp (nếu L2 chọn G1 hoặc G2) | `translate_live.run_calibration` phát mỗi đoạn `calibration_passes` lượt (Configs, theo L2). Lần dịch khởi động chỉ ở lượt đầu. Gộp đúng như mô phỏng: G1 = p95 hạng gần nhất trên các câu của mọi lượt; G2 = trung vị của các giá trị lớn nhất từng lượt. `calibration_min_sentences` áp **từng lượt**. `asr_rtf` = CPU tiến trình / giây âm thanh của **mọi lượt** (định nghĩa không đổi). Cập nhật `calibration_wait_margin_s` nếu cần. Test: số lượt, phép gộp trên dữ liệu đặt sẵn có đáp án tính tay, lượt hai không khởi động dịch, 422 khi một lượt dưới số câu tối thiểu. Hình dạng `calibration_result` không đổi |
| S3 | Nếu L2 giữ G0 | Không đổi `run_calibration`. Ghi lý do vào checkpoint |
| S4 | README | Mục "Máy và hiệu chuẩn": định nghĩa mới, thời gian đo, thiết lập tiến trình, đường dẫn tới báo cáo Việc 2 |

## Việc 4 — Đo xác nhận (máy yên, ~10 phút)

Hỏi người vận hành theo mục "Cổng yên lặng". Chạy lại công cụ Việc 1 với **engine đã sửa**, điều kiện `default` (thiết lập tiến trình, nếu có, giờ do engine tự áp), 8 lần đo **máy thật** (mỗi lần đo = mọi lượt của phép gộp đã chọn). Ghi vào `results/engine/e009c_calibration_confirm.jsonl`.

Đạt khi 8/8 lần ra **cùng một mức**. Không đạt thì ghi nguyên vào báo cáo, không đổi tiêu chí.

## Việc 5 — Dọn sau đợt 8

| # | Điểm | Quyết định |
|---|---|---|
| D1 | F1 của E-009b | `test_web_engine_process_end_to_end`: các bước kiểm tra máy cần đọc phần cứng Windows (`POST /machine/assess`, `PUT /machine/tier` lúc chưa có hồ sơ) chỉ chạy khi `sys.platform == "win32"`. Các bước khác chạy mọi nơi. Mục tiêu: test xanh trên Linux |
| D2 | F2 của E-009b | Quá số kết nối WebSocket giữ nguyên hành vi (từ chối bắt tay, HTTP 403). Orchestrator sửa chú thích hợp đồng ở 1.2.1. Không đổi mã; test hiện có khóa 403 giữ nguyên |
| D3 | N1 của E-009b | README mục "`engine replay-web`": phiên tệp không có `session_started` (tier `none` không thuộc `tier_name`), nên `GET /session/current` là `{active: true, current: null}` suốt phiên, không chỉ lúc chờ giao diện |

## Dừng và báo khi

- Việc 2 không chọn được phép gộp (mục "Không đạt").
- API Windows cần quyền admin, hoặc làm engine không chạy được trên Windows 10.
- Cần đổi hợp đồng (trường, sự kiện, mã lỗi) hay ngưỡng Bảng 7.2.
- Cần ghi ngoài `engine/**` và `results/engine/e009c_*`.

## Tiêu chí hoàn tất

1. **Cả bộ test engine** xanh 3 lần liên tiếp trên Windows, dán số (làn này là cả layer). Test mô hình thật (`-m e2e`) với `LT_PACKS_DIR`, `LT_MODELS_DIR`: dán số.
2. Có ba tệp `results/engine/e009c_calibration_runs.jsonl`, `e009c_calibration_report.md`, `e009c_calibration_confirm.jsonl`, và kết luận L1-L3 viết đúng theo bảng của Việc 2.
3. Việc 4: 8/8 cùng mức, hoặc ghi rõ không đạt.
4. **Phép cắn** (tự làm, mỗi phép một test đỏ):
   - (1) phép gộp quay về lấy lớn nhất của một lượt;
   - (2) lượt hai cũng khởi động dịch;
   - (3) bỏ kiểm số câu tối thiểu ở lượt hai;
   - (4) Main không gọi `process_qos` (nếu S1 làm);
   - (5) `process_qos` ném lỗi khi API thất bại.
5. `check_scope ... wave9.toml check`: phần của làn này chỉ trong `engine/**` và `results/engine/e009c_*`.

## Báo cáo

- Kết luận một dòng.
- Bảng chính của Việc 2 (theo điều kiện: phân bố mức, `S`, tỷ lệ khớp G0/G1/G2) và lựa chọn L1-L3.
- Kết quả Việc 4.
- Thay đổi mã, lệnh và kết quả thật, phép cắn.
- Thời gian đo máy mới.
- "Cần Orchestrator biết".
- Điều chưa kiểm.

Báo cáo là lời khai: Orchestrator tự chạy lại công cụ phân tích trên tệp jsonl và kiểm lựa chọn theo đúng bảng.
