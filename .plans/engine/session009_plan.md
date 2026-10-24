# Plan phiên 009 — engine (E-008: `inspect_hardware`, `assess_machine`, `translate_live.run_calibration`, mở khóa `POST /session/start`)

Mã trong roadmap: E-008 · Soạn: Orchestrator, 24/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng 1.1.0 (`inspect_hardware`, `assess_machine`, `translate_live.run_calibration` và `apply_machine_profile`; kiểu `hardware_report`, `machine_profile`, `calibration_*`, `tier_choice`, `assessment_request`, `session_tuning`, `advice_code`), tài liệu 02 Bảng 4.8, 4.9, 7.2 và mục 4.12, `audit_engine_session007.md` mục 8, `audit_engine_session008.md`, `.plans/engine/session006_plan.md` (R1-R6 chia luồng), `CLAUDE.md` quy ước 4, 6, 7, 8, điều cấm 3, 4, 13.

## Bối cảnh và phạm vi

Sau E-007a/b, engine `web` phục vụ đủ 18 điểm giao tiếp của giao diện **trừ** nhóm máy và chẩn đoán. `POST /session/start` vẫn trả `503 ERR_NOT_READY` vì chưa ai gọi `TranslateLiveRouter.apply_profile`. Phiên này làm hai workflow nghiệp vụ mới và phương thức còn thiếu của `translate_live`, để **lần đầu một phiên dịch thật chạy được qua HTTP/WebSocket**:

| Thành phần | Làm |
|---|---|
| `inspect_hardware` (workflow mới) | `GET /machine/hardware`, `get_hardware_report` (in_process); ghi `hardware_inspected` |
| `assess_machine` (workflow mới) | `POST /machine/assess`, `GET /machine/profile`, `PUT /machine/tier`; chọn mức máy, bộ số luồng, chữ tạm; gọi `run_calibration`; gọi `apply_machine_profile`; lưu hồ sơ; ghi `calibration_run`, `tier_chosen` |
| `translate_live.run_calibration` | Phương thức in_process mới: chạy chuỗi thật trên hai đoạn âm thanh đi kèm, trả `calibration_result` |
| `engine/cross_cutting/web_server/routes.py` | Thêm 4 dòng (4 điểm HTTP) |

**Không làm:** lỗi micro/cắm rút và `export_diagnostics` (E-009); đổi hợp đồng (điểm thiếu → ghi vào NOTES, không tự thêm); tự hiệu chuẩn lại khi đổi nguồn điện (tài liệu 02 nói "để phiên bản sau" — chỉ **trả** `power_source` và lời khuyên `plug_in_power`).

## Làn và phạm vi ghi

