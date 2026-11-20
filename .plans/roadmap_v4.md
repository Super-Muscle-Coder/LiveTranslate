# Lộ trình v4

Soạn: Orchestrator, 15/11/2026 · Bản 1.1 (16/11: Khóa A-v4, rà soát wave 45) · Nền 3.0.0 (`5ab7fc9`), hợp đồng 2.2.0 · Phạm vi: `.plans/v4_scope.md` · Khảo sát: `.plans/v4/research/asr_ru_survey_v4.md`.

Mỗi phiên: một làn, plan ở `.plans/<layer>/`, prompt ở `.reviews/prompts/<layer>/`, audit ở `.reviews/audits/<layer>/`. Thứ tự: **A → (B ‖ D) → C**.

## A — ASR tiếng Anh với giọng người Việt
| Mã | Layer | Việc | Phụ thuộc |
|---|---|---|---|
| S-017 | scripts | Đo ứng viên ASR tiếng Anh (E0-E3) và ngưỡng im lặng chốt câu trên bộ phát triển: WER/CER, giải mã p95, độ trễ chốt câu ước, tỉ lệ cắt đôi câu, RAM, RTF; thử nhỏ hotwords; ghi giấy phép | — |
| B-011 | bench | Đo qua engine thật (cây tạm) độ trễ chốt câu và WER tiếng Anh ở ngưỡng im lặng 350/450/600 ms, dữ liệu phát triển; không đổi hợp đồng | S-017 |
| Khóa A-v4 | Orchestrator + chủ dự án | Khóa ngưỡng A (`v4/lock_a_v4.md`): E1 + giữ 450 ms; Bảng 7.2 có mức tiếng Anh giọng Việt | S-017, B-011 |
| B-012 | bench | Dựng gói ASR tiếng Anh E1 (Parakeet Unified), kèm văn bản giấy phép NVIDIA Open Model License (S-017 chưa lưu) | Khóa A-v4 |
| D-t7 | chủ dự án + Orchestrator | Chủ dự án tải L2-ARCTIC (4 người nói tiếng Việt); Orchestrator soạn manifest t7, không mở chữ | Khóa A-v4 |
| S5-A | bench (B-013) + Orchestrator | B-013 đo một lần trên t7 (L2-ARCTIC); Orchestrator tính A1-A6 theo `v4/lock_a_v4.md` và kết luận | B-012, D-t7 |

## B — tiếng Nga (có cổng) ‖ D — dọn nợ
| Mã | Layer | Việc |
|---|---|---|
| S-018 (B0) | scripts | Đo ASR ru (GigaAM v2 RNN-T, Parakeet v3, Vosk ru) trên FLEURS ru và Golos; dịch en↔ru, vi↔ru (thẳng và qua en) trên FLORES; RAM 3 làn → kết luận làm / cân nhắc / không làm |
| Hợp đồng 2.3.0 | Orchestrator + chủ dự án | `max_lanes` 2 → 3 (mở rộng; duyệt 17/11). Không cần thẻ đích trong hợp đồng (đặt qua `ct2_options.source_prefix_template` của gói), không cần `engine_type` mới (Vosk là transducer) |
| E-023 | engine | `max_lanes` 3 (cấu hình + `shared_values.toml`), test và đo 3 làn; bộ thuật ngữ của gói ở đường hai chặng |
| B-014 | bench | Gói `asr-ru-vosk`, `mt-opus-en-ru`, `mt-opus-ru-en`; `bench/configs/shared_values.toml` `max_lanes` 3; vi↔ru qua tiếng Anh, không đóng gói mô hình thẳng |
| U-013 | ui | Tiếng Nga trong danh sách ngôn ngữ, 3 làn ở Conversation |
| D-x | các layer | Công cụ thuật ngữ (`v3_script_tool.py`); chạy lại toàn bộ test engine và ghi số mới; lỗi nhỏ ui và `ui/docs/i1_decomposition.md` (gỡ workflow ui đã xóa); hai khóa cấu hình không ai đọc (`models_root`, `bytes_per_mb`, R4-015); `.docs` 03 phần đóng gói và Bảng 8.1; tóm tắt số đo B-005 vào `results/soak/`; báo cáo Orchestrator v3. Danh sách đầy đủ: `results/consistency/r00*_findings.csv` (mục chưa xử lý ở lượt 16/11) |

## C — độ bền, phát hành 4.0.0
Máy tối thiểu thật; bài thử nhiễu (việc dở của B-005); ký số (quyết riêng); notices; sửa chuỗi chào bộ cài (WebView2 cần mạng khi thiếu); `build_installer.py` (`ui/dist` theo commit, mặc định `--packs-dir`); P-006 bộ cài 4.0.0. Ngoài v4: chốt câu streaming (E4) để đạt mức Bảng 7.2 dài hạn cho tiếng Anh (v5).

