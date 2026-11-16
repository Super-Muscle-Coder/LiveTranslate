# Plan phiên 019 — scripts, TRÊN MÁY (S-019: dựng `dataset_manifest` cho bộ kiểm tra t7 từ L2-ARCTIC, KHÔNG in chữ)

Mã: S-019 (v4, nhóm A) · Soạn: Orchestrator, 16/11/2026 · Bản 1.0 · Hợp đồng **2.2.0** (không đổi) · Làn S-019 (`.plans/lanes/wave47.toml`) · Ước 1-2 giờ · Trên máy (Windows); không cần máy yên; không cần mạng.
**Điều kiện mở:** `git status --short` trống; snapshot wave47. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), skill `wca-implementation` (`SKILL.md`, `07`), `.plans/v4/lock_a_v4.md` (mục "Bộ kiểm tra t7"), `.plans/v4/test_set_l2arctic.md`, kiểu `dataset_manifest`, `dataset_clip`, `dataset_kind` trong `.contracts/data_schema.yaml`, `bench/workflows/validate_dataset/configs.toml`, `bench/README_dev.md` (lệnh `validate-dataset`), một manifest mẫu `E:\LiveTranslateData\datasets\v3dev-t1\dataset_manifest.json` (**chỉ đọc khóa và kiểu, không in `reference_text`**).

## Nguồn gốc
Khóa A-v4 dùng L2-ARCTIC (4 người nói tiếng Việt) làm bộ kiểm tra t7, đo **một lần** ở S5-A. Dữ liệu đã giải nén ở `E:\LiveTranslateData\datasets\v4test-l2arctic-vi\` (mỗi người `wav/` + `transcript/` 1132 tệp; `suitcase_corpus/` 4 bản nói tự do). Bench cần `dataset_manifest.json` đúng hợp đồng.

## Quy tắc bảo mật bộ kiểm tra (bắt buộc)
**Không in, không ghi ra báo cáo, không dán vào tin nhắn bất kỳ đoạn chữ nào của `transcript/`, `annotation/`, `textgrid/`** (kể cả một câu, một từ ví dụ). Mã đọc chữ để ghi vào manifest; mọi kiểm tra chữ chỉ in **số đếm** (số câu, số từ, số ký tự ngoài bảng chữ, số dòng rỗng). Test dùng chữ giả tự viết, không dùng chữ thật. Lỡ in ra thì ghi rõ trong báo cáo (không che giấu).

## Việc
1. **Mã** ở thư mục mới `scripts/l2arctic_t7/` (`build_t7.py`, `config.toml`, `tests/`), chạy bằng venv `scripts\survey\.venv` (có `soundfile`); không cài gì mới. Mọi con số có tên trong `config.toml`.
2. **Hai bộ dữ liệu** (ngoài kho, thư mục mới):
   - `E:\LiveTranslateData\datasets\v4test-l2vi-read\` — `kind` `scripted_speech`. Mỗi người nói chọn **100 câu** bằng `random.Random(20261116)` trên danh sách tên tệp đã sắp xếp (một bộ sinh số cho mỗi người, ghi rõ cách gọi). `split` **`test`**. Nếu `validate-dataset` bắt buộc có cả `selection`, chọn thêm **10 câu** mỗi người, không trùng, `split` `selection` (không bao giờ chạy), ghi rõ trong báo cáo.
   - `E:\LiveTranslateData\datasets\v4test-l2vi-suitcase\` — `kind` `natural_speech`, 4 bản, `split` `test`.
   - Mỗi đoạn: `clip_id` theo `formats.id` (`<người_nói>-<tên tệp>` chữ thường), `speaker_id` mã người nói chữ thường, `language` `en`, `audio_file` tương đối (`audio/<người_nói>/<clip_id>.wav`), `duration_ms` đo từ tệp, `reference_text` từ tệp chữ tương ứng (bỏ khoảng trắng đầu/cuối, không sửa gì khác), `reference_translation` null, `translation_target_lang` null, `terms` [], `expect_silence` false, `mic_label` null. `consent_ref` = `"license:CC-BY-NC-4.0;source:L2-ARCTIC v5.0"`.
   - Âm thanh: chép (không đổi tần số) nếu tệp gốc là PCM 16 bit một kênh (yêu cầu của `validate_dataset`); nếu không, dừng và báo. Không cắt, không chuẩn hóa âm lượng.
   - Chữ của bản suitcase có thể chứa ký hiệu chú thích: chỉ **đếm** dòng/ký tự ngoài `[A-Za-z0-9 '.,?!-]` và báo số; không tự làm sạch. Có ký tự lạ → dừng và báo số đếm, Orchestrator quyết.
3. **Kiểm.** `bench validate-dataset` cho cả hai bộ: 0 lỗi (`E_`); ghi cảnh báo (`W_`). In tổng: số đoạn theo người nói, tổng thời lượng, tổng số từ tham chiếu (số đếm).
4. **Test** (`scripts/l2arctic_t7/tests/`, chạy 3 lần, kèm 2 phép cắn): chọn câu xác định theo hạt (cùng hạt → cùng tập; đổi hạt → khác); không trùng giữa `test` và `selection`; `clip_id` đúng mẫu; khóa manifest đúng 4 + 12 khóa; chữ giả không bị sửa.
5. **Băm.** SHA-256 của hai `dataset_manifest.json` và danh sách `clip_id` vào `results/survey/s019_t7_hashes.md` (băm, số đếm; không chữ).

## Giao
`results/survey/s019_report.md`: kết luận một dòng; cách chọn câu (hạt, cách gọi); bảng số đoạn và thời lượng theo người nói; kết quả `validate-dataset`; số đếm ký tự lạ; băm; test và phép cắn; **chưa kiểm**; câu khẳng định "không in chữ của bộ kiểm tra" (hoặc ghi lần lỡ in). Khối checkpoint giao thức 07.

## Không làm
Chỉ ghi `scripts/l2arctic_t7/**`, `results/survey/s019_*`, và ngoài kho hai thư mục bộ dữ liệu trên. Không sửa `v4test-l2arctic-vi\` (nguồn), mã bench/engine, hợp đồng. Không chạy `bench run` (việc của S5-A). Không `git add/commit/push`; không tải gì; không cài thư viện.

## Dừng và báo khi
Tệp WAV không phải PCM 16 bit một kênh; số tệp `wav` và `transcript` không khớp; `validate-dataset` báo lỗi ngoài trường hợp `selection` đã nêu; chữ suitcase có ký hiệu lạ; cần in chữ để gỡ lỗi.