- **Làn:** E-008 · **Làn song song:** U-001 (layer `ui/`; hai làn rời nhau, không tệp chung). Cấu hình `.plans/lanes/wave5.toml` (hai làn). Chụp snapshot **một lần** trước khi mở cả hai phiên.
- **Được ghi** (`allow`): `engine/workflows/inspect_hardware/**`, `engine/workflows/assess_machine/**`, `engine/tests/inspect_hardware/**`, `engine/tests/assess_machine/**`, `engine/tests/contract/test_inspect_hardware*.py`, `engine/tests/contract/test_assess_machine*.py`, `engine/workflows/translate_live/**`, `engine/tests/translate_live/**`, `engine/cross_cutting/web_server/**`, `engine/tests/web/**`, `engine/tests/e2e/**`, `engine/tests/main/**`, `engine/main.py`, `engine/README_dev.md`, `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/engine.toml`.
- **Chỉ đọc:** `manage_packs`, `manage_settings`, `manage_glossary`, `publish_subtitles`, `recognize_speech`, `translate_text`, `capture_audio`, `inspect_audio_input`, `prepare_runtime` (gọi qua Router đã khai báo); `engine/configs/shared_values.toml`; `bench/`; `ui/`.
- L1-L10 của `.plans/lanes.md` áp dụng. Làn này là chủ `requirements*.txt` (không dự kiến thêm thư viện: dùng `ctypes`, `winreg`, `subprocess` của thư viện chuẩn; thêm gói nào thì dừng và báo). **L10:** chỉ dừng tiến trình do chính test khởi động.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 nguyên văn. **Cấm 3:** không thêm trường/mã lỗi/điểm giao tiếp/tên sự kiện; mọi tên sự kiện cần dùng đã có (`hardware_inspected`, `calibration_run`, `tier_chosen`). **Cấm 4:** không bịa số đo; số trong `measurements` chỉ đến từ lần chạy thật; test không dùng tiếng "mô phỏng" thay phép đo (test hình dạng và logic dùng cổng giả ghi lại lời gọi, không có âm thanh). **Cấm 12.**
- Quy ước 4 (hình dạng chặt), 5 (không ghi cứng ngôn ngữ/mô hình: chọn gói theo `installed_pack`, không theo tên), 6 (không ghi chữ nhận dạng/dịch của đoạn hiệu chuẩn ra đĩa hay nhật ký), 7 (đồng hồ đơn điệu cho thời gian, `wall_ms` cho `calibrated_wall_ms`), 8 (ghi máy đo), 3 (workflow chỉ gọi Router).
- Không đọc dữ liệu định danh: `hardware_report` chỉ có các trường của hợp đồng (không số seri, không tên người dùng, không tên máy, không địa chỉ MAC).
- Không quyền admin; không tải gì từ mạng.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2. 2. Skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`). 3. Hợp đồng 1.1.0: Điều khoản B của `inspect_hardware`, `assess_machine`, `translate_live` (cả `run_calibration`, `apply_machine_profile`); kiểu liệt kê ở đầu; `mandatory_rules` về nhật ký và đồng hồ. 4. Tài liệu 02: mục 4.12, Bảng 4.8, 4.9, 7.2, phần RAM kênh đơn. 5. Khối checkpoint của `translate_live/services.py`, `main.py`, `web_server/app.py`, `manage_packs/routers.py` (`list_installed_packs`). 6. `.plans/engine/session006_plan.md` mục chia luồng R1-R6 (giá trị mặc định hiện trong `translate_live/configs.toml`). `audit_engine_session008.md` **không đọc** (CLAUDE.md mục 4).

## Việc cần làm, theo thứ tự

### Việc 1 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| H1 | Nguồn dữ liệu phần cứng (Windows, không admin) | Adapter tách khỏi Services bằng một giao diện nhỏ (`HardwareProbe`) để test trên mọi hệ điều hành: **Windows thật** dùng `sys.getwindowsversion()` (`os_name`: "Windows 11" nếu build ≥ 22000, ngược lại "Windows 10"; `os_build` = số build); `winreg` cho `cpu_name` (`HKLM\HARDWARE\DESCRIPTION\System\CentralProcessor\0\ProcessorNameString`, bỏ khoảng trắng thừa) và WebView2 (`pv` dưới `HKLM\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}`, rồi `HKCU` cùng khóa; không có → `null`); `ctypes` cho `GlobalMemoryStatusEx` (RAM, làm tròn xuống MB), `GetLogicalProcessorInformationEx` (nhân vật lý và luồng logic; **không** dùng `os.cpu_count()` vì nó theo nhóm bộ xử lý và affinity), `IsProcessorFeaturePresent(40)` (AVX2), `GetSystemPowerStatus` (`ACLineStatus`: 1 → `ac`, 0 → `battery`, 255 → `unknown`); `shutil.disk_usage` trên thư mục dữ liệu gốc (`disk_free_mb`) |
| H2 | Số thanh RAM | `powershell.exe -NoProfile -NonInteractive -Command "Get-CimInstance Win32_PhysicalMemory | Select-Object -ExpandProperty Capacity"` qua `subprocess`, **hạn chờ** `wmi_timeout_s` (8 s, Configs), không cửa sổ (`CREATE_NO_WINDOW`), chỉ đọc số nguyên mỗi dòng. Số dòng = `ram_stick_count`; 1 → `single`; ≥ 2 → `dual_or_more`. Lỗi, hết hạn, đầu ra lạ → `ram_stick_count = null`, `ram_channel_mode = 'unknown'` (không ném lỗi, không treo). Ghi README: hai thanh có thể không chạy hai kênh nếu cắm sai khe; hợp đồng chỉ hứa "dual_or_more" theo số thanh |
| H3 | Ghi nhật ký | Một sự kiện `hardware_inspected` (stage `machine`) mỗi lần đọc, `detail` = các cờ ngắn không định danh (ví dụ `avx2=1;sticks=2;power=ac`), không có tên CPU/OS nếu bạn thấy có thể định danh; quyết định và ghi NOTES |
| A1 | Lưu hồ sơ | Tệp `machine_profile.json` dưới thư mục dữ liệu gốc (tên trong Configs), UTF-8, đúng hình `machine_profile`; ghi nguyên tử như `manage_settings` (tệp tạm + fsync + `os.replace`); tệp hỏng/sai hình → coi như chưa có, **không** tự ghi đè cho tới khi có hồ sơ mới |
| A2 | `pack_fingerprint` | `sha256` (hex) của các dòng `pack_id@version:size_bytes` đã sắp xếp, lấy từ `list_installed_packs` của `manage_packs` (chỉ gói `integrity != 'failed'`). Đổi tập gói → hồ sơ cũ không còn hợp lệ |
| A3 | `POST /machine/assess` | Hợp lệ → hồ sơ. `force_recalibration = false` và có hồ sơ lưu với `pack_fingerprint` khớp, `tier_source = 'calibration'` hoặc `'manual'`: **áp dụng lại** hồ sơ đã lưu (`apply_machine_profile`) và trả nó, **không** chạy hiệu chuẩn — đây là đường khởi động bình thường của giao diện (sau mỗi lần engine khởi động, giao diện gọi `assess` một lần). Ngược lại: chạy hiệu chuẩn (A5), chọn mức (A6), lưu, áp dụng, trả. Đang có phiên chạy → `409 ERR_CONFLICT` (hiệu chuẩn tranh CPU với phiên). Thiếu gói cần để hiệu chuẩn → `404 ERR_PACK_MISSING` |
| A4 | `GET /machine/profile` | Hồ sơ đã lưu và còn hợp lệ → 200; không có hoặc `pack_fingerprint` không khớp → `404 ERR_NOT_FOUND`. **Không** áp dụng ngầm |
| A5 | Hiệu chuẩn | Bộ số luồng ban đầu lấy từ quy tắc R1-R6 (`translate_live/configs.toml`) theo `cpu_logical_threads` thật (`asr_threads`, `mt_threads`, `partials_enabled`, khoảng chữ tạm mặc định của mức tối thiểu) → `run_calibration({tuning})`. Kết quả hai đoạn (Việt, Anh) gộp thành `measurements = {asr_rtf, finalize_ms, translate_ms}` bằng **giá trị xấu hơn** của hai đoạn (lớn hơn) — ghi rõ trong README; làm tròn `finalize_ms`, `translate_ms` lên số nguyên |
| A6 | Chọn mức | Từ `measurements` và `hardware_report`, ngưỡng đặt trong Configs bằng đúng số của Bảng 7.2: `recommended` khi `finalize_ms ≤ 1000` và `translate_ms ≤ 300` và `asr_rtf ≤ rtf_recommended_max`; `minimum` khi `finalize_ms ≤ 1500` và `translate_ms ≤ 500` và `asr_rtf ≤ rtf_minimum_max`; còn lại `below_minimum`. **`rtf_*_max` không có trong tài liệu**: lấy từ đây: cả hai = `1.0` (nhận dạng phải nhanh hơn thời gian thực để theo kịp), có tên trong Configs, ghi NOTES là giá trị của Orchestrator chờ số đo thật S-002/B-004 hiệu chỉnh. Bộ `tuning` kèm hồ sơ theo mức (Bảng 4.9): `below_minimum` → `partials_enabled = false`, 2/1 luồng; `minimum` → chữ tạm 0,5-1,5 s, luồng theo R1-R6 trong khoảng 2-3 / 1-2; `recommended` → 0,3-0,8 s, 3-4 / 2. Số luồng không vượt giới hạn R1-R6 của máy thật (`cpu_logical_threads − 1` cho dịch khi chạy cùng nhận dạng) |
| A7 | Lời khuyên (`advice`) | Đúng bốn mã hợp đồng: `add_second_ram_stick` khi `ram_stick_count = 1` **và** tổng RAM ≤ `ram_advice_max_mb` (8192; Configs); `use_light_mode` khi mức là `minimum` nhưng `finalize_ms` trong 20% của ngưỡng 1500 ms; `machine_unsupported` khi `below_minimum` **hoặc** thiếu AVX2 **hoặc** `ram_total_mb < ram_floor_mb` (4096); `plug_in_power` khi `power_source = 'battery'`. Không AVX2: **không hiệu chuẩn** (bộ nhận dạng sẽ lỗi); trả hồ sơ `below_minimum`, `tier_source = 'calibration'`, `measurements = null`, `tuning` của mức thấp nhất — ghi NOTES |
| A8 | `PUT /machine/tier` | `tier_choice {tier}`: `null` → bỏ chọn tay, quay về hồ sơ do hiệu chuẩn (nếu còn hợp lệ; nếu không → `409 ERR_CONFLICT`); giá trị hợp lệ → hồ sơ mới `tier_source = 'manual'`, **giữ** `measurements` và `pack_fingerprint` đang có, `tuning` theo mức đã chọn (A6), áp dụng và lưu. Chưa từng hiệu chuẩn (chưa có hồ sơ) → `409 ERR_CONFLICT`. Đang có phiên chạy → `409`. Ghi `tier_chosen` |
| C1 | `run_calibration` | Phương thức mới của Router `translate_live` (`calibration_request {tuning}` → `calibration_result`), **không** đi qua `start_session`: dựng chuỗi như một phiên tệp nội bộ nhưng không phát phụ đề, không ghi `session_start/end` của người dùng; ghi `calibration_run` (stage `machine`, `value_ms`/`count` do bạn chọn, không chữ). Mỗi đoạn: phát lại nhanh nhất có thể hay **theo thời gian thực**? — **theo thời gian thực** (`realtime_factor = 1.0`) vì mục tiêu là đo nhịp thật của máy khi nhận dạng và dịch chạy cùng lúc; mỗi đoạn 10 s → tổng hiệu chuẩn ≈ 20-25 s; ghi README. `asr_rtf` = thời gian CPU nhận dạng ÷ thời lượng âm thanh; `finalize_ms` = từ hết đoạn nói đến khi câu chốt; `translate_ms` = thời gian một lần dịch (đoạn Anh dịch sang tiếng Việt và ngược lại theo gói đang có; nếu không có đường dịch cho một ngôn ngữ → bỏ đoạn đó và ghi) — định nghĩa đúng như `bench`/`score_run` đã dùng để tính cùng đại lượng (đọc `bench/` chỉ để đối chiếu công thức; **không** import) |
| C2 | Đoạn hiệu chuẩn | Hai tệp WAV 16 kHz mono 10 s, tên và mã ngôn ngữ trong Configs (`calibration_clips_dir` của Main: `engine/calibration/`): `cal_vi.wav`, `cal_en.wav`. **Chủ dự án cung cấp bản ghi thật** (D-1a, bộ `calibration`); phiên này **không** tạo hay mô phỏng âm thanh. Thiếu tệp → `run_calibration` trả `404 ERR_PACK_MISSING` (chú thích NOTES: hợp đồng chưa có mã riêng cho tài nguyên đi kèm → mục backlog 1.2.0, Orchestrator ghi). Test đo thật dùng `test_wavs` của nhà phát hành như E-006 Việc 5 (đọc README), bỏ qua khi không có mô hình |
| C3 | Chặn phiên song song | Hiệu chuẩn và phiên dịch loại trừ nhau (một khóa trong `translate_live`); `run_calibration` khi đang có phiên → `409 ERR_CONFLICT`; `start_session` khi đang hiệu chuẩn → `409 ERR_CONFLICT` |
| M1 | Main | Dựng `inspect_hardware`, `assess_machine` (truyền cho nó các **Router** `inspect_hardware`, `manage_packs`, `translate_live` — không truyền Services); thêm vào `build_web_routers` (Router thứ 7, 8); `--mode cli` không đổi (hai workflow chỉ có điểm HTTP/in_process, không lệnh con). **Main không gọi `assess` lúc khởi động** (Main không gọi workflow lúc chạy); giao diện làm việc đó (A3) |
| M2 | Bảng tuyến | Thêm 4 dòng vào `routes.py` bằng đúng khuôn E-007a; tập "hoãn" của `test_contract_coverage.py` chỉ còn E-009 (`POST /diagnostics/export`, `GET /diagnostics/download`) |

### Việc 2 — `inspect_hardware` (năm lớp)

Configs (`wmi_timeout_s`, đường dẫn khóa registry, mã `ACLineStatus`); Entities (`HardwareReport` bất biến + hàm đổi dict **chặt**: đủ 12 khóa, kiểu, `ram_channel_mode`/`power_source` thuộc tập); Adapters (`WindowsHardwareProbe` và nơi để test thay `FakeProbe`; mọi lệnh gọi hệ thống nằm ở đây); Services (ghép báo cáo, chuẩn hóa, ghi `hardware_inspected`); Routers (`get_hardware_report()` → `(200, dict)`, hai nhãn 200 cho hai điểm). Báo cáo **không** được ném lỗi vì một mục không đọc được: mục đó nhận giá trị "không biết" theo hợp đồng (`null`/`'unknown'`), các trường số bắt buộc (nhân, RAM) đọc không được → 500 `ERR_INTERNAL` (chạy trên Windows luôn đọc được; ghi NOTES nếu gặp).
Test: với `FakeProbe` các tình huống (1 thanh RAM, 2 thanh, hết hạn WMI, không AVX2, pin, không WebView2, Windows 10/11); hình dạng; không rò trường lạ; **test Windows thật** (`@pytest.mark.skipif(sys.platform != "win32")`): đọc báo cáo thật, kiểm hình dạng và hợp lý (`cpu_logical_threads ≥ cpu_physical_cores ≥ 1`, `ram_total_mb > 0`) — **dán báo cáo thật vào NOTES (đã bỏ `cpu_name`? không cần, đây là máy của chủ dự án)**.

### Việc 3 — `assess_machine` (năm lớp)

Configs: ngưỡng (A6, A7), tên tệp hồ sơ, bảng `tuning` theo mức, `rtf_*_max`, `calibration_clip_*`. Entities: `MachineProfile` (đã có hình ở `translate_live`; **không import** — định nghĩa lại theo hợp đồng trong workflow này), kiểu `Assessment`, hàm chọn mức thuần túy. Adapters: kho tệp hồ sơ (A1). Services: A3-A8; cổng ra là ba cổng (Protocol) cho `HardwareReader`, `PackLister`, `Calibrator`/`ProfileApplier` do Router nhận từ Main. Routers: ba điểm HTTP với nhãn đúng hợp đồng.
Test: bảng quyết định đầy đủ của A6/A7 (mỗi ngưỡng một cặp biên: sát dưới và sát trên); `assess` lần đầu → hiệu chuẩn một lần, lưu, áp dụng; lần hai (fingerprint khớp) → **không** hiệu chuẩn, vẫn áp dụng; đổi gói → hiệu chuẩn lại; `force` → hiệu chuẩn lại; hồ sơ hỏng → hiệu chuẩn; `PUT /machine/tier` mọi nhánh (bỏ chọn, chọn, chưa có hồ sơ, có phiên); AVX2 vắng; lỗi cổng ra (`ERR_PACK_MISSING`, `ERR_PACK_INVALID` → 422 không có trong nhãn `assess`: ánh xạ về `404/409` theo hợp đồng hay `500`? Hợp đồng `run_assessment` chỉ có 400/404/409 → **`422` đổi thành `500 ERR_INTERNAL`**, ghi NOTES); ghi nguyên tử (giả lỗi giữa chừng); đồng hồ giả; luồng (hai `assess` đồng thời → một cái hiệu chuẩn, cái kia `409`).

### Việc 4 — `translate_live.run_calibration`

Làm C1-C3. Cập nhật checkpoint. Test: cổng giả ghi lời gọi (không có âm thanh) kiểm thứ tự, `tuning` được dùng đúng, kết quả gộp, lỗi cổng → nhãn đúng, loại trừ với `start_session`; test mô hình thật (`@pytest.mark.model`/`e2e` như E-006, bỏ qua khi thiếu `LT_PACKS_DIR`, `LT_MODELS_DIR`): hiệu chuẩn bằng `test_wavs` thật (đoạn dài hơn 10 s thì cắt 10 s đầu bằng cách đọc 160 000 mẫu, không tạo âm thanh mới), dán `calibration_result` thật và máy đo vào NOTES.

### Việc 5 — Khép vòng: phiên dịch thật qua HTTP và WebSocket

`tests/e2e/test_e2e_web.py` và `test_e2e_subtitles_ws.py` (đã có): cập nhật phần "503 khi chưa có hồ sơ" thành hai ca — (a) chưa gọi `assess` → vẫn 503; (b) `POST /machine/assess` (hiệu chuẩn thật hoặc, nếu chỉ có test nhanh, hồ sơ lưu sẵn do test ghi bằng `PUT /machine/tier` sau một hiệu chuẩn thật) → `POST /session/start` phiên tệp vi→en → client WebSocket thật nhận ≥ 1 câu chốt và bản dịch → `render_ack` → `ui_rendered` → dừng. Đây là **lần đầu chuỗi đầu-cuối chạy qua máy chủ web thật**; dán kết quả thật.

### Việc 6 — Bàn giao

Trước hết đóng hai phát hiện nhẹ của audit E-007b (đọc ở đây, không đọc biên bản): **(F1)** sửa `README_dev.md` dòng 12-14 (lệnh cài đặt bị cắt/nối sai; dùng đúng lệnh quy ước 16); **(F2)** thêm một test khóa `ws_per_message_deflate=False` trong cấu hình uvicorn do `launcher.py` dựng (bỏ dòng đó thì test phải đỏ). Sau đó README_dev: mục "Máy và hiệu hiệu chuẩn" (cách đọc phần cứng, nguồn gốc ngưỡng, thời gian hiệu chuẩn, đoạn hiệu chuẩn chủ dự án cung cấp, hành vi `assess` lúc khởi động). Checkpoint của `services.py` ba workflow/`main.py`/`app.py`. Nêu cho U-004 các mã `advice` và ý nghĩa hiển thị. `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#009`.

