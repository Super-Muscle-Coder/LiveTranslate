# Audit phiên engine 016 (E-010: chế độ `desktop`)

Ngày: 31/10/2026 · Người audit: Orchestrator · Đối tượng: báo cáo agent E-010 (đợt 15) · Hợp đồng 1.2.0 (không đổi)

**Kết luận: Đạt có điều kiện.** Chế độ `desktop` chạy thật và tắt êm; một điều kiện (C1) cho đợt 16, một phát hiện thấp (F2). Việc 4 (khóa điều hướng) agent dừng đúng quy định, quyết định ở mục 4.

## 1. Phạm vi

`git status` (24 tệp của làn E-010 gồm `engine/cross_cutting/{desktop_shell,native_dialogs,safe_io.py}`, `launcher.py`, `main.py`, `engine.toml`, `requirements.txt`, test, `results/engine/e010_*`). Các tệp `packaging/**` và `results/packaging/p001b_*` thuộc làn P-001b (chưa audit). Không thấy ghi vào `ui/`, `.contracts/`, `bench/`.

## 2. Tự chạy lại (sandbox Linux, Python 3.11, bản trích 31/10 19:27, md5 tgz `f04e9752…`)

| Phép | Kết quả |
|---|---|
| `engine/tests` toàn bộ | 2111 passed, 42 skipped (agent trên Windows: 2116 passed, 37 skipped; tổng 2153 hai nơi; 5 test chỉ Windows bị bỏ qua ở Linux) |
| `tests/desktop` + `tests/native_dialogs` + `tests/main` | 145 passed, 2 skipped |
| Phép cắn của tôi (9) | Cả 9 bị bắt: M1 bỏ khóa một bản chạy; M2 bỏ lùi về web; M3 không dừng phiên khi đóng; M4 mã thoát bỏ qua lỗi; M5 không làm sạch tên lưu; M6 `target` bất kỳ mở được; M7 lộ thuộc tính công khai trên cầu nối; M8 lộ nội dung lỗi; M9 canh máy chủ không đóng cửa sổ |
| Chạy thật `--mode desktop` | **Không chạy lại được ở sandbox** (không Windows/WebView2). Đọc mã test `tests/e2e/test_e2e_desktop.py`: là test thật (tiến trình con, `EnumWindows` tìm tiêu đề, `GET /` 200, `/settings` 401, `WM_CLOSE` thoát 0, không tiến trình mồ côi, dữ liệu WebView2 trong `data_root`, `LOCALAPPDATA` mồi nguyên). Số của agent là lời khai cho tới khi chủ dự án chạy (mục 5) |

## 3. Đối chiếu plan

Việc 1-3, 5-8 đạt: Main nối dây mỏng, máy chủ luồng nền và cửa sổ luồng chính; đóng cửa sổ → tắt êm → dừng phiên → thoát 0; máy chủ chết → thoát mã 10; mutex theo băm `data_root` (mã 11), lùi về `web` khi thiếu WebView2 hoặc lỗi trước khi cửa sổ hiện, không lùi sau khi đã hiện; `safe_io` an toàn khi `stdout/stderr` là `None`; cầu nối đúng ba phương thức công khai, trạng thái ở thuộc tính gạch dưới; thư viện ghim (`pywebview==6.2.1` + 4 gói), giấy phép BSD/MIT, venv không `torch`/`nvidia*`/`whisper`. Dữ liệu WebView2 nằm trong `data_root` và bị phép cắn thứ 15 bắt (agent tự thêm assert sau khi một mutant sống sót, đúng tinh thần).

Hai test cũ bị sửa vì tiền đề hết hiệu lực (`test_desktop_mode_not_available`, `test_decoy_local_appdata_untouched`): tôi đọc cả hai, thay đổi có lý do ghi trong checkpoint, hành vi được bảo vệ vẫn giữ. Không vi phạm điều cấm 11.

## 4. Quyết định về Việc 4 (khóa điều hướng)

pywebview 6.2.1 không có móc hủy điều hướng và nạp cầu nối vào mọi trang trong cửa sổ. Agent dừng đúng "Dừng và báo", làm phần cho phép được (`debug=False`, `OPEN_EXTERNAL_LINKS_IN_BROWSER=True`), không tự chế cách vòng. Đánh giá rủi ro thật:

