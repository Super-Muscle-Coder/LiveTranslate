# Plan phiên 013 — engine (E-009d: engine không bị Windows hạ tốc độ khi cửa sổ bị che)

Mã trong roadmap: E-009d · Soạn: Orchestrator, 30/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:**
- Audit E-009c (`audit_engine_session012.md`, F1-F3) và số đo của chủ dự án chiều 30/10 (mục "Bằng chứng").
- Hợp đồng 1.2.0 (không đổi trong phiên này). Tài liệu 02 Bảng 7.2 (ngưỡng **không nới**), Bảng 4.9.
- `CLAUDE.md`: quy ước 2, 7, 8, 13; điều cấm 3, 4, 7, 11.
- Plan E-009c (`session012_plan.md`): thiết kế `process_qos` (S1) và công cụ thí nghiệm đã có; phiên này **mở rộng, không viết lại**.

Mục tiêu của chủ dự án: **khắc phục triệt để** lỗi này. "Triệt để" ở đây có nghĩa kiểm được (mục "Tiêu chí hoàn tất"), không phải "đo thấy đẹp một lần".

## Bối cảnh

Phép đo máy (`POST /machine/assess`) và, quan trọng hơn, **tốc độ nhận dạng thật khi dùng**, bị chậm 4-5 lần ở những lúc nhất định. Mức máy quyết định tuning (`below_minimum` tắt chữ tạm), và phụ đề tiếng Anh sẽ trễ 3-4 giây.

### Bằng chứng (chủ dự án đo tay trên giao diện, 30/10, i5-12450HX, cắm sạc)

Cùng một máy, cùng hai đoạn mẫu, engine chạy trong cửa sổ cmd (Windows Terminal), `--mode web`:

| Lần | Bố trí cửa sổ | Chốt câu | Dịch | `asr_rtf` | Mức |
|---|---|---|---|---|---|
| 1-3 | cmd và trình duyệt cạnh nhau, không che nhau; tiêu điểm đổi bất kỳ | 883 / 821 / 821 ms | 94 ms | 0,52-0,54 | recommended |
| 4 | trình duyệt phóng to, **cmd bị che** | **4196 ms** | 203 ms | **1,31** | below_minimum |
| 5 | cmd phóng to, trình duyệt bị che | 1103 ms | 79 ms | 0,54 | minimum |

Nhật ký `E:\LiveTranslateData\webtest\logs\engine-20261030T083705Z-5696.jsonl` và `…T084037Z-18260.jsonl` (chạy lúc cmd bị che; 105 s và 107,5 s, cả hai `below_minimum`):

| | Đo của agent E-009c (engine là tiến trình con) | Đo từ giao diện lúc cmd bị che |
|---|---|---|
| `decode_ms` câu chốt đoạn en | khoảng 300 ms, mọi lượt | 1000-1780 ms ở 2 trong 3 lượt |
| `finalize` đoạn en | 800-1000 ms | 3500-4578 ms ở các lượt chậm |
| Đoạn vi (Zipformer) | nhanh | nhanh (100-200 ms), mọi lượt |

Ở lần chạy 1, lượt en đầu: ba câu đầu `decode` 344, 234, 313 ms, rồi câu 4-5 nhảy lên 1328, 1032 ms **ngay giữa đoạn**. Hai lượt en sau chậm cả lượt. Phép gộp G2 (trung vị của giá trị lớn nhất từng lượt) không cứu được vì chậm kéo dài qua nhiều lượt.

Lần 5 (cmd phóng to) chỉ vượt ngưỡng 10 % với `asr_rtf` bình thường: nhiều khả năng nhiễu gần ngưỡng (F3 của audit E-009c), không phải hạ tốc độ.

### Vì sao E-009c bỏ lọt

