# Plan phiên 021: scripts, TRÊN MÁY (S-021 = B0-de: khảo sát đo tiếng Đức — ASR, dịch, dấu câu, RAM, kích thước)

Mã: S-021 (v5, làn B, cổng B0-de) · Soạn: Orchestrator, 20/11/2026 · Hợp đồng 2.3.0 (không đổi) · Làn S-021 (`.plans/lanes/wave60.toml`).
Chạy trên máy Windows, **cần mạng**. Bước đo thời gian cần máy yên: chạy sau khi S-020 tải dữ liệu xong, hoặc ghi rõ lúc đo máy đang bận.

**Điều kiện mở:** `git status --short` trống, snapshot wave60 đã chụp.

**Đọc trước:**
- `CLAUDE.md`;
- skill `wca-implementation` (`SKILL.md`, `07`, `08`);
- **`.plans/v5/lock_b0_de.md`**: ngưỡng đã khóa; bạn **không** kết luận;
- `.plans/scripts/session018_plan.md` và `scripts/ru_survey/`: mẫu đo của S-018 tiếng Nga, dùng lại cách làm;
- `.plans/v5_scope.md` mục 4.

## Nguồn được phép tải (chỉ những nguồn này)

**Mô hình** lưu vào `E:\LiveTranslate_models\de_<tên>\`. Ghi URL, kích thước, SHA-256 vào `results/survey/s021_models.jsonl`.
- **D1 Parakeet TDT 0.6B v3** (đa ngôn ngữ, có de): **đã có** ở `E:\LiveTranslate_models\parakeet_tdt_0.6b_v3_int8\`, không tải lại.
- **D2:** các asset ASR tiếng Đức chính thức trong GitHub release `k2-fsa/sherpa-onnx` (`asr-models`), loại transducer hoặc zipformer có `de` trong tên. Ghi tên asset đã chọn và lý do chọn.
- **D3 Vosk de:** `alphacep/vosk-model-de` trên Hugging Face, chỉ khi có bản sherpa-onnx nạp được. Không nạp được thì ghi lại và bỏ.
- **Dịch:**
  - `Helsinki-NLP/opus-mt-en-de` và `Helsinki-NLP/opus-mt-de-en`;
  - nếu có, thêm bản tc-big tương ứng (`opus-mt-tc-big-en-de`, `opus-mt-tc-big-de-en`) để so;
  - `Helsinki-NLP/opus-mt-vi-de` và `opus-mt-de-vi` nếu tồn tại (để so dịch thẳng).
  - Chuyển sang CTranslate2 int8 bằng venv `scripts\survey`.
  - Bộ dịch vi↔en dùng envit5 đã có.

**Dữ liệu** lưu vào `E:\LiveTranslateData\public\`:
- FLEURS `de_de` phần test (CC-BY-4.0);
- FLORES-200 đã có ở `public\flores200` (`deu_Latn`, `eng_Latn`, `vie_Latn`).

**Giấy phép:** lưu vào `results/survey/licenses/de_<tên>/2026-11-20/`.

## Việc

1. **Mã** đặt ở `scripts/de_survey/`. Chép cách làm của `ru_survey` (không import chéo nếu tránh được; nếu phải import thì ghi rõ).
2. **G1, G3:** chạy D1, D2, D3 trên FLEURS de, 300 câu, hạt `20261120`. Dùng chuẩn hóa de theo khóa, giải mã 3 lần lặp và bỏ lần đầu. Với D1, đếm số câu ra sai ngôn ngữ.
3. **G4, G5:** FLORES devtest 1012 câu.
   - Chiều en→de và de→en.
   - Chiều vi→de và de→vi theo cả đường thẳng (nếu có mô hình) và đường qua tiếng Anh.
   - Dùng chrF++, đo thời gian dịch mỗi câu, kiểm đầu ra có đúng ngôn ngữ không.
4. **G6:** chạy de→en với nguồn đã bỏ dấu câu và viết thường; ghi D1 có tự sinh dấu câu không.
5. **G7:** một tiến trình nạp trường hợp 3 làn nặng nhất có tiếng Đức. Đo hai tổ hợp vi+en+de và de+ru+en với gói hiện có, ghi đỉnh working set.
6. **G9:** ước tính kích thước zip nén của gói ASR de và gói dịch en↔de, dùng cách nén như `build_pack`.
7. **Kiểm:** test ở `scripts/de_survey/tests/`, chạy 3 lần, có 3 phép cắn (hạt, chuẩn hóa de, bỏ lần lặp đầu).

## Giao

**Báo cáo** `results/survey/s021_report.md` gồm:
- bảng ASR;
- bảng dịch cho 4 chiều, có hai đường vi↔de;
- dấu câu;
- RAM;
- kích thước;
- giấy phép;
- mục **chưa kiểm**.

Không ghi kết luận. Số đo thô để ở `results/survey/s021_*`. Kèm khối checkpoint theo giao thức 07.

## Không làm

- Chỉ ghi vào `scripts/de_survey/**`, `results/survey/s021_*` và `results/survey/licenses/de_*/**`. Ngoài kho chỉ ghi vào `E:\LiveTranslate_models\de_*`, `E:\LiveTranslate_models\opus_mt_*de*` và `E:\LiveTranslateData\public\fleurs_de*`.
- Không dựng gói. Không sửa `engine/`, `bench/`, hợp đồng.
- Không kết luận.
- Không `pip install` vào venv `scripts\survey` vì làn kia dùng chung venv này. Thiếu gói thì dừng và báo.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log, không tải từ nguồn ngoài danh sách.

## Dừng và báo khi

- D1 và D2 đều không nạp được.
- FLEURS de hoặc opus-mt en↔de không tải được.
- Giấy phép mâu thuẫn.
- RAM vượt khả năng máy.
