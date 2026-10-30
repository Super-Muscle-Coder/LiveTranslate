# Audit E-009e (session 014) — `process_qos`

Ngày: 30/10/2026. Người audit: Orchestrator. Phạm vi: `engine/cross_cutting/process_qos.py`, `engine/configs/engine.toml` ([process_qos]), `engine/main.py` (gọi một lần), `engine/tests/process_qos/` (27 test), `engine/README_dev.md`.

## 1. Kết luận

**Đạt có điều kiện.** Code đúng thiết kế plan 014 và đúng bằng chứng của chủ dự án (StateMask 0, ControlMask 1, Version 1, class 4). Điều kiện: **Việc 3 (thử tay trên máy thật) chưa làm**, nên chưa được ghi "đã sửa lỗi đo bị che cửa sổ". Điều kiện đóng khi phiếu 8 lượt đạt (mục 5).

## 2. Tôi tự chạy lại (không dựa báo cáo agent)

| Việc | Kết quả |
|---|---|
| `tests/process_qos` trên Linux (sandbox, cây `git archive` + tệp lane) | 26 qua, 1 hỏng: `test_parent_with_same_image_gets_both_applied_case_insensitively` |
| 12 đột biến của tôi | 12/12 bị test bắt |
| Đọc code từng dòng | Khớp plan; không import từ `tests/`; không ghi dữ liệu người dùng |

12 đột biến: so sánh ảnh cha luôn đúng; bỏ đọc lại xác minh; áp lên cha dù cờ tắt; ControlMask 0x2; Version 2; class 5; cho khóa lạ; nới kiểm bool; bỏ `except`; lộ nội dung ngoại lệ ra stderr; bỏ qua `enabled`; Main không gọi `process_qos`.

Lời khai của agent (2056 qua ×3, e2e 20/21) là lời khai; tôi không chạy lại được toàn bộ trên Linux (không có Windows, thiếu hợp đồng trong cây sandbox cho `tests/contract`). Chủ dự án chạy lại khi commit.

## 3. Phát hiện

- **F1 (thấp) — test phụ thuộc nền Windows.** `..._case_insensitively` dùng `os.path.normcase`, trên Linux không hạ chữ thường nên hỏng. Mã sản phẩm đúng trên Windows (máy mục tiêu); test cần dùng `ntpath` hoặc `skipif(sys.platform != "win32")`. Không nới ngưỡng, chỉ làm test di động.
- **F2 (trung bình) — e2e quá hạn cũ.** `engine/tests/e2e/test_e2e_web.py:192` `CALIBRATION_TIMEOUT_S = 120` (chú thích "~25 s") đã lỗi thời: `POST /machine/assess` hiện ~80 s, tới ~105 s khi chậm. Đây là 1/21 e2e hỏng, không do E-009e. Cần nâng (đề xuất 300) và sửa chú thích; đây là sửa hằng số chờ, không phải nới ngưỡng Bảng 7.2.
- **F3 (thông tin) — chưa biết có cần `apply_to_parent`.** Mặc định `false`. Chỉ bật (một dòng `engine.toml`) nếu phiếu 8 lượt không đạt. Mã đã có sẵn và chỉ chạm cha khi ảnh cha bằng `sys.executable`.
- **F4 (thông tin) — bằng chứng E-009c L1 vẫn vô hiệu** (áp lên bộ chuyển tiếp venv); đã ghi ở audit session013.

## 4. Điểm tốt đáng ghi

- `from_values` từ chối thiếu mục, thiếu khóa, khóa lạ, sai kiểu (đúng "hợp đồng không có trường tùy chọn").
- Lỗi API chỉ thành một dòng stderr, không ném; nền không phải Windows không chạm ctypes.
- Main gọi đúng một lần, trước Router và các luồng nặng; không phụ thuộc pywebview (quy ước 14).

## 5. Điều kiện đóng — phiếu thử tay (Việc 3)

Chạy engine **bình thường**, không `apply_m1.py`. 8 lượt `POST /machine/assess`: 2 lượt hai cửa sổ cạnh nhau, 3 lượt Edge che cmd, 3 lượt Notepad che cmd.
Đạt khi: cả 8 lượt `recommended` (hoặc không thấp hơn mức của lượt cạnh nhau); trung vị `decode` en của lượt bị che ≤ 1,5× lượt cạnh nhau; không lượt nào có trung vị `decode` ≥ 1000 ms.
Không đạt → giai đoạn 2: `apply_to_parent = true`. Vẫn không đạt → Orchestrator soạn M2/M3.

## 6. Việc chuyển phiên sau

1. Nâng `CALIBRATION_TIMEOUT_S` (F2) và làm test F1 di động; chạy lại e2e.
2. Sau khi phiếu đạt: cập nhật `CLAUDE.md` §7 và roadmap; E-010/P-001 kiểm `process_qos` từ `engine.exe` (`sys.frozen`).
3. B-005: lặp assess nhiều giờ, xem lại số lượt hiệu chuẩn.

## 7. Cập nhật 30/10 21:45 — phiếu thử tay Việc 3: ĐẠT

Chủ dự án chạy 8 lượt trên engine khởi động bình thường (không `apply_m1.py`): lượt 1-2 hai cửa sổ cạnh nhau; lượt 3-5 Edge che cmd; lượt 6-8 Notepad che cmd. Log `engine-20261030T140451Z-32720.jsonl`, tôi tự đọc lại.

- Cả 8 lượt `recommended`; thời gian chốt câu 820-867 ms (trước đó khi bị che: below_minimum).
- Trung vị `decode` en của 24 phiên đo: 281-313 ms ở mọi lượt, kể cả bị che. Không phiên nào ≥ 1000 ms. Tỷ lệ bị che / cạnh nhau ≈ 1,0 (≤ 1,5).
- vi: trung vị 32-47 ms.

Điều kiện Việc 3 **đóng**. `apply_to_parent` giữ `false`, không cần giai đoạn 2. Còn lại: F1, F2 (agent vá test) và kiểm lại từ `engine.exe` khi đóng gói.
Kết luận sau cập nhật: **Đạt** (F1/F2 là việc vá test).
