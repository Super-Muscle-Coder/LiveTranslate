# Lộ trình v5

Orchestrator soạn ngày 20/11/2026; đóng ngày 30/11/2026 sau khi giao 5.0.0. Nền: 4.0.1 (`9f9f53e`), hợp đồng 2.3.0. Phạm vi: `.plans/v5_scope.md` (đã chốt 20/11).

Mỗi phiên là một làn. Plan để ở `.plans/<layer>/`, prompt ở `.reviews/prompts/<layer>/`, audit ở `.reviews/audits/<layer>/`.

Thứ tự: **(A0 ‖ B0) → khóa A và khóa B → (A1 ‖ B1) → A2 → (A3 nếu cần) → C (cổng LLM) → phát hành 5.0.0**. Các việc dọn nợ (D) chen vào những đợt còn chỗ trống.

## Đợt đầu
| Mã | Layer | Việc | Phụ thuộc |
|---|---|---|---|
| S-020 (A0 dữ liệu) | scripts | Dựng bộ phát triển và bộ kiểm tra nhiều giọng cho vi, en (giọng Việt) và ru. Nguồn: FLEURS và phần L2-ARCTIC chưa dùng, nối câu cùng người nói và ghi rõ cách nối. Ghi giấy phép. Không mở chữ của bộ kiểm tra | — |
| B-015 (A0 đo) | bench | Chạy engine thật trên bộ phát triển. Đo độ dài câu phụ đề, F1 ranh giới câu, F1 dấu câu, độ trễ chốt câu | S-020 |
| S-021 (B0 tiếng Đức) | scripts | Khảo sát ASR tiếng Đức qua sherpa-onnx và OPUS-MT en↔de. Đo trên FLEURS-de và FLORES. Đo RAM khi chạy 3 làn có tiếng Đức, kích thước gói, giấy phép. Kết luận theo khóa B0-de | khóa B0-de (Orchestrator, trước khi đo) |
| Khóa A (A0 → A1) | Orchestrator + chủ dự án | Chốt ngưỡng của A1/A2 dựa trên số nền A0 | B-015 |
| D-5 | packaging | Bản phát hành luôn chạy `npm run build`, kèm D-3 của C-003 | — |
| D-6 | engine | Tìm nguyên nhân gốc của lỗi dịch hai chặng trả 422/RuntimeError khi máy tải nặng | — |

## Sau đó
A1 (khôi phục dấu câu), B1 (gói tiếng Đức, nhãn de trên giao diện), A2 (tách câu theo ngữ nghĩa), B2 (bộ cài ≤ 2,5 GB), A3 (nếu cần), cổng C, phát hành 5.0.0. Các việc D còn lại theo CLAUDE.md mục 7.

