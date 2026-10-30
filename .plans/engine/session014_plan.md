# Plan phiên 014 — engine (E-009e: `process_qos`, tắt điều tiết năng lượng cho chính engine)

Mã trong roadmap: E-009e · Soạn: Orchestrator, 30/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:**
- Audit E-009c (`audit_engine_session012.md`) và E-009d (`audit_engine_session013.md`, mục "Cập nhật 30/10 20:10").
- Phép thử tay của chủ dự án 30/10 (mục "Bằng chứng"). Hợp đồng 1.2.0 (không đổi). Tài liệu 02 Bảng 7.2 (ngưỡng **không nới**).
- `CLAUDE.md`: quy ước 2, 7, 13; điều cấm 3, 4, 7, 11. Plan E-009c mục S1 (thiết kế `process_qos`) và plan E-009d mục Việc 3 (S1-S5): phiên này **làm đúng phần đó**, đã có biện pháp được chứng minh.

## Bằng chứng

Máy i5-12450HX, cắm sạc, engine chạy trong Windows Terminal (cmd), `--mode web`, đo bằng nút "Đo lại máy" trên giao diện. Số đo từ nhật ký (`decode_ms` trung vị câu chốt đoạn en, ba lượt; mức máy):

| Tình huống | Số lần | Chậm (`decode` 1100-1800 ms, `below_minimum`) | Nhanh (~300 ms, `recommended`) |
|---|---|---|---|
| Hai cửa sổ cạnh nhau | 5 (3 buổi chiều + 2 buổi tối) | 0 | 5 |
| cmd bị che (Edge hoặc Notepad phóng to), **chưa** có `process_qos` | 7 | 6 | 1 |
| cmd bị che, **đã tắt điều tiết bằng `apply_m1.py`** (script chủ dự án chạy tay sau khi engine khởi động) | 3 | **0** | **3** |

Trong ba lần cuối `decode` 297-313 ms, chốt câu 837-883 ms; đọc lại từ nhật ký (không chỉ số trên giao diện). Script tắt điều tiết trên **cả hai** tiến trình Python của engine: bộ chuyển tiếp của venv (`python.exe` trong `.venv\Scripts`, PID cha) và thông dịch viên thật (PID con, nơi chạy mã engine).

Kết luận: Windows hạ tốc độ tiến trình engine khi cửa sổ cmd bị che; tắt điều tiết thực thi (`ProcessPowerThrottling`, `EXECUTION_SPEED`, `StateMask = 0`) khắc phục được trong phép thử tay. Cỡ mẫu nhỏ nên Việc 3 (xác nhận) là bắt buộc.

