# Plan phiên P-005 — packaging, TRÊN MÁY (bộ cài 3.0.0)

Soạn: Orchestrator, 15/11/2026 · Bản 1.0 · Hợp đồng 2.2.0 · Làn P-005 (`.plans/lanes/wave42.toml`) · Ước 2-4 giờ. **Điều kiện mở:** B-010 đã audit đạt và commit; `git status --short` **trống** (bắt buộc cho `--release`); **chụp `snapshot`** trước khi mở phiên; máy **không có bản Live Translate cài thật** (gỡ bản đang cài nếu có); ≥ 5 GB trống; Inno Setup có; `E:\LiveTranslate_models\packs_v3\` có bốn gói từ B-010. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), `.plans/packaging/p004_plan.md`, `results/packaging/p004_report.md`, `results/bench/b010_report.md`, `.plans/v3/s5_results.md`.

## Nguồn gốc
v3 đã qua S5 (Khóa A/B → 3.0.0 "không kém, có sửa lỗi có mục tiêu"). Giao bản này: engine có E-020, gói dịch `mt-envit5-1.1.0` mang bộ thuật ngữ v3 làm mặc định. Hợp đồng, ui và logic cài/gỡ không đổi.

## Việc
1. **Phiên bản:** đặt `app_version = "3.0.0"` trong `engine/configs/engine.toml` (dòng duy nhất của engine làn này được sửa; `engine_version` giữ nguyên). Tìm trong `packaging/` và `engine/tests` các test ghim `2.0.0` làm phiên bản ứng dụng; chỉ sửa test ghim số phát hành, liệt kê ra.
2. **Kiểm tĩnh:** `py -3.11 -m unittest discover packaging\tests` x3 xanh.
3. **Điểm dừng commit:** dừng và báo "đã xong việc 1-2, chờ commit" kèm danh sách tệp; chủ dự án commit `CAC:`, push, `git status --short` trống, chụp lại snapshot rồi báo agent tiếp tục.
4. **Dựng `--release` từ cây sạch:** `py -3.11 packaging\build_installer.py --release --packs-dir E:\LiveTranslate_models\packs_v3` với `--out E:\LiveTranslate_build\p002` (thư mục các bản trước; `index.jsonl` chỉ thêm). Không `--from-head`/`--reuse-ui-dist`. Kỳ vọng: `app_version=3.0.0`, `dirty_tree=false`, `ui_dist` dựng mới, 4 gói với **mt-envit5 1.1.0**, kích thước ~1,07 GB (cảnh báo nếu > 1,3 GB), SHA-256 ghi vào báo cáo.
5. **Smoke:** `smoke_installer.py app` PASSED; `smoke_installer.py installer --clean-work` **chạy 3 lần liên tiếp**, nhật ký thô `results/packaging/p005_smoke_installer_{1,2,3}.txt`; 3/3 PASSED. Nếu có lần FAIL (như lần đầu ở P-003/P-004): **dừng, không dọn**, giữ `unins000.dat`, `setup*.log` và báo.
6. **Cài đè từ 2.0.0** (`E:\LiveTranslate_build\p002\LiveTranslate-Setup-1373a82-20261109.exe`): cài 2.0.0 vào thư mục thử với `/DataRoot` thử, cài đè bằng bản mới (silent), kiểm: một mục gỡ duy nhất; `LiveTranslate.exe` chạy được; danh sách gói đã cài có `mt-envit5` **1.1.0**, không còn 1.0.0; dịch thử một câu qua bản đã cài ra kết quả; rồi gỡ. Nếu cần mở rộng `smoke_installer.py` thì làm gọn và có test.
7. **Bộ thuật ngữ trong bản cài:** trên bản cài mới (thư mục làm việc của việc 5 được), dịch hai câu vi→en có thuật ngữ của gói (lấy từ bộ phát triển, không lấy bộ kiểm tra) và xác nhận dạng đích của thuật ngữ xuất hiện. Dán mã câu và bản dịch.

## Giao
`results/packaging/p005_report.md`: kết luận một dòng; thay đổi phiên bản và các test đã sửa; đường dẫn + SHA-256 + kích thước bộ cài; `BUILD_INFO` (các trường chính, phiên bản gói, nguồn `ui_dist`); smoke app; smoke installer x3 (dòng tổng + nhật ký thô); cài đè từ 2.0.0; kiểm bộ thuật ngữ; unittest x3; `check_scope`; **chưa kiểm** (đọc cửa sổ cài/gỡ bằng mắt, AVG, máy tối thiểu). Không `git add/commit/push`.

## Không làm
Không sửa ngoài `packaging/**`, `results/packaging/p005_*` và dòng `app_version` của `engine/configs/engine.toml`. Không sửa hợp đồng, ui, bench, phần engine khác và tệp `results/` cũ. Không xóa ngoài `build_guard.safe_remove`; **cấm `taskkill /IM`**; không ký số; không tải gì ngoài những gì `build_installer.py` đã tải theo thiết kế.

## Dừng và báo khi
Cây git bẩn lúc mở; thiếu `packs_v3` hoặc gói dịch không phải 1.1.0; thiếu ISCC; smoke hỏng lần nào; bộ cài > 1,3 GB; cài đè còn 1.0.0 hoặc hai mục gỡ; thuật ngữ không được áp dụng.
