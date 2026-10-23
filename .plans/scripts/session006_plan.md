# Plan phiên 006 — scripts (S-004: chia phần kiểm tra theo câu và bộ thử khó cho một người nói)

Mã trong roadmap: S-004 · Soạn: Orchestrator, 22/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: quyết định của chủ dự án 22/10 16:04-16:09 (`.plans/owner/d001_data_collection.md` mục 11); audit `audit_scripts_session005.md`; hợp đồng `data_schema` 1.0.0 (kiểu `dataset_clip`, `dataset_manifest`, `dataset_kind`).

## Bối cảnh và phạm vi

Chủ dự án quyết định tự thu **toàn bộ** bộ dữ liệu D-1a bằng giọng của mình, cố ý đọc theo nhiều sắc thái (rõ, nhỏ, lớn, nhanh, chậm gượng, vấp, cà lăm, ngọng, sai âm tiết). Công cụ S-003 (đã audit) đặt `split` theo **danh sách người nói**, nên với một người nói mọi đoạn rơi vào cùng một phần. Phiên này sửa công cụ để:

1. chia phần chọn lựa/kiểm tra **theo câu**, cố định bằng `seed`, giữ nguyên ở mọi bộ;
2. chọn tập con câu dùng chung cho các bộ thử khó, để so từng câu giữa các điều kiện;
3. ghi nhãn điều kiện đọc vào tệp kèm (không vào manifest).

**Được ghi:** chỉ `scripts/dataset_tools/` (mã, test, README, ví dụ). **Không ghi:** mọi chỗ khác. **Không đổi hợp đồng**: mỗi điều kiện là một `dataset_id` riêng, một manifest riêng; `dataset_clip` không thêm trường.

## Thông tin đã chốt (không hỏi lại)

| Mục | Giá trị |
|---|---|
| Kịch bản | `.plans/owner/d001_script.jsonl` (200 câu, đã qua `check-script`: `ok: true`). Chủ dự án có thể sửa vài câu về sau; công cụ không được ghi cứng số câu |
| Người nói | Một người, `spk01` |
| Bộ dữ liệu (`dataset_id`) | `ds-clean` (200 câu, kind `scripted_speech`), các bộ thử khó `ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron` (mỗi bộ 40 câu, cùng tập câu, kind `scripted_speech`), `ds-terms` (kind `terminology`, dẫn xuất từ `ds-clean`), `ds-silence`, `ds-calibration` |
| Tỷ lệ chia | 60% `selection`, 40% `test`, theo **câu**, phân tầng theo (`language`, `genre`) và có/không có thuật ngữ; làm tròn sao cho tổng đúng 60/40 mỗi ngôn ngữ (ví dụ 60/40 trên 100 câu) |
| Câu thuộc phần nào | Quyết định một lần bằng `split-sentences --seed 20261022`, lưu `split.csv` (cột `sentence_id,split`); mọi bộ dùng lại tệp này |
| Chữ chuẩn của bộ thử khó | Mặc định `spoken_text` = câu kịch bản (nhấn Enter). Chủ dự án chỉ gõ lại khi **thực sự đổi, bỏ hoặc thêm từ**. Ngọng, sai âm tiết, cà lăm: giữ câu kịch bản. Quy tắc này ghi vào README, không phải việc của mã |

## Ràng buộc

