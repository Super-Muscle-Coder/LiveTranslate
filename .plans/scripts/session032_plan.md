# Plan phiên 032: scripts, TRÊN MÁY (S-031: README và K5; phân tích lỗi chuyển làn, chỉ đọc)

Mã: S-031 (v5, đợt 96) · Soạn: Orchestrator, 27/11/2026 · Làn S-031 (`.plans/lanes/wave96.toml`).

**Không cần máy yên.** Không chạy engine, không chạy test engine, không mở app đã cài. Phiên xử lý D14 và D15 trong `.plans/v5/debt_5_0_final.md`.

## Đọc trước

- `CLAUDE.md`
- `.plans/v5/cleanup_policy_v5.md`
- `.plans/v5/debt_5_0_final.md`
- `results/survey/s030_report.md`
- `results/packaging/p010_report.md` và `p012_report.md` (mục phiên 3 làn)
- các báo cáo G1 của v2 và v5 có số liệu chuyển làn (tìm `lane_switch`, `chuyển làn` trong `results/`)

## Việc

### A. D14: dọn nốt phần scripts

1. Thêm vào `scripts/survey/README_survey.md` một đoạn ngắn: venv `scripts\survey\.venv` chạy mọi bộ test trừ `dataset_tools`; `dataset_tools` dùng venv riêng. Kèm vòng lặp lệnh mà Orchestrator dùng ở `.reviews/audits/audit_wave94.md` mục 7.
2. **K5:** với mỗi thư mục con của `scripts/` có tệp cấu hình (`*.toml`, `*.json` cấu hình), đối chiếu từng khóa với chỗ code đọc nó. Khóa không ai đọc thì **chỉ báo cáo**.
3. Chạy toàn bộ 13 bộ test ba lần sau lần sửa cuối. Log ở `results/survey/s031_final_run*.txt`. Kỳ vọng 403.

### B. D15: phân tích lỗi chuyển làn (chỉ đọc, không sửa engine)

**Hiện tượng.** Trong phiên 3 làn (vi, en, de), ở cả P-010 và P-012, có một đoạn tiếng Đức bị gán vào làn en. Cần trả lời:

1. **Tần suất.** Liệt kê mọi bằng chứng sẵn có về gán nhầm làn: `results/packaging/p010_app_lanes3_*.json`, `p012_app_lanes3_*.json`, dữ liệu G1 (v2: 173/173 đúng làn; v5 nếu có), các phiên đo khác có ghi `lane`. Với mỗi nguồn: tổng số đoạn, số đoạn nhầm, đoạn nhầm nằm ở vị trí nào (ngay sau khi chuyển làn hay giữa chừng).
2. **Cơ chế.** Đọc code engine để hiểu làn được chọn và chuyển ở đâu, bằng tín hiệu gì: điểm giao tiếp chuyển làn của hợp đồng 2.8.0, `translate_live`, `recognize_speech`. Chỉ đọc, không sửa. Đối chiếu với dấu thời gian trong JSON: thời điểm lệnh chuyển làn so với lúc đoạn đó bắt đầu và lúc nó chốt.
3. **Phân loại nguyên nhân:**
   - (a) người nói bắt đầu trước khi lệnh chuyển làn tới, nên đây là hành vi đúng theo hợp đồng;
   - (b) đoạn đang mở lúc chuyển bị chốt vào làn cũ;
   - (c) lỗi khác.

   Nêu bằng chứng cho từng loại.
4. **Đề xuất cho bản sau:**
   - cách sửa, nếu có (ví dụ chốt đoạn đang mở khi có lệnh chuyển, hay gán theo thời điểm bắt đầu nói);
   - sửa đó có đụng hợp đồng không;
   - cần đo gì để kiểm (G1 lặp lại, bộ chồng nhau).

   **Không viết code sửa.**

Nếu cần chạy script phân tích thì đặt ở `scripts/lane_switch_review/`, venv survey, chỉ đọc `results/`. Không đọc và không in nội dung câu của bộ kiểm tra (`v5test-*`), chỉ dùng mã đoạn và thời gian.

## Giao

- `results/survey/s031_report.md`: phần A (README, K5, test ×3, mtime).
- `results/survey/s031_lane_switch.md`: phần B (tần suất, cơ chế có trích dòng code, phân loại kèm bằng chứng, đề xuất).
- Khối checkpoint cho mọi script mới.

## Không làm

- Chỉ ghi `scripts/**` (gồm `scripts/lane_switch_review/` nếu tạo) và `results/survey/s031_*`.
- Không sửa engine. Không chạy engine.
- Không `pip install`. Không `git add/commit/push`. Không ghi đè log.

## Dừng và báo khi

- Phân tích cho thấy lỗi có thể làm **mất** đoạn hoặc **mất** bản dịch, không chỉ gán nhầm làn. Khi đó Orchestrator cần xem lại việc phát hành.
- Có phát hiện thuộc K7 hoặc K8.