## Trạng thái
| Mã | Trạng thái |
|---|---|
| Khảo sát (4 hướng) | xong 15/11 |
| S-017 | xong, audit Pass có điều kiện 15/11 (`.reviews/audits/scripts/audit_scripts_s017.md`) |
| B-011 | xong, audit đạt 15/11 (`.reviews/audits/bench/audit_bench_b011.md`) |
| Rà soát wave 45 (R-001..R-005) | xong, audit đạt 16/11 (`.reviews/audits/review_v4/audit_wave45.md`); sửa tài liệu một lượt 16/11 |
| Khóa A-v4 | khóa 16/11 |
| B-012 | xong, audit đạt 16/11 (`.reviews/audits/bench/audit_bench_b012.md`); gói `packs_v4\asr-en-parakeet-2.0.0.zip` |
| D-t7 | xong 16/11: L2-ARCTIC đã tải; S-019 dựng `v4test-l2vi-read` (400) và `v4test-l2vi-suitcase` (4), audit đạt |
| S5-A (B-013) | xong 17/11 (`v4/s5a_results.md`): E1 **không** tốt hơn E0 trên t7 (A1-A3 trượt, A4-A6 đạt) → giữ gói tiếng Anh 1.0.0; nhóm A đóng |
| Khóa B0 | khóa 17/11 (`v4/lock_b0.md`) |
| S-018 (B0) | xong 17/11, audit đạt; kết luận theo khóa: **Làm** (`v4/b0_results.md`), chủ dự án xác nhận 17/11 |
| Hợp đồng 2.3.0 | duyệt 17/11 (`max_lanes` 3; thuật ngữ theo chặng) |
| E-023 ‖ B-014 | xong 17/11, audit đạt cả hai (`.reviews/audits/engine/audit_engine_e023.md`, `.reviews/audits/bench/audit_bench_b014.md`); ba gói tiếng Nga ở `packs_v4`; en→ru không thẻ `>>rus<<` |
| U-013 | xong 17/11, audit đạt (`.reviews/audits/ui/audit_ui_u013.md`); ui 1518 passed |
| Chạy thử ba làn (vi+en+ru) | chủ dự án 17/11: đạt — một chiều và hội thoại ba làn chạy được; nói tiếng Nga ra en và vi (qua tiếng Anh); chốt câu và dịch dưới 1 s bằng cảm nhận; giao diện ổn. **Nhóm B xong** |
| D-1 ‖ D-2 (đợt D đầu) | xong 18/11, audit đạt (`audit_engine_d1.md`, `audit_bench_d2.md`). D-1: không lỗi tính `asr_rtf`; `below_minimum` do đoạn ghép của test e2e; máy chuẩn ổn định ở `minimum`. D-2: Marian dựng thẳng được, trùng byte |
| Việc D mới | làm bền `test_e2e_web`/`machine_support` khi máy bận; quyết ngưỡng chọn mức theo Bảng 7.2 mức tiếng Anh giọng Việt (chủ dự án) |
| Thử tay chủ dự án (18/11) | độ trễ, chất lượng đạt mức dùng thường; giới hạn chủ yếu từ cách nói của người dùng; ý v5: LLM nhẹ hậu xử lý bản dịch khi lõi CPU chạm trần |
| U-014 | xong 18/11, audit đạt (`.reviews/audits/ui/audit_ui_u014.md`); ui 1536 passed; chờ chủ dự án xem bằng mắt |
| Thử U-014 (chủ dự án 18/11) | chức năng đúng; thiếu chuyển tiếp, dòng thu gọn hội thoại vỡ hàng, bung khi chạy thừa |
| U-015 | xong 18/11 sau năm vòng góp ý của chủ dự án, audit đạt (`.reviews/audits/ui/audit_ui_u015.md`); ui 1573 passed; 0 khung > 32 ms, không tràn ngang, không thanh cuộn trang; dòng thu gọn hai cụm + đồng hồ phiên, nút làn mã ngắn; năm vòng góp ý |
| Việc D nhỏ | test `main_u007b` chậm (quá 5 s khi máy bận) |
| Quyết định đóng v4 (chủ dự án 18/11) | kèm gói Nga trong bộ cài; mức khuyến nghị tiếng Anh giọng Việt 1,5 s; giữ nền trắng Phụ đề; không ký số; D-4 dời v5; ITM thử v4 trên ThinkPad |
| D-3 ‖ U-016 | xong 18/11, audit đạt (`audit_engine_d3.md`, `audit_ui_u016.md`); D-3 thêm tệp ghi chú `.calibrated` ngoài plan (chấp nhận); bộ engine đầy đủ chạy lại ở P-006 |
| P-006 (bộ cài 4.0.0) | xong 18/11, audit đạt kèm ghi chú (`audit_packaging_p006.md`): 1,63 GB, smoke 3/3 + cài đè từ 3.0.0 đạt, dịch 5 hướng; lỗi lần cài đầu của exe mới lặp lại lần 3 (theo dõi) |
| U-017 (giao diện: chiều sâu, nguồn sáng, viền) | xong 19/11, audit đạt kèm ghi chú (`audit_ui_u017.md`); chủ dự án tự chỉnh trên tuner; bỏ grain vì chi phí khung hình; ui 1628 passed |
| P-007 (bộ cài 4.0.1) | xong 19/11, audit đạt (`audit_packaging_p007.md`); 1,63 GB, smoke 3/3, cài đè từ 4.0.0 đạt; chủ dự án xác nhận giao diện; bản giao cho ITM |
| Wave 59 dọn mã (C-001..C-005) | xong 20/11, audit đạt (`.reviews/audits/cleanup_v4/audit_wave59.md`): không lệch hợp đồng; xóa EditableTable, 4 dòng mã chết; đổi tên `test_unicode_path.py`; sửa checkpoint; ui 1620 |
| **v4 đóng** | 20/11; báo cáo `.reviews/orchestrator_reports/orchestrator_report_v4.md`; v5 nháp ở `.plans/v5_scope.md` |
