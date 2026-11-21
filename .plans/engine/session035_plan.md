# Plan phiên 035: engine, TRÊN MÁY (E-025: thiết kế A2, tách câu theo nghĩa khi chạy trực tiếp; **chỉ thiết kế, không viết mã sản phẩm**)

Mã: E-025 (v5, trục A, bậc A2) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.5.0 (phiên này không sửa) · Làn E-025 (`.plans/lanes/wave67.toml`).

## Đọc trước

- `CLAUDE.md`.
- Skill `wca-implementation`, đủ các tệp `00`–`08`, và skill `iwca-implementation` (phần màn hình và luồng dữ liệu).
- Hai tệp hợp đồng (2.5.0).
- `.plans/v5_scope.md` mục 3.
- `.plans/v5/a1_results.md`: đã chọn mô hình `horizon_small`, chạy bằng onnxruntime.
- `.reviews/audits/bench/audit_bench_b015v3.md`: số nền A0.
- `results/survey/s022_report.md` và `results/survey/s023_report.md`.
- Mã engine:
  - `engine/workflows/recognize_speech/` (VAD, cắt cưỡng bức, chốt câu);
  - `engine/workflows/translate_live/` (luồng phiên, làn, gọi dịch);
  - `engine/workflows/publish_subtitles/` (khung gửi qua WebSocket);
  - `engine/workflows/translate_text/`;
  - `engine/main.py`.
- Mã ui, **chỉ đọc**:
  - `ui/src/logic/workflows/show_subtitles/`;
  - `ui/src/screens/` (phần phụ đề).

## Bài toán

Engine hiện chốt câu theo khoảng lặng: VAD thấy lặng ≥ 450 ms thì chốt, ngoài ra cắt cưỡng bức khoảng mỗi 8 s. Số nền A0 cho thấy ba vấn đề:
- lời nói liền, nghỉ dưới 450 ms, không được ngắt (F1 0,08–0,23);
- câu bị cắt giữa ý mỗi khoảng 8 s;
- tiếng Việt bị ngắt quá nhiều (716 đoạn trên 215 câu gốc).

Mô hình `horizon_small` đặt lại dấu câu tốt: F1 ranh giới mức chữ 0,785, trong khi số nền là 0,413. Nhưng con số đó đo **ngoại tuyến**, mô hình nhìn thấy cả các từ phía sau. A2 phải đưa mô hình vào chạy trực tiếp mà người dùng vẫn thấy phụ đề kịp thời.

## Việc

1. **Đọc và vẽ lại luồng hiện tại**, từ âm thanh tới phụ đề và bản dịch: chỗ chốt câu, chỗ gọi dịch, khung WebSocket gửi gì (chữ tạm, chữ chốt, bản dịch), `flicker_ratio` đo ở đâu. Nêu tên tệp và hàm.
2. **Đưa ra 2–3 phương án tích hợp.** Mỗi phương án phải nêu:
   - **Chỗ đặt mô hình:** một workflow mới, hay một bước trong `translate_live` hoặc `recognize_speech`. Xét theo WCA: workflow không import nội bộ của nhau, ngôn ngữ là dữ liệu gói (quy ước 5).
   - **Cách ghép câu:** dồn chữ đã nhận dạng của làn, chạy mô hình trên cửa sổ trượt, và quy tắc **chốt câu khi nào**. Ví dụ: có dấu kết câu và đã thấy thêm K từ phía sau, hoặc lặng ≥ X ms, hoặc dồn quá N từ. Cắt cưỡng bức 8 s của ASR giữ nguyên hay thay đổi.
   - **Độ trễ thêm:** ước tính theo K, dùng tốc độ nói đo được trên bộ dev `-v3` và thời gian chạy mô hình của S-022 (p95 107 ms).
   - **Phụ đề tạm:** hiện gì trong lúc chờ chốt câu; khi một câu gom nhiều đoạn ASR thì ui cập nhật thế nào để không nhấp nháy.
   - **Dịch:** dịch theo câu đã ghép; câu tạm có dịch hay không. Nếu có, chi phí CPU là bao nhiêu.
   - **Dấu câu ASR sinh sẵn:** Parakeet tiếng Anh và fastconformer tiếng Đức có dấu sẵn, Zipformer tiếng Việt không có. Chọn cách xử lý **thống nhất cho mọi ngôn ngữ**, không có nhánh `if language`. Gợi ý: dùng cờ `needs_punctuation` có sẵn trong manifest của gói.
   - **Thay đổi hợp đồng cần có (2.6.0):**
     - `pack_kind` hoặc `engine_type` mới cho mô hình dấu câu;
     - trường hoặc kiểu mới trên khung phụ đề, nếu có;
     - cấu hình phiên;
     - tên sự kiện nhật ký cho bước ghép câu;
     - tên sự kiện riêng cho lỗi nạp mô hình (nợ của E-024).

     Phải là **mở rộng, không phá vỡ**.
   - **Thư viện mới:** onnxruntime, ghi phiên bản và **kích thước cài thật**. Đo bằng một venv tạm **ngoài kho**, ví dụ `E:\LiveTranslate_work\e025_ort_venv`. Không cài vào `engine\.venv`.
   - **CPU và RAM** khi chạy 3 làn, trên máy chuẩn và ước tính cho máy yếu (4 nhân).
   - **Cờ bật/tắt:** cách đặt cờ để phát hành sau cờ, mặc định tắt.
   - **Rủi ro**, và những gì có thể cần làm ở ui.
3. **Kiểm cách đo chất lượng dịch cho cổng A2.** Xem `id` của câu FLEURS có khớp với câu FLORES-200 (`E:\LiveTranslateData\public\flores200`) để lấy bản dịch tham chiếu sang ngôn ngữ khác không. Chỉ đọc, chỉ dùng bộ dev. Báo tỉ lệ khớp.
4. **Đề xuất phép đo cho Khóa A2**, ở mức thời gian trên engine thật:
   - dùng `bench longform-score`;
   - thêm chỉ số dịch, độ nhấp nháy, độ trễ thêm, CPU/RAM;
   - nêu cần mở rộng bench hay hợp đồng ở đâu.

   **Không đặt ngưỡng.** Ngưỡng do Orchestrator khóa sau.
5. **Khuyến nghị một phương án**, kèm lý do, và ước tính số phiên theo layer (engine, ui, bench, packaging).

## Giao

`results/engine/e025_design.md`:
- sơ đồ luồng hiện tại và luồng mới cho từng phương án (vẽ bằng chữ là đủ);
- bảng so sánh các phương án;
- bản nháp thay đổi hợp đồng 2.6.0, viết như changelog cộng các dòng kiểu, **chưa sửa tệp hợp đồng**;
- kết quả đo kích thước onnxruntime;
- kết quả kiểm FLEURS↔FLORES;
- đề xuất phép đo A2;
- khuyến nghị;
- mục **chưa kiểm**.

Kèm khối checkpoint ở cuối báo cáo, dạng chú thích.

## Không làm

- Không sửa bất kỳ tệp nào trong `engine/`, `ui/`, `bench/` hay hợp đồng.
- Chỉ ghi `results/engine/e025_*`, và ngoài kho chỉ ghi `E:\LiveTranslate_work\e025_*`.
- Không cài gì vào `engine\.venv` hay venv khác của kho.
- Không đọc `v5test-*`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Mọi phương án đều buộc phải **đổi phá vỡ** hợp đồng.
- onnxruntime không cài được nếu không có PyTorch, hoặc kích thước cài làm bộ cài vượt 2,5 GB (mốc hiện tại khoảng 2,15 GB, đã gồm tiếng Đức và mô hình dấu câu).
