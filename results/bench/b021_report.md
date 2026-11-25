# B-021 report (bench, 25/11/2026, hợp đồng 2.8.0)

## Mốc trước khi sửa
Toàn bộ bench, không đặt `LT_PACKS_DIR`: **3 failed, 903 passed, 11 skipped** (log `b021_tests_baseline.txt`).
Ba test đỏ là ba test ghim phiên bản (`test_b008`, `test_b009`, `test_b015`), kỳ vọng 2.7.0, hợp đồng là 2.8.0.

## N1: ghim đã đổi (2.7.0 -> 2.8.0, chỉ số phiên bản)
- `bench/tests/contract/test_b008_contract.py:14` `CONTRACT_VERSION`
- `bench/tests/contract/test_b009_contract.py:16` `CONTRACT_VERSION`
- `bench/tests/contract/test_b015_contract.py:21` so sánh `api_version`
- `bench/configs/shared_values.toml:18` chú thích "(2.7.0)" thành "(2.8.0)" (nội dung giá trị không đổi)

Plan ghi 2.6.0, thực tế các ghim đang là 2.7.0. Không tìm thấy ghim 2.6.0 nào khác trong test (còn 2.6.0 ở `requirements.txt`: `sacrebleu==2.6.0`, và ở chú thích lịch sử; không liên quan). Không phải đổi gì khác ngoài số phiên bản.

## N2: `test_installed_packs.py`
Danh sách gói lấy từ dữ liệu: mọi thư mục con của `LT_PACKS_DIR` có `manifest.json` (tên thư mục = `pack_id`, kiểm `manifest["pack_id"] == tên thư mục`).
- Kiểm tệp theo bố cục và băm: một ca mỗi gói. Thêm bố cục `onnx_token_classifier` (`model.onnx`, `tokenizer.json`, `config.json`) cho gói punct.
- Kiểm dịch: mọi chiều trong `directions` của gói `ct2_seq2seq` mà `SAMPLES` có câu mẫu. Thêm câu mẫu de/en và ru/en. Tiền tố đọc từ `ct2_options.json` của chính gói như trước.
- Thêm `test_packs_dir_has_at_least_one_pack`. Điều kiện kiểm không nới.
- Thiếu `LT_PACKS_DIR`: danh sách rỗng, mọi ca skip (conftest giữ lý do `models`).

Ba bộ gói là tệp zip, nên tôi giải nén vào thư mục tạm của phiên, đổi tên thư mục thành `pack_id` (như data-root thật), ngoài kho:

| Bộ gói | Kết quả | Log |
|---|---|---|
| `packs` (v1, 4 gói) | 7 passed | `b021_installed_packs.txt` |
| `packs_release_v4` (7 gói) | 12 passed | `b021_installed_packs_release_v4.txt` |
| `packs_v5` (de, de-en, en-de, punct) | 7 passed | `b021_installed_packs_v5.txt` |

Phép cắn: viết cứng thêm `mt-envit5` vào bộ `packs_v5` (bản sao tạm của test, đã xóa): 1 failed, 7 passed (`b021_mutation.txt`).

## Toàn bộ bench x3, không đặt `LT_PACKS_DIR`, sau lần sửa cuối
`906 passed, 8 skipped` ở cả ba lượt (`b021_tests_final_1.txt`, `_2.txt`, `_3.txt`).
Skip 11 -> 8 vì ca `models` thành 3 ca skip (số ca phụ thuộc dữ liệu) thay cho 6 ca cứng.

## mtime
- Tệp sửa cuối: `bench/tests/models/test_installed_packs.py` 15:48:17
- Log cuối: `results/bench/b021_tests_final_3.txt` 15:54:04

## Khối checkpoint
- Chỉ ghi `bench/**` và `results/bench/b021_*`. Không `git add/commit/push`, không worktree, không `pip install`, không ghi đè log.
- Chưa kiểm: chạy riêng với `LT_PACKS_DIR` trỏ thẳng vào data-root cài thật (chỉ kiểm với bản giải nén từ zip).
