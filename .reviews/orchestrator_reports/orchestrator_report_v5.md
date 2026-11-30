# Báo cáo tổng kết của Orchestrator: Live Translate v5 (5.0.0) và hướng bản sau

Ngày 30/11/2026 · Orchestrator (phiên đóng v5) · Người nhận: chủ dự án Trương Gia Nghi và Orchestrator kế nhiệm.

Chi tiết từng việc nằm ở các biên bản audit (`.reviews/audits/`), `.plans/roadmap_v5.md`, `.plans/v5/debt_5_0_final.md` và các khối checkpoint trong mã. Báo cáo này chỉ giữ bức tranh chung, các quyết định lớn, sự cố, bài học và phần bàn giao.

## 1. Kết quả

**Live Translate 5.0.0 đã giao** (P-015, commit `a96f555`).
- **Bộ cài:** `LiveTranslate-Setup-a96f555-20261129.exe`, 2 205 968 052 B (trần 2,5 GB), SHA-256 `c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6`.
- **Nội dung:**
  - 4 ngôn ngữ (vi, en, ru, de), 11 gói;
  - ghép câu theo nghĩa, có dấu câu, bật mặc định;
  - giao diện Sáng / Tối / Theo Windows;
  - logo trên app, lối tắt, trình cài và favicon;
  - bộ đệm trước 600 ms khi đổi làn.
- **Kiểm:**
  - cài 5/5;
  - cài đè từ 4.0.1 và từ 593c16c đạt;
  - `/KEEPDATA` giữ nguyên dữ liệu;
  - notices `unresolved` 0.
- **Nghiệm thu:** chủ dự án đạt toàn bộ trên web (W1–W11) và trên app (A1–A8) ngày 30/11. ITM nhận bộ cài qua Google Drive.
- **Hợp đồng:** 2.8.0, có hai lần làm rõ (28/11 và 30/11). 21 workflow, 66 điểm giao tiếp, 136 kiểu.
- **Số test cuối (×3):**

  | Lớp | Kết quả |
  |---|---|
  | engine | 2788 + 6 skipped |
  | ui | 1729 |
  | bench | 909 + 8 skipped |
  | scripts | 403 |
  | packaging | 183 |

## 2. Hành trình (20/11 → 30/11)

1. **Đo hiện trạng (A0).** Dựng bộ phát triển và bộ kiểm tra lời nói dài từ FLEURS và L2-ARCTIC. Phải sửa ba vòng (`-v2`, `-v3`): FLEURS có lặng ở cuối câu và chênh âm lượng 20–30 dB. Có số nền rồi mới khóa ngưỡng.
2. **Dấu câu (A1).** Chọn `horizon_small` chạy trên onnxruntime, không dùng PyTorch.
3. **Ghép câu (A2).**
   - E-025 thiết kế; S-024 và S-024b đo rẻ; chủ dự án chọn mức "Cân bằng".
   - Khóa A2 trước khi đo, rồi triển khai qua E-027 đến E-031.
   - Hợp đồng đi từ 2.6.0 đến 2.8.0. Cờ bật mặc định; gói dấu câu nạp lỗi thì quay về đường 4.0.x.
4. **Tiếng Đức (B0–B2).**
   - Gói fastconformer-de cùng OPUS-MT en↔de.
   - Khóa de đã sửa ngày 26/11. Đạt D1–D5 khi bật ghép câu.
5. **Giao diện.** Hai chế độ màu, qua các vòng tinh chỉnh với chủ dự án (U-019 đến U-023). Logo sau đó được đưa vào mọi nơi (U-024, P-011, U-026, P-014).
6. **Phát hành.**
   - P-010 dựng bộ cài đầu tiên. Chủ dự án yêu cầu logo và một đợt dọn dẹp trước khi giao.
   - Wave 94 dọn mã và rà khung K1–K12. P-012 dựng lại.
   - Danh sách nợ cuối D1–D21. Wave 96–98 dọn nợ, xong N7 (logic ra khỏi `screens`).
   - S-031 phát hiện D19, E-033 đo, E-034 sửa.
   - P-015 là bản phát hành.

## 3. Quyết định lớn và lý do

