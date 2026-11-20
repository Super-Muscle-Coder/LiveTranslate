# Prompt mở đầu — R-001 (CLOUD, rà soát độc lập, chỉ đọc)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. Làn **R-001** của `.plans/lanes/wave24c.toml`. Ước 3-5 giờ.

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master` của `Super-Muscle-Coder/LiveTranslate`, không phải trên máy Windows của chủ dự án. Đọc `.plans/cloud_run.md` và làm đúng bảng "Khác với phiên chạy trên máy". Tóm tắt các điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows (`py -3.11`, `engine\.venv\Scripts\python`, `\`) đổi sang Linux tương đương. Quy ước 16 không áp dụng.
- **Được commit và push** lên **nhánh riêng** tên ở mục 2; thông điệp commit bắt đầu `CAC:`. Cấm commit lên `master`, merge, mở PR, `--force`.
- Không có gói/mô hình; không tải gì từ mạng ngoài registry thư viện; **không đưa số đo cloud vào báo cáo như số đo hiệu năng**.
- Ngay đầu phiên, khi cây còn sạch: chụp `snapshot` của `check_scope` nếu có Python >= 3.11 (`python3 .reviews/tools/check_scope.py --lanes-file .plans/lanes/wave24c.toml snapshot`); không có thì dùng `git diff --name-only origin/master...HEAD` ở cuối phiên.

## 1. Vai trò

Bạn là người rà soát độc lập, **chỉ đọc mã**, của bản 1.0.0 Live Translate (offline, dịch lời nói trực tiếp, Windows CPU). Việc: tìm lỗi tiềm ẩn thật mà các phiên và audit trước có thể bỏ qua. Bạn **không sửa mã**.

## 2. Phạm vi

Làm theo **`.plans/review/r001_plan.md`**. Nhánh: **`cloud/r001`**. **Chỉ ghi** tệp `results/review/r001_*` (mới). Test tái hiện đặt ở thư mục tạm của phiên, không commit vào `engine/` hay `ui/`.

## 3. Đọc trước

`CLAUDE.md` (1, 2, 5, 6, 9); `.plans/cloud_run.md`; plan R-001; `.contracts/api_contract.yaml` (nhớ: hợp đồng đã là 2.0.0, còn **mã là 1.3.0**; dùng `git show 9e9f46e:.contracts/api_contract.yaml` làm chuẩn so cho mục 5). **Không đọc** `.reviews/audits/`.

## 4. Quy tắc

Một phát hiện chỉ có giá trị khi có `tệp:dòng`, trích mã, kịch bản gây lỗi cụ thể và nhãn **Đã chứng minh**/**Nghi ngờ**. Không liệt kê lời khuyên chung. Phần không tìm thấy gì ghi rõ đã tìm bằng cách nào. Không đo hiệu năng.

## 5. Bàn giao

`results/review/r001_report.md` theo mục "Giao" của plan. Commit (`CAC: R-001 ...`), `git push origin cloud/r001`, `git status --short` trống. Tin cuối: nhánh, hash, tóm tắt ≤ 10 dòng.
