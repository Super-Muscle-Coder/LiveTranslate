# Plan phiên 027: bench, TRÊN MÁY (B-024: dọn nợ bench còn lại)

Mã: B-024 (v5, đợt 96) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn B-024 (`.plans/lanes/wave96.toml`).

**Không cần máy yên.** Không chạy test engine, không mở app đã cài. Mọi quy tắc trong `.plans/v5/cleanup_policy_v5.md` áp dụng. Phiên xử lý D6–D9 trong `.plans/v5/debt_5_0_final.md`.

## Đọc trước

- `CLAUDE.md`
- `.plans/v5/cleanup_policy_v5.md`
- `.plans/v5/debt_5_0_final.md`
- skill `wca-implementation`, mục checkpoint (07)
- `results/bench/b023_report.md`, `b015_report.md`, `b022_report.md`, `b022b_report.md`, `b021_report.md`

## Mốc

906 passed + 8 skipped (chủ dự án chạy lại lúc 13:57, 27/11; không đặt `LT_PACKS_DIR`). Có thể chạy lại một lần để xác nhận, mất khoảng 1 phút.

## Việc

1. **D6: checkpoint cho `workflows/score_longform/services.py`.**
   - Đặt khối ở đầu tệp, đúng khuôn của 7 workflow kia: `workflow`, `clause`, `component`, `last_updated_*`, `EXPERIENCES`, `UNSOLVED_PROBLEMS`, `EVIDENCE`, `NOTES`.
   - Nội dung chỉ lấy từ B-015, B-022, B-022b: điểm giao tiếp `longform-score`, các kiểu `longform_*` theo hợp đồng 2.8.0, rào chặn chấm trên bộ kiểm tra, các bài học đã ghi.
   - Mỗi mục `EVIDENCE` phải trỏ tới tệp `results/...` có thật. Kiểm từng đường dẫn bằng `Test-Path`.
2. **D7: README** thêm mục `longform-score`: dùng để làm gì, lệnh, đầu vào và đầu ra, biến môi trường, rào chặn bộ kiểm tra.
3. **D8: `tests/models/test_installed_packs.py`.**
   - Khi `LT_PACKS_DIR` không đặt, hoặc trỏ tới thư mục không tồn tại, các test tham số hóa phải bỏ qua với lý do rõ (ví dụ `"đặt LT_PACKS_DIR=<thư mục gói> để chạy"`), thay vì "got empty parameter set".
   - Khi có biến thì hành vi phải giữ nguyên. Xác nhận bằng cách chạy riêng thư mục `bench\tests\models` với `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all`. Kỳ vọng như I-001: 18 passed, hoặc nhiều hơn nếu bộ gói có thêm; ghi số đúng.
   - **Phép cắn:** tạm đặt biến trỏ tới một thư mục rỗng: test đầu `test_packs_dir_has_at_least_one_pack` phải đỏ. Rồi trả lại như cũ.
   - Sửa lời khai sai "cứng 4 gói v1" của B-023 bằng một dòng trong báo cáo mới. Không sửa báo cáo cũ.
4. **D9: import thừa trong test và checkpoint 8 workflow.**
   - Quét import thừa trong `bench/tests` bằng script AST như B-023, rồi xóa những import chắc chắn thừa.
   - Đọc khối checkpoint của 8 workflow cùng `main.py`, đối chiếu với hợp đồng 2.8.0 và các báo cáo gần nhất. Chỉ sửa câu sai sự thật.
5. **Kiểm cuối ×3:**
   - `bench\.venv\Scripts\python -m pytest bench\tests -q -rs -p no:cacheprovider`, chạy 3 lần sau lần sửa cuối;
   - cộng một lần chạy `bench\tests\models` có `LT_PACKS_DIR`.

   Log ở `results/bench/b024_*`.

## Giao

`results/bench/b024_report.md`, gồm:
- D6–D9: đã làm gì, ở tệp nào;
- phép cắn của D8;
- số test (906 + 8, với lý do bỏ qua mới);
- log và mtime;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` và `results/bench/b024_*`.
- Không đổi tên test `*2_4_0`.
- Không xóa test.
- Không đụng `orders/`.
- Không `pip install`.
- Không `git add`, `commit` hay `push`. Không ghi đè log.

## Dừng và báo khi

- Gặp phát hiện thuộc K7 hoặc K8.
- Có test đổi kết quả khi đang đặt `LT_PACKS_DIR`.
