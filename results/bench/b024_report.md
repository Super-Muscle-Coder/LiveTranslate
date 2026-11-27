# B-024: dọn nợ bench D6–D9 (đợt 96), báo cáo

Phiên B-024, làn bench, hợp đồng 2.8.0, 27/11/2026. Chỉ ghi `bench/**` và `results/bench/b024_*`. Không `git add/commit/push`, không xóa test, không đổi tên test `*2_4_0`.

## 1. Đã làm

| Việc | Tệp | Nội dung |
|---|---|---|
| D6 | `bench/workflows/score_longform/services.py` | Thêm khối checkpoint ở đầu tệp (đúng khuôn 7 workflow kia), viết từ B-015, B-022, B-022b. 3 mục EVIDENCE, 15 đường dẫn `results/bench/...` đã kiểm tồn tại (`[ -e ]`, tất cả ok). Mã không đổi |
| D7 | `bench/README_dev.md` | Thêm mục "Lệnh `longform-score`": mục đích, lệnh, đơn (8 khóa), đầu ra, biến môi trường (không có), rào chặn `v5test-`, test. Cập nhật dòng `LT_PACKS_DIR` trong bảng biến |
| D8 | `bench/tests/models/test_installed_packs.py` | Khi `LT_PACKS_DIR` không đặt hoặc không phải thư mục: ca giữ chỗ bị bỏ qua với lý do "đặt LT_PACKS_DIR=..." thay cho "got empty parameter set"; test đầu có `skipif`. Khi biến trỏ tới thư mục có thật: danh sách ca không đổi |
| D9a | `test_main_b009.py`, `test_rr_errors.py`, `test_sr_ui.py`, `test_su_ui.py`, `su_support.py` | Xóa 9 import thừa: `write_sentences`; `clip_entry`, `write_tone_wav`; `OFFSET`, `UI`, `sent`; `Path`, `UI` (test_su_ui); `json` (su_support). Quét lại AST: chỉ còn 2 import có `noqa` cố ý (`RunReplayService`, `ScoreRunConfig`, kiểm nhập được) |
| D9b | `bench/workflows/build_pack/services.py` | Sửa 1 câu sai trong NOTES: "bốn gói" của `tests/models` nay là mọi gói trong `LT_PACKS_DIR` (từ B-021) |

Đã đọc khối checkpoint của 8 workflow và `main.py`: không thấy câu nào nhắc phiên bản hợp đồng sai. Các số test trong EVIDENCE (861 v.v.) là kết quả có ghi ngày, giữ nguyên.

## 2. D8: xác nhận và phép cắn

- Không đặt biến: 3 skipped, đều lý do "đặt LT_PACKS_DIR" (`b024_final_1.txt`). Biến trỏ thư mục không tồn tại: 3 skipped, cùng lý do (chạy tay, không có log riêng).
- **Có biến, đúng gói:** `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_release_v5_byid` → **18 passed** cả file mới (`b024_models_byid_new.txt`, `b024_final_models.txt`) lẫn file cũ lấy từ `git show HEAD` (`b024_models_oldfile_byid.txt`): hành vi giữ nguyên.
- **Sai lệch plan:** `E:\LiveTranslate_g11\packs_all` chứa **zip**, không phải gói đã giải nén, nên chạy với nó cho 1 failed + 2 skipped (`b024_models_packs_all_zips.txt`; như I-001, gói đã giải nén ở `packs_release_v5_byid`). Không phải lỗi của thay đổi.
- **Phép cắn:** biến trỏ tới thư mục rỗng có thật (`E:\LiveTranslate_work\b024_empty`) → `test_packs_dir_has_at_least_one_pack` **đỏ** (`b024_models_bite_empty.txt`). Đã trả lại như cũ (biến chỉ đặt trong lệnh, thư mục rỗng nằm ngoài kho).
- **Sửa lời khai B-023:** "test_installed_packs cứng 4 gói v1" là **sai**; test đã lấy danh sách từ `manifest.json` từ B-021, chạy 18 passed với bộ gói v5. Không sửa báo cáo cũ.

## 3. Số test

| Lần | Kết quả | Log |
|---|---|---|
| Mốc | 906 passed, 8 skipped (plan, chủ dự án 13:57) | |
| Cuối, đợt 1 | 906 + 8 (lần 2, 3); **lần 1: 1 failed, 905 passed, 8 skipped** | `b024_final_1.txt` … `_3.txt` |
| Cuối, đợt 2 (chạy lại, sau lần sửa cuối, không sửa gì thêm) | 906 + 8 ×3 | `b024_final_r2_1.txt` … `_3.txt` |
| models có `LT_PACKS_DIR` | 18 passed | `b024_final_models.txt` |

Lý do 8 skip: 3 e2e (`LT_E2E`), 3 models (`LT_PACKS_DIR`, lý do mới rõ), 1 browser (Edge), 1 comet (`LT_COMET_DIR`).

**Test đỏ ngắt quãng (chưa xử lý):** `tests/run_replay/test_rr_ui.py` (`test_a_browser_that_cannot_launch_is_502_with_a_browser_prefix`, dòng 304: `('close', True, False) != ('close', False, False)`). Đỏ 1 lần trong đợt 1; chạy riêng 5 lần: 1 lần đỏ 2 test, 4 lần xanh. Tệp và mã `run_replay` tôi không sửa; nghi phụ thuộc thời gian khi máy bận (ba làn khác chạy song song). Chưa tìm nguyên nhân gốc. Không nới, không sửa test. Đề nghị Orchestrator xem xét.

## 4. Quan sát ngoài phạm vi (K4)

Hợp đồng data_schema 2.4.0 (làm rõ 21/11) nói `punctuation` là null cả khi `reference_text` không có dấu câu, nhưng `score_longform/services.py` `_punctuation` chỉ trả `None` khi chữ chốt của ASR không có dấu. Đổi hành vi nên **không sửa**; đã ghi vào UNSOLVED_PROBLEMS của checkpoint. Cần Orchestrator quyết (sửa mã hay sửa hợp đồng).

## 5. mtime (giờ máy, 27/11)

Sửa cuối: `README_dev.md` 16:05:37. Log đợt 2: 16:15:59, 16:17:29, 16:18:39 (đều mới hơn mọi tệp đã sửa); log models 16:11:47.

## 6. Chưa kiểm

- Nguyên nhân test `test_rr_ui.py` đỏ ngắt quãng.
- Nội dung EVIDENCE của khối D6 chỉ đối chiếu với báo cáo, không chạy lại phép đo; câu "mỗi phép cắn đều đỏ" đã đọc trực tiếp trong `b015_mutation.txt`.
- Phép thử "thư mục không tồn tại" chạy tay, không lưu log riêng.
- Không chạy test engine, không mở app đã cài, không đo tải máy lúc chạy.

## 7. Khối checkpoint

Đã đặt trong `bench/workflows/score_longform/services.py` (`last_updated_by: coding-agent@2026-11-27#B-024`); khối `build_pack` chỉ sửa một câu NOTES, không đổi `last_updated_*`.
