# Audit phiên packaging P-001b (làm chắc script dựng: F3, F4, F5, N3)

Ngày: 31/10/2026 · Người audit: Orchestrator · Đối tượng: báo cáo agent P-001b (đợt 15, `results/packaging/p001b_report.md`) · Hợp đồng 1.2.0 (không đổi)

**Kết luận: Đạt.** Bốn điểm yếu của P-001a đã được xử lý có test và phép cắn; ba ghi chú cho P-002.

## 1. Phạm vi

`git status`: `packaging/build_portable.py`, `packaging/smoke_portable.py` (sửa); `packaging/build_guard.py`, `packaging/tests/{test_build_guard,test_build_portable}.py`, `results/packaging/p001b_{report.md,mutations.json}` (mới) = 8 tệp, đúng làn. Không ghi vào `engine/`, `ui/`, `.contracts/`. (Các tệp `results/engine/e010_*` thuộc làn E-010.)

## 2. Tự chạy lại

| Phép | Kết quả |
|---|---|
| `unittest discover packaging/tests` ×3 (sandbox Linux) | 48/55 qua mỗi lần; 7 hỏng **đều do nền tảng**: 2 test junction cần `cmd` của Windows, 4 test nguồn DLL và 1 test PATH dùng đường dẫn kiểu `C:\...`. Không phải lỗi mã. Agent báo 55/55 ×3 trên Windows: lời khai, chưa chạy lại trên Windows |
| Phép cắn của tôi (9) trên `build_guard.py` | 9/9 bị bắt: bỏ kiểm marker trong `safe_remove`; bỏ whitelist thư mục con; bỏ kiểm "nằm trong --out"; bỏ chặn cha của kho; cho phép gốc ổ đĩa; cho phép `--out` không rỗng không marker; ghi đè `index.jsonl` thay vì thêm; chấp nhận DLL không rõ nguồn; chấp nhận mọi thư mục nguồn DLL |
| Tệp đầu ra dựng thật (`E:\LiveTranslate_build\p001b\`) | Hai zip còn nguyên cùng `.BUILD_INFO.json`/`.manifest.json`, `index.jsonl` 2 dòng, tên zip có giờ-phút-giây và `-dirty` (F4 đạt). `BUILD_INFO`: `pyinstaller_path_env` = `System32;Windows;venv\Scripts` (F5), `forbidden_found: 0`, `onnxruntime_dll_count: 1`, nguồn từng DLL VC++ có SHA-256, phiên bản, chữ ký Microsoft hợp lệ |

Mã `safe_remove`/`check_out_dir` đọc kỹ: một hàm xóa duy nhất; từ chối khi thiếu marker hợp lệ, khi đường dẫn đi qua liên kết/junction, khi không nằm trong `--out`, khi thư mục con không thuộc danh sách của script; `--out` bị từ chối khi là gốc ổ đĩa, thư mục người dùng hoặc cha của nó, kho hoặc cha/con của kho, có `.git`, hoặc không rỗng mà không có marker do script ghi.

## 3. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Thấp | Bộ DLL VC++ **lẫn phiên bản**: `MSVCP140.dll` 14.52 từ `System32`, `VCRUNTIME140(_1).dll` 14.38 từ thư mục Python. Quy tắc nguồn của plan cho phép cả hai thư mục nên không bắt được. Kiểm khói qua nên chưa thấy hỏng, nhưng MSVCP mới hơn VCRUNTIME là tổ hợp nên tránh | P-002: dùng **một** bộ nhất quán (xem plan P-002 Việc 1), BUILD_INFO ghi phiên bản, cảnh báo/dừng khi lệch |
| F2 | Thấp | Cờ `--from-head` ngoài plan (agent thêm vì `engine/` đang bị E-010 sửa). Hợp lý và có ghi `source_mode`; nhưng zip dựng bằng nó **không chứa** mã chưa commit (hai zip của phiên không có `desktop`) | Chấp nhận. Bản giao/bộ cài chỉ dựng từ cây sạch, không `--from-head` (P-002 Việc 7) |
| F3 | Thông tin | Bằng chứng F5 là quy tắc nguồn + PATH tối thiểu, không phải một lần dựng dưới PATH có Visual Studio Insiders (lúc cuối PATH đã sạch). Nhánh `npm ci`/`npm run build` chạy thật chưa chạy (dùng lại `ui/dist`); chỉ phần so khớp lock có test | Chấp nhận; P-002 sẽ chạy nhánh npm thật |
| F4 | Thông tin | Bản dựng vẫn đóng `cal_vi.wav`/`cal_en.wav` (giọng chủ dự án) từ cây làm việc (từ P-001a). Plan P-002 nháp ghi "không đóng gói" nên **mâu thuẫn** với việc đo máy cần các clip này | Cần quyết định của chủ dự án (N2), sửa plan P-002 sau khi có |

## 4. Chưa kiểm

Test trên Windows (tôi chỉ chạy được phần không phụ thuộc đường dẫn Windows; chủ dự án chạy lại 1 lệnh bên dưới), máy sạch, Windows 10, Defender/SmartScreen, dựng từ cây git sạch.

```
cd /d E:\LiveTranslate
```

```
py -3.11 -m unittest discover packaging\tests
```
Kỳ vọng `OK`, 55 test.