Như plan 005 (không âm thanh giả ngoài test, không mạng, không ghi âm trong kho, không cài toàn cục, không GPU, không sửa ngoài `scripts/dataset_tools/`, không `git add/commit/push`). Thêm: **không đổi định dạng tệp mà S-003 đã ghi** (`.wav`, tệp kèm, sổ phiếu); thay đổi chỉ thêm khóa tùy chọn, bộ cũ vẫn đọc được. Phiên khác có thể chạy song song trong `engine/`: không đọc hay sửa.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md`. 2. Tệp này. 3. `.plans/scripts/session005_plan.md` và `scripts/dataset_tools/README.md`, `dt.py`, `tests/` (mã hiện có). 4. `.plans/owner/d001_data_collection.md` (mục 11). 5. `.contracts/data_schema.yaml`: `dataset_kind`, `dataset_clip`, `dataset_manifest`. 6. `.reviews/audits/scripts/audit_scripts_session005.md` **sau khi** xong việc 1-4 (để không viết cho qua audit; nếu bị chặn không đọc được thì bỏ qua).

## Việc cần làm, theo thứ tự

### Việc 1 — `split-sentences`

`dt.py split-sentences --script <tệp> --seed <số> --out <split.csv>`: gán `selection`/`test` cho từng câu theo mục "Thông tin đã chốt". Cùng `seed` và cùng kịch bản cho cùng kết quả; thay đổi một câu trong kịch bản không được làm đổi phần của các câu còn lại **quá** mức cần thiết (chấp nhận xáo lại trong tầng bị ảnh hưởng, không xáo toàn bộ; ghi cách làm vào NOTES). Mỗi tầng có từ 2 câu trở lên phải có đủ cả hai phần; tầng 1 câu vào `selection`. In một dòng JSON tóm tắt `{ok, sentences, by_split, by_language_split, by_genre_split, terms_by_split, out}`.

**Xong khi:** trên `d001_script.jsonl`, mỗi ngôn ngữ đúng 60/40 và mỗi thể loại chênh tối đa 1 câu so với tỷ lệ.

### Việc 2 — `build-manifest --split-file`

Thêm `--split-file <split.csv>`: với kind `scripted_speech`/`terminology`, `split` của đoạn lấy theo `sentence_id` của nó. Loại trừ nhau với `--test-speakers` (đưa cả hai thì báo lỗi). Thiếu câu trong tệp, hoặc giá trị khác `selection`/`test`, là lỗi. `--test-speakers` giữ nguyên hành vi cũ (không phá bộ thử đã có). Manifest vẫn đúng tập khóa của hợp đồng.

### Việc 3 — `pick-stress`

`dt.py pick-stress --script <tệp> --split-file <split.csv> --speaker spk01 --per-language 20 --seed <số> --out <stress_assignment.csv>`: chọn tập con câu cho các bộ thử khó, ghi theo đúng định dạng tệp chia câu của `record` (`speaker_id,sentence_id`) để dùng được ngay với `record --assignment`. Yêu cầu: mỗi ngôn ngữ đúng 20 câu; trải đều thể loại (5 mỗi thể loại); ít nhất 6 câu có thuật ngữ mỗi ngôn ngữ; tỷ lệ `selection`/`test` của tập con xấp xỉ 60/40 (12/8 mỗi ngôn ngữ). Tái lập theo `seed`. In dòng JSON tóm tắt.

### Việc 4 — `record --condition`

Thêm tham số tùy chọn `--condition <nhãn>` cho `record`: hiển thị nhãn ở dòng nhắc mỗi câu (để chủ dự án nhớ đang thu kiểu gì, ví dụ `[quiet]`) và ghi khóa `condition` vào tệp kèm `.json`. Không vào manifest. Nhãn theo `formats.id`. Không có tham số thì hành vi như cũ, tệp kèm cũ vẫn đọc được.

### Việc 5 — Thu một người nói nhiều bộ trên cùng kịch bản

Kiểm (và sửa nếu cần) rằng một người nói thu được nhiều `dataset_id` từ cùng kịch bản mà không đè lên nhau, `ds-terms` dẫn xuất từ `ds-clean` đúng, `build-manifest` mỗi bộ độc lập. Thêm vào `examples/` một kịch bản hư cấu đủ lớn để thử `split-sentences` và `pick-stress` (ít nhất 24 câu, hai ngôn ngữ, bốn thể loại, vài thuật ngữ). Không dùng kịch bản thật của dự án trong test.

### Việc 6 — README cho chủ dự án (cập nhật)

Thêm vào `README.md` mục "Thu một mình nhiều sắc thái": thứ tự lệnh dán được (cmd): `check-script` → `split-sentences` → `pick-stress` → tạo sổ phiếu cho `spk01` → `level-check` → `record` bộ `ds-clean` với `assign` một người → `record` từng bộ thử khó với `--condition` → `record-noise` → `build-manifest --split-file` cho từng bộ → `build-manifest --kind terminology` → hiệu chuẩn → sao lưu. Ghi rõ quy tắc chữ chuẩn (mục "Thông tin đã chốt"), lưu ý ngọng/cà lăm là **mô phỏng** nên gọi là "mô phỏng" trong mọi báo cáo, và lệnh `--allow-pending-review` cho bộ thử khó khi có câu đã sửa chữ.

## Điểm dễ sai

| Bẫy | Cách tránh |
|---|---|
| Hai bộ cùng người nói đè nhau | Đường dẫn đã theo `dataset_id`; test hai bộ cùng `spk01` |
| `split` khác nhau giữa các bộ vì seed khác | Chỉ một tệp `split.csv`, đọc lại ở mọi `build-manifest` |
| Tầng quá nhỏ làm lệch 60/40 | Test với tầng 1, 2, 3 câu; kiểm tổng mỗi ngôn ngữ |
| Phá bộ đã thu bằng S-003 | Giữ nguyên `--test-speakers`; test hồi quy cho bộ cũ |
| Thêm trường vào manifest | Test so khóa với `data_schema.yaml` như S-003 |

## Dừng và báo khi

- Cần thêm trường vào `dataset_clip` hoặc `dataset_manifest` để biểu diễn điều kiện đọc: **không thêm**, ghi vào báo cáo (đã chọn phương án mỗi điều kiện một bộ).
- Phát hiện công cụ S-003 làm hỏng bộ đã thu.
- Cần ghi ra ngoài `scripts/dataset_tools/`.

## Tiêu chí hoàn tất

- [ ] `pytest scripts\dataset_tools\tests -q` qua hết (gồm 27 test cũ), chạy 3 lần liên tiếp đều qua; dán cả 3 lần.
- [ ] Test mới: `split-sentences` (tái lập, 60/40 mỗi ngôn ngữ, phân tầng, tầng nhỏ); `build-manifest --split-file` (đúng phần theo câu, loại trừ với `--test-speakers`, thiếu câu báo lỗi, `--test-speakers` cũ không đổi); `pick-stress` (20 mỗi ngôn ngữ, thể loại, thuật ngữ, tỷ lệ phần, đúng định dạng tệp chia câu); `record --condition` (nhãn vào tệp kèm, không vào manifest); hai bộ cùng người nói.
- [ ] Chạy thật trên `.plans/owner/d001_script.jsonl`: `check-script`, `split-sentences --seed 20261022`, `pick-stress --per-language 20 --seed 20261022`; dán ba dòng JSON tóm tắt. **Không** thu âm thanh thật cho dữ liệu dự án; chỉ chạy các lệnh không cần micro.
- [ ] Chạy thật quy trình ngắn với kịch bản ví dụ vào thư mục tạm ngoài kho (hai bộ, `--condition`), dựng hai manifest bằng `--split-file`, rồi xóa thư mục tạm; dán tóm tắt.
- [ ] `git status --short` chỉ thấy tệp trong `scripts/dataset_tools/`.
- [ ] Khối checkpoint ở đầu `dt.py` cập nhật (giữ lịch sử #005, thêm #006).

## Ghi chú bàn giao

`last_updated_by: coding-agent@<ngày từ đồng hồ>#006`. Thời gian dự kiến 1-1,5 giờ; không cần máy yên.

## Báo cáo

1. **Kết luận một dòng.** 2. **Lệnh chủ dự án sẽ dán** (đúng thứ tự README, tối đa 12 dòng). 3. **Bảng đối chiếu tiêu chí**, mỗi ô kèm lệnh và kết quả thật dán nguyên văn. 4. **Câu hỏi và điều chưa chắc.** 5. **Đường dẫn tệp.** 6. **Điều đã thử nhưng không thành.**
