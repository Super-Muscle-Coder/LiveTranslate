# Plan phiên 034: engine, TRÊN MÁY (E-024 = D-6: lỗi dịch hai chặng trả 422 khi máy tải nặng)

Mã: E-024 (v5, D-6) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.4.0 · Làn E-024 (`.plans/lanes/wave66.toml`).

**Đọc trước:**
- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- `.reviews/audits/cleanup_v4/audit_wave59.md` (mục "Engine full re-run");
- `engine/workflows/translate_text/` (routers, services, adapters);
- `engine/tests/translate_text/test_translate_text_real_models.py`.

## Hiện tượng

Trong lần chạy toàn bộ test engine ngày 20/11 (30 phút, máy chạy liên tục), test `test_two_hops_on_one_pack_load_once_and_log_the_time` nhận `(422, {code: ERR_PACK_INVALID ..., RuntimeError})` thay vì 200. Chạy riêng thì test qua.

`routers.py` chuyển `PackInvalid` thành `422 ERR_PACK_INVALID`. Giả thuyết, **chưa kiểm**: một `RuntimeError` lúc nạp mô hình CTranslate2 khi máy tải nặng bị gói thành `PackInvalid`. Nếu đúng, lỗi tạm thời đang bị báo thành "gói hỏng", và người dùng sẽ mất bản dịch.

## Việc

1. **Tái hiện có kiểm soát.**
   - Chạy test đó lặp lại trong lúc một tiến trình gây tải chạy song song. Tiến trình gây tải là script đặt trong `engine/tests/`, dùng CPU và bộ nhớ, **không đụng tệp của gói**.
   - Thử ba kiểu tải: CPU 100 % mọi nhân; bộ nhớ đầy gần giới hạn; nhiều luồng nạp mô hình cùng lúc.
   - Ghi số lần lỗi trên số lần chạy và **nguyên văn `RuntimeError`**.
2. **Tìm nguyên nhân gốc.** Lần theo từ chỗ phát sinh `RuntimeError`: nạp CT2, đọc tệp gói, khóa mô hình (`translate_model_lock`), giới hạn thời gian. Phân biệt rõ lỗi do gói thật sự hỏng với lỗi tạm thời do tài nguyên.
3. **Sửa nếu là lỗi mã engine**, trong phạm vi hợp đồng 2.4.0:
   - Lỗi tạm thời không được báo thành `ERR_PACK_INVALID`.
   - Dùng mã lỗi **đã có** trong hợp đồng cho điểm giao tiếp này. Nếu không có mã nào phù hợp thì **dừng và báo**, không tự thêm mã lỗi.
   - Nếu cần thử lại khi nạp thì đặt giới hạn số lần thử, ghi log, và để giá trị trong `configs.toml`.
4. **Test.**
   - Một test tái hiện được bằng cách giả lập `RuntimeError` lúc nạp. Phép cắn: bỏ phần sửa thì test này phải đỏ.
   - Chạy toàn bộ `engine/tests/translate_text` 3 lần, có gói thật.
   - Chủ dự án sẽ chạy toàn bộ test engine một lần sau phiên. Mốc: 2600 + 3 skipped.

## Giao

`results/engine/e024_report.md`:
- tỉ lệ tái hiện theo từng kiểu tải;
- nguyên văn lỗi;
- nguyên nhân gốc;
- phần sửa (hoặc lý do không sửa);
- mục **chưa kiểm**.

Kèm khối checkpoint.

## Không làm

- Chỉ ghi `engine/workflows/translate_text/**`, `engine/tests/translate_text/**` và `results/engine/e024_*`.
- Không sửa Main, `requirements` hay hợp đồng.
- Không `git add/commit/push`, không `git worktree`, không kill tiến trình theo tên.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Nguyên nhân nằm ngoài `translate_text`, ví dụ ở `manage_packs`.
- Cần một mã lỗi hoặc một trường mà hợp đồng chưa có.
