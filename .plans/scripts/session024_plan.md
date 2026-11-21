# Plan phiên 024: scripts, TRÊN MÁY (S-024: mô phỏng tách câu chạy trực tiếp, ngoại tuyến; đo lại thời gian chạy mô hình)

Mã: S-024 (v5, trục A, trước Khóa A2) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.5.0 · Làn S-024 (`.plans/lanes/wave68.toml`).
Chạy trên máy. Không cần mạng. Bước đo thời gian phải chạy khi máy yên.

## Đọc trước

- `results/engine/e025_design.md` mục 2 (sổ từ, quy tắc chốt K/Y/N, độ trễ) và mục 5 (thời gian chạy mô hình);
- `.reviews/audits/engine/audit_engine_e025.md`;
- `results/survey/s022_report.md` và `scripts/punct_survey/` (mã S-022, cách gióng hàng từ);
- `results/bench/b015v3_report.md` và nhật ký các lượt B-015 `-v3` (đường dẫn trong `results/bench/b015v3_runs_*.json`).

## Mục tiêu

Trả lời bằng số, trước khi viết dòng mã engine nào:
1. Khi mô hình chỉ được nhìn thêm **K từ** phía sau thay vì cả đoạn, F1 ranh giới **còn lại bao nhiêu**?
2. Độ trễ chốt câu **thật** là bao nhiêu giây, với hai nguồn chữ: chỉ câu ASR đã chốt, hoặc cả chữ tạm đã ổn định?
3. Thời gian chạy `horizon_small` đúng là khoảng 107 ms (S-022) hay khoảng 220 ms (E-025)? Vì sao hai lần đo khác nhau?

## Việc

1. **Dựng dòng từ theo thời gian.** Từ nhật ký 4 lượt B-015 `-v3` (bộ dev, `log_text` bật), dựng chuỗi sự kiện theo `stream_ms`. Có hai nguồn chữ:
   - **F** (final): từ có mặt khi `final_emitted` của đoạn chứa nó xuất hiện.
   - **S** (stable): từ có mặt khi lần đầu nằm trong `stable_prefix_chars` của một `partial_emitted`, hoặc khi đoạn của nó được chốt, tùy cái nào đến trước.

   Ghi rõ cách quy từ về thời điểm.
2. **Mô phỏng sổ từ** đúng như E-025 mục 2: bỏ dấu và chữ hoa, cửa sổ W = 64. Mỗi khi có từ mới thì chạy mô hình. Chốt câu theo ba quy tắc:
   - nghĩa: từ đã ổn định (có ≥ K từ phía sau) mang dấu `. ? !`;
   - lặng: thời gian từ lúc VAD báo hết tiếng (`speech_end` trong nhật ký) ≥ Y mà không có từ mới;
   - độ dài: sổ dồn quá N từ.

   Lưới tham số:
   - K ∈ {2, 3, 4, 6};
   - Y ∈ {450, 700, 1000} ms;
   - N ∈ {40, 60, 80};
   - nguồn chữ ∈ {F, S}.

   Không đọc `v5test-*`.

   Để chạy nhanh, được dùng lại kết quả mô hình cho cùng một cửa sổ (cache), vì kết quả là tất định. Thời gian chạy thật đo riêng ở bước 4.
3. **Chỉ số, cho từng cấu hình và từng bộ:**
   - F1 ranh giới mức chữ, cùng cách gióng hàng từ như S-022, tính chung và tách theo mức lặng chèn;
   - **độ trễ chốt** = thời điểm chốt câu − thời điểm kết thúc câu gốc (`end_ms` trong đáp án cộng độ lệch của clip trong dòng phát lại), cho p50 và p95, tách hai nhóm lặng < 450 ms và lặng ≥ 450 ms;
   - tỉ lệ cắt vụn;
   - số lần gọi mô hình mỗi giây, mỗi làn.

   Thêm **hai dòng đối chứng**:
   - nền engine 4.0.1, lấy ranh giới ở chỗ engine chốt câu, đo bằng cùng phép đo;
   - trần trên ngoại tuyến của S-022.
