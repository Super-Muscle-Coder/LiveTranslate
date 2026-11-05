# Plan phiên B-007 (bench, CLOUD): đồng bộ `shared_values.toml` với hợp đồng 2.0.0

Soạn: Orchestrator, 05/11/2026 · ~30-60 phút · nhánh `cloud/b007` · làn B-007 (`.plans/lanes/wave26c.toml`). **Credits hết hạn 14:59 (GMT+7) 05/11: commit + push ngay khi xong từng bước.**

## Vấn đề
`bench/tests/contract/test_build_pack_contract.py::test_shared_values_toml_matches_contract_verbatim` đỏ (cả cloud lẫn Windows, đã đỏ từ trước B-006). `bench/configs/shared_values.toml` lần cuối sửa ở hợp đồng 1.2.0; hợp đồng 2.0.0 thêm vào `shared_values` (ít nhất): giá trị `max_lanes` và tên sự kiện nhật ký `lane_switched` trong `log_event_names` (có thể còn khác). Quy ước: tệp là bản sao **đúng nguyên văn** của `shared_values` hợp đồng.

## Việc
1. Chạy test trên, đọc chênh lệch bằng `-vv`; đối chiếu `shared_values` trong `.contracts/data_schema.yaml`. Liệt kê MỌI khóa lệch (không chỉ hai khóa ở trên).
2. Sửa `bench/configs/shared_values.toml` cho khớp nguyên văn hợp đồng (kiểu, thứ tự danh sách như hợp đồng). **Không sửa test, không sửa hợp đồng.**
3. Tìm các bản sao/cache khác của `shared_values` hay `log_event_names` trong `bench/` hiện đang lệch với 2.0.0 (grep `session_start`, `clock_offset_estimated`, `max_lanes`); sửa nếu thuộc `bench/configs/**`; nếu nằm ngoài làn thì chỉ liệt kê trong báo cáo.
4. Chạy `bench/tests` + `scripts/log_tools/tests` (nếu thiếu playwright thì bỏ qua các tệp đó, nêu rõ); so sánh danh sách lỗi trước/sau: test trên phải xanh, không test nào khác đổi trạng thái.
5. Phép cắn: bỏ lại `lane_switched` khỏi tệp → test đỏ; khôi phục.
6. Báo cáo ngắn `results/bench/b007_report.md`: khóa lệch tìm thấy, diff, kết quả trước/sau, bản sao ngoài làn nếu có, chưa kiểm.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ packaging/ scripts/`, test, `results/` cũ. Không thêm thư viện. Dừng và báo nếu hợp đồng và tệp lệch kiểu mà không rõ cách khớp nguyên văn.
