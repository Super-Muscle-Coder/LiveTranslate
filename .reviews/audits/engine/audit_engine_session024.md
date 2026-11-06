# Audit E-015 (trên máy) — Orchestrator, 06/11/2026

Kết luận: **Đạt** (các điều kiện 1-3 đã đóng 06/11 15:14: khối checkpoint, lý do 3 test skip = cần cửa sổ desktop/micro thật, N-2 rộng là chủ ý; chạy lại tests\main, assess_machine, web: 887 passed). Sáu việc làm đúng plan; pytest toàn bộ ×3 trên Windows với gói thật: 0 đỏ.

## Đã tự đối chiếu
- Ba tệp `results/engine/e015_pytest_run{1,2,3}.txt` có dòng tổng `2424 passed, 3 skipped` (964/959/952 s), `e015_pytest_status.txt` exit=0 ba lần. Không đặt `PYTHONUTF8`.
- Đọc toàn bộ diff mã: 8 tệp, +89/-11; chỉ ghi trong `engine/**` và `results/engine/e015_*`. Việc 1-3: đổi `direction`→`lanes`, đọc `detail` bằng biểu thức `^decode_ms=(\d+(?:\.\d+)?);lane=(\d+)$`, `print` bằng `ascii()`: chỉ đổi dữ liệu/định dạng, khẳng định giữ nguyên. Việc 4: nguyên nhân gốc đúng và thuyết phục (`capfd.readouterr()` đọc liên tục khi luồng `web-announce` ghi stderr cắt tệp tạm); sửa test bằng sự kiện đồng bộ + chờ luồng kết thúc; 5/40 đỏ trước, 0/100 sau; mã `web` không sai. Việc 5: `GetUserDefaultUILanguage` rồi `LCIDToLocaleName`. Việc 6 (N-2): `assess` giữ hồ sơ cũ khi hiệu chuẩn lại lỗi lạ.

## Điều kiện (1-3 đã đóng; 4 còn mở tới D-2)
1. **Khối checkpoint** chưa ghi ở hai tệp mã sản phẩm đã sửa (`engine/main.py`, `engine/workflows/assess_machine/services.py`; test không cần). Bổ sung (EXPERIENCES + EVIDENCE) trước khi commit.
2. **Lý do 3 test skip** chưa kiểm: liệt kê (`pytest -rs`) và ghi vào báo cáo; xác nhận không phải test cần gói mà bị bỏ qua.
3. **N-2** dùng `except Exception` rộng (có cảnh báo, giữ hồ sơ cũ). Chấp nhận cho lớp lỗi "không đoán trước" nhưng ghi rõ ở báo cáo là cố ý; nếu muốn hẹp hơn thì làm ở phiên sau.
4. **Việc 5 chưa thử trên máy có ngôn ngữ giao diện ≠ ngôn ngữ vùng** (máy bạn đang trùng). Kiểm ở D-2 trên máy ITM; test tiêm giá trị đã khóa phần logic.

## Lỗi của Orchestrator
Plan ghi "không cần `snapshot` nếu cây sạch". Sai: `check_scope.py check` đòi có ảnh chụp sẵn (dòng 198) và so với ảnh cũ, nên báo `ok: false` với các tệp G0 và vùng Orchestrator thay đổi từ trước. Tôi tự kiểm phạm vi bằng `git diff --name-only` + tệp chưa theo dõi: 8 tệp sửa và 5 tệp `e015_*` đều trong `allow`, không tệp nào ngoài làn. Lần sau: chạy `snapshot` khi cây sạch rồi mới mở phiên.

## Còn lại (không làm ở E-015)
Chia luồng hai ASR chồng nhau; bộ nhớ commit đỉnh/working set; test "chồng nhau" mới → G1/E-016.
