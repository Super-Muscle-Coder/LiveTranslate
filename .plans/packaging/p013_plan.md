# Plan P-013: packaging, TRÊN MÁY (dọn nợ packaging; không dựng)

Mã: P-013 (v5, đợt 96) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn P-013 (`.plans/lanes/wave96.toml`).

**Không dựng bộ cài**, vì việc đó thuộc P-014 ở đợt 98. Không chạy test engine, không mở app đã cài. Áp dụng toàn bộ `.plans/v5/cleanup_policy_v5.md`. Phiên này xử lý D10–D13 trong `.plans/v5/debt_5_0_final.md`.

## Đọc trước

- `CLAUDE.md`
- `.plans/v5/cleanup_policy_v5.md`
- `.plans/v5/debt_5_0_final.md`
- skill `wca-implementation`, mục checkpoint (07)
- `results/packaging/p011_report.md`, `p012_report.md`

## Mốc

164 OK, không bỏ qua test nào, khi máy không có bản Live Translate cài thật. Trước khi chạy, xác nhận trong Settings → Apps là máy không còn bản cài nào. Nếu còn thì 12 test `test_iss_data_root` sẽ bỏ qua; khi đó dừng và báo, **không tự gỡ**.

## Việc

1. **D10: khối checkpoint cho 7 tệp.**
   - Danh sách: `assemble_packs.py`, `notices_diff.py`, `p010_app_smoke.py`, `p010_upgrade_check.py`, `tests/test_p009.py`, `spikes/p008/probe.py`, `spikes/p008/probe.spec`.
   - Khối theo đúng khuôn `test_icon.py` (P-011). Nội dung lấy từ báo cáo P-008, P-009, P-010, P-012; mỗi `EVIDENCE` trỏ tới tệp có thật.
   - Riêng `probe.spec` là tệp spec của PyInstaller: dùng chú thích `#`, và giữ cho nó vẫn chạy được.
2. **D11:** thoát chuỗi `\L` ở `assemble_packs.py:3`. Sau đó chạy `py -3.11 -W error::SyntaxWarning -m py_compile` trên **mọi** tệp `.py` trong `packaging/` và ghi kết quả: không tệp nào được còn cảnh báo.
3. **D12: tham số tiền tố cho tệp kết quả.**
   - Thêm `--prefix` vào `p010_app_smoke.py` và `p010_upgrade_check.py`, mặc định `p010`, để lệnh cũ cho đúng tên tệp cũ. Không đổi tên script, vì báo cáo cũ trỏ tới tên này.
   - Thêm test cho hai việc: mặc định vẫn ra tên cũ, và `--prefix p014` ra tên mới. Test không chạy app, không cài gì.
   - Ghi cách dùng vào docstring của từng script.
4. **D13:** đối chiếu `requirements-build.txt` với các import thật trong `packaging/`. **Chỉ báo cáo**, không sửa.
5. **Kiểm cuối ×3:** `py -3.11 -m unittest discover -s packaging\tests` ba lần sau lần sửa cuối, log ở `results/packaging/p013_unittest_*`. Kỳ vọng 164 cộng số test mới, OK, không có test nào bị bỏ qua.

## Giao

`results/packaging/p013_report.md`, gồm:
- việc đã làm cho D10–D13;
- kết quả `py_compile -W error`;
- số test;
- log và mtime;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `packaging/**` và `results/packaging/p013_*`.
- Không dựng, không cài, không gỡ.
- Không xóa `spikes/`.
- Không `git add/commit/push`; không ghi đè log.

## Dừng và báo khi

- Máy còn bản Live Translate đang cài.
- Có phát hiện thuộc K7 hoặc K8.