4. **Đo lại thời gian chạy mô hình**, máy yên, ghi tải nền trước mỗi lần:
   - W ∈ {32, 64};
   - `intra_op_num_threads` ∈ {1, 2};
   - tùy chọn phiên lấy **đúng như S-022** và **đúng như E-025**.

   Mỗi cấu hình 200 lần gọi, bỏ 20 lần đầu, ghi p50 và p95. Giải thích vì sao S-022 và E-025 ra số khác nhau.

   Đo thêm **3 làn chạy song song** trên cùng một phiên onnxruntime và trên 3 phiên riêng. Ghi p95 và CPU.
5. **Test** chạy ×3, có phép cắn cho:
   - quy tắc "chỉ tin từ đã có ≥ K từ phía sau": thử tin ngay từ cuối thì test phải đỏ;
   - quy đổi thời điểm;
   - không đọc `v5test-*`.

## Giao

`results/survey/s024_report.md`, gồm:
- **bảng đánh đổi chính**: với mỗi K và mỗi nguồn chữ (Y, N lấy giá trị tốt nhất theo F1), F1 gộp và độ trễ p50/p95 của hai nhóm lặng, so với nền và với trần ngoại tuyến;
- bảng thời gian chạy mô hình, kèm phần giải thích chênh lệch;
- mục **chưa kiểm**, trong đó ghi rõ: đây là mô phỏng trên nhật ký, không phải engine; chưa thử hạ `max_segment_ms`.

**Không ghi kết luận, không chọn K.** Số thô để ở `results/survey/s024_*`. Cuối báo cáo có khối checkpoint.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` và `results/survey/s024_*`.
- Không sửa `engine/`, `bench/`.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Nhật ký B-015 không có `partial_emitted.text` hoặc `stable_prefix_chars`. Khi đó chỉ làm nguồn F, rồi báo.
- Không quy được thời điểm câu gốc về dòng phát lại.

## Bổ sung 21/11: S-024b, quy tắc "lặng có mô hình xác nhận" (sau audit `audit_wave68.md`)

Kết quả S-024: quy tắc lặng chốt câu ở mọi chỗ VAD cắt (precision 0,42), vì từ đầu đoạn sau vào sổ muộn hơn 1,2 s. S-024b thử quy tắc thay thế trên **cùng dữ liệu và cùng mã**.

**Quy tắc mới**, thay quy tắc 2:
- Khi VAD báo hết tiếng, chạy mô hình trên cuối sổ, không có từ nào phía sau.
- Nếu từ cuối mang `. ? !` với xác suất ≥ θ thì **chốt ngay**.
- Nếu không, đợi từ mới. Có từ mới thì quay về quy tắc nghĩa với K.
- Nếu lặng kéo dài tới `Y_max` mà vẫn không có từ mới thì chốt hết sổ, vì người nói đã dừng hẳn.

**Lưới:**
- θ ∈ {0,5; 0,7; 0,9};
- `Y_max` ∈ {2000, 3000, 5000} ms;
- K ∈ {2, 3, 4};
- N = 60;
- nguồn ∈ {F, S}.

Đọc xác suất từ đầu ra softmax của mô hình. Nếu mô hình chỉ trả nhãn thì dừng và báo.

**Báo cáo bổ sung** vào `results/survey/s024b_report.md`, gồm:
- bảng như bảng chính của S-024, thêm cột θ, `Y_max`, và **F1 riêng tiếng Việt**;
- p50 và p95 độ trễ của hai nhóm lặng;
- tỉ lệ câu có lặng phải đợi tới `Y_max`.

Test ×3, có phép cắn cho quy tắc mới.

Không kết luận, không chọn tham số. Phạm vi ghi như S-024, đổi tiền tố thành `s024b_*`.
