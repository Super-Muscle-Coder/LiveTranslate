# Plan phiên 044: engine, TRÊN MÁY (E-034: bộ đệm trước cho làn đóng cổng, D19)

Mã: E-034 (v5, đợt 97b) · Soạn: Orchestrator, 28/11/2026 · Hợp đồng **2.8.0**, có đoạn làm rõ ngày 28/11 · Làn E-034 (`.plans/lanes/wave97b.toml`, **một làn**).

**Máy yên suốt phiên, khoảng 4–5 giờ.** Không chạy phiên nào khác, không mở app đã cài hay engine web. Áp dụng `.plans/v5/cleanup_policy_v5.md` mục 4b.

## Căn cứ

- **Số đo D19 của E-033** (`results/engine/e033_d19_measure.json`, báo cáo mục D19): khi cổng làn mở muộn Δ ms sau lúc câu bắt đầu, phần đầu câu bị mất. Trung vị phần bị mất của tiếng Việt: 15 % ở Δ = 300 ms, 38 % ở Δ = 500 ms, 31 % ở Δ = 800 ms. Tiếng Anh: 9 % ở Δ = 800 ms, 17 % ở Δ = 1200 ms.
- **Nguyên nhân:** làn đang đóng cổng bỏ âm thanh ngay khi nhận (`recognize_speech/services.py`, khoảng dòng 795).
- **Quyết định của chủ dự án (28/11):** sửa ngay trong 5.0.0 theo phương án F1.
- **Hợp đồng:** `data_schema.yaml` mô tả `recognize_speech` (làm rõ 28/11), kèm hai dòng changelog `v2.8.0 (làm rõ 28/11/2026)` ở cả hai tệp hợp đồng. Không thêm kiểu, trường, điểm giao tiếp hay mã lỗi. **Đọc kỹ đoạn này trước khi viết mã.**

## Đọc trước

- `CLAUDE.md`, đặc biệt bài học "Tính năng mới lộ lỗi ngủ sẵn": phải test trường hợp bắt đầu giữa dòng và trường hợp chồng nhau.
- Skill `wca-implementation`.
- Đoạn làm rõ 28/11 trong hợp đồng.
- `results/engine/e033_report.md` (D19 và đánh giá F1), `results/survey/s031_lane_switch.md`, `results/engine/e016_report.md` (G1 và `_settle`), `results/engine/e014*` (làn, `stream_ms`).
- `engine/workflows/recognize_speech/` (cả năm lớp), `engine/tests/recognize_speech/test_d19_late_gate_real.py`, `engine/tests/g1/g1_lanes_http.py`.

## Mốc

2772 passed + 4 skipped. Gồm 3 skip cũ, cộng tệp D19 bị bỏ qua khi không đặt `LT_D19_MEASURE`. Không chạy lại mốc; nếu lần chạy đầu tiên khác số này thì dừng và báo.

## Việc

### 1. Thiết kế (ghi vào báo cáo trước khi viết mã)

- **Bộ đệm.** Mỗi lần chạy (làn) khi **đóng cổng** giữ một bộ đệm vòng chứa mẫu int16, tối đa `pre_roll_ms` (khóa mới trong `recognize_speech/configs.toml` và lớp Configs; giá trị 0 nghĩa là tắt, chạy y như trước). Âm thanh vào bộ đệm **không** đưa vào VAD hay mô hình khi cổng còn đóng. Không ghi ra đĩa, không ghi vào nhật ký (quy ước 6).
- **Khi cổng mở cho làn đó:** nạp nội dung bộ đệm vào đường VAD/nhận dạng **trước** khối âm thanh mới, giữ đúng thứ tự mẫu và đúng `stream_ms`. Sau đó xóa bộ đệm.
- **Khi làn đang mở bị đóng cổng:** hành vi chốt câu dở giữ nguyên như E-016. Bộ đệm bắt đầu tích từ khối âm thanh kế tiếp.
- **Gốc `stream_ms`.** Làn bắt đầu giữa dòng thì trừ gốc của riêng nó (hợp đồng). Phần bộ đệm có thể sớm hơn gốc đó: chỉ ra cách xử lý (gốc tính theo mẫu đầu tiên của bộ đệm, hoặc cắt phần trước gốc), và chứng minh không có `stream_ms` âm, không chèn số 0, không lệch thời gian.
- **Đóng mở liên tục** (A→B→A trong vài trăm ms): không nạp trùng một mẫu hai lần vào cùng một làn.
- **Luồng:** chỉ ra `accept_audio` và `set_lane_gate` chạy trên luồng nào, và bộ đệm được bảo vệ ra sao.
- **Làn cũ:** khi chuyển A→B giữa câu, A đã nhận phần đầu câu của người nói mới và sẽ chốt nó thành chữ sai ngôn ngữ. F1 không giải quyết việc này. **Chỉ đo**, không sửa (bước 4).

