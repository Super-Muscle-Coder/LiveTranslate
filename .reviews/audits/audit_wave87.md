# Audit đợt 87 (B-021, U-022, P-009, S-028), 25/11/2026

## B-021: PASS
- **Mốc trước khi sửa:** 3 failed, đúng 3 test ghim phiên bản. Plan ghi ghim là 2.6.0; thực tế là 2.7.0 vì B-019 đã đổi. Không ảnh hưởng.
- **Sau sửa:** 906 passed + 8 skipped ×3.
- **Skip giảm từ 11 xuống 8** vì `test_installed_packs` giờ sinh ca từ dữ liệu: không có `LT_PACKS_DIR` thì không có ca nào để bỏ qua.
- **Ba bộ gói:** `packs` 7, `packs_release_v4` 12, `packs_v5` 7, đều passed. Phép cắn bị bắt.
- **Ghi cho G11:** các bộ gói trong `E:\LiveTranslate_models` là tệp zip, còn test cần thư mục đã giải nén. Kịch bản G11 phải trỏ `LT_PACKS_DIR` vào thư mục gói đã cài, hoặc giải nén vào thư mục tạm ngoài kho như agent đã làm.

## U-022: PASS
- **N8:** mã nút và đường điều hướng không sai. Nút chỉ hiện khi không có gói nhận dạng nào, hoặc khi bấm Bắt đầu bị từ chối `ERR_PACK_MISSING`; bản cài bình thường không bao giờ rơi vào hai ca này. Agent thêm ca `ERR_PACK_INVALID` (gói hỏng), có test và phép cắn. Cách sửa hợp lý, không đổi điều hướng.
- **N9:** 20/20 lượt xanh. **Đóng có bằng chứng** (`u022_n9_runs.log`).
- **Thứ tự thời gian, Orchestrator tự kiểm:**
  - `u022_bite.log` 15:50:59;
  - sửa `SessionPage.tsx` lần cuối lúc 15:51:00 (khôi phục sau phép cắn);
  - `u022_test_run1..3` 15:51:35 → 15:52:49, mỗi lượt 1714 passed;
  - lint, rồi build 15:53:08.

  Đúng thứ tự.
- **Chưa kiểm:** engine thật có trả `ERR_PACK_INVALID` lúc mở phiên không. Kiểm ở bước kiểm khói P-010 bằng một gói ASR hỏng.

## P-009: PASS, N4 chưa tái hiện
- **N3:** `--release` luôn chạy `npm ci` và `npm run build`; băm `dist` vào `BUILD_INFO`. Mới kiểm bằng mock; P-010 là lần chạy thật đầu tiên.
- **`packs_release_v5`:** 11 gói sao chép, SHA-256 khớp nguồn. Ngôn ngữ bắt buộc lấy từ `packaging/pack_set.toml` (vi, en, ru, de), đúng quy ước 5.
- **Bản thử:** không có `torch`; có đủ hai `onnxruntime.dll`, `tokenizers` và VC++. Kích thước 2,21 GB, dưới 2,5 GB.
- **Notices:** `unresolved` rỗng; so với 4.0.1 thêm 9 mục, bớt 0. Bản dựng dừng nếu `unresolved` khác rỗng.
- **N4:** 5/5 lần cài đạt, không tái hiện. Smoke giờ từ chối chạy khi đang có Setup khác, và kiểm tệp `unins*.dat` rỗng. Câu chữ cho ghi chú phát hành đã có.
- **Test:** 159 ×3; 2 phép cắn đều bị bắt.
- **Việc cho P-010:**
  - (1) đổi `app_version` sang 5.0.0: notices hiện vẫn ghi 4.0.1;
  - (2) dựng từ cây sạch với `--release`;
  - (3) kiểm ca `ERR_PACK_INVALID` của U-022.

## S-028: PASS
- **Bộ dữ liệu:** 40 clip dài 31–88 s, 256 câu, 216 ranh giới. Phép đo S-020d đạt 98,6 %, trong khoảng của các bộ dev v3.
- **FLORES:** 256/256 câu khớp.
- **Test:** 33 ×3.
- **Lệch plan, chấp nhận:** câu FLORES nằm trong `flores_targets.json`, không nằm trong `answer_key.json`. Agent đúng: hợp đồng không có trường cho chúng (quy ước 4). S-029 đọc tệp này.
- **Giới hạn:** phần test của FLEURS de_de **chỉ có giọng nam** (862/862), nên kết quả kiểm de không đại diện cho giọng nữ. Ghi vào ghi chú phát hành.
