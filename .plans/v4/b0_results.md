# B0 — kết luận cổng tiếng Nga (đánh giá tự động, sơ bộ; chưa người bản ngữ kiểm)

Soạn: Orchestrator, 17/11/2026 · Căn cứ: `.plans/v4/lock_b0.md` (khóa trước khi đo), `results/survey/s018_report.md`, audit `.reviews/audits/scripts/audit_scripts_s018.md`.

| # | Ngưỡng | R1 GigaAM v2 | R2 Parakeet v3 | R3 Vosk Zipformer ru | Dịch / chung | Kết quả |
|---|---|---|---|---|---|---|
| G1 | WER FLEURS ≤ 12 % | 7,69 | 8,30 | 10,00 | — | đạt (cả ba) |
| G2 | WER Golos ≤ 15 % | — | — | — | máy chủ chính thức hết hạn chứng chỉ TLS | **bỏ có lý do** |
| G3 | giải mã p95 ≤ 1,0 s | 2,82 s (câu ≤ 9 s: 1,27 s) | 2,48 s (≤ 9 s: 1,13 s) | **0,43 s** (≤ 9 s: 0,18 s) | — | chỉ **R3** đạt |
| G4 | en↔ru chrF++ ≥ 50 | | | | en→ru 56,24 · ru→en 60,41 | đạt |
| G5 | vi↔ru chrF++ ≥ 40 | | | | qua tiếng Anh: vi→ru 46,28 · ru→vi 51,26 (thẳng: 34,58 / 40,37) | đạt (đường qua tiếng Anh) |
| G6 | dấu câu: giảm ≤ 5 điểm | | | | ru→en 60,41 → 55,82 (−4,60) | đạt |
| G7 | RAM ≤ 6 GB | | | | 2740 MB (nạp R1; R3 nhỏ hơn) | đạt |
| G8 | giấy phép ghi đủ | MIT | CC-BY-4.0 (S-017) | Apache-2.0 | tc-big CC-BY-4.0; FLEURS CC-BY-4.0; FLORES-200 CC-BY-SA-4.0 | đạt |

Ứng viên duy nhất đạt cả G1 và G3: **R3 Vosk Zipformer ru** (70 MB, nạp bằng `sherpa_offline_transducer` có sẵn). R1, R2 chính xác hơn nhưng giải mã câu dài quá chậm trên máy chuẩn, kể cả câu ≤ 9 s (mức cắt cưỡng bức của engine).

## Kết luận theo khóa: **Làm** (đề xuất; chủ dự án xác nhận)
- ASR tiếng Nga: **R3 Vosk Zipformer ru** (không dấu câu: G6 cho thấy mất 4,6 điểm chrF++ ở ru→en, trong ngưỡng; đọc số thành chữ).
- Dịch en↔ru: OPUS-MT tc-big hai chiều. Thẻ `>>rus<<` không bắt buộc (thiếu thẻ vẫn ra tiếng Nga 1012/1012), nhưng nên ghi vào gói cho chắc.
- vi↔ru: **qua tiếng Anh** (đường hai chặng hợp đồng đã có); không đóng gói mô hình thẳng 2020.
- Hạn chế: FLEURS là câu đọc; G2 không đo; chưa ai đọc tiếng Nga; thời gian dịch một lượt.

## Việc kéo theo (nếu chủ dự án xác nhận)
Hợp đồng: `max_lanes` 2 → 3 (chú thích hợp đồng ghi là thay giá trị cấu hình, không đổi hình dạng; ghi thành 2.3.0, mở rộng). Engine (E-023): ba làn, bộ thuật ngữ của gói ở đường hai chặng. Bench (B-014): gói `asr-ru-vosk`, `mt-opus-en-ru`, `mt-opus-ru-en`. ui (U-013): tiếng Nga, ba làn.
