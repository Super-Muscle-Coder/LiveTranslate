# Audit phiên 010 — engine (E-009: sửa gộp hiệu chuẩn, `export_diagnostics`, lỗi micro qua web)

Orchestrator · 25/10/2026 · Bản cuối · **Kết luận: Đạt.** Điều kiện C1 của E-008 **đóng**: phép gộp hiệu chuẩn lấy giá trị lớn nhất, được kiểm trên mã thật với mô hình thật. Phát hiện F1-F3 nhẹ, chuyển cho phiên engine kế tiếp.

Nguyên tắc: lời báo cáo của agent là lời khai. Orchestrator tự chạy mọi số dưới đây trên Linux (Python 3.11, 2 nhân logic, 8 GB). Cây thử là cây E-008 đã audit, cộng 29 tệp agent đổi. Bộ đọc phần cứng Windows không chạy được trên Linux, nên chỉ ở **kịch bản thăm dò của Orchestrator** nó được thay bằng probe Linux (`run_web.py`, plugin `linuxhw.py`). Phần còn lại là mã thật.

## 1. Phạm vi đã đối chiếu

| Phần | Tệp |
|---|---|
| Workflow mới | `workflows/export_diagnostics/*` (năm lớp) |
| Workflow sửa | `workflows/translate_live/{services,adapters,entities,configs}` |
| Hạ tầng và Main | `cross_cutting/web_server/{app,routes}.py`, `main.py`, `README_dev.md` |
| Test | 15 tệp |

Đối chiếu từng quyết định K1-K5, D1-D5, M1-M2 của plan. Cả 29 tệp nằm trong `allow` của làn (kiểm bằng `Matcher` của `check_scope.py` với `wave6.toml`). Tệp rỗng `%DT%` ở gốc kho được tạo lúc 09:24, trước khi hai phiên mở, do một lệnh trong cửa sổ dòng lệnh của chủ dự án. Đó không phải tệp của agent nào.

## 2. Số tự chạy lại

| Phép đo | Kết quả |
|---|---|
| Cả bộ engine, lần 1 và 2 | **1852 passed + 27 skipped**, 1 đỏ: `test_e2e_web::test_web_engine_process_end_to_end`. Test này khởi động engine thật trong tiến trình con, nên probe Windows chạy thật và hỏng trên Linux (F1). |
| Cả bộ engine, lần 3 | 1851 passed + 27 skipped. Thêm 1 đỏ chập chờn: `test_capture_audio_mic::test_single_nonzero_sample_resets_silence_run`. Lần đó chạy cùng lúc với `npm run check` của U-002. |
| Test chập chờn, chạy lại | 20 lần dưới tải: **2/20 đỏ**. Test cũ từ E-003. Hàng đợi bỏ khối khi CPU bận, nên số khối không bao giờ đạt `needed*3` (N3). |
| e2e mô hình thật, từng mô-đun (plugin probe Linux) | hiệu chuẩn 2/2, web 5/6 (đỏ đúng test ở F1), WebSocket 2/2, replay 4/4 |
| `check_contract.py` | 0 lỗi (18 workflow, 53 điểm, 97 kiểu) |

Chạy mọi e2e trong một tiến trình thì bị hủy vì hết RAM (8 GB). Đó là giới hạn của máy thử, không phải lỗi của mã: mỗi mô-đun nạp lại mô hình.

## 3. C1 — phép gộp hiệu chuẩn trên mô hình thật

Kịch bản `cal9.py` bọc `_clip_result` để in mọi mẫu trước khi gộp. Đoạn mẫu dài 15 s, ghép như test của agent (vi: 3 tệp `test_wavs`; en: Parakeet `0.wav` + moonshine-base `0.wav`).

| Lần | Đoạn | Số câu | `finalize` từng câu (ms) | `translate` từng câu (ms) | Kết quả | Đúng giá trị lớn nhất? |
|---|---|---|---|---|---|---|
| 1 | vi | 3 | 574, 499, 493 | 528, 252, 227 | 574 / 528 | có |
| 1 | en | 3 | 1160, 1083, 1482 | 537, 260, 434 | 1482 / 538 | có |
| 2 | vi | 3 | 556, 516, 500 | 512, 236, 243 | 556 / 513 | có |
| 2 | en | 3 | 1523, 940, 805 | 503, 274, 498 | 1524 / 504 | có |

Qua máy chủ web thật (`integ9.py`):

