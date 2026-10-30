# Plan phiên 004 — bench (B-004: `bench run-ui`, độ trễ tới lúc giao diện vẽ)

Mã trong roadmap: B-004 · Soạn: Orchestrator, 26/10/2026 · Bản 1.0 · Trạng thái: chính thức, mở khi hợp đồng 1.2.0 đã duyệt và nằm ở `.contracts/`

**Căn cứ:**
- Hợp đồng **1.2.0**:
  - `run_replay.run_ui_cli` (`bench run-ui`);
  - kiểu `web_replay_order`, `web_ready_info`;
  - trường mới `run_manifest.ui_client_id`, `run_manifest.ui_browser`, `run_score.unassigned_segments`, `latency_stats.finalize_decode_ms`;
  - `translate_live.run_web_file_session` (`engine replay-web`), khuôn `cli`;
  - luật fragment (`view=subtitles_only`), luật tín hiệu sẵn sàng;
  - chú thích `log_event_names` (ý nghĩa `value_ms`/`count`/`detail` của `final_emitted`, `message_sent`, `ui_rendered`, `clock_offset_estimated`);
  - chú thích `render_ack` (xác nhận dồn);
  - nghĩa `ERR_ENGINE_FAILED`.
- `.plans/contract_1_2/decisions.md` mục 2.1 (luồng đo).
- Plan B-003 bảng M (định nghĩa độ trễ theo mốc engine); tài liệu 03 Phần 5; tài liệu 02 Bảng 7.2.
- Audit đợt 6 và E-009 (N4). Agent **không** đọc biên bản: mọi điều cần làm đã chép vào đây.
- `CLAUDE.md`: quy ước 3, 7, 8, 9, 13, 16; điều cấm 4, 8, 10, 11, 12.

## Bối cảnh và phạm vi

B-003 tính ba độ trễ (`first_text_ms`, `finalize_ms`, `translation_ms`) theo **mốc trong engine**, vì chặng 1 chưa có giao diện. Cổng chặng 2 cần độ trễ **tới lúc giao diện vẽ**. Hợp đồng 1.2.0 thêm `engine replay-web`: engine phát một phiên tệp và có máy chủ cục bộ để một trình duyệt mở giao diện chỉ phụ đề. Phiên này thêm `bench run-ui` để chạy lệnh đó, mở giao diện bằng trình duyệt tự động, rồi chấm điểm theo mốc `ui_rendered` của đúng giao diện đó.

| Thành phần | Làm |
|---|---|
| `run_replay` | Lệnh `bench run-ui`: gọi `engine replay-web`, đọc tệp sẵn sàng, mở trình duyệt, ghim nhân, lấy `ui_client_id`; ghi hai trường mới của `run_manifest` (cả `bench run`, với giá trị `null`) |
| `score_run` | Độ trễ theo mốc giao diện khi có `ui_client_id`; `finalize_decode_ms`; `unassigned_segments` |
| `summarize_runs` | Nguồn mốc theo từng cấu hình; bảng giải mã/chờ VAD; cảnh báo câu không quy được |

**Không làm:** sửa `engine/` hay `ui/`; định nghĩa lại `asr_rtf` (Orchestrator tự tính ở audit); đo chính thức trên `ds-clean` (việc sau, máy yên); bộ kiểm tra `test` (chỉ dùng một lần ở O-4).

## Làn và phạm vi ghi

- **Cấu hình làn:** `.plans/lanes/wave8.toml`. Ba làn chạy song song:
  - **B-004** (làn này);
  - **E-009b** (`engine/**`): làm chính `engine replay-web` mà bạn gọi;
  - **U-004** (`ui/**`).
  Không đọc, không sửa thư mục của hai làn kia. Engine chỉ được biết qua hợp đồng, mục "Giao diện với `engine replay-web`" dưới đây, và `engine/README_dev.md` **sau khi** E-009b xong.
- **Được ghi:** `bench/**`. Chủ `bench/main.py`, `bench/requirements*.txt`, môi trường ảo của bench.
- **Thư viện mới:** `playwright` từ PyPI vào `bench/requirements.txt`. Ghim chính xác **bản mới nhất phát hành ít nhất 14 ngày trước ngày bạn chạy**. Cài theo quy ước 16. **Không** chạy `playwright install`: dùng Edge có sẵn trên máy (`channel="msedge"`). Không tải trình duyệt nào khác (điều cấm 8).
- **Ngoài kho:** thư mục lần chạy và dữ liệu engine của bạn ở thư mục tạm, không ở `results/`.
- L1-L10 của `.plans/lanes.md` áp dụng.

