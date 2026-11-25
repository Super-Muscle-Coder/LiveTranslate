# Plan phiên 029: scripts, TRÊN MÁY (S-028: dựng bộ kiểm tiếng Đức nói dài cho phép kiểm ghép câu)

Mã: S-028 (v5, N5) · Soạn: Orchestrator, 25/11/2026 · Làn S-028 (`.plans/lanes/wave87.toml`, song song với B-021, U-022, P-009).

**Căn cứ:** `.plans/v5/release_5_0_plan.md` mục 3. Ghép câu đã bật mặc định cho mọi ngôn ngữ, nhưng khóa A2 chỉ đo vi, en và ru. Bộ này để kiểm **an toàn khi bật** cho de. **Không** dùng để chỉnh tham số.

## Đọc trước

- `.plans/scripts/session020_plan.md`, `session020c_plan.md`, `session020d_plan.md` cùng các báo cáo `results/survey/s020*_report.md`;
- `scripts/a0_data/` (`a0_build.py`, `a0_v2.py`, `a0_v3.py`, `config.toml`).

## Dữ liệu

- **Nguồn:** FLEURS `de_de` ở `E:\LiveTranslateData\public\fleurs_de\data\de_de\` (`test.tsv`, `audio/test.tar.gz`). Trên máy chỉ có phần test.
  - Phần này đã dùng ở S-021 để **chọn mô hình ASR** tiếng Đức.
  - Tham số ghép câu chưa từng chỉnh trên de, nên dùng lại phần này cho một phép kiểm an toàn là được. Ghi rõ điều này trong manifest.
  - **Không tải thêm dữ liệu.**
- **Tên bộ:** `v5chk-de-longform-v3` ("chk" là bộ kiểm an toàn, không phải dev hay test của A2).
- **FLORES:** dùng bản ở `E:\LiveTranslateData\public\flores200`. Đáp án ghi câu FLORES đích (eng, vie) theo mã câu của FLEURS, để S-029 chấm chrF++ de→en và de→vi.

## Việc

1. **Cấu hình:** thêm de vào `scripts/a0_data/config.toml` (`fleurs_langs`, cfg `de_de`, thư mục `fleurs_de`), rồi tạo bộ bằng **đúng quy trình S-020d**:
   - nối cùng giới tính;
   - cắt lặng bằng Silero;
   - chuẩn hóa âm lượng;
   - quy tắc tạp âm nền;
   - 40 clip dài 30–90 s;
   - `seed` cố định.

   Không đổi tham số nào của S-020d.
2. **Đáp án:** `answer_key.json` có ranh giới câu, chữ gốc có dấu câu (FLEURS `raw_transcription`) và câu FLORES đích, theo đúng định dạng các bộ `-v3`.
3. **Phép đo của S-020d:** tỉ lệ đạt mép tiếng, chênh âm lượng, tạp âm nền. Bộ phải đạt **cùng ngưỡng** các bộ dev v3 (93,5–99,6 %); không đạt thì dừng và báo.
4. **Không mở bộ test A2** của vi, en, ru.

### Test

- `scripts/a0_data/tests` ×3 sau lần sửa cuối. Thêm test cho mục de trong cấu hình, và cho việc khớp FLORES đủ với mọi câu.

## Giao

- **Bộ dữ liệu:** `E:\LiveTranslateData\datasets\v5chk-de-longform-v3\` (không vào kho).
- **Báo cáo:** `results/survey/s028_report.md`, gồm:
  - thống kê bộ;
  - kết quả phép đo;
  - tỉ lệ khớp FLORES;
  - ghi chú về việc dùng lại phần test của FLEURS-de;
  - giấy phép (FLEURS CC-BY-4.0, FLORES CC-BY-SA-4.0);
  - mtime;
  - khối checkpoint.

## Không làm

- Chỉ ghi `scripts/a0_data/**`, `results/survey/s028_*` và thư mục bộ dữ liệu mới.
- Không sửa bộ cũ. Không tải dữ liệu.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