| Bước | Kết quả |
|---|---|
| `POST /machine/assess`, chưa có đoạn mẫu | `404 ERR_PACK_MISSING` |
| Đoạn 10 s, 2 câu (đoạn của audit E-008) | **500** `ERR_INTERNAL`, `details` "port returned 422" (13,8 s), đúng ngưỡng 3 câu (K3) |
| Đoạn 15 s | 200 sau 42,0 s: `minimum`, {rtf 0,601, finalize 1487, translate 488}, `use_light_mode` |
| e2e `assess` của agent | `below_minimum`, finalize 1648-1709, translate 494-522 |

Máy thử của Orchestrator (2 nhân) đứng ngay biên giữa hai mức. Đó là đúng hệ quả mong muốn của phép gộp chặt hơn: không còn được "đẩy lên" một mức như với trung vị.

### 3.1. Sửa lời Orchestrator nói ở audit E-008

Audit E-008 (F1) nói lần dịch đầu chậm hơn hẳn vì "mô hình nguội". Nói vậy là **sai nguyên nhân**. Kết quả ba thí nghiệm trên cùng máy, cùng đoạn mẫu:

| Thí nghiệm | Lần dịch đầu được đo (ms) |
|---|---|
| 1 lần khởi động (mã của agent) | 528, 537 |
| 3 lần khởi động | 523, 516 |
| Khởi động ngay trên luồng dịch | 505, 457 |

Thời gian dịch đi theo **độ dài câu**: câu 53 ký tự mất 505-577 ms, câu 37 ký tự 227-254 ms, câu 19 ký tự 211-232 ms. Hai câu tiếng Anh cùng 78 ký tự mất 456-489 ms và 401-420 ms. Phần chênh còn lại là do câu đầu được dịch trong lúc bộ nhận dạng đang chạy. Kết luận:

- Lần dịch khởi động K2 vô hại nhưng gần như không đổi số đo.
- Với phép gộp giá trị lớn nhất, `translate_ms` do **câu dài nhất** của đoạn mẫu quyết định.

Vì vậy đoạn mẫu thật phải gồm câu ngắn, dài gần bằng nhau. README_dev đã ghi "mỗi câu 1-2 s"; hướng dẫn của Orchestrator cho chủ dự án nói rõ thêm (mục 6).

## 4. `export_diagnostics` qua máy chủ thật

| Bước | Kết quả |
|---|---|
| `target_path` khác null ở chế độ web | 400, "target_path is only accepted in desktop mode" |
| Trường thừa | 400 |
| Xuất | 200; `diagnostics-<UTC>-<4hex>.zip`, `files_included` 2 |
| Tải về, token trong query | 200, `application/zip`, `attachment; filename="…"` |
| Tải về, token chỉ ở header | 401 |
| Sai token | 401 |
| Tên `../x`, `..%2Fx`, `.txt`, hex sai, `/etc/passwd` | 400 cả năm |
| Tên đúng mẫu nhưng không có tệp | 404 |
| Trường query thừa | 400 |
| Xuất thêm 7 lần | còn đúng **5** gói mới nhất |
| Gói xuất **trong lúc** phiên đo chạy (`log_text = true`) | zip gồm `logs/s….jsonl`, `logs/engine-….jsonl`, `settings.json`; 140 dòng, mọi `text` là `null` |
| Nhật ký gốc của chính phiên đó | 42 dòng có chữ, không dòng nào lọt vào gói |
| Token | không có trong zip, nhật ký hay console |

M1 (thông báo micro qua WebSocket thật) có test `tests/web/test_mic_notices_ws.py`. Phép cắn E20 (`mic_lost` làm dừng phiên) bị test này bắt. M2 (rút micro thật, tắt quyền micro trong Windows) là việc của chủ dự án theo README_dev mục "Kiểm tay micro": **chưa kiểm**.

## 5. Phép cắn (22, Orchestrator tự viết)

19/22 bị bắt. Ba phép sống đều đã phân loại:

| Mã | Phép cắn | Phân loại |
|---|---|---|
| E06 | Đếm cả câu chốt có chữ rỗng vào ngưỡng 3 câu và vào số đo | **Thiếu test** (F2). Mã đúng (`if text.strip()`), nhưng không test nào khóa nó |
| E13 | Bỏ kiểm mẫu tên ở `parse_bundle_ref` | Lớp kiểm thứ hai (`BundleStore`) vẫn chặn. Agent đã tự khai cặp M06/M06b; bỏ cả hai lớp thì bị bắt. Phòng thủ hai lớp có chủ đích |
| E21 | Bỏ bước bỏ dòng dở khi cắt đuôi tệp lớn | Tương đương: dòng dở không parse được nên vẫn bị bỏ ở bước làm sạch, chỉ khác số dòng in ra stderr |