Công cụ `calibration_experiment.py` khởi động engine bằng `subprocess.Popen(..., creationflags=CREATE_NEW_PROCESS_GROUP)`: engine thừa hưởng console của chính phiên agent, không có cửa sổ cmd riêng của nó bị che. Đây không phải cách chủ dự án chạy engine, và càng không phải cách người dùng cuối dùng (phụ đề chạy ở nền, cửa sổ khác ở trước). Kết luận L1 "không áp thiết lập tiến trình nào" của E-009c vì thế **chưa đáng tin**.

### Giả thuyết (mỗi cái cần bị kiểm, chưa phải kết luận)

- **H-A:** Windows 11 tự đặt EcoQoS (điều tiết tốc độ thực thi) cho tiến trình bị coi là nền khi cửa sổ liên quan bị che hoặc thu nhỏ. Luồng nhận dạng nặng (Parakeet, bộ mã hóa ~650 MB, `asr_threads = 1`) chịu nặng hơn Zipformer nhỏ.
- **H-B:** luồng bị xếp lên nhân tiết kiệm điện (12450HX: 4 nhân P có siêu luồng = luồng logic 0-7, 4 nhân E = luồng 8-11; xác nhận bằng `GetSystemCpuSetInformation`, trường `EfficiencyClass`).
- **H-C:** chỉ xảy ra với một kiểu cửa sổ chủ (Windows Terminal hay console cổ điển).
- **H-D:** có nguyên nhân thứ hai **không liên quan** che cửa sổ. Dấu hiệu: ở E-009c điều kiện `high_priority` (không có cửa sổ nào bị che) có hai lần `below_minimum` và `S = 5,00`. Nếu sau khi sửa H-A mà vẫn thấy hạ tốc độ ở điều kiện cửa sổ hiện, **dừng và báo**, không tự giải thích.

## Làn và phạm vi ghi