| Quyết định | Lý do |
|---|---|
| A2 theo phương án A: sổ từ, mô hình dấu câu trên cửa sổ trượt, chốt câu theo nghĩa | Đo rẻ trước (S-024, S-024b) cho thấy chỉ dựa vào lặng thì không đủ. Mức "Cân bằng" giữ độ trễ chấp nhận được |
| Bật ghép câu mặc định; chấp nhận G8 vi là ngoại lệ | Lợi ích lớn ở các ngôn ngữ khác. Có đường lùi bằng biến môi trường và đường dự phòng khi nạp lỗi |
| Không mở cổng C (LLM) | Chưa có bằng chứng mô hình lõi chạm trần. CPU và RAM đã dành cho A2 |
| Sửa D19 ngay trong 5.0.0 | Tiếng Việt mất 15–38 % đầu câu khi đổi làn muộn. Sửa rẻ (khoảng 3 MB RAM), không phá vỡ hợp đồng, có đường lùi `pre_roll_ms = 0` |
| Chỉ làm rõ hợp đồng, không nâng số phiên bản, cho các thay đổi không đổi hình dạng | Nâng số phiên bản buộc cả bốn layer cập nhật ghim. Tiền lệ: làm rõ ngày 05/11, 06/11, 21/11 |
| Không đo cấu hình từng máy ở nghiệm thu nhiều người dùng | Chủ dự án quyết ngày 30/11: chỉ đo khi có phản hồi xấu |

## 4. Sự cố và bài học

- **Lỗi plan của Orchestrator bị agent bắt được.** Ví dụ:
  - E-028: mã 422 thay cho 400;
  - B-020: bộ en-l2vi không tồn tại;
  - B-022: một làn hai đích;
  - P-010: vị trí số phiên bản;
  - B-024: `packs_all` chỉ chứa zip.

  Bài học: plan phải được đối chiếu với hợp đồng và cây thật trước khi giao. Agent dừng đúng luật là có ích.
- **BOM của PowerShell** làm hỏng `engine.toml` (112 test đỏ). Ghi tệp TOML phải dùng UTF-8 không BOM.
- **Thiếu RAM khi chạy song song** (wave 94). Làn có test nạp mô hình phải chạy một mình. App đã cài cũng là một "làn ẩn".
- **Test chập chờn khi máy bận** (wave 96). Chạy lại khi máy yên trước khi kết luận. Có một lần đỏ do biến môi trường còn sót trong cửa sổ PowerShell.
- **G1 không phủ đúng cách người dùng thật đổi làn.** Phải có phép đo theo tình huống thật (D19).
- **Trình điều khiển đo cũng có thể sai.** Lần "trượt" D19 ở P-015 là do đồng hồ của driver lệch. Đối chiếu với nhật ký engine.
- **Dựng `--release` cần cây sạch.** Tách phiên sửa và phiên dựng (P-012 phải revert tạm thời; P-014 → P-015 làm đúng).
- **Mtime và đuôi log** đã bắt được S-025 sửa tệp sau khi chạy test. Từ đó audit nào cũng kiểm hai thứ này.

## 5. Bàn giao cho bản sau

- **Giới hạn đã biết** L1–L11 (`.plans/v5/debt_5_0_final.md`, release notes). Ưu tiên đề xuất:
  1. **L1:** nói liền tiếng Anh chậm. Hướng xử lý là A3, ASR streaming tiếng Anh.
  2. **L11 và L4:** tăng bộ đệm trước lên 1000 ms (phải đo lại G1); xử lý chữ rác ở làn cũ khi đổi làn giữa câu.
  3. **L3:** kiểm tiếng Đức với giọng nữ.
  4. **L8:** hiệu năng trên máy tối thiểu. Chỉ làm khi ITM hoặc Lễ tân phản hồi xấu.
- **RAM phiên 3 làn** cao hơn P-012 khoảng 150 MB, chưa rõ nguyên nhân.
- **Nghiệm thu nhiều người dùng** (ITM, các máy Lễ tân) đang để trống. Khi có phản hồi: ghi lại máy, triệu chứng và nhật ký (gói chẩn đoán của app), rồi mới mở phiên.
- **Trạng thái tài liệu:**
  - `.docs` có thêm Phần v4–v5.
  - `.plans/README.md`, `roadmap_v5.md`, `v5_scope.md` mục 8 và `lanes.md` đã cập nhật.
  - `CLAUDE.md` mục 1, 7, 8, 9 đã cập nhật.
  - Hợp đồng được làm rõ ngày 30/11: `score_longform` đã hoàn thiện; ghi chú bộ đệm trước trong `mandatory_rules`.
- **Quy trình giữ nguyên:**
  - khóa ngưỡng trước khi đo;
  - đo rẻ trước khi quyết;
  - mỗi đợt có snapshot và check bằng `check_scope`;
  - audit bằng mtime, đuôi log và chạy lại;
  - chủ dự án commit theo cặp CAC rồi OAC.