## Dừng và báo khi

Cần sửa ngoài `allow`; hợp đồng thiếu điểm/trường/mã cho một việc ở trên (đừng tự thêm); cần thư viện ngoài thư viện chuẩn; `run_calibration` không thể chạy theo thời gian thực mà không sửa `recognize_speech`/`translate_text`/`capture_audio`; số đo thật cho thấy `rtf` không phản ánh được tình trạng máy (báo số, đừng tự đổi ngưỡng).

## Tiêu chí hoàn tất

- Lệnh test làn (liệt kê thư mục test của làn: `inspect_hardware`, `assess_machine`, `translate_live`, `web`, `main`, `contract/test_inspect_hardware*`, `contract/test_assess_machine*`, `publish_subtitles`, `manage_settings`) xanh **3 lần liên tiếp** (dán số).
- Đầu-cuối thật (Việc 4, 5) trên Windows: dán `calibration_result` thật, `machine_profile` thật, số câu chốt/bản dịch; phần chưa kiểm ghi rõ.
- Báo cáo phần cứng thật của máy phát triển dán vào NOTES.
- Cắn thử tối thiểu: bỏ khóa loại trừ phiên/hiệu chuẩn; `assess` luôn hiệu chuẩn lại (bỏ nhánh fingerprint khớp); bỏ so `pack_fingerprint`; ngưỡng `≤`→`<` ở A6; bỏ nhánh AVX2; hết hạn WMI không áp dụng; `PUT tier` làm mất `measurements`; ghi hồ sơ không nguyên tử; bỏ `apply_machine_profile`; `409` khi đang hiệu chuẩn bị bỏ.
- `check_contract.py`: 0 lỗi; `check_scope.py --lanes-file .plans\lanes\wave5.toml check`: không tệp ngoài `allow`.

## Báo cáo

Khuôn như E-007a/b, cộng: báo cáo phần cứng thật, `calibration_result` thật (máy đo, số nhân), bảng quyết định A6 đã chạy với số thật, danh sách điều "Cần Orchestrator biết" (đặc biệt ngưỡng `rtf_*_max`, mã 404 cho đoạn hiệu chuẩn thiếu).
