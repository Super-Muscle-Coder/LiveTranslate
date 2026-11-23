# Plan phiên 026: scripts, TRÊN MÁY (S-026: mô phỏng 4 cải tiến cho ghép câu trước E-029)

Mã: S-026 (v5, A2, chỉnh trên bộ dev) · Soạn: Orchestrator, 23/11/2026 · Hợp đồng **2.7.0** · Làn S-026 (`.plans/lanes/wave76.toml`).

Không cần mạng, không cần máy yên: mọi thứ chạy trên nhật ký có sẵn, không đo thời gian thật.

## Vì sao có phiên này

B-019 và S-025 cho thấy F1 tăng rất mạnh, nhưng còn 4 điểm yếu (`.reviews/audits/scripts/audit_scripts_s025.md`):
1. dấu câu và chữ hoa chỉ hiện lúc chốt, làm G8 trượt;
2. nói liền chậm ở en và en-l2vi: p50 3,6–4,1 s, p95 tới 7,2 s; en có 137 lần cắt cưỡng bức nhưng chỉ 302 lần VAD báo hết tiếng;
3. câu vi dài: 11,7 % câu trên 30 từ, phần lớn chốt ở chỗ lặng;
4. en cắt vụn hơn nền, làm G6 trượt; 14 câu chốt theo mô hình chỉ có ≤ 3 từ.

E-029 chỉ cài những cải tiến **có số chứng minh** ở phiên này. Mô phỏng S-024b đã khớp engine thật trong khoảng ±0,006 F1 và ±69 ms, nên dùng được để chọn.

## Đọc trước

- `.plans/v5/lock_a2_v5.md`: ngưỡng đã khóa, không đổi. Được chỉnh tham số trên dev, mọi lần chỉnh phải ghi lại;
- `results/survey/s024_report.md`, `s024b_report.md`, `s025_report.md` và mã `scripts/punct_survey/`;
- `.reviews/audits/scripts/audit_scripts_s025.md` mục 3: cách tính G8 bỏ qua hoa thường và dấu câu;
- nhật ký B-015v3 (cờ tắt; nguồn dữ liệu của mô phỏng như S-024) và B-019 (cờ bật; để kiểm mô phỏng), theo `results/bench/b019_log_index.json`.

## Việc

Dùng lại bộ mô phỏng S-024b, nguồn S, chạy trên 4 bộ dev. **Mốc gốc** là cấu hình đã khóa: K = 2, θ = 0,7, `Y_max` = 3000, N = 60, W = 64. Mốc gốc phải tái hiện số S-024b; lệch thì dừng và báo.

Thử từng biến thể **riêng lẻ**, rồi thử **gộp** những biến thể đã có lợi.

- **V1, dấu câu trong chữ tạm:** phần chữ tạm đã ổn định mang dấu câu và chữ hoa theo lần chạy mô hình gần nhất; phần chưa ổn định giữ nguyên. Không chạy thêm mô hình.
  - Đo nhấp nháy theo **định nghĩa bench nguyên văn** (G8) và theo cách bỏ qua hoa thường và dấu câu (để đối chiếu).
  - Đo thêm số lần một dấu đã hiện bị đổi hoặc mất trước khi câu chốt (dấu "nhảy").
- **V2, xác nhận bằng mô hình ở chỗ cắt cưỡng bức:** khi ASR chốt một đoạn vì cắt cưỡng bức (`forced_cut`), áp đúng quy tắc lặng có mô hình xác nhận (θ) như khi VAD báo hết tiếng, nhưng không có nhánh `Y_max`.
- **V3, nhìn trước một từ:** K = 1, giữ nguyên các quy tắc khác. S-024b chưa thử K = 1.
- **V4, chống câu vụn:** không chốt theo quy tắc nghĩa khi câu có ít hơn M từ, M ∈ {3, 4}. Lặng, độ dài và xả vẫn chốt như cũ.
- **V5, câu ngắn hơn:** N ∈ {30, 40}, cắt ở dấu đã ổn định gần cuối nhất, như quy tắc 3 hiện nay.

Mọi biến thể áp **như nhau cho mọi ngôn ngữ**, không rẽ nhánh theo ngôn ngữ (điều cấm 13).

**Chỉ số** cho mỗi cấu hình, theo từng bộ và gộp vi+en+ru, cùng mã S-025:
- F1 ranh giới mức chữ (G1–G3);
- độ trễ chốt p50/p95 theo hai nhóm lặng, gộp và từng bộ (G4, G5);
- cắt vụn: số mức thời gian cùng định nghĩa B-015, và số mức chữ (G6);
- nhấp nháy (G8);
- tỉ lệ câu trên 30 từ, và p99 số từ;
- số lần gọi mô hình mỗi giây.

**Bảng kết quả:** mỗi cấu hình một dòng, đánh dấu cổng nào đạt hay trượt theo ngưỡng đã khóa. Ghi thêm số từng bộ của G4/G5.

### Test

Chạy ×3, có phép cắn cho:
- V1: dấu hiện ở phần chưa ổn định thì test phải đỏ;
- V2: áp quy tắc ở chỗ cắt cưỡng bức mà không kiểm θ;
- V4: chặn cả quy tắc lặng thay vì chỉ quy tắc nghĩa;
- không đọc `v5test-*`.

## Giao

`results/survey/s026_report.md`, gồm:
- mốc gốc so với S-024b;
- bảng biến thể;
- 2 hoặc 3 cấu hình gộp tốt nhất;
- mục **chưa kiểm**, ghi rõ: đây là mô phỏng; G9 và G10 không đo được ở đây.

Được xếp hạng cấu hình theo số, **không chọn thay Orchestrator**. Số thô để ở `results/survey/s026_*`. Cuối báo cáo có khối checkpoint.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` và `results/survey/s026_*`.
- Không sửa `engine/`, `bench/`, hợp đồng.
- Không đọc hay in chữ của `v5test-*`.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Mốc gốc không tái hiện S-024b.
- Nhật ký thiếu `forced_cut` hoặc mốc thời gian cần cho V2.
