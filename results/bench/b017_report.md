# B-017: báo cáo (21/11/2026)

**Kết luận:** ba test ghim hợp đồng đã đổi "2.4.0" -> "2.5.0"; mọi test xanh, đúng mốc.

## Trước khi sửa (`bench/tests/contract`, 1 lần; `b017_before.txt`)
3 failed, 90 passed: `test_b008_contract.py::test_the_contract_is_still_2_4_0`, `test_b009_contract.py::test_the_contract_is_still_2_4_0`, `test_b015_contract.py::test_the_contract_is_2_4_0` (đúng ba test dự kiến).

## Sửa
Chỉ giá trị ghim: `CONTRACT_VERSION` ở b008, b009; `api_version == "2.5.0"` ở b015. Docstring và tên hàm còn ghi 2.4.0 (không đổi, ngoài phạm vi "chỉ đổi pin").

## Sau khi sửa
| Bộ | Kết quả x3 | Mốc |
|---|---|---|
| contract + build_pack | 235 passed (x3) | 235 |
| toàn bộ `bench/tests` | 894 passed, 11 skipped (x3) | 894 + 11 |
Tệp: `b017_tests_cb_{1,2,3}.txt`, `b017_tests_full_{1,2,3}.txt`.

## Chưa kiểm
Cây làm việc còn thay đổi của làn khác (engine translate_text, .plans bị xóa) không thuộc phiên này; không chạy test engine.

STATUS: DONE · LAYER: bench · FILES: bench/tests/contract/test_b008_contract.py, test_b009_contract.py, test_b015_contract.py, results/bench/b017_* · UNSOLVED: — · EVIDENCE: before 3 failed/90 passed; after 235 x3, 894+11 skipped x3.