## Ràng buộc

- **Điều cấm 4:** thư mục lần chạy trong test là dụng cụ do mã dựng (`synthetic_run_*`, thư mục tạm của pytest), không bao giờ trình bày như số đo.
- **Token:** tệp sẵn sàng chứa token. Đặt nó trong một thư mục tạm **riêng**, ngoài thư mục lần chạy. Đọc xong xóa ngay, kể cả khi đọc lỗi. Không ghi `ui_url` hay token vào thư mục lần chạy, stderr, `details` hay nhật ký của bench. Trước khi dùng stderr của engine ở bất cứ đâu, thay mọi `token=<giá trị>` bằng `token=<redacted>`.
- **Quy ước 8:** mỗi lần chạy ghi tên, phiên bản và chế độ trình duyệt (`ui_browser`). Có giới hạn nhân mà không ghim được trình duyệt thì ghi rõ là giả lập một phần.
- **Giao diện:** chỉ mở bằng `view=subtitles_only` (giao diện chỉ nghe, không đo máy, không bắt đầu/dừng phiên). Không bấm gì trên trang, không đọc DOM để tính số đo: số đo chỉ lấy từ nhật ký engine.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2.
2. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
3. Hợp đồng 1.2.0: changelog v1.2.0, rồi các mục ở "Căn cứ". `.plans/contract_1_2/decisions.md` mục 2.1.
4. Plan B-003 bảng M; khối checkpoint của `run_replay`, `score_run`, `summarize_runs`; `bench/tests/run_replay/fakes/fake_engine.py`.

## Giao diện với `engine replay-web` (chép từ plan E-009b, bản đang làm)

1. Dòng lệnh: `<engine> --mode cli --data-root <D> replay-web --input <tệp web_replay_order> --ready-file <đường dẫn tuyệt đối>`. Tệp sẵn sàng **chưa được tồn tại**, thư mục cha có sẵn.
2. Engine mở máy chủ (127.0.0.1, cổng ngẫu nhiên, token mới), **không in địa chỉ**. Khi máy chủ nhận kết nối, engine ghi nguyên tử `{"ui_url": "http://127.0.0.1:<cổng>/#api=…&token=…"}` vào tệp sẵn sàng.
3. Engine chờ tối đa `ui_wait_ms` tới khi có một giao diện đã mở luồng phụ đề **và** đã hỏi giờ. Không có → thoát với nhãn 503 (`ERR_NOT_READY`), mã thoát 8.
4. Có → phát phiên tệp đúng như `engine replay`, giữ máy chủ thêm `ui_linger_ms`, tắt máy chủ (WebSocket đóng 1001), xóa tệp sẵn sàng nếu còn, rồi in **một** dòng JSON `session_summary` ra stdout, mã thoát 0.
5. Miền engine nhận: `ui_wait_ms` 1 000-600 000; `ui_linger_ms` 0-60 000. Ngoài miền → 400.
6. Trong lúc chạy, `POST /session/start` và kiểm tra máy trả 409. Giao diện chỉ phụ đề vẫn đọc được `GET /session/current` và `GET /settings`.

Hành vi thật khác bản này thì dừng và báo. Đừng tự chỉnh theo mã engine.

