# Audit phiên 009 — engine (E-008: `inspect_hardware`, `assess_machine`, `translate_live.run_calibration`)

Orchestrator · 24/10/2026 · Bản cuối · **Kết luận: Đạt có điều kiện.** Điều kiện **C1**: sửa cách gộp số đo hiệu chuẩn (F1) ở E-009, trước khi giao diện U-004 hiện mức máy cho người dùng và trước khi đoạn hiệu chuẩn thật của chủ dự án được dùng để kết luận.

Nguyên tắc: lời báo cáo của agent là lời khai. Mọi số dưới đây do Orchestrator tự chạy trên Linux (Python 3.11, 2 nhân logic, 8 GB), với 38 tệp agent đổi đặt trên cây E-007b đã audit. Bộ đọc phần cứng Windows không chạy được trên Linux; mọi chỗ cần nó được thay bằng một probe Linux **chỉ trong kịch bản thăm dò của Orchestrator**, phần còn lại là mã thật.

## 1. Phạm vi đã đối chiếu

`workflows/inspect_hardware/*` (mới), `workflows/assess_machine/*` (mới), `workflows/translate_live/{services,routers,entities,adapters,configs}`, `cross_cutting/web_server/{routes,app,launcher}.py`, `main.py`, `README_dev.md`, 15 tệp test. Đối chiếu từng quyết định H1-H3, A1-A8, C1-C3, M1-M2 của plan.

## 2. Số tự chạy lại

| Phép đo | Kết quả |
|---|---|
| Làn (`inspect_hardware`, `assess_machine`, `translate_live`, `web`, `main`, `publish_subtitles`, `manage_settings`, `contract`) | **1080 passed + 1 skipped**; 2 đỏ chỉ do Linux (`creationflags` của Windows; probe Windows) |
| Cả bộ engine ×3 | **1703 passed + 25 skipped, 3 lần**; 3 đỏ cố định đều là test cần API Windows (thêm `test_e2e_web` gọi `GET /machine/hardware`) |
| e2e hiệu chuẩn của agent với gói thật (Linux) | `test_e2e_calibration` 2 passed; số đo vi {rtf 0,26, finalize 538, translate 353}, en {rtf 0,55, finalize 1149, translate 368}; 39 s |
| `check_contract.py` | 0 lỗi |

## 3. Thăm dò thật qua máy chủ web (kịch bản riêng của Orchestrator)

Engine `--mode web` thật, bốn gói thật nhập qua `POST /packs/import`:

| Bước | Kết quả |
|---|---|
| `POST /session/start` trước khi có hồ sơ | 503 `ERR_NOT_READY` |
| `GET /machine/profile` trước khi có hồ sơ | 404 |
| `POST /machine/assess` khi **chưa có** `engine/calibration/cal_*.wav` | 404 `ERR_PACK_MISSING` (không tự tạo âm thanh) |
| `POST /machine/assess` có đoạn mẫu (cắt từ `test_wavs` của nhà phát hành) | 200 sau **47,2 s** (2 nhân): `minimum`, `measurements` {rtf 0,575, finalize 1324, translate 478}, `advice` [`use_light_mode`], `mt_threads = 1` (= luồng logic − 1) |
| `assess` lần hai, `force=false` | 200 sau 0,0 s, hồ sơ giống hệt (dùng lại, vẫn áp dụng) |
| `POST /session/start` phiên tệp vi→en | 200, `tier = minimum` |
| `POST /machine/assess` `force=true` khi phiên đang chạy | 409 |
| Nhật ký | `hardware_inspected`, `calibration_run` 1, `tier_chosen` 1, không có token |

## 4. Phép cắn (27, Orchestrator tự viết)

26/27 bị bắt. Sống: **E21** (bỏ kiểm tệp thiếu trong `CalibrationClips.path_of`): adapter thật không có test; đường thật vẫn đúng (thăm dò mục 3 cho 404), nên đây là thiếu test (F3), không phải lỗi mã.

