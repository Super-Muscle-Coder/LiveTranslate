# Plan phiên 013 — scripts, TRÊN MÁY (S-013: đo ứng viên gói dịch nâng cao H2) — NHÁP, CHƯA MỞ

Mã: S-013 (v3, đợt 40) · Soạn: Orchestrator, 10/11/2026 · Bản 0.1 nháp · Hợp đồng 2.2.0 (không đổi) · Làn riêng, **một mình** · Trên máy (Windows, CPU).
**Điều kiện mở (tất cả):** (1) **Khóa A đã khóa** (ngưỡng thời gian dịch và RAM của tầng nâng cao ghi trong `.plans/v3/thresholds.md`); (2) chủ dự án đã duyệt `.plans/v3/madlad_license_note.md`: **phương án 1 (điểm kiểm T5X gốc, tự chuyển) đã chọn 10/11/2026**; (3) `git status --short` trống, snapshot `check_scope`; (4) M1-text xong (có số nền envit5 trên cùng `eval_sentences.jsonl`). Thiếu một điều kiện: không mở.

Bản nháp này **chưa phải plan để chạy**: các phần ghi "(điền khi mở)" phụ thuộc quyết định nguồn tải và Khóa A. Soạn sẵn để mở nhanh.

## Phạm vi
Đo **một** ứng viên đã duyệt (MADLAD-400-3B-MT) theo đúng khuôn lần chạy `text-eval` để `bench text-score` (không đổi) chấm, hai chiều, so với số nền envit5. **Không** tích hợp vào engine, **không** dựng gói, **không** hợp đồng. Đây là phép đo để quyết H2 ở Khóa A/K-text (bốn cổng).

## Làn và phạm vi ghi
- **Được ghi:** `scripts/h2/**` (thư mục mới, cạnh `scripts/baseline/`, không đụng) và `results/survey/s013_*`. Trọng số và bản chuyển đổi: `E:\LiveTranslate_models\madlad400_3b_mt_*\` (ngoài kho, không `git add`). Mọi nơi khác chỉ đọc.
- Môi trường: venv của `scripts\baseline` hoặc `scripts\survey` **chỉ để chạy**, nếu có `ctranslate2`, `transformers`, `torch`, `sentencepiece`; thiếu thì **dừng** (không `pip install`, quy ước 9, 16). Cần thêm thư viện cho chuyển đổi T5X → dừng và báo, Orchestrator đề xuất, chủ dự án duyệt.

## Việc cần làm (điền khi mở)
0. Kiểm môi trường, chỗ trống đĩa (cần vài chục GB nếu đi đường T5X: điểm kiểm + bản HF + bản CT2), ghi `results/survey/s013_env.txt`.
1. **Tải** theo phương án chủ dự án chọn: (1) điểm kiểm T5X và bộ từ vựng ở repo Google Research, ghim commit và ghi SHA-256; hoặc (2) kho HF đã duyệt ngoại lệ, ghim commit đầy đủ. Đọc **tệp LICENSE gốc** tại commit đã ghim, chép vào `results/survey/s013_license.txt`; khác với ghi chú (không phải Apache-2.0) → dừng và báo.
2. **Chuyển** sang CTranslate2 int8 bằng công cụ chính thức; ghi lệnh, phiên bản, kích thước, SHA-256 vào `results/survey/s013_models.jsonl`. Phương án 1 cần bước T5X → HF trước (không dùng bản của người khác); không chuyển được trong một buổi → dừng và báo.
3. **Tập lệnh chạy** `scripts/h2/h2_baseline.py` theo mẫu `scripts/baseline/nllb_baseline.py` (đọc để tái dùng khuôn, không sửa): tiền tố đích `<2vi>`/`<2en>` (kiểm với bộ tách từ rằng mã tồn tại; không đoán), dịch từng câu, `translate_ms` đơn điệu, câu khởi động nguội bỏ đi, thư mục lần chạy đúng khuôn `text-eval`, `HF_HUB_OFFLINE=1`.
4. **Lần chạy:** mỗi chiều, giải mã greedy và beam 4 (≤ hai cấu hình), **hai mức luồng: 2 và 8**; ghi RAM đỉnh (đo ngoài tiến trình, ghi cách đo), `translate_ms` p50/p95 không câu đầu, ghi đúng số nhân và ghi "giả lập" nếu giới hạn nhân (quy ước 8). Chạy máy yên.
5. **Chấm** bằng `bench text-score` như S-012; dán bảng `overall`, không diễn giải. Chấm tay mù do chủ dự án làm sau (Orchestrator dựng phiếu).
6. **Test** `scripts/h2/tests/` (không cần mô hình): như S-012 mục 6, thêm: tiền tố đích đúng chiều; khởi động nguội không lọt kết quả. Chạy ×3. **Phép cắn** như S-012 mục 7.
7. **Báo cáo** `results/survey/s013_report.md`: kết luận, phiên bản, commit ghim, SHA-256, lệnh chuyển, bảng lần chạy (có cột luồng, giải mã, RAM), **chưa kiểm**, ghi công giấy phép.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ bench/ packaging/ results/` cũ; không đụng `scripts/survey/`, `scripts/baseline/`; không tải mô hình nào khác; không đưa trọng số vào git; không `pip install`; không dịch vụ trực tuyến; không `git add/commit/push`; không nới test, ngưỡng.

## Dừng và báo khi
LICENSE khác Apache-2.0; điểm kiểm T5X không chuyển được; thiếu thư viện; thiếu chỗ đĩa; `bench text-score` từ chối thư mục lần chạy; cần ghi ngoài `allow`; RAM đỉnh vượt 12 GB trong lúc đo (dừng, báo, không ép chạy).

## Tiêu chí hoàn tất (điền khi mở)
Báo cáo đủ bảng hai chiều × hai luồng; test ×3 xanh; phép cắn đỏ/xanh; `check_scope` sạch; không trọng số trong git; Orchestrator chạy lại một cấu hình trên Windows.
