# Audit S-007 — công cụ dựng bộ dữ liệu dài và phân tích chạy liên tục 3 giờ (cho B-005)

Orchestrator · 31/10/2026 · Plan: `.plans/scripts/session010_plan.md` · Đợt 14 (một làn)

**Kết luận: Đạt (công cụ).** Chưa có kết luận B-005: lượt 3 giờ do chủ dự án chạy sau audit này. Một điểm diễn giải bộ nhớ cần nhớ khi đọc kết quả (F1).

## 1. Cách audit

- **Phạm vi ghi (kiểm tay, `git status --short --untracked-files=all`):** chỉ có `scripts/soak/{README.md, analyze_soak.py, build_soak_dataset.py, configs.toml, tests/test_*.py}` và `results/soak/s007_dryrun.md`; đều trong `wave14.toml`. Không sửa bench, engine, hợp đồng.
- **Tự chạy (Linux, Python 3.11):** `unittest discover` → `Ran 40 tests ... OK` ×3 (cần tệp `engine/workflows/assess_machine/configs.toml` đúng vị trí tương đối, vì công cụ đọc nó; lần đầu thiếu tệp này, 6 test lỗi do đường dẫn, đúng như agent khai).
- **Phép cắn của Orchestrator (10, trên `analyze_soak.py`):** (A) `<=`→`<` ở tỷ lệ; (B) R2 chỉ xét chốt câu; (C) bỏ kiểm "lần lặp đủ"; (D) R1 bỏ mã thoát; (E) R1 bỏ `source_ended`; (F) R4 cho phép ≤ 5 chunk mất; (G) R3 dùng ngưỡng 120%; (H) mốc cuối cố định lần lặp 2; (I) mốc đầu bộ nhớ không bỏ khởi động; (J) mốc đầu độ trễ không bỏ khởi động. **10/10 bị bắt**; tệp khôi phục (`diff` sạch). Cộng 5 phép cắn của agent theo plan.
- **Bộ dữ liệu thật (kiểm trực tiếp trên `E:\LiveTranslateData\soak\`):** 1350 đoạn, `order_b005.json` có đúng 1350 mã trùng thứ tự với `dataset_manifest.json`; 100% tiếng Việt; `split` chỉ có `selection` (1323) và `none` (27 đoạn im lặng); **0 đoạn từ phần `test`**, không `ds-calibration`; mọi mã truy ngược được về đoạn gốc; **210 tệp âm thanh băm SHA-256 trùng byte với tệp gốc** (60 đầu + toàn lần lặp 9). `tuning` = `asr_threads` 1, `mt_threads` 2, `partials_enabled` true, 500-1500 ms, `cpu_core_limit` 4: khớp mức `minimum` của `assess_machine`. 9 lần lặp, 3,14 giờ tường dự kiến.
- **Lượt chạy thử (lời khai, có tệp):** `s007_dryrun.md`: `validate-dataset` ok, `bench run` mã thoát 0, hai lần lặp cùng 10 câu chốt, độ lệch ranh giới so layout 0 ms.

## 2. Đối chiếu plan

| Tiêu chí | Kết quả |
|---|---|
| Test ×3 xanh, 5 phép cắn đỏ | Đạt (tự chạy lại; thêm 10 phép cắn của Orchestrator) |
| Quy tắc chốt trước R1-R4 ghi trong `configs.toml` trước khi có số | Đạt (hằng số 120 / 110 / 120 s đúng plan) |
| Không dùng `test`, không sửa âm thanh | Đạt (kiểm trực tiếp trên dữ liệu thật) |
| Chạy thử ngắn, `validate` bộ 3 giờ | Đạt (lời khai kèm `s007_dryrun.md`) |
| Không đổi hợp đồng/bench/engine | Đạt |

## 3. Phát hiện

- **F1 (vừa, cách đọc kết quả) — B-005 đo bộ nhớ của một phiên `cli` một chiều, không phải kịch bản xấu nhất.** Lượt thử cho median `rss_mb` khoảng 593-598 MB (chỉ nạp nhận dạng vi, dịch, VAD; không có giao diện), trong khi đo tay 31/10 của engine web sau đo máy và hai chiều là 1331 MB hiện tại, **đỉnh 1894 MB**. Dòng "rss đỉnh ... trong giới hạn" của `analyze_soak.py` sẽ ra "trong giới hạn" gần như chắc chắn nhưng **không** chứng minh ngưỡng 2 GB. Khi đọc kết quả B-005 chỉ dùng R3 (tăng ≤ 10% giữa đầu và cuối) cho rò rỉ; ngưỡng 2 GB dựa vào số đo tay 1894 MB (dư khoảng 7%). Không sửa công cụ lúc này (quy tắc chốt trước); ghi vào báo cáo B-005.
- **N1 (thấp) — mốc đầu và mốc cuối không cùng tập câu.** Mốc đầu bỏ 120 s âm thanh đầu của lần lặp 1; mốc cuối là cả lần lặp N. Độ khó câu hơi khác nhau. Dòng độ nhạy (lấy lần lặp 2 làm mốc đầu) bù một phần; nếu R2 sát ngưỡng, Orchestrator sẽ tự tính lại trên cùng tập câu từ nhật ký thô.
- **N2** — Nội dung lặp lại 9 lần (cùng 150 đoạn); bộ nhớ đệm có thể ưu ái. README đã ghi giới hạn này.
- **N3** — README nói che hay thu nhỏ cửa sổ cmd được, nhưng cách chặn điều tiết (E-009e) chưa kiểm cho lượt dài. Đã dặn chủ dự án để cửa sổ hiện.

## 4. Chưa kiểm

Lượt 3 giờ thật; `analyze_soak.py` trên một lần chạy dài thật (chỉ có test tổng hợp và lượt hai lần lặp); máy mức tối thiểu thật.

## 5. Việc kế tiếp

Chủ dự án chạy lượt 3 giờ (máy để yên) và dán kết quả; Orchestrator audit B-005 (tự tính lại R2/R3 từ nhật ký thô, đối chiếu mã thoát và `chunks_dropped`).
