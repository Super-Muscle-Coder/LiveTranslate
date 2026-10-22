# Audit — phiên scripts 005 (S-003: công cụ thu dữ liệu thử)

Ngày: 22/10/2026 · Người kiểm: Orchestrator · Căn cứ: `.plans/scripts/session005_plan.md` bản 1.0; báo cáo agent (lời khai); mã trong `scripts/dataset_tools/`.

## 1. Phán quyết

**Đạt có điều kiện.** Mã đúng plan và hợp đồng, test tự chạy lại qua 3/3, các phép cắn đều bị bắt. **Điều kiện (không phải lỗi mã):** micro của máy phát triển chưa được chứng minh thu được tiếng — mọi lần thử của agent cho đỉnh −90 dBFS (MME/DirectSound) và −120 dBFS (WASAPI) khi phòng im lặng. Trước khi thu D-1a, chủ dự án chạy `level-check` **trong lúc nói**; đạt khi đỉnh ≥ −30 dBFS và không cảnh báo vỡ tiếng.

## 2. Tự chạy lại

| Hạng mục | Kết quả |
|---|---|
| Test (`pytest tests`, Python 3.11 sạch, thư viện đúng `requirements.txt`), 3 lần | `27 passed` × 3 (1,10-1,40 s); khớp báo cáo agent (27 × 3 trên Windows) |
| Manifest đúng hợp đồng | Đọc `build_manifest`: đúng 12 khóa `dataset_clip`, 4 khóa `dataset_manifest`; `reference_text`/`reference_translation` null cho im lặng và hiệu chuẩn (đúng chú thích hợp đồng); `split` `none` cho `silence_noise`, `calibration` |
| Chặn thư mục trong kho | `ensure_outside_repo` ở cả ba lệnh ghi (`record`, `record-noise`, `build-manifest`); gốc kho tính đúng (`scripts/dataset_tools` → cha của `scripts`) |
| Chặn người chưa có phiếu | `require_consent` chạy trước khi mở micro; người rút lui và `calibration_ok` kiểm cả khi dựng manifest |
| Phạm vi ghi | 7 tệp mới trong `scripts/dataset_tools/` (+ `.venv/` bị ignore); không đụng thư mục khác |

## 3. Phép cắn bằng sửa mã

| Sửa cố ý | Test bắt? |
|---|---|
| Bỏ kiểm phiếu đồng ý khi thu | Có (3 test) |
| Bỏ chặn thư mục trong kho | Có |
| Thêm trường thừa (`genre`) vào `dataset_clip` | Có (2 test) |
| Gán mọi đoạn vào `selection` | Có |

## 4. Đánh giá

- Quyết định nội bộ chấp nhận: `terminology` và `calibration` là bộ mới chép từ bộ nguồn (tránh ghi đè manifest); thu đủ N giây đếm theo số mẫu; tự tắt QuickEdit khi chạy (chưa kiểm trên console cũ — README vẫn dặn dùng Windows Terminal).
- Khối checkpoint dùng `clause: none` theo tiền lệ của khối `scripts` (ngoài WCA). Giao thức 07 chưa liệt kê giá trị này; ghi nhận, sẽ đề xuất bổ sung bảng "Giá trị mở rộng" khi chủ dự án duyệt thay đổi `.claude/`.
- Không thêm trường ngoài hợp đồng; thông tin phụ (tần số mẫu, thiết bị, cờ duyệt bản dịch) nằm ở tệp kèm `.json` — đúng.

## 5. Bước kế

Chủ dự án: kiểm micro bằng `level-check` khi nói (điều kiện mục 1); commit `CAC:` cho `scripts/dataset_tools/`. Orchestrator: O-5 (kịch bản) để bắt đầu D-1a.