- **Cấu hình làn:** `.plans/lanes/wave10.toml` (một làn).
- **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009d_*`.
- L1-L10 của `.plans/lanes.md` áp dụng, với **hai ngoại lệ có chủ đích** ghi ở mục "Ràng buộc" (token trong tệp tạm; tìm tiến trình theo thư mục dữ liệu riêng của lần chạy).
- Phiên chạy **một mình**: máy phải yên và màn hình bị phủ trong từng khối đo.

## Cổng yên lặng và cửa sổ phủ

Công cụ phủ một cửa sổ đen toàn màn hình (luôn ở trên cùng) để che cửa sổ chủ của engine. Trong lúc đó chủ dự án **không dùng máy**. Do vậy:
- Hỏi chủ dự án **hai lần** trong cả phiên, mỗi lần một dòng, rồi chờ "ok": trước khối 1 (Việc 1 và 2): `CẦN MÁY YÊN VÀ MÀN HÌNH BỊ PHỦ ~90 PHÚT`; trước khối 2 (Việc 4 và 5): `CẦN MÁY YÊN VÀ MÀN HÌNH BỊ PHỦ ~50 PHÚT`. Đây là hai câu hỏi duy nhất được phép.
- Cửa sổ phủ hiện chữ trạng thái (điều kiện, lần đo n/N, giờ dự kiến xong, "Esc để dừng"). Nhấn **Esc** hủy: công cụ dừng engine theo PID của nó, đóng cửa sổ phủ, ghi dòng `aborted` và thoát mã 3.
- Cửa sổ phủ có hạn chót tổng cộng (mặc định gấp 1,5 lần giờ dự kiến); hết hạn tự đóng. Công cụ **không bao giờ** bỏ cửa sổ phủ sống sau khi thoát, kể cả khi lỗi (dọn trong `finally`).
- Cần `tkinter` (thư viện chuẩn của Python). Nếu `import tkinter` lỗi trong venv engine: dừng và báo (chủ dự án cài lại Tcl/Tk cho Python 3.11).
- Chỉ phủ **màn hình chính**; công cụ đặt cửa sổ chủ lên màn hình chính trước khi đo (đa màn hình).

## Ràng buộc

- **Ngưỡng Bảng 7.2 giữ nguyên.** Không đổi ngưỡng cho mức "đẹp" hơn (cấm 11).
- **Không đổi hợp đồng.** Không thêm trường, sự kiện nhật ký, mã lỗi. Dữ liệu thí nghiệm đọc từ nhật ký đã có (`final_emitted` với `value_ms` và `decode_ms=` trong `detail`, `translate_done`, `calibration_run`, `tier_chosen`).
- **Không tạo âm thanh** (cấm 4): chỉ hai đoạn `engine\calibration\cal_vi.wav`, `cal_en.wav` của chủ dự án và `test_wavs` của gói như E-006. Không chép chúng đi đâu.
- **Không thêm thư viện** vào `requirements.txt`. API Windows qua `ctypes`; công cụ đo có thể dùng lệnh có sẵn của Windows (`typeperf`, PowerShell `Get-CimInstance`).
- Đo thời gian bằng đồng hồ đơn điệu (quy ước 7). Ghi máy, số nhân, nguồn điện, phiên bản thư viện vào mọi kết quả (quy ước 8). Nguồn điện phải là cắm sạc (`ac`); đo trên pin thì ghi rõ và không dùng để chọn.
- **Giao diện đóng băng**: không đụng `ui/`. Thời gian đo máy quá "20-60 giây" thì ghi vào "Cần Orchestrator biết".
- **Ngoại lệ 1 (token trong tệp tạm):** để chạy engine bên trong Windows Terminal mà công cụ vẫn đọc được dòng `listening:`, được ghi stderr của engine ra một tệp tạm **trong thư mục dữ liệu tạm của lần chạy** (`%TEMP%\lt-e009d-<id>\`). Công cụ đọc dòng ngay khi nó xuất hiện, **xóa tệp ngay sau đó**, kiểm đã xóa, và xóa cả thư mục tạm cuối điều kiện. Token không bao giờ vào `results/`, màn hình hay nhật ký. Báo cáo nêu rõ ngoại lệ này.
- **Ngoại lệ 2 (tìm tiến trình):** engine chạy trong cửa sổ do `wt.exe`/`conhost` mở nên không phải con trực tiếp của công cụ. Cho phép tìm PID **theo chuỗi duy nhất của lần chạy** (đường `--data-root` ngẫu nhiên có uuid, đọc bằng `Get-CimInstance Win32_Process`), rồi dừng theo PID đó: trước tiên `taskkill /PID <pid> /T`, sau hạn 15 s mới thêm `/F`. Không giết theo tên hay mẫu tên (L10).
- Không `git add/commit/push/stash/checkout/reset/clean`; không `pip install`; không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan này (toàn bộ) và `session012_plan.md` mục "Việc 1-3" (chỉ để biết cái đã có).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2i.
4. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
5. `engine/README_dev.md` mục "Máy và hiệu chuẩn", "`engine replay`", "`engine replay-web`".
6. `engine/tests/assess_machine/calibration_experiment.py` và `calibration_analysis.py` (E-009c): dùng lại hàm đặt thiết lập tiến trình, đọc nhật ký, gộp.
7. Khối checkpoint của `main.py`, `translate_live/services.py`, `assess_machine/services.py`.

## Việc 1 — Dựng công cụ và Pha A: tái hiện (khối yên lặng thứ nhất)

Viết `engine/tests/assess_machine/occlusion_experiment.py` (không phải test, pytest không thu thập; chạy bằng `engine\.venv\Scripts\python`), dùng lại phần có sẵn của `calibration_experiment.py` (import hoặc chép có ghi chú; không sửa tệp cũ của E-009c ngoài việc cần để dùng chung).

### Điều kiện đo

Hai trục độc lập:

| Trục | Giá trị |
|---|---|
| **Chủ (host)** | **W**: Windows Terminal chạy `cmd` (đúng cách chủ dự án dùng; mở bằng `wt.exe -w new` với tiêu đề đặt sẵn). **C**: console cổ điển (`CREATE_NEW_CONSOLE`). **N**: không cửa sổ (như E-009c; đối chứng) |
| **Hiển thị** | **V**: cửa sổ hiện, không bị che, không thu nhỏ. **M**: thu nhỏ (`ShowWindow SW_MINIMIZE`). **O**: bị che hoàn toàn bởi cửa sổ phủ toàn màn hình |

Pha A (chưa có sửa, engine như hiện tại; 5 lần `POST /machine/assess {"force_recalibration": true}` mỗi điều kiện, nghỉ 10 s giữa hai lần):

| Mã | Chủ-Hiển thị | Mục đích |
|---|---|---|
| A1 | W-V | chuẩn |
| A2 | W-O | tái hiện lỗi của chủ dự án (lần 4) |
| A3 | W-M | thu nhỏ có giống bị che không |
| A4 | C-V | chuẩn của console cổ điển |
| A5 | C-O | lỗi có phụ thuộc loại cửa sổ chủ không |
| A6 | N | đối chứng E-009c (không cửa sổ) |

Thời gian dự kiến: 6 điều kiện × 5 lần × (95-110 s + 10 s) ≈ 55-65 phút. Đầu công cụ in giờ dự kiến xong.

### Ghi (T-ghi)

Mỗi lần đo một dòng vào `results/engine/e009d_runs.jsonl` (tệp mới; chạy lại thì ghi thêm, không xóa): `phase`, `condition`, `host`, `visibility`, `mitigation` (hoặc `none`), `run_index`, `wall_ms`, `mono_ms`, `http_status`, `tier`, `measurements`, `elapsed_s`, theo từng đoạn (`language`) và từng lượt (`pass_index`) danh sách `value_ms` và `decode_ms` của mọi `final_emitted`, danh sách `translate_done.value_ms`, `power_source`, CPU, số nhân, phiên bản thư viện, hệ điều hành. **Không có chữ, không có token.**

### Chẩn đoán thêm (làm được trong ngân sách thì làm; không bắt buộc)

- Tỷ lệ thời gian bận trên nhân E trong mỗi lần đo: `typeperf "\Processor(*)\% Processor Time" -si 1` chạy song song, tách nhân P/E bằng `GetSystemCpuSetInformation` (`EfficiencyClass`). Ghi vào `results/engine/e009d_runs.jsonl` ở trường `core_share`. Trả lời H-B.
- Tình trạng điều tiết (nếu API trả được): `GetProcessInformation(ProcessPowerThrottling)` của PID engine. Ghi lại giá trị nhận được (có thể chỉ phản ánh thiết lập tường minh).

### Điều kiện dừng Pha A

- **Tái hiện được** nếu ít nhất một trong A2, A3, A5 có `trung vị decode_ms đoạn en` ≥ 1,5 lần trung vị của A1, **và** mức máy khác A1 ở ít nhất 3/5 lần đo.
- Không điều kiện nào tái hiện được: **dừng và báo**, kèm báo cáo Việc 2. Không tự thêm điều kiện khác. (Chủ dự án đã thấy lỗi bằng tay; nếu công cụ không dựng được lại, lỗi nằm ở cách dựng. Báo cách dựng để Orchestrator và chủ dự án bàn.)
- Gọi điều kiện tái hiện mạnh nhất là **R** (tỷ lệ trung vị lớn nhất so với chuẩn tương ứng).

## Việc 2 — Pha B: thử biện pháp và chọn (cùng khối yên lặng thứ nhất)

Phân tích bằng `engine/tests/assess_machine/occlusion_analysis.py` → `results/engine/e009d_report.md` (tiếng Việt). Với mỗi điều kiện: phân bố mức; theo từng lần: `finalize` lớn nhất của đoạn vi và en, trung vị `decode_ms` đoạn en, `translate` lớn nhất, `asr_rtf`, giây; độ dao động `S` = (lớn nhất ÷ nhỏ nhất) của trung vị `decode_ms` đoạn en qua các lần.

### Biện pháp, theo đúng thứ tự thử (ít xâm lấn trước)

Mỗi biện pháp áp lên **tiến trình engine** ngay sau dòng `listening:` và **trước** lần đo đầu (như E-009c), trên điều kiện R, 5 lần đo mỗi biện pháp (~10 phút mỗi biện pháp):

| Mã | Biện pháp | API |
|---|---|---|
| M1 | Tắt điều tiết năng lượng của tiến trình | `SetProcessInformation(ProcessPowerThrottling=4, {Version 1, ControlMask EXECUTION_SPEED, StateMask 0})` |
| M2 | M1 + ưu tiên cao hơn bình thường | M1 + `SetPriorityClass(ABOVE_NORMAL_PRIORITY_CLASS = 0x8000)` |
| M3 | M1 + yêu cầu nguồn "cần thực thi" | M1 + `PowerCreateRequest` / `PowerSetRequest(PowerRequestExecutionRequired)` (giữ tay cầm đến khi dừng) |
| M4 | **Chỉ điều tra, không triển khai ở chế độ web:** tách console | `FreeConsole()` ngay từ đầu tiến trình (chỉ để biết cơ chế; không đủ cho chế độ web vì mất Ctrl+C) |

Ghi mã lỗi Win32 nếu không đặt được. Nếu một API không chạy trên bản Windows này, ghi lại và coi biện pháp "không áp dụng được".

### Chọn (tiêu chí chốt sẵn, áp đúng thứ tự, không thêm điều kiện)

Một biện pháp **đạt** trên R khi tất cả:
1. `trung vị decode_ms đoạn en` ≤ 1,3 lần trung vị tương ứng của chuẩn (A1 nếu R thuộc W; A4 nếu R thuộc C);
2. `S` ≤ 1,5 qua 5 lần đo;
3. ít nhất 4/5 lần đo ra **cùng mức** với chuẩn;
4. ≥ 4/5 lần `finalize` đoạn en không vượt ngưỡng `recommended` hơn 5 % so với chuẩn (không "chuyển cái chậm sang chỗ khác").

**Chọn biện pháp đạt đầu tiên theo thứ tự M1 → M2 → M3.** Không biện pháp nào đạt (kể cả khi M4 đạt): **dừng và báo**, kèm báo cáo; không tự chế biện pháp khác. Nếu chỉ M4 đạt thì ghi "chỉ khi tách console" để Orchestrator và chủ dự án quyết thiết kế (ví dụ chế độ desktop sở hữu cửa sổ).

Báo cáo ghi rõ: biện pháp nào thử, mã lỗi, kết quả từng điều kiện, `core_share` (H-B), và kết luận về H-A, H-B, H-C, H-D: bằng chứng ủng hộ, bằng chứng chống, hoặc "chưa kết luận".

## Việc 3 — Sửa engine theo biện pháp đã chọn

| # | Điểm | Quyết định |
|---|---|---|
| S1 | Hạ tầng cắt ngang | `engine/cross_cutting/process_qos.py`: hàm áp biện pháp lên **chính tiến trình engine**, chỉ trên Windows. Lỗi API: một dòng stderr không chứa chữ nào khác (chỉ tên API và mã lỗi), không ném ngoại lệ, không làm sập engine. Main gọi **đúng một lần** lúc khởi động, ở **mọi** chế độ (cli, web, và chế độ desktop sau này), **trước** khi dựng Router và trước khi tạo luồng nặng |
| S2 | Cấu hình | `engine/configs/engine.toml` thêm mục `[process_qos]`: bật/tắt từng biện pháp (mặc định theo kết quả Việc 2). Main đọc, truyền xuống |
| S3 | Test | Hàm gọi đúng API với đúng cấu trúc (giả `ctypes`: `ControlMask`, `StateMask`, loại thông tin); API trả lỗi thì không ném và in đúng một dòng; nền khác Windows thì không làm gì; Main gọi đúng một lần ở cli và ở web; Main không gọi khi cấu hình tắt. Mỗi test khóa một ý, không test "tự khớp" với mã |
| S4 | README | Mục "Máy và hiệu chuẩn": nguyên nhân, biện pháp, cách kiểm lại, đường dẫn tới báo cáo Việc 2 |
| S5 | Bàn giao | Ghi vào README "Cho P-001": bản dựng PyInstaller phải kiểm lại biện pháp có tác dụng từ `engine.exe` (cùng `ctypes`, nhưng chạy khác môi trường) |

## Việc 4 — Pha C: xác nhận bằng engine đã sửa (khối yên lặng thứ hai)

Công cụ chạy **engine thật đã sửa**, không đặt thiết lập từ bên ngoài. Điều kiện: **W-V** và **W-O** (và **C-O** nếu Pha A cho thấy C có lỗi), mỗi điều kiện 8 lần đo, mỗi lần đo là mọi lượt của cấu hình hiện hành (G2, 3 lượt). Ghi vào `results/engine/e009d_confirm.jsonl`.

**Đạt** khi tất cả:
1. mỗi điều kiện 8/8 lần đo ra **cùng một mức**, và mức của W-O bằng mức của W-V;
2. `trung vị decode_ms đoạn en` của W-O ≤ 1,3 lần của W-V; `S` ≤ 1,5 trong từng điều kiện;
3. không lần nào `finalize` đoạn en vượt 1000 ms mà chuẩn không vượt (báo riêng lần gần ngưỡng).

Không đạt thì ghi nguyên vào báo cáo, **không đổi tiêu chí**; không lặp lại cho đến khi đạt.

### Đánh giá lại phép gộp (cùng dữ liệu Pha C)

Dữ liệu từng lượt (`pass_index`) cho phép mô phỏng lại G0/G1/G2 như E-009c Việc 2, nhưng ở **hai điều kiện** W-V và W-O:

| Bước | Quy tắc |
|---|---|
| P1 | Mức chuẩn của mỗi điều kiện = mức tính từ p95 của mọi câu trong 8 lần đo |
| P2 | Chọn phép gộp **rẻ nhất** (G0 < G1 < G2) có tỷ lệ khớp ≥ 90 % **ở cả hai điều kiện** |
| P3 | Nếu chọn G0 hoặc G1 thì đổi `calibration_passes` (1 hoặc 2) trong `translate_live/configs.toml`, kèm test: thời gian đo máy sẽ giảm về ~28 s hoặc ~56 s (trong "20-60 giây" của giao diện). Nếu vẫn phải G2 thì giữ, ghi thời gian ~80 s vào "Cần Orchestrator biết" |
| P4 | Không phép nào đạt: **dừng và báo** |

Lý do: lượt thừa chỉ cần khi có nhiễu; nếu nguyên nhân đã bỏ, đo đơn giản và nhanh hơn là tốt hơn (tránh ép chủ dự án chờ 80-107 s).

## Việc 5 — Phiên thật dưới điều kiện bị che (cùng khối yên lặng thứ hai)

Phép đo máy là đại diện; lỗi thật nằm ở phiên phụ đề. Chạy một phiên **thật** (nhận dạng + dịch, `engine replay` ở chế độ cli với `realtime_factor` 1,0, nguồn tệp `cal_en.wav` đi vi↔en theo hướng có gói; hoặc `replay-web` nếu thuận hơn) trong cửa sổ chủ W, hai điều kiện: **V** và **O**. Mỗi điều kiện 3 lần.

Đo từ nhật ký: `finalize` (value_ms của `final_emitted`), `decode_ms`, độ trễ chữ tạm đầu (nếu có). **Đạt** khi p95 `finalize` của O ≤ 1,3 lần của V và trung vị `decode_ms` của O ≤ 1,3 lần. Ghi cả số của engine **chưa sửa** ở điều kiện O để chứng minh lỗi tồn tại ở phiên thật (một lần chạy với biện pháp tắt bằng cấu hình `[process_qos]` hoặc đặt trước khi sửa: chọn cách rẻ hơn, ghi rõ cách).

Kết quả vào `results/engine/e009d_session.jsonl` và một mục trong báo cáo.

## Dừng và báo khi

- Pha A không tái hiện được (mục "Điều kiện dừng Pha A").
- Không biện pháp nào đạt (mục "Chọn"), hoặc chỉ M4 đạt.
- Sau khi sửa vẫn thấy hạ tốc độ ở điều kiện cửa sổ hiện (H-D).
- Cần đổi hợp đồng (trường, sự kiện, mã lỗi) hay ngưỡng Bảng 7.2.
- API Windows cần quyền admin hoặc làm engine không chạy được trên Windows 10.
- `tkinter` không có; không dựng được cửa sổ chủ W đáng tin cậy (khi đó dùng C và ghi rõ giới hạn, rồi báo).
- Cần ghi ngoài `engine/**` và `results/engine/e009d_*`.

## Tiêu chí hoàn tất

1. **Cả bộ test engine** xanh 3 lần liên tiếp trên Windows (làn này là cả layer), dán số. Test mô hình thật (`-m e2e`) với `LT_PACKS_DIR`, `LT_MODELS_DIR`: dán số. Hai bài này chạy **sau** các khối đo (cần máy yên), và agent xin "ok" một lần nữa nếu cần, hoặc chạy ngay sau khối 2 trong cùng quãng yên.
2. Có `results/engine/e009d_runs.jsonl`, `e009d_report.md`, `e009d_confirm.jsonl`, `e009d_session.jsonl`; báo cáo viết đúng theo bảng chọn của Việc 2 và Việc 4.
3. Việc 4: đạt, hoặc ghi rõ không đạt.
4. **Phép cắn** (tự làm, mỗi phép một test đỏ):
   - (1) Main không gọi `process_qos`;
   - (2) `process_qos` ném lỗi khi API thất bại;
   - (3) cấu trúc gửi API sai `StateMask` (bật điều tiết thay vì tắt);
   - (4) gọi hai lần;
   - (5) áp trên nền khác Windows;
   - (6) nếu đổi `calibration_passes`: bỏ kiểm số lượt, hoặc lượt hai cũng khởi động dịch.
5. `check_scope ... wave10.toml check`: phần của làn chỉ trong `engine/**` và `results/engine/e009d_*`.
6. Công cụ **dọn sạch** sau mọi lần chạy (kể cả hủy/lỗi): không còn cửa sổ phủ, không còn tiến trình engine mồ côi, không còn thư mục tạm hay tệp có token. Agent kiểm và dán lệnh kiểm.

## Báo cáo

- Kết luận một dòng.
- Bảng Pha A (theo điều kiện: phân bố mức, trung vị `decode_ms` en, `S`, tỷ lệ so với chuẩn) và kết luận về H-A, H-B, H-C, H-D.
- Bảng Pha B và biện pháp đã chọn (hoặc "dừng").
- Kết quả Việc 4 (xác nhận) và đánh giá phép gộp (P1-P4).
- Kết quả Việc 5 (phiên thật): chưa sửa so với đã sửa.
- Thay đổi mã, lệnh và kết quả thật, phép cắn.
- Thời gian đo máy mới.
- "Cần Orchestrator biết" (kể cả: thời gian đo máy nếu vẫn G2; câu giao diện "20-60 giây"; phát hiện về bản dựng đóng gói).
- Điều chưa kiểm (Windows 10, pin, máy khác, bản dựng PyInstaller).

Báo cáo là lời khai: Orchestrator tự chạy lại công cụ phân tích trên các tệp jsonl, kiểm lựa chọn theo đúng bảng, và đề nghị chủ dự án lặp lại phép thử tay (cmd bị che) trên giao diện.
