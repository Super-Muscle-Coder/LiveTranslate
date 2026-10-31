# E-010 — gói Python mới trong engine/.venv (cho THIRD_PARTY_NOTICES của P-002)

Cài ngày 31/10/2026 từ PyPI bằng `py -3.11 -m pip --python engine\.venv\Scripts\python.exe install pywebview==6.2.1` (quy ước 16; không bản chuyển đổi cá nhân).
Giấy phép đọc từ metadata đã cài (importlib.metadata và tệp LICENSE trong dist-info), không từ trí nhớ.

| Gói | Phiên bản | Giấy phép | Vai trò | Nơi lấy |
|---|---|---|---|---|
| pywebview | 6.2.1 | BSD-3-Clause | Cửa sổ ứng dụng (WebView2) chế độ `desktop` | PyPI |
| pythonnet | 3.2.1 | MIT | Cầu nối .NET cho pywebview/WinForms | PyPI |
| clr_loader | 0.3.1 | MIT | Nạp runtime .NET cho pythonnet | PyPI (kéo theo cffi, đã ghim từ trước) |
| proxy_tools | 0.1.0 | MIT | Phụ thuộc của pywebview | PyPI |
| bottle | 0.13.4 | MIT | Phụ thuộc của pywebview (máy chủ HTTP nhúng; engine không bật `http_server` của pywebview) | PyPI |

Không gói nào thuộc điều cấm 5. `engine\.venv` sau khi cài: không `torch`, `faster-whisper`, `whisper`, `nvidia*`, `cuda*` (kiểm bằng `pip list`).
Danh sách trước/sau: `e010_pip_before.txt`, `e010_pip_after.txt`. WebView2 Runtime là thành phần của hệ điều hành/Microsoft, không nằm trong bộ cài.
