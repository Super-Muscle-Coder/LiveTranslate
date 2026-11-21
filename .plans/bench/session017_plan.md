# Plan phiên B-016: bench, TRÊN MÁY (B1 tiếng Đức: dựng 3 gói)

Mã: B-016 (v5, làn B, bậc B1) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.4.0 (không đổi) · Làn B-016 (`.plans/lanes/wave62.toml`).

**Đọc trước:**
- `.plans/bench/session015_plan.md` và `results/bench/b014_report.md` (mẫu dựng gói tiếng Nga);
- `.plans/v5/b0_de_results.md` (chủ dự án xác nhận Làm ngày 21/11);
- `results/survey/s021_report.md` và `results/survey/s021b_report.md`.

## Việc

1. **Dựng 3 gói bằng `build_pack`**, ghi vào `E:\LiveTranslate_models\packs_v5\`:
   - **`asr-de-fastconformer-1.0.0`**:
     - nguồn `E:\LiveTranslate_models\de_fastconformer_transducer_int8\`;
     - `engine_type: sherpa_offline_transducer`, `languages: [de]`;
     - `needs_punctuation` đặt theo kết quả G6 (mô hình tự sinh dấu câu);
     - giấy phép CC-BY-4.0, lấy văn bản đã lưu ở `results/survey/licenses/de_*`.
   - **`mt-opus-en-de-1.0.0`** và **`mt-opus-de-en-1.0.0`**:
     - dựng thẳng từ HF bằng `convert_from: ctranslate2_from_hf`, `quantization: int8` (như D-2);
     - `ct2_options` rỗng, không thẻ đích (bài học `>>rus<<`).
   - vi↔de đi qua tiếng Anh. **Không** đóng gói mô hình vi↔de thẳng.
2. **Kiểm từng gói trên engine thật, thư mục dữ liệu riêng:**
   - `engine import-pack` cả 3 gói cùng các gói của `packs_release_v4`;
   - `engine translate-text` trên 20 câu FLORES devtest cho en→de, de→en, vi→de, de→vi. Chữ đích tiếng Đức phải có ký tự Latin và umlaut khi câu cần;
   - `bench run` trên 5 câu FLEURS de (không phải 300 câu đã chọn ở S-021), lấy WER và độ trễ chốt câu.
3. **Ghi tổng kích thước** của `packs_release_v4` cộng 3 gói mới. Ước tính bộ cài so với ngưỡng 2,5 GB.
4. **Test bench ×3.** Mốc: contract + build_pack 235, toàn bộ 894 + 11 skipped.

## Giao

`results/bench/b016_report.md`:
- SHA-256 và kích thước từng gói;
- kết quả kiểm trên engine;
- ước tính kích thước bộ cài;
- mục **chưa kiểm**.

Kèm khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` (nếu cần) và `results/bench/b016_*`. Ngoài kho chỉ ghi `E:\LiveTranslate_models\packs_v5\`.
- Không sửa `engine/`, `ui/` hay hợp đồng.
- Không `pip install`, không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Engine không nạp được gói tiếng Đức vì cần sửa mã engine, ví dụ danh sách ngôn ngữ ghi cứng.
- Ước tính bộ cài vượt 2,5 GB.
