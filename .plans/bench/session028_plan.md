# Plan phiên 028: bench, TRÊN MÁY (B-024b: `longform_score.punctuation` theo đúng hợp đồng)

Mã: B-024b (v5, đợt 96b) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn B-024b (`.plans/lanes/wave96b.toml`, một làn). Thời gian khoảng 30 phút.

**Căn cứ:** `.reviews/audits/audit_wave96.md` mục 2 (B-024), và khối checkpoint D6 của `score_longform`, phần UNSOLVED_PROBLEMS.

## Lỗi

`.contracts/data_schema.yaml` dòng 526 (làm rõ 21/11, v2.4.0) ghi:

> `punctuation` null khi chữ chốt của ASR **hoặc đáp án** không có dấu câu.

Mã `ScoreLongformService._punctuation` (`bench/workflows/score_longform/services.py`, khoảng dòng 323) chỉ trả `None` khi phần chữ của ASR không có dấu. Với bộ en-l2vi, đáp án không có dấu, nên kết quả là một danh sách điểm 0, sai hợp đồng.

## Việc

1. **Sửa `_punctuation`:** trả `None` khi trên toàn bộ các clip được chấm, chữ ASR không có dấu nào thuộc `punctuation_marks` **hoặc** đáp án (ghép `reference_text`) không có dấu nào. Ngoài hai trường hợp này, hành vi giữ nguyên.
2. **Test, đặt trong thư mục test của `score_longform`:**
   - đáp án có dấu, ASR có dấu: ra danh sách, giống hệt kết quả hiện tại;
   - đáp án có dấu, ASR không dấu: `None`, như hiện tại;
   - **đáp án không dấu, ASR có dấu: `None`.** Đây là trường hợp mới;
   - phép cắn: tạm bỏ nhánh mới thì test thứ ba phải đỏ. Làm xong thì trả mã lại.
3. **Checkpoint:** cập nhật khối D6. Chuyển mục UNSOLVED_PROBLEMS này sang EXPERIENCES với mã B-024b, ghi rõ trường hợp nào đổi kết quả.
4. **Ảnh hưởng tới số cũ, chỉ báo cáo:** liệt kê các báo cáo trong `results/` có chấm `longform-score` trên bộ có đáp án không dấu (tìm `en-l2vi` trong các báo cáo `b0*`, `s0*`) và có ghi số F1 dấu câu. **Không sửa số cũ.** Ghi rõ là không khóa nào (G1–G11, D1–D5) dùng F1 dấu câu của en-l2vi; đối chiếu `.plans/v5/lock_a2_v5.md` và `lock_de_v5.md`.
5. **Kiểm cuối ×3:** chạy toàn bộ bench 3 lần sau lần sửa cuối, **không** đặt `LT_PACKS_DIR` (xóa biến trước khi chạy). Kỳ vọng 906 + số test mới passed, 8 skipped. Log ở `results/bench/b024b_*`.

## Giao

`results/bench/b024b_report.md`, gồm: diff, các test cùng phép cắn, danh sách báo cáo cũ bị ảnh hưởng, log ×3 và mtime, khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` và `results/bench/b024b_*`.
- Không sửa hợp đồng, không sửa số cũ trong `results/`.
- Không chạy chấm lại trên bộ kiểm tra.
- Không `git add`, `git commit` hay `git push`. Không ghi đè log.

## Dừng và báo khi

- Đọc kỹ lại thấy hợp đồng có thể hiểu theo nghĩa khác.
- Một khóa phát hành có dùng F1 dấu câu của en-l2vi.
