# Báo cáo E-014c (engine, CLOUD): test dừng đồng thời xác định

Ngày 05/11/2026 · nhánh `cloud/e014c` · Linux, Python 3.13.18 (không phải 3.11) · không có số đo hiệu năng.

## 1. Tái hiện (trước khi sửa)
Test: `engine/tests/translate_live/test_translate_live_lanes.py::test_two_concurrent_stops_return_the_same_summary_and_close_each_lane_once`.
Lặp trong một tiến trình (gọi thẳng hàm test), luồng thứ hai khởi động trễ bằng lớp con `threading.Thread`:

| Điều kiện | Lần chạy | Đỏ |
|---|---|---|
| Không trễ | 200 | **6 (3%)** |
| Luồng thứ hai trễ 30 ms | 100 | **100 (100%)** |

Dò riêng một lần: lần dừng thứ nhất trả 200 + bản tóm tắt; lần thứ hai (trễ 50 ms) trả `404 ERR_NOT_FOUND "no such session"`.

## 2. Phán đoán: LỖI TEST, không phải lỗi mã
- Hợp đồng (`api_contract.yaml`, `stop_session`): đầu ra chỉ `200 session_summary`, `400 ERR_VALIDATION`, `404 ERR_NOT_FOUND`. Không có điều khoản nào buộc lần dừng sau khi phiên đã đóng phải nhận lại bản tóm tắt; 404 là mã của "không có phiên".
- Mã (`services.py`, `TranslateLiveService.stop`): trong lúc lần đầu đang xả, `_current` vẫn là phiên đó, lần hai vào `_stop` và chờ `stop_lock` rồi trả **cùng** `session.summary`. Sau khi lần đầu xong, `_last_summary` được trao cho lần đầu rồi bị xóa (tiêu thụ một lần) nên lần đến sau nhận 404. Vậy 404 chỉ xảy ra **sau** khi lần đầu đã xong; trong khoảng đang xả mã đúng.
- Nguyên nhân đỏ: bộ giả dừng tức thì nên đôi khi lần dừng thứ nhất xong hẳn trước khi luồng thứ hai chạy: hai lệnh không chồng nhau. Không sửa mã sản phẩm (làn không có quyền ghi `engine/workflows/**`, và cũng không cần).

## 3. Sửa (chỉ test; khẳng định giữ nguyên)
Cổng đồng bộ bằng `threading.Event`:
- `stop_capture` giả (trong `stop_lock` của lần dừng thứ nhất) chờ `second_inside`;
- `service._stop` được bọc để đếm; khi lần gọi thứ hai vào `_stop` (đã chụp phiên, sắp chờ khóa) thì đặt `second_inside`; rồi mới mở cổng;
- thêm một khẳng định về chính cổng (`gate_opened == [True]`) để nếu lần hai không bao giờ vào thì test báo rõ thay vì treo hay xanh giả;
- các khẳng định gốc (hai kết quả 200, cùng bản tóm tắt, `end_recognition`/`end_translation` mỗi làn một lần, `session_stopped` một lần) **không đổi**.

Diff: `engine/tests/translate_live/test_translate_live_lanes.py`, +27 dòng, không xóa dòng nào. Không thêm khối checkpoint vào tệp test (khối chỉ có ở tệp sản phẩm; các tệp test hiện không có).

## 4. Kết quả sau khi sửa
| Điều kiện | Lần chạy | Đỏ |
|---|---|---|
| Không trễ | 200 | **0** |
| Luồng thứ hai trễ 30 ms | 100 | **0** |
| Luồng thứ hai trễ 200 ms | 50 | **0** |
| `test_translate_live_lanes.py` | 47 test | 47 passed |
| Toàn bộ `engine/tests` (tiền cảnh, 1 lần) | 2415 | **2367 passed, 48 skipped, 0 đỏ** (73,9 s) |

## 5. Phép cắn
| Phép | Kết quả |
|---|---|
| Sửa `TranslateLiveService.stop`: nếu `session.state == STATE_STOPPING` thì `raise SessionNotFound` (lần hai nhận 404 khi lần đầu đang xả) | test **đỏ 4/4 lần** (1 + 3 lần lặp), mỗi lần ~10 s do cổng hết hạn; đã **khôi phục** `services.py` (`git status` chỉ còn tệp test, `grep BITE` = 0) |

Test cũ trước khi sửa **không** bắt được phép cắn này một cách ổn định (đỏ hay xanh tùy thời gian); bản mới bắt 100%.

## 6. Phạm vi ghi
`git diff --name-only origin/master...HEAD` chỉ gồm `engine/tests/translate_live/test_translate_live_lanes.py` và `results/engine/e014c_report.md`; cả hai nằm trong `allow` của làn E-014c.

## 7. Chưa kiểm
- Chưa chạy trên Windows/Python 3.11 (cloud là Linux/Python 3.13); chủ dự án chạy lại ×200 trên Windows trước khi commit `CAC:` chính thức.
- Vòng ×200 chạy trong một tiến trình (gọi hàm test trực tiếp), không phải 200 lần gọi `pytest` riêng.
- Test giờ dựa vào `service._stop` (thành viên riêng) để biết lần dừng thứ hai đã vào; nếu đổi tên `_stop` thì test báo ngay (AttributeError) chứ không xanh giả.
- Hành vi "dừng sau khi phiên đã đóng trả 404" là theo mã hiện tại, hợp đồng không nói rõ; nếu chủ dự án muốn lần dừng trễ nhận lại bản tóm tắt thì là thay đổi hợp đồng, ngoài làn này.
