# Audit P-000 — dựng thử PyInstaller

Orchestrator · 30/10/2026 · Plan: `.plans/packaging/p000_plan.md` (+ bổ sung 30/10) · Đợt 9

**Kết luận: Đạt** (phiên dò đường: mục tiêu là biết được, và đã biết đủ cho P-001).

## 1. Cách audit

Đọc `p000_report.md`, `p000_facts.json`; đối chiếu các khẳng định về đường dẫn với mã engine (cây audit đợt 8, `main.py` và `cross_cutting/web_server/app.py` không đổi trong E-009c). Không dựng lại trên Windows: mọi số chạy là lời khai.

## 2. Đối chiếu với mã

| Khẳng định của agent | Mã | Kết quả |
|---|---|---|
| `ENGINE_DIR = Path(__file__).resolve().parent`, `REPO_ROOT = ENGINE_DIR.parent` | `main.py` dòng 170, 175 | đúng |
| Giao diện tìm ở `REPO_ROOT / "ui/dist"`, nên trong bản dựng là `dist\engine\ui\dist` | `engine.toml` `ui_dist_dir = "ui/dist"`, `WebConfig.from_values(…, REPO_ROOT, …)` | đúng |
| `GET /` có `X-LT-Token` trả 404, chưa rõ có chủ ý | `app.py` dòng 66: GET ngoài bảng mang token là lời gọi API → 404, không mang token là điều hướng → trang tĩnh | **có chủ ý** (E-007a), không phải lỗi. Đóng |
| Cảnh báo `tzdata` | mã engine không có `zoneinfo`/`tzdata` | vô hại (do thư viện tùy chọn). Đóng |

## 3. Phát hiện cho P-001 / E-010

| # | Mức | Nội dung |
|---|---|---|
| P1 | Quan trọng | Đường dẫn dựa vào việc PyInstaller 6 giả lập `__file__` về `_internal`. E-010: Main nhận biết `sys.frozen`, nêu rõ thư mục cấu hình và thư mục giao diện; ghim PyInstaller 6.22.3 |
| P2 | Quan trọng | Bộ cài phải đặt `ui\dist` ở `<thư mục cài>\ui\dist` (cạnh `engine.exe`), không trong `_internal`. Quyết định chốt ở plan P-001 |
| P3 | Vừa | `PyYAML 6.0.3` kéo theo chưa ghim trong `requirements.txt` → E-010 thêm vào nhóm kéo theo |
| P4 | Vừa | Chưa quét Defender (máy đang dùng AVG), chưa chạy trên máy sạch / Windows Sandbox, chưa thử đường dẫn có dấu cách và ký tự không ASCII |
| P5 | Nhẹ | 6 tệp PortAudio không dùng (1,9 MB); `engine.exe` là ứng dụng console, chế độ desktop cần `--noconsole` hoặc exe thứ hai |

Cỡ 159 MB (zip 57 MB), không PyTorch, một bản ONNX Runtime, đủ DLL VC++: đạt mục tiêu "không phình bộ cài" của quy ước 9.

## 4. Chưa kiểm

Toàn bộ số chạy trên Windows (2a-2g, cỡ, DLL) là lời khai; Defender; máy khác.
