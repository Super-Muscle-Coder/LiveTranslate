# Plan phiên 023: bench, TRÊN MÁY (B-021: ghim hợp đồng 2.8.0; `test_installed_packs` hết cứng gói v1)

Mã: B-021 (v5, dọn nợ N1, N2) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn B-021 (`.plans/lanes/wave87.toml`, chạy song song với U-022, P-009, S-028).

Căn cứ: `.plans/v5/release_5_0_plan.md` mục 1.

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- `.plans/v5/release_5_0_plan.md`;
- lịch sử phiên bản 2.7.0 và 2.8.0 ở đầu `.contracts/data_schema.yaml`;
- `bench/tests/models/test_installed_packs.py`;
- `bench/configs/shared_values.toml`.

## Việc

0. **Mốc trước khi sửa:** toàn bộ bench một lần, không đặt `LT_PACKS_DIR`. Ghi số passed/failed; các test ghim phiên bản đang đỏ.
1. **N1, ghim hợp đồng:**
   - đổi các test ghim 2.6.0 (`test_b008_contract.py`, `test_b009_contract.py`, `test_b015_contract.py` và mọi chỗ khác tìm được) cùng dòng đầu `shared_values.toml` sang 2.8.0;
   - liệt kê từng chỗ đã đổi;
   - 2.7.0 và 2.8.0 không đổi kiểu nào mà bench dùng. Nếu thấy phải đổi gì khác ngoài số phiên bản thì dừng và báo.
2. **N2, `test_installed_packs.py`:**
   - test lấy danh sách gói mong đợi **từ dữ liệu**: manifest của các gói trong `LT_PACKS_DIR`, hoặc cấu hình bench đã có, thay cho danh sách 4 gói v1 viết cứng;
   - chạy đúng với ba bộ gói: `packs` (v1), `packs_release_v4`, `packs_v5`;
   - thiếu `LT_PACKS_DIR` thì bỏ qua (skip) có lý do, như hiện nay;
   - không nới điều mà test kiểm, chỉ đổi nguồn của danh sách.

### Test

- **Toàn bộ bench ×3, không đặt `LT_PACKS_DIR`.** Mốc: 906 + 11 skipped, cộng hoặc trừ số test đổi.
- **`test_installed_packs.py`:** chạy riêng với từng bộ gói trên, mỗi bộ một lượt, ghi kết quả.
- **Phép cắn:** viết cứng lại một gói không có trong bộ, test phải đỏ.
- **Thứ tự:** test chạy sau lần sửa cuối; log mới, không ghi đè log cũ.

## Giao

`results/bench/b021_report.md`, gồm:
- mốc trước khi sửa;
- các ghim đã đổi;
- cách lấy danh sách gói;
- kết quả với ba bộ gói;
- mtime của tệp sửa cuối và log cuối;
- khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` và `results/bench/b021_*`.
- Không sửa `engine/` hay hợp đồng.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