### 2. Viết mã và test đơn vị

Phạm vi: `recognize_speech`. Nếu cần đụng workflow khác thì dừng và báo. Test mới phải phủ:
- giới hạn dung lượng của bộ đệm vòng (bỏ mẫu cũ nhất);
- `pre_roll_ms = 0` cho kết quả **giống hệt** mã cũ, so trên một chuỗi khối cố định;
- thứ tự mẫu và `stream_ms` sau khi nạp;
- trường hợp bắt đầu giữa dòng;
- đóng mở liên tục;
- cổng `null`, tức không làn nào mở: mọi làn đều đệm;
- dừng phiên khi bộ đệm còn dữ liệu: không chốt câu từ bộ đệm của làn đóng;
- không có gì ghi ra đĩa.

Kèm **phép cắn**: tạm tắt bước nạp bộ đệm thì test nạp phải đỏ.

### 3. Chọn giá trị mặc định bằng số đo

- Mở rộng `test_d19_late_gate_real.py` để quét thêm `pre_roll_ms` ∈ {0, 600, 800, 1000}, với Δ ∈ {100, 300, 500, 800, 1200}, cho vi và en. Ghi kết quả vào `results/engine/e034_d19_preroll.json`. Mỗi ô đo: phần trăm từ bị mất, số câu chốt, và thời điểm câu chốt đầu tiên so với lúc mở cổng.
- **Quy tắc chọn:** lấy **giá trị nhỏ nhất** sao cho, ở mọi Δ không lớn hơn giá trị đó, trung vị phần trăm từ mất của vi ≤ 5 % và của en ≤ 5 %. Giá trị chọn ghi vào `configs.toml`. Nếu không giá trị nào đạt thì dừng và báo.

### 4. Hồi quy

- **G1** dùng `engine/tests/g1/g1_lanes_http.py`, đúng cách chạy trong E-016, ở cả hai cấu hình `full` và `sim4`. Chạy với giá trị đã chọn và với 0. Ghi: số câu mất (phải bằng 0), số câu lẫn làn (phải bằng 0), độ trễ chuyển làn p50 và p95 (mốc 32–47 ms). Nếu p95 tăng quá 100 ms thì dừng và báo.
- **Làn cũ:** trong phép quét ở bước 3, có thêm một kịch bản hai làn chuyển A→B giữa câu. Ghi số từ mà làn A chốt sau lệnh. So hai trường hợp có F1 và không có F1: số này phải không đổi, vì F1 không đụng tới làn A.
- **RAM:** đo đỉnh bộ nhớ của phiên 2 làn, có và không có bộ đệm. Kỳ vọng chênh lệch dưới 1 MB.

### 5. Kiểm cuối ×3

- Chạy toàn bộ `engine\tests` ba lần nối tiếp **sau lần sửa cuối**, với `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all` và `LT_MODELS_DIR=E:\LiveTranslate_models`. Kỳ vọng: 2772 cộng số test mới passed, 4 skipped.
- Phép đo D19 và G1 phải chạy **trước** lần sửa cuối. Nếu sau đó còn sửa mã thì đo lại.
- Cập nhật checkpoint của `recognize_speech`: EXP về F1 kèm số đo, và trạng thái UNSOLVED của lỗi rác ở làn cũ.

## Giao

`results/engine/e034_report.md`, gồm:
- thiết kế (bước 1);
- danh sách test và phép cắn;
- bảng quét `pre_roll_ms` × Δ, giá trị đã chọn và lý do;
- G1 hai cấu hình, có và không có bộ đệm;
- số đo làn cũ;
- RAM;
- log ba lần chạy cuối kèm mtime;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `engine/**` và `results/engine/e034_*`.
- Không sửa hợp đồng. Nếu thấy đoạn làm rõ 28/11 chưa đủ hoặc sai thì dừng và báo.
- Không thêm điểm giao tiếp hay trường mới.
- Không đổi tham số A2.
- Không sửa test cũ để cho qua, không nới ngưỡng.
- Không `git add`, `commit`, `push`. Không ghi đè log.

## Dừng và báo khi

- Phải đụng workflow ngoài `recognize_speech`, hoặc phải đổi hợp đồng.
- Không giá trị `pre_roll_ms` nào đạt quy tắc chọn.
- G1 có câu mất hoặc câu lẫn làn, hoặc p95 chuyển làn tăng quá 100 ms.
- Có test cũ đỏ.