## Việc 1 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| Q1 | `bench run-ui` | Cùng input `replay_order`, cùng thứ tự với `bench run` (thư mục dữ liệu riêng, nhập gói, ghép âm thanh, lấy mẫu tài nguyên, chép nhật ký, `run_manifest`, lặp). Chỉ khác bước chạy engine và bước mở giao diện. Dùng chung Services, có tham số chế độ; không chép mã |
| Q2 | Gọi engine | `web_replay_order = { session: <đúng file_session_request mà bench run dựng>, ui_wait_ms, ui_linger_ms }`. Configs: `ui_wait_ms = 60000` (lần đầu mở Edge có thể chậm), `ui_linger_ms = 3000`. Tệp sẵn sàng: `ready.json` trong một `tempfile.mkdtemp()` riêng, xóa thư mục sau lần chạy. Hết hạn tổng của lần chạy giữ công thức của B-002 R7, cộng `ui_wait_ms` |
| Q3 | Chờ tệp sẵn sàng | Hỏi mỗi `ready_poll_ms` (50) tới `ready_timeout_s` (60). Dừng sớm nếu engine đã thoát. Đọc JSON chặt: đúng một khóa `ui_url`, chuỗi bắt đầu bằng `http://127.0.0.1:` và có `#`. Xóa tệp ngay sau khi đọc, cả khi sai. Không có tệp đúng hạn, hoặc tệp sai → giết cây engine, `502 ERR_ENGINE_FAILED`, `details` bắt đầu bằng `ui:` |
| Q4 | Trình duyệt | Adapter `BrowserSession` dùng Playwright đồng bộ. Configs: `browser_channel = "msedge"`, `headless = true`, `viewport = 1280×720`. Mỗi lần chạy một trình duyệt mới và một context mới (`sessionStorage` sạch, không hồ sơ lưu). Mở `ui_url + "&view=subtitles_only"`. Không thao tác gì thêm trên trang. Đóng trình duyệt trong `finally`, sau khi engine đã thoát. Không mở được → giết cây engine, `502`, `details` bắt đầu bằng `browser:` |
| Q5 | `ui_browser` | `"<channel> <browser.version> <headless|headed>"`, cộng `" pinned=<n>"` hoặc `" unpinned"` khi có `cpu_core_limit`. `bench run` ghi `null` |
| Q6 | Ghim nhân | Có `cpu_core_limit` thì ghim **cả cây tiến trình trình duyệt** vào đúng tập nhân của engine. Tìm bằng `psutil`: các tiến trình con (đệ quy) của tiến trình bench có tên trong Configs `browser_process_names` (`msedge.exe`, `chrome.exe`, `chromium`, `headless_shell`), sinh sau lúc mở. Lặp trong cửa sổ `affinity_settle_ms` như engine, và mỗi lần lấy mẫu. Không ghim được tiến trình nào → `unpinned`, một dòng stderr "giả lập một phần: trình duyệt không bị giới hạn nhân". Không làm hỏng lần chạy |
| Q7 | `ui_client_id` | Sau khi chép nhật ký: tập `client_id` khác `null` của mọi sự kiện `clock_offset_estimated` và `ui_rendered`. Đúng một → ghi vào `run_manifest`. Không có hoặc hơn một → lần chạy hỏng, `502`, `details` `ui: <n> client_id` |
| Q8 | Đọc `run_manifest` cũ | Manifest thiếu hai khóa mới không còn đúng hợp đồng: `read_run` từ chối như mọi manifest sai hình dạng. README: chạy lại các lần chạy trước 1.2.0 |
| Q9 | Độ trễ theo mốc giao diện | Khi `ui_client_id` khác `null`: xem bảng U dưới. `ui_rendered` của `client_id` khác, hay của `session_id` khác phiên của lần chạy, bị bỏ. Khi `ui_client_id` là `null`: giữ đúng bảng M của B-003. `ui_rendered` có trong nhật ký thì bỏ qua, thay cho `ValueError` hiện nay |
| Q10 | `finalize_decode_ms` | `percentile_pair` của `decode_ms` đọc từ `detail` của `final_emitted` (khớp `^decode_ms=(\d+\.\d)$`; không khớp → `422`, vì nhật ký trái hợp đồng). Cách tính phân vị như M2 |
| Q11 | `unassigned_segments` | Số `final_emitted` có `stream_ms` (mốc dứt câu) nằm ngoài mọi khoảng `[start_stream_ms, end_stream_ms]` của `clip_offsets`. Thay dòng stderr cũ bằng trường này |
| Q12 | Báo cáo | Nguồn mốc theo từng cấu hình (`label`): mọi lần chạy có `ui_client_id` → "ui"; không lần nào có → "engine"; lẫn lộn → `400 ERR_VALIDATION` "runs mix latency sources". Lời rào "chặng 1, chưa có mốc giao diện" chỉ in khi nguồn là "engine". Thêm cột `finalize_decode_ms` (trung vị, p95) và "chờ VAD ≈ trung vị `finalize_ms` − trung vị `finalize_decode_ms`" (ghi rõ là xấp xỉ). Cấu hình có `unassigned_segments > 0` vào khối cảnh báo |

### Bảng U — độ trễ theo mốc giao diện

