# Chạy phiên coding trên cloud — quy tắc chung (đợt 24c)

Soạn: Orchestrator, 04/11/2026 · Áp dụng cho E-014a-code, U-007a, R-001. Chủ dự án đồng ý 04/11 (dùng hết credit cloud trước hạn).

## Khác với phiên chạy trên máy

| Mục | Máy cục bộ (Windows) | Cloud (Linux, bản clone `origin/master`) |
|---|---|---|
| Python | `py -3.11`, venv `engine\.venv` | `python3` (cần >= 3.11; ghi phiên bản). venv: `python3 -m venv engine/.venv`; cài `pip install -r engine/requirements.txt -r engine/requirements-dev.txt` **trừ `pywebview`** (chỉ chế độ desktop). Quy ước 16 (pip hệ thống Windows) không áp dụng |
| Node | đã có `node_modules` | `cd ui && npm ci` (theo `package-lock.json`; **ngoại lệ** cho "không `npm install`": chỉ `npm ci`, không thêm/đổi phụ thuộc) |
| Mô hình, gói | `LT_PACKS_DIR`, `LT_MODELS_DIR` | **Không có.** Test cần gói thật phải tự bỏ qua (skip) như hiện nay. Không tải mô hình (điều cấm 8) |
| Đo hiệu năng | CPU máy mục tiêu | **Cấm đưa số đo cloud vào báo cáo như số đo** (quy ước 8). Chỉ chạy test đúng/sai |
| Git | agent không commit (quy ước 15) | **Ngoại lệ có chủ đích:** agent commit lên **nhánh riêng** và `git push origin <nhánh>`; **không** commit lên `master`, không merge, không mở PR, không `--force`. Tiền tố thông điệp `CAC:`. Chủ dự án rà và merge |
| Phạm vi ghi | `check_scope.py` bằng `py -3.11` | Chụp `snapshot` ở đầu phiên (cây sạch), `check` ở cuối, với `--lanes-file .plans/lanes/wave24c.toml`. Không có Python 3.11: đối chiếu `git diff --name-only origin/master...HEAD` với `allow` của làn và dán danh sách |

## Điều không đổi

Hợp đồng 2.0.0 là nguồn sự thật; chỉ ghi trong `allow` của làn; không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md`; không sửa test hay nới ngưỡng cho qua (khi test hỏng **vì nền tảng Linux**, ghi vào danh sách "hỏng do nền tảng", không sửa test); mọi báo cáo đúng khuôn plan; "chưa kiểm" ghi thẳng.

## Nhánh và bàn giao

- E-014a-code → nhánh `cloud/e014a-code`; U-007a → `cloud/u007a`; R-001 → `cloud/r001`.
- Ba làn ghi tệp rời nhau nên merge không xung đột. Thứ tự merge tùy ý.
- Kết thúc phiên: `git status --short` trống, đã push, báo cáo đã commit (nằm trong `allow`), dán vào tin cuối: tên nhánh, hash commit cuối, kết quả kiểm.

## Sau cloud, trên máy

E-014a-G0 (`.plans/engine/session021g_plan.md`): Cổng G0 và mọi phép đo, chạy trên máy với gói thật. G0 hỏng thì mã E-014a-code vẫn dùng được với khóa dịch an toàn (xem plan 021c Việc 4).
