# Plan phiên 020d: scripts, TRÊN MÁY (S-020d: chuẩn hóa âm lượng từng câu rồi dựng lại bộ A0 `-v3`)

Mã: S-020d (v5, A0) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.4.0 · Làn S-020d (`.plans/lanes/wave63.toml`).
Chạy trên máy. Không cần mạng.

**Đọc trước:**
- `results/survey/s020c_report.md`;
- `.reviews/audits/scripts/audit_scripts_s020c_b016.md`.

## Lý do

Các câu FLEURS nối liền nhau chênh nhau 20–30 dB về mức âm lượng. Người nói thật trong một đoạn nói liền không chênh như vậy. Khi chênh lớn, câu nhỏ có thể bị VAD của engine coi là lặng, và phép kiểm bước 4 của S-020c cũng đo sai theo.

## Việc

1. Lấy lại phần cắt lặng của S-020c, giữ nguyên tham số.
2. **Chuẩn hóa mức âm lượng từng câu sau khi cắt lặng.**
   - Đưa RMS của phần có tiếng về một mức chung là −23 dBFS.
   - Giới hạn đỉnh ở −1 dBFS: câu nào bị chạm giới hạn thì hạ cả câu xuống, không cắt méo.
   - Mức tạp âm nền giữa hai câu đặt thấp hơn mức tiếng nói ít nhất 40 dB.
   - Ghi hệ số khuếch đại của từng câu.
3. Nối câu và ghi đáp án như S-020c. Dựng 7 bộ với hậu tố **`-v3`**. Giữ nguyên các bộ cũ (`v5*` và `v5*-v2`).
4. **Kiểm** bằng phép đo năng lượng của audit: ngưỡng bằng 5 % đỉnh **của từng câu**, khung 20 ms.
   - Lặng thật giữa hai câu phải nằm trong `gap_ms` ± 100 ms ở **ít nhất 90 % ranh giới của mỗi bộ dev**.
   - Bộ test kiểm theo cùng cách, nhưng **chỉ đọc mảng `boundaries`**. Không đọc `reference_text`, không in chữ.
5. **Test** ×3, có phép cắn cho bước chuẩn hóa.

## Giao

Báo cáo `results/survey/s020d_report.md` gồm:
- bảng tỉ lệ đạt theo từng bộ;
- phân bố hệ số khuếch đại;
- hash;
- mục **chưa kiểm**.

Kèm khối checkpoint.

## Không làm

- Chỉ ghi `scripts/a0_data/**` và `results/survey/s020d_*`. Ngoài kho chỉ ghi `E:\LiveTranslateData\datasets\v5*-v3`.
- Không xóa bộ cũ.
- Không `pip install`, không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

Một bộ dev vẫn dưới 90 %.
