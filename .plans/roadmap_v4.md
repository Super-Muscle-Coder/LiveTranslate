# Lộ trình v4

Soạn: Orchestrator, 15/11/2026 · Bản 1.0 · Nền 3.0.0 (`5ab7fc9`), hợp đồng 2.2.0 · Phạm vi: `.plans/v4_scope.md` · Khảo sát: `.plans/v4/research/asr_ru_survey_v4.md`.

Mỗi phiên: một làn, plan ở `.plans/<layer>/`, prompt ở `.reviews/prompts/<layer>/`, audit ở `.reviews/audits/<layer>/`. Thứ tự: **A → (B ‖ D) → C**.

## A — ASR tiếng Anh với giọng người Việt
| Mã | Layer | Việc | Phụ thuộc |
|---|---|---|---|
| S-017 | scripts | Đo ứng viên ASR tiếng Anh (E0-E3) và ngưỡng im lặng chốt câu trên bộ phát triển: WER/CER, giải mã p95, độ trễ chốt câu ước, tỉ lệ cắt đôi câu, RAM, RTF; thử nhỏ hotwords; ghi giấy phép | — |
| (chủ dự án) | — | Tuỳ chọn: mời 2-3 người Việt khác đọc kịch bản phát triển tiếng Anh (có phiếu đồng ý) | song song S-017 |
| B-011 | bench | Đo qua engine thật (cây tạm) độ trễ chốt câu và WER tiếng Anh ở ngưỡng im lặng 350/450/600 ms, dữ liệu phát triển; không đổi hợp đồng | S-017 |
| Khóa A-v4 | Orchestrator | Khóa ngưỡng A (sau S-017 và B-011, trước bộ kiểm tra) | S-017, B-011 |
| B-012 | bench | Dựng gói ASR tiếng Anh mới (nếu Khóa A-v4 chọn mô hình khác v2; E1 cần văn bản giấy phép NVIDIA Open Model License, S-017 chưa lưu) | Khóa A-v4 |
| E-022 | engine | Ngưỡng chốt câu/VAD theo ngôn ngữ (dữ liệu cấu hình), nếu S-017 và B-011 cho thấy đáng | B-011, Khóa A-v4 |
| S5-A | Orchestrator + chủ dự án | Đo một lần trên bộ kiểm tra tiếng Anh mới (t7), kết luận A | B-012 (nếu có), E-022 |

## B — tiếng Nga (có cổng) ‖ D — dọn nợ
| Mã | Layer | Việc |
|---|---|---|
| S-018 (B0) | scripts | Đo ASR ru (GigaAM v2 RNN-T, Parakeet v3, Vosk ru) trên FLEURS ru và Golos; dịch en↔ru, vi↔ru (thẳng và qua en) trên FLORES; RAM 3 làn → kết luận làm / cân nhắc / không làm |
| Hợp đồng 2.3.0 | Orchestrator | Chỉ khi B0 "làm": `max_lanes` 3; thẻ đích OPUS-MT nếu cần; `engine_type` CTC nếu chọn mô hình CTC |
| E-023 | engine | Bộ thuật ngữ của gói ở đường hai chặng; adapter cho dịch ru; 3 làn |
| B-013 | bench | Gói ASR ru, gói dịch en↔ru (và vi↔ru nếu thẳng tốt hơn) |
| U-013 | ui | Tiếng Nga trong danh sách ngôn ngữ, 3 làn ở Conversation |
| D-x | các layer | Công cụ thuật ngữ, `ui/dist`, chạy lại toàn bộ test engine, lỗi nhỏ ui, `.docs` 03, báo cáo v3 |

## C — độ bền, phát hành 4.0.0
Máy tối thiểu thật, nhiều giọng, ký số (quyết riêng), notices, P-006 bộ cài 4.0.0.

## Trạng thái
| Mã | Trạng thái |
|---|---|
| Khảo sát (4 hướng) | xong 15/11 |
| S-017 | xong, audit Pass có điều kiện 15/11 (`.reviews/audits/scripts/audit_scripts_s017.md`) |
| B-011 | plan và prompt soạn 15/11 |