Ký hiệu, tất cả theo đồng hồ hệ thống của engine (`wall_ms` của sự kiện):
- `t_ref(câu)` = `wall_ms(final_emitted) − value_ms(final_emitted)`: lúc dứt câu, đúng mốc mà M1 dùng.
- `t_start(câu)` = `wall_ms(partial_emitted với count = 1) − value_ms(của sự kiện đó)`.
- `render(seq)` = nhỏ nhất của `peer_wall_ms − clock_offset_ms` trên các `ui_rendered` của `ui_client_id` có `count ≥ seq` (**xác nhận dồn**). `clock_offset_ms` là của `clock_offset_estimated` gần nhất cùng `client_id`, ghi trước sự kiện `ui_rendered` đó.

| Đại lượng | Bản tin | Công thức |
|---|---|---|
| `first_text_ms` | `message_sent` đầu tiên của câu có `detail` `source_partial` (không có thì `source_final`) | `render(seq) − t_start` (không có `partial_emitted` count 1 thì dùng `t_ref` và ghi NOTES) |
| `finalize_ms` | `message_sent` `source_final` của câu | `render(seq) − t_ref` |
| `translation_ms` | `message_sent` `translation` của câu | `render(seq) − t_ref` |
| `translate_only_ms` | không đổi (M1) | |

Điều kiện:
- Bản tin không có `ui_rendered` nào phủ (`count ≥ seq`) thì bỏ khỏi mẫu. Quá `max_unacked_ratio` (Configs 0,02) số bản tin cần đo của lần chạy không có xác nhận → `422 ERR_DATASET_INVALID` (`details` `unacked <n>/<m>`). Dưới ngưỡng: một dòng stderr.
- `render(seq) − wall_ms(message_sent)` âm quá `clock_tolerance_ms` (Configs 20) nghĩa là đồng hồ lệch hay ghép sai: `422`.

## Việc 2 — `run_replay`

Làm Q1-Q8.

Engine giả (`bench/tests/run_replay/fakes/fake_engine.py`) thêm lệnh `replay-web`, mô phỏng đúng mục "Giao diện với `engine replay-web`" với các chế độ:
- ghi tệp sẵn sàng chậm;
- không ghi tệp;
- tệp sai;
- thoát 503;
- nhật ký có không, một, hoặc hai `client_id`;
- in một chuỗi `token=` ra stderr.

Trình duyệt giả cho `BrowserSession` ghi lại URL đã mở và thứ tự mở/đóng.

Test:
- `&view=subtitles_only` có trong URL mở;
- tệp sẵn sàng đã xóa, cả khi sai;
- không có token ở bất kỳ tệp nào trong thư mục lần chạy, ở stderr của bench hay ở `details`;
- trình duyệt đóng sau khi engine thoát, cả khi lỗi;
- ghim nhân (dùng `psutil` giả);
- 502 của từng lỗi ở Q3, Q4, Q7;
- `bench run` ghi hai khóa mới là `null`;
- test đối chiếu hợp đồng của `replay_order`, `run_manifest` và của nhãn `run_ui_cli` khớp YAML 1.2.0.

Một test với trình duyệt thật (mở một trang tĩnh do test dựng, không cần engine), chỉ chạy khi có biến `LT_BENCH_BROWSER_TEST=1`. Mặc định bỏ qua, vì máy kiểm của Orchestrator không có Edge.

## Việc 3 — `score_run` và `summarize_runs`

Làm Q9-Q12 và bảng U. Test bằng nhật ký tổng hợp nhỏ có số biết trước:
- xác nhận dồn: một `ui_rendered` phủ nhiều bản tin;
- bỏ `client_id` lạ và phiên lạ;
- hiệu chỉnh `clock_offset_ms` (dấu đúng: giao diện trừ engine);
- bản tin không có xác nhận, dưới và trên ngưỡng;
- âm quá dung sai;
- `decode_ms` sai dạng → 422;
- `unassigned_segments`;
- nguồn mốc lẫn lộn → 400;
- báo cáo nguồn "ui" không có lời rào chặng 1;
- `ui_client_id` null vẫn cho đúng số của B-003 (test cũ của B-003 phải xanh nguyên).

## Việc 4 — Chạy thật (Windows, Edge)

**Chỉ làm khi người vận hành báo E-009b đã xong.** Nếu tới cuối phiên mà E-009b chưa xong thì ghi "chưa kiểm", vì Orchestrator chạy chuỗi này ở audit tích hợp.

