# S-019 — dựng dataset_manifest bộ kiểm tra t7 (L2-ARCTIC)

**Kết luận:** xong; hai bộ dữ liệu dựng đủ (400 + 4 đoạn), `validate-dataset` 0 vấn đề (0 `E_`, 0 `W_`), test 5/5 x3 và 2 phép cắn đều bắt được.

## Cách chọn câu
- Cho mỗi người nói (HQTV, PNV, THV, TLV): `random.Random(20261116).sample(sorted(tên_tệp_không_đuôi), 100)` (một bộ sinh số mới cho mỗi người), kết quả sắp xếp lại theo tên. `split` = `test`.
- `validate-dataset` **không bắt buộc** `selection` (kiểm trên bản dựng thử 400 đoạn: `ok`, 0 vấn đề) nên **không chọn câu `selection`**; `selection_per_speaker = 0` trong `config.toml`.
- Suitcase: 4 bản (một mỗi người), clip_id `<người>-suitcase`, `split` `test`.
- Âm thanh chép nguyên (PCM 16 bit, 1 kênh, 44,1 kHz), không đổi tần số.

## Số đoạn và thời lượng
| Bộ | Người nói | Số đoạn | Thời lượng (s) |
|---|---|---|---|
| v4test-l2vi-read | hqtv | 100 | 377,0 |
| | pnv | 100 | 386,3 |
| | thv | 100 | 359,0 |
| | tlv | 100 | 421,6 |
| | tổng | 400 | 1543,9 (3661 từ tham chiếu) |
| v4test-l2vi-suitcase | hqtv / pnv / thv / tlv | 1 mỗi người | 27,6 / 71,2 / 34,4 / 61,5; tổng 194,7 (363 từ) |

## validate-dataset
- read: `{"ok":true,"clip_count":400,"speaker_count":4,"issues":[]}`
- suitcase: `{"ok":true,"clip_count":4,"speaker_count":4,"issues":[]}`

## Ký tự lạ (ngoài `[A-Za-z0-9 '.,?!-]`)
0 ở cả hai bộ; 0 dòng rỗng; 0 xuống dòng bên trong. Số tệp `wav` = số tệp `transcript` = 1132 ở mỗi người.

## Băm
Xem `results/survey/s019_t7_hashes.md` (SHA-256 hai manifest + danh sách clip_id).
- read `efa5ea697b5797d3a890bda4a80e53fd5671bd3ca52f56a826ee540ea1b810c5`
- suitcase `c5c2528b123d9287f7101a523e57de845212b99b090987b9cb0b6ecef1cfb76e`

## Test và phép cắn
`scripts/l2arctic_t7/tests/` (venv `scripts\survey\.venv`): 5 passed, chạy 3 lần. Cắn 1: bỏ `sorted` trong `select_stems` → 1 failed. Cắn 2: bỏ `.strip()` khi đọc chữ → 1 failed. Khôi phục: 5 passed. (Lần chạy đầu có 1 test sai do lỗi đếm của chính test, đã sửa giá trị mong đợi 4→3 vì chuỗi giả có 3 ký tự lạ; không đụng ngưỡng nào.)

## Chưa kiểm
Chưa nghe/so khớp âm thanh với chữ; chưa chạy `bench run` (việc của S5-A); không kiểm tính đúng của nội dung chữ ngoài số đếm; thư mục dựng thử trong scratchpad chưa dọn (ngoài kho).

## Bảo mật
Không in, không trích, không dán chữ của `transcript/`, `annotation/`, `textgrid/`: xác nhận. (Chỉ đọc khóa và kiểu của manifest mẫu v3dev-t1; một lần in thử `c` mẫu v3dev-t1 trước đó gặp lỗi mã hóa và không in được gì từ bộ t7.)

## Checkpoint (giao thức 07)
- Ghi: `scripts/l2arctic_t7/{build_t7.py,config.toml,tests/}`, `results/survey/s019_*`, hai thư mục `v4test-l2vi-read`, `v4test-l2vi-suitcase` ngoài kho.
- Không git add/commit/push; không sửa nguồn, bench, engine, hợp đồng.
