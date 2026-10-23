# Audit tích hợp đợt 3 — E-006 ∥ B-003

Ngày: 23/10/2026. Người audit: Orchestrator.

## 1. Kết luận: **Đạt**
Hai làn không chạm tệp của nhau; cây gộp xanh; chuỗi bench → engine thật chạy được lần đầu.

## 2. Phạm vi
- E-006 chỉ ghi `engine/` (danh sách ở audit E-006 mục 2); B-003 chỉ ghi `bench/`. Không bên nào sửa venv hay `requirements` của bên kia; COMET ở venv thứ ba (`bench\comet\.venv`).
- `engine/engine.pyproj` không đổi; không `git add` tệp này.

## 3. Bằng chứng (cây gộp `w3`: đợt 1-2 + E-006 + B-003 + `.contracts` 1.1.0)
- Engine **875 passed, 17 skipped ×3**; bench **503 passed, 11 skipped ×3** (Linux 2 nhân).
- `check_contract.py .contracts`: 0 lỗi.
- Chuỗi thật `bench run` (gọi `engine replay --mode cli` qua tiến trình con) → `bench summarize`: mã thoát 0 cả hai; số chấm khớp tính tay (audit B-003 mục 3.2). Lần đầu engine và bench nói chuyện qua ranh giới thật.
- Lỗi lộ ra ở ranh giới: `engine_version` (audit B-003 F1). Đúng loại lỗi mà chỉ test tích hợp bắt được: hai bên đều xanh với giả định riêng.

## 4. Bài học
Plan ghi một giá trị "lấy từ" trường của layer khác thì phải trích **định dạng** của trường đó, không chỉ tên. Áp dụng cho plan E-007 (giao diện đọc `session_start.detail`? — không; giao diện chỉ đọc kiểu trong hợp đồng).

## 5. Mở cho đợt kế
- Đợt 4: S-002 ∥ P-000 (khi D-1a có manifest). P-000 giờ có `engine replay` để đóng gói thử.
- E-007 (chế độ `web`) mở được ngay sau commit đợt 3, không phụ thuộc D-1a; có thể chạy song song với đợt 4 vì chỉ ghi `engine/`.
- Bench: phiên sửa nhỏ (Việc 0b: F1-F3 của audit B-003) gộp vào phiên bench kế tiếp (B-004, chặng 2) hoặc làm riêng nếu đo bench thật trên `ds-clean` đến trước.