Chưa biết: việc tắt trên **bộ chuyển tiếp** có cần thiết không, hay chỉ cần trên thông dịch viên thật (phép thử tay áp cả hai). Plan có cả hai đường (Việc 1, mục "Cha").

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave11.toml` (một làn). Được ghi: `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009e_*`.
- Phiên **không cần máy yên** (không có phép đo thời gian). Chạy một mình, vì phần xác nhận cuối do chủ dự án làm tay trên máy.

## Ràng buộc

- Ngưỡng Bảng 7.2 giữ nguyên. Không đổi hợp đồng (trường, sự kiện, mã lỗi). Không thêm thư viện.
- API Windows qua `ctypes`. Lỗi API: một dòng stderr chỉ có tên API và mã lỗi, không ném, không sập. Không cần quyền admin. Không có nhánh ứng dụng riêng cho một tình huống (cấm 13).
- Không đổi `calibration_passes` (giữ 3). Câu hỏi giảm số lượt dời sang B-005 (cần dữ liệu dài).
- Giao diện đóng băng: không đụng `ui/`.
- Không `git add/commit/push/stash/checkout/reset/clean`; không `pip install`; không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và plan này.
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2j.
3. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
4. `engine/main.py` (khối checkpoint, `main`/ráp nối), `engine/configs/engine.toml`, `engine/README_dev.md` mục "Máy và hiệu chuẩn".
5. `engine/tests/assess_machine/occlusion_launcher.py` và `calibration_experiment.py`: có sẵn mã đặt `ProcessPowerThrottling` bằng `ctypes` (khai báo cấu trúc, hằng số) để dùng lại; **không import từ `tests/` vào mã sản phẩm**, chép phần cần thiết vào `process_qos.py` với ghi chú nguồn.

## Việc 1 — `process_qos` (S1-S4)

| # | Điểm | Quyết định |
|---|---|---|
| S1 | Hạ tầng cắt ngang | `engine/cross_cutting/process_qos.py`: hàm áp dụng lên **chính tiến trình engine**, chỉ trên Windows. Gọi `SetProcessInformation(GetCurrentProcess(), ProcessPowerThrottling (=4), {Version 1, ControlMask EXECUTION_SPEED (=1), StateMask 0})`. Đọc lại bằng `GetProcessInformation`, ghi một dòng stderr khi lỗi (tên API, mã lỗi Win32, không chữ nào khác). Không ném, không sập engine, không cần admin. Nền khác Windows: không làm gì |
| S2 | Cha (khi chạy dưới bộ chuyển tiếp của venv) | Cùng hàm cũng áp lên **tiến trình cha** nếu và chỉ nếu `[process_qos].apply_to_parent = true` **và** đường dẫn ảnh của cha (`QueryFullProcessImageNameW`) bằng `sys.executable` của chính tiến trình hiện tại (đúng trường hợp bộ chuyển tiếp venv; không chạm vào `cmd.exe`, `wt.exe`, `explorer.exe` hay bất kỳ tiến trình nào khác). Mặc định `apply_to_parent = false` |
| S3 | Cấu hình | `engine/configs/engine.toml` thêm mục `[process_qos]`: `enabled = true`, `apply_to_parent = false`. Main đọc và truyền xuống; hàm không tự đọc tệp |
| S4 | Main | Gọi **đúng một lần** lúc khởi động ở **mọi** chế độ (cli, web, và chế độ desktop sau này), sau khi đọc cấu hình, **trước** khi dựng Router và tạo luồng nặng. Không gọi khi `enabled = false` |
| S5 | README | Mục "Máy và hiệu chuẩn": nguyên nhân (Windows hạ tốc độ tiến trình khi cửa sổ bị che, bằng chứng), biện pháp, cách bật `apply_to_parent`, cách kiểm lại bằng tay (đo máy với cmd bị che), đường dẫn tới `audit_engine_session013.md` mục cập nhật |
| S6 | Bàn giao | Ghi vào README "Cho P-001/E-010": kiểm lại từ `engine.exe` (không có bộ chuyển tiếp, cha là `cmd.exe`/`explorer.exe`); chế độ `desktop` dùng cùng hàm |

## Việc 2 — Test và phép cắn

Test (mỗi test khóa một ý; không viết test "tự khớp" với mã):
1. Hàm gọi đúng API với đúng cấu trúc: `ProcessPowerThrottling`, `Version = 1`, `ControlMask = 1`, `StateMask = 0` (giả `ctypes`).
2. API trả lỗi: không ném, đúng **một** dòng stderr, dòng đó không chứa gì ngoài tên API và mã lỗi.
3. Nền khác Windows: không gọi `ctypes`.
4. Main gọi đúng một lần ở cli và ở web; không gọi khi `enabled = false`; gọi **trước** khi dựng Router (kiểm thứ tự).
5. `apply_to_parent = false`: không mở tiến trình cha. `= true` mà cha không phải cùng `sys.executable`: không áp (quan trọng: không áp nhầm lên `cmd.exe`). `= true` và cha cùng ảnh: áp lên cha và con.
6. Mục `[process_qos]` thiếu hoặc sai kiểu: lỗi cấu hình rõ ràng từ Main (khớp cách các mục cấu hình khác).

Phép cắn (tự làm, mỗi phép một test đỏ):
- (1) Main không gọi `process_qos`;
- (2) hàm ném lỗi khi API thất bại;
- (3) `StateMask = 1` (bật điều tiết thay vì tắt);
- (4) gọi hai lần;
- (5) chạy cả trên nền khác Windows;
- (6) áp lên cha mà không kiểm cùng ảnh;
- (7) gọi sau khi dựng Router.

Cả bộ test engine xanh 3 lần liên tiếp trên Windows (làn này là cả layer), dán số. Test mô hình thật (`-m e2e`, `LT_PACKS_DIR`, `LT_MODELS_DIR`): dán số. Hai bài này không cần "máy yên" nghiêm ngặt như phép đo, nhưng đừng chạy việc nặng khác cùng lúc.

## Việc 3 — Xác nhận bằng tay (chủ dự án; Orchestrator đọc nhật ký)

Agent không làm việc này (công cụ của agent không tái hiện được lỗi). Sau khi phiên xong, Orchestrator đưa chủ dự án một phiếu lệnh. Tiêu chí đạt, chốt sẵn:

1. **Giai đoạn 1** (`apply_to_parent = false`, chỉ engine tự áp lên chính nó): khởi động engine **bình thường** (không chạy `apply_m1.py`), đo 8 lần: 2 lần cạnh nhau, 3 lần Edge phóng to che cmd, 3 lần Notepad phóng to che cả hai. **Đạt** khi cả 8 lần ra cùng mức `recommended`, hoặc mức không thấp hơn mức của các lần cạnh nhau, và trung vị `decode_ms` đoạn en của mỗi lần che ≤ 1,5 lần trung vị của hai lần cạnh nhau. Không lần nào có trung vị `decode_ms` ≥ 1000 ms.
2. Không đạt giai đoạn 1: **Giai đoạn 2** với `apply_to_parent = true` (chỉ đổi dòng trong `engine.toml`, không cần phiên mới), đo lại 8 lần như trên.
3. Không đạt cả hai: dừng; Orchestrator đưa script thử M2 (ưu tiên cao hơn) và M3 (yêu cầu "cần thực thi"), kèm plan bổ sung.

Kết quả ghi vào audit E-009e.

## Dừng và báo khi

- API Windows cần quyền admin hoặc làm engine không chạy được trên Windows 10.
- Cần đổi hợp đồng hay ngưỡng Bảng 7.2.
- Cần ghi ngoài `engine/**` và `results/engine/e009e_*`.
- Test cũ đỏ vì thay đổi này (không sửa test hay ngưỡng cho qua; báo).

## Tiêu chí hoàn tất

1. Cả bộ test xanh 3 lần liên tiếp; e2e mô hình thật xanh; số dán thật.
2. Sáu nhóm test của Việc 2 (và mọi test cũ) xanh; bảy phép cắn đều làm test đỏ.
3. `process_qos.py`, `[process_qos]` trong `engine.toml`, Main gọi một lần, README cập nhật, khối checkpoint các tệp đã sửa (`last_updated_by: coding-agent@<ngày>#014`).
4. `check_scope ... wave11.toml check`: phần của làn chỉ trong `engine/**` và `results/engine/e009e_*`.

## Báo cáo

- Kết luận một dòng; thay đổi mã; lệnh và kết quả thật; phép cắn.
- "Cần Orchestrator biết": kể cả bất kỳ ngạc nhiên nào về cha/con tiến trình hoặc về Windows 10.
- Điều chưa kiểm: xác nhận trên máy thật (Việc 3, do chủ dự án), Windows 10, bản dựng PyInstaller.
