# Plan phiên 020: scripts, TRÊN MÁY (S-020 = A0 dữ liệu: bộ phát triển và bộ kiểm tra nhiều giọng cho chốt câu và dấu câu)

Mã: S-020 (v5, trục A, bậc A0) · Soạn: Orchestrator, 20/11/2026 · Hợp đồng 2.3.0 (không đổi) · Làn S-020 (`.plans/lanes/wave60.toml`).
Chạy trên máy Windows, **cần mạng** để tải dữ liệu công khai.

**Điều kiện mở:** `git status --short` trống, snapshot wave60 đã chụp.

**Đọc trước:**
- `CLAUDE.md`;
- skill `wca-implementation` (`SKILL.md`, `07`, `08`);
- `.plans/v5_scope.md` (mục 2, 3 và 8);
- `.plans/v4/test_set_l2arctic.md`;
- `scripts/l2arctic_t7/` (S-019, mẫu dựng manifest không mở chữ);
- `scripts/dataset_tools/` (định dạng manifest);
- `.contracts/data_schema.yaml` (kiểu manifest và `dataset_kind`).

## Nguồn gốc

Trục A của v5 cần số nền về **câu nói dài, nói liền**: phụ đề dài bao nhiêu, ngắt đúng hay sai, dấu câu ra sao, chốt câu nhanh hay chậm. Chủ dự án chốt ngày 20/11 là **chỉ dùng dữ liệu công khai**, không thu giọng người thật. Phiên này chỉ dựng dữ liệu. Việc đo là của B-015.

## Nguồn được phép (chỉ những nguồn này)

**Dùng lại bản đã có trước khi tải mới.**

- **FLEURS** (`google/fleurs` trên Hugging Face, CC-BY-4.0):
  - các cấu hình `vi_vn`, `en_us`, `ru_ru`, phần `validation` và `test`;
  - phần đã có ở `E:\LiveTranslateData\public\fleurs_ru*` thì dùng lại.
- **L2-ARCTIC**, chỉ 4 người nói tiếng Việt:
  - đã giải nén ở `E:\LiveTranslateData\datasets\v4test-l2arctic-vi\`;
  - **chỉ những câu không thuộc** `v4test-l2vi-read` và `v4test-l2vi-suitcase` (đối chiếu theo id);
  - không giải nén thêm gì, **không đọc `PROMPTS`**.
- Lưu giấy phép: văn bản giấy phép và `source.txt` (URL, ngày, SHA-256) vào `results/survey/licenses/a0_<tên>/2026-11-20/`.

## Việc

1. **Mã** đặt ở `scripts/a0_data/`:
   - các tệp `a0_build.py`, `config.toml`, `tests/`;
   - venv dùng `scripts\survey\.venv`;
   - không import torch.
2. **Tách bộ phát triển (dev) và bộ kiểm tra (test) theo người nói:**
   - FLEURS: dev lấy từ `validation`, test lấy từ `test`. Kiểm và ghi lại xem hai phần có trùng người nói không, dựa trên siêu dữ liệu FLEURS có sẵn.
   - **Nếu FLEURS không có mã người nói để nối câu cùng người: dừng và báo**, không đoán.
   - L2-ARCTIC (en giọng Việt): chỉ dựng **dev**. Cả 4 người nói đã nằm trong bộ kiểm tra t7, nên không có người nói mới để làm test. Báo cáo ghi rõ chỗ thiếu này.
3. **Dựng lời nói dài, nói liền** bằng cách nối câu của **cùng một người nói** thành đoạn 30–90 s:
   - Khoảng lặng chèn giữa hai câu chọn theo hạt `20261120` từ {150, 250, 350, 600, 900} ms, kèm tạp âm nền nhẹ cắt từ đoạn lặng của chính bản ghi nếu có. Không dùng lặng số tuyệt đối.
   - Ghi từng ranh giới: vị trí ms, khoảng lặng ms, id câu gốc.
   - Ranh giới câu gốc và dấu câu của bản chữ FLEURS là đáp án.
   - Mọi tệp và báo cáo đều gắn nhãn **"dữ liệu dựng từ âm thanh thật"** (điều cấm 4).
4. **Cỡ:**
   - mỗi ngôn ngữ dev khoảng 40 đoạn, test khoảng 40 đoạn;
   - en giọng Việt chỉ có dev, khoảng 40 đoạn, chia đều 4 người nói.
5. **Manifest** theo kiểu trong `data_schema.yaml`:
   - bộ phát triển: `v5dev-<lang>-longform`;
   - bộ kiểm tra: `v5test-<lang>-longform`.
   - Tệp đáp án (ranh giới, dấu câu) đặt cạnh manifest. Nếu manifest không có chỗ cho đáp án: **dừng và báo**, không thêm trường vào hợp đồng.
   - **Không mở và không in chữ của bộ kiểm tra**, chỉ ghi băm.
6. **Kiểm:**
   - test ở `scripts/a0_data/tests/`, chạy 3 lần, có 3 phép cắn: chọn câu xác định theo hạt; ranh giới đúng vị trí sau khi nối; không câu nào của t7 lọt vào dev;
   - chạy `validate_dataset` của bench trên các manifest nếu dùng được.

## Giao

**Báo cáo** `results/survey/s020_report.md`:
- bảng các bộ: số đoạn, số câu, số người nói, tổng thời lượng, phân bố khoảng lặng;
- nguồn, SHA-256, giấy phép;
- chỗ thiếu (không có test cho en giọng Việt);
- mục **chưa kiểm**.

Kèm khối checkpoint theo giao thức 07.

## Không làm

- Chỉ ghi vào `scripts/a0_data/**`, `results/survey/s020_*` và `results/survey/licenses/a0_*/**`. Ngoài kho chỉ ghi vào `E:\LiveTranslateData\public\fleurs_*` và `E:\LiveTranslateData\datasets\v5*`.
- Không đo engine. Không sửa `engine/`, `bench/`, hợp đồng.
- Không dùng `v3test-*`, `v4test-l2vi-*` làm nguồn câu.
- Không `pip install` vào venv `scripts\survey` vì làn kia dùng chung venv này. Thiếu gói thì dừng và báo.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log, không đưa ảnh vào kho.

## Dừng và báo khi

- FLEURS không có mã người nói.
- Manifest không chứa được đáp án.
- Một nguồn không tải được hoặc giấy phép không rõ.

## Sửa plan ngày 20/11, sau khi phiên dừng: FLEURS không có mã người nói

Orchestrator quyết định như sau, thay cho việc 2 và việc 3 đối với FLEURS:

- **Nối câu FLEURS cùng giới tính** (`gender`), không đòi cùng một người nói.
  - Mọi tệp và báo cáo gắn nhãn **"dữ liệu dựng từ âm thanh thật, nối khác người nói cùng giới tính"**.
  - Lý do: A0 là số nền để so trước và sau A1, A2 trên **cùng một bộ**. Sự nhất quán của phép đo quan trọng hơn chuyện cùng người nói. FLEURS có dấu câu chuẩn trong `raw_transcription`, là đáp án cần cho F1 dấu câu; các nguồn có mã người nói khác không có dấu câu.
- **Dev lấy từ `validation`, test lấy từ `test`.** Tách theo phần chính thức của FLEURS (không trùng câu). Không kiểm được trùng người nói, nên báo cáo ghi rõ là "không kiểm được trùng người nói".
- **L2-ARCTIC dev giữ như plan cũ:** cùng người nói, vì có thư mục riêng cho từng người.
- Không thêm nguồn nào khác. Không mở `golos_meta`.