1. Chuẩn bị (không thuộc làn bạn, chỉ chạy): `ui\dist` đã build; bốn gói ở `E:\LiveTranslate_models\packs`.
2. `bench run-ui` trên `ds-clean`, chiều vi→en, 10 đoạn đầu **thuộc phần `selection`**, `repeat_count` 1, không giới hạn nhân. Rồi `bench run` trên đúng tập đó.
3. `bench summarize` cho hai lần chạy (hai cấu hình). Dán:
   - bảng độ trễ hai nguồn;
   - `ui_browser`;
   - số `ui_rendered`;
   - số bản tin không có xác nhận.
   Kỳ vọng: mốc giao diện chậm hơn mốc engine vài chục mili-giây. Chênh âm, hay trên 500 ms, thì ghi lại và giải thích nếu được.
4. Lặp bước 2 với `cpu_core_limit` 4: dán `ui_browser` (có `pinned=` hay `unpinned`).

Đây là chạy kiểm chức năng, **không** phải số đo chính thức: máy không yên, ba phiên đang chạy. Báo cáo ghi rõ.

## Dừng và báo khi

- Hợp đồng 1.2.0 thiếu thứ cần: không tự thêm.
- Hành vi thật của `engine replay-web` khác mục "Giao diện với `engine replay-web`".
- Edge không mở được bằng Playwright (`channel="msedge"`) trên máy Windows.
- Cần sửa `engine/`, `ui/`.

## Tiêu chí hoàn tất

- Cả bộ test bench (làn là cả layer) xanh **3 lần**, dán số. Test B-003 cũ xanh nguyên, trừ test đã đổi vì 1.2.0 (ghi từng test trong NOTES, điều cấm 11).
- **Cắn thử tối thiểu** (mỗi phép phải có test đỏ):
  - không xóa tệp sẵn sàng;
  - tệp sẵn sàng nằm trong thư mục lần chạy;
  - quên `view=subtitles_only`;
  - lấy xác nhận không dồn (`count == seq` thay vì `count ≥ seq`);
  - đảo dấu `clock_offset_ms`;
  - không lọc `client_id`;
  - chấp nhận hai `client_id`;
  - đóng trình duyệt trước khi engine thoát;
  - bỏ `redacted`;
  - `unassigned_segments` luôn 0;
  - nguồn mốc lẫn lộn mà không lỗi.
- Việc 4 trên Windows có bằng chứng, hoặc "chưa kiểm" kèm lý do.
- `check_scope.py --lanes-file .plans\lanes\wave8.toml check`: không tệp nào của làn B-004 ngoài `bench/**`.
- Khối checkpoint có `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#004`.

## Báo cáo

Theo khuôn B-003, cộng:
- danh sách tệp;
- phiên bản `playwright` đã ghim và ngày phát hành;
- kết quả Việc 4;
- NOTES về test cũ đã đổi;
- mục "Cần Orchestrator biết", đặc biệt mọi chỗ hành vi engine khác mục "Giao diện với `engine replay-web`".

## Bổ sung 27/10 (sau khi E-009b xong, Orchestrator đọc `engine/README_dev.md` mục "`engine replay-web`")

Hành vi thật khớp mục "Giao diện với `engine replay-web`" ở trên. Một điểm phải làm thêm:

- **Lượt hỏi giờ nằm ngoài tệp nhật ký của phiên.** Giao diện hỏi giờ **trước** khi phiên bắt đầu, nên `clock_offset_estimated` có `session_id = null` và nằm trong tệp nhật ký tiến trình `<data-root>\logs\engine-*.jsonl`, không ở tệp phiên (`session_summary.log_path`). Với `bench run-ui`, chép **cả** tệp `engine-*.jsonl` của thư mục dữ liệu riêng của lần chạy vào thư mục lần chạy, cạnh nhật ký phiên. Q7 (lấy `ui_client_id`) và bảng U (`clock_offset_ms`) đọc sự kiện từ **cả hai** tệp. Ghi cách đặt tên tệp chép trong `bench/README_dev.md`. Test: lần chạy giả có `clock_offset_estimated` chỉ ở tệp tiến trình vẫn ra đúng `ui_client_id` và đúng độ lệch.
- Phiên tệp của `replay-web` không có `session_started` và có `tier=none`, như `engine replay`: không cần xử lý riêng.