Bị bắt:
- Gộp quay về trung vị; `translate` lấy giá trị nhỏ nhất.
- Bỏ lần khởi động; khởi động dùng nhầm ngôn ngữ; ngưỡng 3 câu thành 1.
- Không xóa `text`; chép thô dòng hỏng.
- Lấy tệp cũ trước; bỏ trần 200 MB; luôn đọc cả tệp.
- Giữ quá 5 gói; xóa luôn gói vừa tạo.
- Nhận `target_path` ở chế độ web; mặc định `accept_target_path = True` ở Main.
- Để `token` lọt xuống Router.
- Bỏ `settings.json`.
- Bỏ kiểm 16 kHz mono; bỏ kiểm tệp thiếu (E21 sống của E-008 nay bị bắt).
- `mic_lost` dừng phiên.

## 6. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ | Còn 1 test đỏ trên Linux: `test_web_engine_process_end_to_end` khởi động engine thật trong tiến trình con và gọi `GET /machine/hardware` (probe Windows). Agent đã đánh dấu 2 test nhưng không tìm ra test thứ ba (tự khai) | Phiên engine kế tiếp: `skipif(sys.platform != "win32")` cho bước phần cứng của test này, hoặc tách bước đó ra |
| F2 | Nhẹ | E06 sống: không test nào khóa việc bỏ câu chốt chữ rỗng khỏi ngưỡng và số đo | Phiên engine kế tiếp thêm test |
| F3 | Nhẹ | `CalibrationClips` chỉ nhận WAV **16 kHz** mono 16 bit (K4 của plan). Công cụ thu `dt.py` ghi theo tần số gốc của micro (44,1 kHz), nên chủ dự án phải đổi tần số trước khi đặt tệp | Hướng dẫn kèm lệnh đổi (trả lời chủ dự án, CLAUDE.md "Việc kế tiếp"). Về sau có thể cho adapter tự đổi tần số khi đọc |
| N1 | Ghi chú (Orchestrator) | Mục 3.1: chênh của lần dịch đầu là do độ dài câu, không do mô hình nguội | Sửa lời audit E-008; hướng dẫn đoạn mẫu: 4-5 câu ngắn, dài gần bằng nhau |
| N2 | Ghi chú | Đoạn mẫu < 3 câu ra 500 ở `POST /machine/assess` (hợp đồng chưa có 422 cho `run_assessment`, backlog mục 11). Giao diện chỉ hiện "lỗi nội bộ" | Backlog 1.2.0 mục 11 (đã có). Chủ dự án được dặn: gặp lỗi nội bộ khi đo máy là đoạn mẫu thiếu câu |
| N3 | Ghi chú | Test chập chờn E-003 `test_single_nonzero_sample_resets_silence_run` (2/20 dưới tải) | Phiên engine kế tiếp: chờ `chunks + dropped == needed*3` hoặc dùng backend giả không bỏ khối |
| N4 | Ghi chú | Tiếng Anh (Parakeet, `segment_redecode`) có `finalize_ms` ≥ 0,8-2,4 s ở mọi máy đã đo, kể cả máy 8 nhân của agent (1435 ms qua `assess`). Mức `recommended` (≤ 1000 ms) có thể không đạt được với chiều en→vi | B-004 / O-3: tách `finalize_ms` thành phần chờ VAD và phần giải mã; quyết định ở O-3 |
| N5 | Ghi chú | Không có tên sự kiện nhật ký cho việc xuất chẩn đoán (agent không tự thêm, đúng điều cấm 3) | Backlog 1.2.0 mục 15 |
| N6 | Ghi chú | Tải về nạp cả gói vào bộ nhớ (`diagnostic_file.content` là bytes). Trần 200 MB giữ đỉnh bộ nhớ chấp nhận được | Ghi nhận |

## 7. Chưa kiểm (Windows hoặc dữ liệu của chủ dự án)

- M2: rút micro thật, tắt quyền micro.
- Hiệu chuẩn với đoạn mẫu thật của chủ dự án (chưa thu).
- Số Windows của agent: i5-12450HX; vi {0,22-0,25 / 624-655 / 172-188}, en {0,69-0,78 / 2165-2451 / 250}; qua `assess` ra `minimum`. Hợp lý nhưng Orchestrator chưa tái hiện được.
