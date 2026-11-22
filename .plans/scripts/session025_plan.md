# Plan phiên 025: scripts, TRÊN MÁY (S-025: tính chỉ số cổng A2 từ nhật ký B-019)

Mã: S-025 (v5, A2, chấm cổng) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.7.0** · Làn S-025 (`.plans/lanes/wave75.toml`).

Chạy sau khi B-019 xong và đã audit. Không cần mạng. Phiên này không đo thời gian chạy mô hình, nên không cần máy yên.

## Đọc trước

- `.plans/v5/lock_a2_v5.md`: cổng G1–G11 và ngưỡng. **Đã khóa**, không đổi;
- `results/bench/b019_report.md` và `results/bench/b019_runs_*.json` (đường dẫn nhật ký);
- `results/survey/s024_report.md`, `s024b_report.md` và mã `scripts/punct_survey/` (gióng hàng từ, F1 mức chữ, độ trễ theo hai nhóm lặng);
- `answer_key.json` của 4 bộ dev `v5dev-*-longform-v3`;
- hợp đồng 2.7.0: định dạng các sự kiện `commit.sentence_committed`, `commit.punct_applied`, `final_emitted`, `partial_emitted`.

## Việc

Tính các chỉ số dưới đây cho 4 lượt cờ bật của B-019 và 4 lượt cờ tắt (nhật ký B-015v3, đường dẫn trong `b019_report.md`), **dùng lại mã S-024** ở mọi chỗ có thể. Chỗ nào phải viết mới thì ghi rõ.

1. **F1 ranh giới mức chữ (G1, G2, G3).**
   - Cờ bật: ranh giới lấy từ `sentence_committed`. Cờ tắt: lấy từ `final_emitted`.
   - Gióng hàng từ như S-022/S-024. Tính gộp vi+en+ru (G1), riêng vi (G2), và từng bộ kể cả en-l2vi (G3).
   - **Số nền của G3** là lượt cờ tắt (B-015v3) của chính bộ đó, tính lại bằng cùng mã, không phải số mô phỏng. Phải trùng dòng "nền engine 4.0.1" của S-024; lệch thì ghi rõ.
2. **Độ trễ chốt câu (G4, G5):** thời điểm chốt − thời điểm kết thúc câu gốc. Cho p50 và p95, tách hai nhóm lặng < 450 ms và ≥ 450 ms, đúng như S-024.
3. **Tỉ lệ cắt vụn (G6):** cùng định nghĩa B-015 (câu ngắn hơn 1,5 s và không trùng ranh giới gốc). So từng bộ, bật với tắt.
4. **Chất lượng dịch (G7):** chrF++ mức clip.
   - Bản dịch: ghép mọi bản dịch đã chốt của một clip theo thứ tự.
   - Bản tham chiếu: ghép câu FLORES đích của các câu gốc trong clip, khớp theo chữ hoặc mã câu của FLEURS. Ghi rõ cách khớp.
   - Tính gộp và theo từng chiều dịch, bật so với tắt.
   - en-l2vi không có tham chiếu FLORES: ghi "không áp dụng", không tự dựng tham chiếu.
   - Dùng `sacrebleu` có sẵn trong venv. Nếu venv không có thì dừng và báo; không `pip install`.
5. **Nhấp nháy (G8):** `flicker_ratio` theo đúng định nghĩa bench đang dùng. Nếu B-019 đã có số từ `bench` thì dùng số đó; nếu không, tính từ `partial_emitted` và ghi định nghĩa. Bật so với tắt.
6. **Thời gian chạy mô hình (G9):** p95 của `punct_applied` trên các lượt cờ bật, cùng tải nền B-019 ghi lại.
7. **RAM (G10):** chép số một làn của B-019. G10 ba làn ghi "chưa kiểm".
8. **Bảng cổng:** mỗi cổng một dòng gồm ngưỡng, số đo và đạt/trượt. Áp đúng ngưỡng đã khóa, **không làm tròn có lợi**. Cổng nào thiếu số thì ghi "chưa kiểm", không ghi đạt.
9. **Đối chiếu mô phỏng:** đặt số engine cạnh số S-024b cùng tham số (F1 gộp 0,669, vi 0,572, độ trễ p50/p95). Giải thích chênh lệch lớn nếu có.

### Test

Chạy ×3, có phép cắn cho:
- lấy ranh giới từ `final_emitted` thay vì `sentence_committed` ở lượt cờ bật;
- khớp nhầm câu FLORES (lệch một câu) thì chrF phải giảm rõ;
- không đọc `v5test-*`.

## Giao

`results/survey/s025_report.md`, gồm:
- bảng cổng G1–G11;
- bảng chỉ số theo từng bộ, bật và tắt;
- đối chiếu với S-024b;
- mục **chưa kiểm**.

**Không đề xuất đổi tham số, không chạy bộ test.** Số thô để ở `results/survey/s025_*`. Cuối báo cáo có khối checkpoint.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` và `results/survey/s025_*`.
- Không sửa `engine/`, `bench/`, hợp đồng.
- Không đọc hay in chữ của `v5test-*`.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Nhật ký B-019 thiếu `sentence_committed`, thiếu chữ bản dịch, hoặc thiếu mốc thời gian cần cho độ trễ.
- Không khớp được câu gốc với câu FLORES cho một bộ.