- Ba lối vào cầu nối đều cần người dùng thao tác hộp thoại hệ điều hành và chỉ trả **chuỗi đường dẫn** (không đọc nội dung tệp), hoặc mở trang cài đặt micro cố định. Trang lạ không đọc được tệp nào.
- API engine vẫn được token/Host/Origin bảo vệ (quy ước 13); trang lạ trong cửa sổ không gọi được engine.
- Điều hướng cùng cửa sổ ra nguồn lạ chỉ xảy ra khi giao diện của ta có liên kết không `target` hoặc có lỗ chèn mã; giao diện hiện hiển thị chữ qua React (thoát ký tự).

**Quyết định (C1):** chấp nhận rủi ro dư thấp, và thêm **một lớp phòng thủ rẻ trong cầu nối**: mỗi phương thức kiểm `window.get_current_url()` có cùng nguồn (`http://127.0.0.1:<cổng>`) với máy chủ của chính engine, ngược lại trả lỗi định dạng và không mở gì. Không móc WebView2 qua pythonnet. Làm trong đợt 16 (Việc A của plan 017), trước khi bộ cài phát cho người dùng lạ.

## 5. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| C1 | Điều kiện | Cầu nối chưa kiểm nguồn của cửa sổ (mục 4) | Việc A, plan 017 (đợt 16); chặn P-002 phát hành |
| F2 | Thấp | Cầu nối trả `ERR_VALIDATION` khi `target`/`suggested_name` sai; hợp đồng khai cho ba lối vào này chỉ 200/500 (400 không nằm trong nhãn ngầm định: ngầm định chỉ 401 và 500). Agent ghi nhầm "nhãn 400 ngầm định" | Giữ nguyên; thêm khai 400 cho ba lối vào vào gói hợp đồng 1.2.1/1.3.0 (U-006). Giao diện không bao giờ gửi giá trị sai nên không lộ ra người dùng |
| F3 | Thấp | Bản chạy thứ hai: Main đã tạo `data_root`, thư mục log và một tệp nhật ký phiên rỗng (và có thể dọn nhật ký cũ theo hạn dung lượng) trước khi mutex chặn | Chấp nhận. Không xóa nhật ký của phiên đang chạy (tệp mới nhất). Ghi để biết |
| F4 | Thông tin | Test e2e thật chỉ kiểm cửa sổ hiện và máy chủ trả trang; không kiểm giao diện vẽ ra đúng | Chủ dự án nhìn bằng mắt (mục 6) |

## 6. Chủ dự án chạy (5 phút, không dùng `data_root` mặc định để khỏi đụng ứng dụng đang dùng)

```
cd /d E:\LiveTranslate
```

```
set LT_DESKTOP_E2E=1
```

```
engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_desktop.py -q
```
Mở cửa sổ ~15 giây, kỳ vọng `1 passed`.

```
engine\.venv\Scripts\python engine\main.py --mode desktop --data-root E:\lt_desk_test
```
Nhìn giao diện, thử một phiên ngắn, đóng cửa sổ bằng nút X (kỳ vọng cmd quay lại dấu nhắc, mã thoát 0: `echo %ERRORLEVEL%`). Mở lần hai khi lần một còn chạy: kỳ vọng hộp thông báo "đang chạy", mã 11.

## 7. Chưa kiểm (ghi trung thực)

Giao diện vẽ đúng bằng mắt; hộp thoại chọn tệp/"Lưu thành"/mở cài đặt micro thật (cần U-005 để giao diện gọi); Windows 10; máy chưa cài WebView2 (lối lùi chỉ qua cổng giả); bản đóng băng `.exe` cửa sổ (P-002); DPI cao, nhiều màn hình.

## 8. Việc kế tiếp

C1 vào plan 017 (Việc A). U-005 và P-002 dùng cầu nối hiện có (tên và hình dạng không đổi). Roadmap: E-010 xong, audit Đạt có điều kiện.

## 9. Xác nhận của chủ dự án (31/10 19:42, bổ sung sau audit)

Chủ dự án tự chạy trên Windows: test chạy thật `test_e2e_desktop.py` **1 passed (14,72 s)**; `unittest` của P-001b **55 tests OK**; `--mode desktop --data-root E:\lt_desk_test`: giao diện hiện thật, mượt, thoát mã 0; AVG và RAV không cảnh báo. Mở phiên chưa được vì máy thử chưa có gói ngôn ngữ (đúng dự kiến; bộ cài P-002 sẽ giải quyết). Lần chạy này in 4 dòng `calibration clip ... skipped: no pack route` ra cmd khi chưa có gói: vô hại, nhưng ở bản không console sẽ không thấy. Số của agent (F4 và mục 2) nay đã có xác nhận độc lập trên Windows cho e2e; "nhìn giao diện bằng mắt" đã làm; còn lại mục 7.