## Trạng thái
| Mã | Trạng thái |
|---|---|
| Phạm vi v5 | chốt 20/11 |
| Khóa B0-de | khóa 20/11 (`.plans/v5/lock_b0_de.md`) |
| S-020 ‖ S-021 (wave 60) | plan và prompt soạn 20/11 |
| S-020 sửa plan 20/11 | FLEURS không có mã người nói → nối cùng giới tính, gắn nhãn; dev = validation, test = test |
| S-020 ‖ S-021 | xong 20/11, audit đạt (`audit_scripts_s020_s021.md`); 7 bộ A0; B0-de chưa kết luận: G3 trượt ở hai ứng viên lớn, G8 thiếu → đề xuất S-021b (zipformer de nhỏ, giấy phép) |
| S-021b ‖ B-015 (wave 61) | plan và prompt soạn 20/11 |
| Hợp đồng 2.4.0 | duyệt 20/11 (score_longform); làm rõ 21/11 (punctuation null khi đáp án không có dấu) |
| S-020b ‖ S-021b ‖ B-015 (wave 61) | xong 21/11 (`audit_bench_b015.md`): B0-de theo khóa **Làm** (D2 fastconformer-de), chờ chủ dự án; số nền A0 **chưa dùng được** vì FLEURS có lặng cuối câu (ru trung vị 870 ms) → S-020c dựng lại, B-015 chạy lại |
| Quyết định chủ dự án 21/11 | B0-de **Làm** (D2 fastconformer-de); A2 ưu tiên tách câu theo nghĩa |
| S-020c ‖ B-016 (wave 62) | plan và prompt soạn 21/11; sau đó B-015 chạy lại trên bộ `-v2`, 1 lượt mỗi bộ dev |
| S-020c ‖ B-016 (wave 62) | xong 21/11 (`audit_scripts_s020c_b016.md`): 3 gói tiếng Đức ở `packs_v5` (bộ cài ước 1,92 GB); bộ A0 `-v2` chưa đạt phép kiểm vì các câu nối chênh âm lượng 20–30 dB → S-020d (`-v3`, chuẩn hóa âm lượng) |
| Chạy thử tiếng Đức | chủ dự án nhập 3 gói `packs_v5` vào app, chạy 3 làn có de |
| S-020d (wave 63) | xong 21/11, audit đạt (`audit_scripts_s020d.md`); bộ `-v3`, các bộ dev đạt 93,5–99,6 % |
| B-015 chạy lại (wave 64) | plan và prompt soạn 21/11 |
| B-015 chạy lại `-v3` (wave 64) | xong 21/11, audit đạt (`audit_bench_b015v3.md`). **Số nền A0 có:** lặng < 450 ms thì không ngắt (F1 0,08–0,23); cắt cưỡng bức khoảng 8 s; vi ngắt quá nhiều (716/215, chưa rõ nguyên nhân) |
| Khóa A1 | khóa 21/11 (`.plans/v5/lock_a1_v5.md`), trước S-022 |
| S-022 (wave 65) | plan và prompt soạn 21/11 |
| S-022 (wave 65) | xong 21/11, audit đạt (`audit_scripts_s022.md`). A1: **Chọn horizon_small** (`.plans/v5/a1_results.md`), cần onnxruntime trong engine (chờ duyệt); vi ngắt quá nhiều do Silero coi đoạn chưa im là lặng |
| Rà lại kế hoạch A2 (21/11) | trình tự mới: (1) E-024 D-6 ‖ S-023 ngưỡng VAD vi → (2) E-025 thiết kế A2 (chưa viết mã; lắp câu chạy trực tiếp, độ trễ chờ thêm từ, chữ tạm trên ui, dấu sẵn có của en, hợp đồng 2.5.0) → (3) Khóa A2 (mức thời gian + chất lượng dịch + nhấp nháy + CPU/RAM) → (4) triển khai sau cờ bật/tắt → (5) B2 bộ cài gộp. horizon_small và onnxruntime: chủ dự án đồng ý về hướng, áp dụng ở bước 2–4 |
| E-024 ‖ S-023 (wave 66) | plan và prompt soạn 21/11 |
| S-023 | xong 21/11, audit đạt (`audit_wave66.md`): giữ VAD 0,50/450 cho mọi ngôn ngữ; A2 phải gánh phần sửa |
| Hợp đồng 2.5.0 | 21/11: begin_translation thêm 500 ERR_INTERNAL (D-6); A2 sẽ là 2.6.0 |
| E-024 | dừng đúng luật (không tái hiện); làm tiếp theo quyết định ở `audit_wave66.md`; B-017 đổi ghim phiên bản hợp đồng ở bench |
| Wave 66 (E-024 ‖ S-023 ‖ B-017) | xong 21/11, audit đạt (`audit_wave66.md`); engine 2605 + 3 skipped, 0 failed |
| E-025 thiết kế A2 (wave 67) | plan `.plans/engine/session035_plan.md`, prompt `.reviews/prompts/engine/session035_opening_prompt.md`, soạn 21/11 |
| E-025 thiết kế A2 | xong 21/11, audit đạt (`audit_engine_e025.md`): phương án A được đề xuất; lợi ích khi chạy trực tiếp, độ trễ và thời gian mô hình **chưa đo** → đo rẻ trước |
| S-024 ‖ P-008 (wave 68) | plan và prompt soạn 21/11 (`.plans/scripts/session024_plan.md`, `.plans/packaging/p008_plan.md`) |
| S-024 ‖ P-008 (wave 68) | xong 21/11, audit đạt (`audit_wave68.md`): hai DLL chạy được trong bản dựng; F1 chạy trực tiếp khoảng 0,58 vì quy tắc lặng chốt ở mọi chỗ cắt; mô hình chậm 2,6× trên lõi E → S-024b (lặng có mô hình xác nhận) |
| S-024b (wave 69) | xong 22/11, audit đạt; bảng đánh đổi; **chủ dự án chọn "Cân bằng"** (K=2, θ=0,7, Y_max=3 s, nguồn chữ tạm ổn định); bỏ giai đoạn A.1 |
| Hợp đồng 2.6.0 | soạn 22/11 (phương án A: gói punct, onnx_token_classifier, punct_pack, sự kiện mới, cờ sentence_assembly, begin_recognition 500); chờ chủ dự án duyệt |
| Khóa A2 | khóa 22/11 (`.plans/v5/lock_a2_v5.md`) |
| D-7 (mới) | engine có thể bị đẩy sang lõi E trên CPU lai, mô hình chậm 2,6×: kiểm `process_qos` trước 5.0.0 |
| Thứ tự tiếp | U-018 (ui nhận enum mới) ‖ B-018 (build_pack gói punct `horizon_small`) → E-026 (gói punct trong manage_packs + nạp onnxruntime, thêm `requirements`) → E-027 (sổ từ + ghép câu trong recognize_speech) → E-028 (translate_live, cờ, sự kiện) → B-019/S-025 đo A2 → bộ test → bộ cài 5.0.0 |
| Hợp đồng 2.6.0 + thư viện onnxruntime/tokenizers | chủ dự án duyệt 22/11 |
| U-018 ‖ B-018 (wave 70) | plan `.plans/ui/session024_plan.md`, `.plans/bench/session019_plan.md`; prompt `.reviews/prompts/ui/session024_opening_prompt.md`, `.reviews/prompts/bench/session019_opening_prompt.md`; soạn 22/11 |
| U-018 ‖ B-018 (wave 70) | xong 22/11, audit đạt (`.reviews/audits/ui/audit_wave70.md`); gói `punct-horizon-small-1.0.0` ở `packs_v5`; ui 1623, bench 906 + 11; cần bổ sung khối checkpoint |
| E-026 (wave 71) | plan `.plans/engine/session036_plan.md`, prompt `.reviews/prompts/engine/session036_opening_prompt.md`, soạn 22/11 |
| E-026 (wave 71) | xong 22/11, audit đạt (`audit_engine_e026.md`); làm rõ hợp đồng 2.6.0 (detail sự kiện, bỏ khóa `punct=`); `requirements-nodeps.txt` (quy ước 16) |
| E-027 (wave 72) | plan `.plans/engine/session037_plan.md`, prompt `.reviews/prompts/engine/session037_opening_prompt.md`, soạn 22/11. E-028 cũ (nối `translate_live`) đã gộp vào E-026 |
| Chủ dự án chạy toàn bộ test engine sau E-026 | 22/11: 2659 passed + 6 skipped, 0 failed |
| Giao diện 5.0 (quyết định 22/11) | hai chế độ sáng/tối cho toàn app; **4 màu thương hiệu**: đen (đen khói), trắng ngà, navy, lapis; không dùng vàng kim (chỉ thử trong tuner); khung phụ đề theo chế độ app (bỏ `subtitle_theme`, thêm `ui_theme` → hợp đồng 2.7.0); làm trong 5.0. Bản phác: https://claude.ai/artifact/NEvqvsDi9CWtKUpE1z8tug. Thiết kế chi tiết do phiên ui làm (tuner + kiểm tương phản) |
| Giao diện hai chế độ | tài liệu `.plans/v5/ui_theme_v5.md`; hợp đồng 2.7.0 nháp ở `.plans/v5/contract_2_7_draft/` (áp sau E-027); U-019 pha A (plan `.plans/ui/session025_plan.md`, prompt `.reviews/prompts/ui/session025_opening_prompt.md`) chạy song song với E-027, làn thêm vào wave72 |
| A2 thực hiện và đo (E-027 … E-031, B-019 … B-020, S-025 … S-027) | 22–24/11. Audit ở `.reviews/audits/engine/audit_engine_e027.md` … `e030.md`, `.reviews/audits/audit_wave83.md` (E-031), `.reviews/audits/bench/audit_bench_b019*.md` và `b020.md`, `.reviews/audits/scripts/audit_scripts_s025*.md` … `s027.md`. Quyết định ở `.plans/v5/a2_decision.md` |
| Hợp đồng 2.7.0 và 2.8.0 | 2.7.0 (`ui_theme`) duyệt 22/11; 2.8.0 (cờ mặc định true, punct nạp lỗi thì quay về đường cũ) duyệt 24/11 |
| Giao diện hai chế độ (U-019A, U-019B, U-020, U-021) | 23–25/11. Chủ dự án chọn lapis `#2f6db5` ở chế độ tối, bỏ vàng, bỏ thanh trái; gói tự kiểm khi kết nối (`.plans/v5/u020_findings.md`) |
| Kế hoạch phát hành | `.plans/v5/release_5_0_plan.md` (N1–N18, đợt 87–93) |
| Đợt 87–89 (B-021, U-022, P-009, S-028, B-022, B-022b, S-029) | 25–26/11. Đạt, tiếng Đức qua cả 5 cổng (`audit_wave87.md`, `audit_scripts_s029.md`) |
| Đợt 90 I-001 (G11) | 26/11. Đạt (`audit_integration_i001.md`) |
| Đợt 92 P-010 | 26/11. Bộ cài `d4c3ac1`; chủ dự án nghiệm thu phần A, thấy còn thiếu logo và chưa dọn dẹp, nên không phát hành bản này |
| Đợt 93 U-023 | 27/11. Số phím tắt theo màu của nút đang chọn |
| Đợt 94 dọn dẹp (E-032, U-024, B-023, S-030, P-011) | 27/11. Đạt (`audit_wave94.md`). Có thêm favicon và biểu tượng bộ cài. Bài học: không chạy song song các test nạp mô hình |
| P-012 | 27/11. Bộ cài `593c16c` có logo (`audit_packaging_p012.md`). Bị thay bởi P-015 |
| Danh sách nợ cuối | `.plans/v5/debt_5_0_final.md` (D1–D21, V1–V6, L1–L11) |
| Đợt 96, 96b (U-025, B-024, P-013, S-031, B-024b, U-026) | 27–28/11. Đạt (`audit_wave96.md`, `audit_wave96b.md`). Xong N7; `punctuation` theo hợp đồng; logo trên thanh điều hướng; S-031 phát hiện D19 |
| Đợt 97 E-033 | 28/11. Đạt (`.reviews/audits/engine/audit_engine_e033.md`). Rà sâu engine và đo D19 |
| Hợp đồng 2.8.0, làm rõ 28/11 | Bộ đệm trước của làn đóng cổng (chủ dự án duyệt hướng 1) |
| Đợt 97b E-034 | 28/11. Đạt (`.reviews/audits/engine/audit_engine_e034.md`). `pre_roll_ms = 600` |
| Đợt 98 P-014 | 29/11. Đạt. Ảnh trình cài, câu chào lấy từ dữ liệu gói (có tiếng Đức), biểu tượng lối tắt |
| Đợt 99 P-015 | 29/11. Đạt. **Bộ cài phát hành 5.0.0 `a96f555`**, 2 205 968 052 B, SHA-256 `c49794da…80e7d6` |
| **Phát hành 5.0.0** | **30/11/2026.** Nghiệm thu web và app đạt (`acceptance_5_0_0.md`). Release notes ở `.plans/v5/release_notes_5_0_0.md`. Nghiệm thu nhiều người dùng (ITM, các máy Lễ tân) để trống, chỉ đo khi có phản hồi |
| Rà soát tài liệu Orchestrator | 30/11. `.docs` có thêm phần v4–v5; hợp đồng làm rõ ngày 30/11; báo cáo Orchestrator v5 |

## Đóng v5

v5 đóng ngày 30/11/2026, khi bản 5.0.0 đã được giao. Tổng kết nằm ở `.reviews/orchestrator_reports/orchestrator_report_v5.md`. Các việc mở cho bản sau gồm: giới hạn L1–L11, A3 (ASR streaming tiếng Anh), mức bộ đệm trước 1000 ms, và nghiệm thu nhiều người dùng khi có phản hồi.