Ghi chú vận hành: lần chạy đầu, hai phép cắn treo ở `test_ctrl_c_during_a_file_session…` vì kịch bản chạy nền của Orchestrator kế thừa SIGINT bị bỏ qua (`interrupt_main` không có tác dụng). Đó là lỗi môi trường của Orchestrator, không phải của mã; đã chạy lại với SIGINT mặc định.

## 5. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | **Trung bình (điều kiện C1)** | Hiệu chuẩn dùng **trung vị** từng đoạn, trong khi Bảng 7.2 là **p95**. Đoạn 10 s chỉ có **2 câu chốt**, nên trung vị là trung bình của 2 số và lệch hẳn về phía dễ dãi. Đo thật (2 lần): đoạn en finalize {1714, 948} → trung vị 1331 (mức `minimum`), lớn nhất 1714 (vượt 1500 → `below_minimum`); translate {625, 242} → 433 thay vì 625 (vượt 500). **Mức máy đổi theo cách gộp.** Lần dịch đầu chậm hơn hẳn (mô hình nguội: 625 so với 242 ms). Ngoài ra số câu quá ít nên hai lần chạy lệch nhau 1097 và 1331 ms. Plan C1 đã không chốt phép gộp trong một đoạn: lỗi của Orchestrator. | E-009: một lần dịch khởi động bỏ đi trước khi đo; gộp trong đoạn bằng **giá trị lớn nhất** (với ≤ 19 mẫu, p95 = max); đoạn mẫu có **≥ 4 câu ngắn** cách nhau khoảng lặng (chủ dự án thu lại theo hướng dẫn). Test khóa phép gộp. |
| F2 | Nhẹ | `asr_rtf` = giây CPU **cả tiến trình** ÷ giây âm thanh, khác định nghĩa của bench (`decode_ms` / độ dài câu). Agent đã nêu. Số đo hai bên không so được; với ngưỡng 1,0 hiện tại thì chưa đổi kết luận nào. | Backlog 1.2.0 mục 14; B-004 so hai định nghĩa trên cùng dữ liệu |
| F3 | Nhẹ | Adapter `CalibrationClips` (tệp thiếu → 404, tệp hỏng → 422) không có test với tệp thật (E21 sống) | E-009 thêm test với thư mục tạm |
| F4 | Nhẹ | Ba test cần API Windows chạy (và đỏ) trên hệ khác; không đánh dấu `skipif(sys.platform != "win32")` | E-009 đánh dấu; giữ test hình dạng chạy được mọi nơi |
| F5 | Lỗi của Orchestrator | `allow` của làn thiếu `engine/tests/contract/test_translate_live_contract.py`; agent phải sửa test đó (tiền đề "run_calibration chưa làm" hết hiệu lực) và tự khai. Sửa tối thiểu, không nới gì. | Chấp nhận. Các plan sau liệt kê test hợp đồng của mọi workflow được sửa |
| N1 | Ghi chú | `POST /machine/assess` mất 28 s (máy agent) đến 47 s (2 nhân). Giao diện cần hạn chờ ≥ 120 s, không phải 60 s như agent gợi ý | U-002/U-004 |
| N2 | Ghi chú | Bảng 4.9 và R1 mâu thuẫn về số luồng nhận dạng; agent lấy R1 làm trần (1 luồng khi chạy cùng dịch). Đúng hướng số đo S-001b. | Chấp nhận |
| N3 | Ghi chú | Bốn điểm hợp đồng còn thiếu: mã lỗi tài nguyên đi kèm bộ cài; `run_assessment` không có nhãn cho đoạn mẫu hỏng (422 → 500); `apply_machine_profile` không có 409; `PUT /machine/tier` khi đang có phiên chỉ tác dụng phiên sau | Backlog 1.2.0 mục 10-12 |

## 6. Chưa kiểm (Windows hoặc dữ liệu chủ dự án)

Probe Windows thật (báo cáo phần cứng của agent: i5-12450HX 8/12, 32475 MB, 2 thanh, cắm điện: hợp lý, chưa tái hiện); PowerShell treo thật; chạy pin; đoạn hiệu chuẩn thật của chủ dự án.
