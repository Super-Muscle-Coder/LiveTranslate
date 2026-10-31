# Audit E-009f — nạp SentencePiece bằng bytes, chuỗi chạy được dưới đường dẫn có dấu

Orchestrator · 31/10/2026 · Plan: `.plans/engine/session015_plan.md` · Đợt 13 (làn E-009f)

**Kết luận: Đạt.** Sửa đúng chỗ F1 của audit P-001a, đúng phạm vi, không đụng bộ nhớ. Phần chỉ chạy được trên Windows (e2e mô hình thật, bộ test 2100 × 3) là lời khai, chưa tự chạy lại được; Orchestrator đã chạy lại phần đọc mã, test giả và phép cắn.

## 1. Cách audit

- **Phạm vi ghi (kiểm tay, `git status --short --untracked-files=all`):** phần của làn E-009f gồm `engine/README_dev.md`, `translate_text/adapters.py`, `translate_text/services.py`, `tests/e2e/test_e2e_accented_path.py`, `tests/translate_text/test_translate_text_spm_bytes.py`, tất cả trong `engine/**`. Không có tệp ngoài làn, không có tệp bị cấm, không có `results/engine/e009f_*` (báo cáo nằm trong tin nhắn, được phép).
- **Mã:** đọc toàn bộ diff `adapters.py` và `services.py`; grep mọi chỗ `adapters.py` gọi `SentencePiece`, `ctranslate2`, `sherpa_onnx`, `soxr`, `sounddevice`, `open(`.
- **Tự chạy (Linux, bản sao `translate_text` + test mới):** `test_translate_text_spm_bytes.py` ×3 → mỗi lần 3 passed, 2 skipped (2 test mô hình thật bị bỏ vì không phải Windows, đúng thiết kế).
- **Phép cắn của Orchestrator (6, trên `adapters.py`):** (M1) trở lại `model_file=` → đỏ; (M2) truyền đường dẫn vào `model_proto` → đỏ; (M3) nuốt lỗi đọc tệp → đỏ; (M4) hoán vai nguồn/đích → đỏ 2; (M5) đưa đường dẫn đầy đủ vào thông điệp lỗi → đỏ; (M6) nuốt lỗi nạp, trả `None` → đỏ. Cả sáu bị bắt; tệp đã khôi phục (`diff` sạch). Số đỏ khác lời khai của agent (3/3/1 so với 1/1/1) vì agent đếm cả hai tham số của test mô hình thật trên Windows; không mâu thuẫn.

## 2. Đối chiếu plan

| Việc | Kết quả |
|---|---|
| 1. `model_proto` bằng bytes, lỗi → `PackInvalid` không lộ đường dẫn | Đạt (đọc mã + test + phép cắn) |
| 2. Bảng rà thư viện native | Đạt: grep của Orchestrator khớp bảng. `sentencepiece` là chỗ duy nhất sửa; CTranslate2 và sherpa-onnx (Zipformer, Parakeet, Silero) nhận đường dẫn qua thư viện nhưng agent báo đã chạy e2e dưới đường dẫn có dấu; `wave.open` và `open()` của Python nhận Unicode. `capture_audio`/`inspect_audio_input` không đưa đường dẫn tệp mô hình cho thư viện |
| 3. E2E dưới `data_root` có dấu và dấu cách | **Lời khai**: 6 passed (79,7 s), khớp số câu chốt/dịch, `chunks_dropped = 0`; bộ engine đầy đủ 2100 passed, 2 skipped ×3 (742,5 / 730,9 / 735,7 s) |
| Điều kiện chặn bộ nhớ | Đạt: không đổi `model_cache_max`, cách nạp/trả mô hình |
| Hợp đồng, bố cục gói, thư viện | Không đổi |

## 3. Phát hiện

- **F1 (thấp) — test cũ đỏ trên console cp1258.** `test_translates_five_sentences_deterministically` in tiếng Việt và ném `UnicodeEncodeError` trên console cp1258 khi bật mô hình thật; xanh với `PYTHONUTF8=1`. Agent đúng khi không sửa test. Cần quyết định ở phiên sau: sửa test cho an toàn (không `print` chữ Việt), hoặc ghi `PYTHONUTF8=1` vào `README_dev.md` mục chạy test mô hình thật. Không chặn.
- **N1** — Dấu giờ `last_updated_at: 2026-10-31T12:00:00+07:00` ở khối checkpoint `services.py` muộn hơn lúc phiên báo xong (khoảng 11:40). Chỉ là số liệu thô trong khối bàn giao, không ảnh hưởng hành vi; lần sau lấy giờ từ đồng hồ máy.
- **N2** — Khối checkpoint cập nhật ở `services.py` chứ không phải `adapters.py` như plan ghi; đúng chỗ theo skill 07 (khối checkpoint ở đầu `services.py`), plan viết nhầm.
- **N3** — `except Exception` khi nạp bytes là chủ ý (thư viện native ném nhiều kiểu); thông điệp chỉ mang tên lớp lỗi. Chấp nhận.

## 4. Chưa kiểm

Cài đặt thật bằng tài khoản Windows có dấu (P-001/P-002); e2e và 2100 test chạy trên Windows chỉ có lời khai; hành vi trên Windows 10.

## 5. Việc kế tiếp

F1 gói vào phiên engine tiếp theo hoặc README. E-009g (bộ nhớ) chờ số đo của chủ dự án.
