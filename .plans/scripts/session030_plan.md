# Plan phiên 030: scripts, TRÊN MÁY (S-029: chấm khóa tiếng Đức từ nhật ký B-022)

Mã: S-029 (v5, N5) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn S-029 (`.plans/lanes/wave89.toml`). Chạy sau khi B-022 đã audit và commit. Không cần máy yên.

## Đọc trước

- `.plans/v5/lock_de_v5.md`: cổng D1–D5 và ngưỡng đã khóa;
- `.plans/scripts/session027_plan.md` và `session028_plan.md` (cách chấm của S-025b và S-027);
- `results/bench/b022_report.md`, `b022_log_index.json` (de→vi), `results/bench/b022b_report.md`, `b022b_log_index.json` (de→en);
- **phần bổ sung ngày 26/11** của khóa: lượt nào dùng cho cổng nào;
- `results/survey/s028_report.md`;
- `flores_targets.json` của bộ `v5chk-de-longform-v3`.

## Việc

0. **Cho phép bộ `v5chk-` trong bộ bảo vệ:**
   - `assert_dev_only` nhận thêm tiền tố `v5chk-` một cách tường minh, **không** mở `v5test-`;
   - test bảo vệ hiện có vẫn xanh;
   - thêm test: `v5chk-` qua được, `v5test-` vẫn bị chặn khi không có cờ.
1. **Đọc câu FLORES:** đọc `flores_targets.json` (eng, vie) để chấm chrF++ de→en và de→vi mức clip, theo cách ghép của S-025.
2. **Chấm bằng đúng mã S-025b, đúng phần bổ sung của khóa:**
   - D1, D2, D4 và D3 de→vi lấy từ B-022;
   - D3 de→en lấy từ B-022b;
   - D5 tính trên cả 4 lượt;
   - số D1, D2, D4 của B-022b chỉ ghi để tham khảo.

   **Chấm một lần.**
3. **Bảng cổng:** mỗi cổng một dòng gồm ngưỡng, số đo, đạt hay trượt. Áp đúng khóa, không làm tròn có lợi.
4. **Ghi kèm để tham khảo:** nhấp nháy, câu trên 30 từ, số lần chốt theo V2. Đặt cạnh số dev của vi, en, ru (S-025b).

### Test

`scripts/punct_survey/tests` ×3 sau lần sửa cuối, 0 failed. Lượt chấm chạy sau 3 lượt test.

## Giao

`results/survey/s029_report.md`, gồm:
- bảng D1–D5;
- số tham khảo;
- mtime;
- mục **chưa kiểm**, ghi rõ: chỉ giọng nam, 1 lượt;
- khối checkpoint.

Không đề xuất chỉnh tham số.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` và `results/survey/s029_*`.
- Không sửa `engine/`, `bench/`, gói hay hợp đồng.
- Không mở bộ test A2.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
