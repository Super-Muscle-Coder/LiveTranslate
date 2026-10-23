# Audit tích hợp đợt 1 (B-001 ∥ E-004)

Ngày: 23/10/2026.

1. **Phạm vi:** hai làn khác layer, không tệp chung. `check_scope.py` chưa chạy được (không có snapshot trước đợt); danh sách tệp đối chiếu bằng tay với hai báo cáo: khớp.
2. **Cả bộ trên cây gộp** (engine sau E-002b + E-004, bench B-001, hợp đồng 1.1.0): engine **529 passed, 7 skipped**; bench **163 passed, 6 skipped**; `check_contract.py` 0 lỗi; test đối chiếu `shared_values.toml` của engine và bench đều xanh với hợp đồng 1.1.0.
3. **Phát hiện F1 (test chập chờn có từ E-003, không do đợt 1):** `tests/capture_audio/test_capture_audio_mic.py::test_48k_blocks_are_resampled_to_exact_chunks` đỏ khoảng 1/3 số lần khi chạy riêng (9/30 trên cây trước E-004; 3/8 lần chạy cả bộ trên cây gộp). Nguyên nhân: test đẩy 40 khối liên tiếp vào hàng đợi `queue_max_blocks = 8` của cấu hình test; luồng nền chưa kịp lấy thì khối bị bỏ — **hành vi đúng của mã** (đếm rơi, `audio_dropped`), test sai vì giả định không rơi. Audit E-003 bỏ sót (3 lần chạy đều may xanh; agent báo 12/12). Giao **E-005** sửa test (đẩy theo lô không vượt hàng đợi và chờ xả, khẳng định đúng 40 khối, 0 rơi), không sửa mã `capture_audio`.
4. **Gói chung:** bốn gói của B-001 nạp được bằng mã của E-004 (VAD + hai mô hình nhận dạng) và CTranslate2 (envit5) — kiểm ở audit B-001 mục 3.
5. **Kết luận tích hợp: Đạt** (F1 là lỗi test cũ, đã giao).
6. **Commit:** `CAC:` B-001 (`bench/`), `CAC:` E-004 (tệp ở mục 2 audit E-004), rồi `OAC:`.
