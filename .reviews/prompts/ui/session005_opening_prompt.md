# Prompt mở đầu — U-005 (giao diện dùng hộp thoại hệ điều hành khi chạy trong cửa sổ ứng dụng)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 16, làn U-005** song song với P-002 và E-009g: `.plans\lanes\wave16.toml`. Dự kiến 2-3 giờ. Không cần máy yên.
> - Trước khi dán: `git status --short` trống và đã chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **ui** của Live Translate (iWCA; hợp đồng **1.2.0**, không đổi). Chế độ `desktop` (E-010, đã audit) đưa giao diện vào một cửa sổ ứng dụng có cầu nối JS `window.pywebview.api` với ba hàm: `pick_pack_archive`, `pick_save_path`, `open_system_settings`. Phiên này làm giao diện dùng chúng khi có, và giữ nguyên đường tải lên/tải về/liên kết khi chạy trong trình duyệt. **Không** chuốt bố cục (việc của U-006).

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-3 của `.plans/ui/session005_plan.md`. **Chỉ ghi** trong `ui/**` (trừ `ui/node_modules`, `ui/dist`) và tệp **mới** `results/ui/u005_*`.

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml snapshot
```
(chỉ chạy nếu chưa chụp cho đợt 16.)

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan (toàn bộ, gồm mục "Hình dạng kết quả của cầu nối"). 2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2o. 3. Skill **iWCA** (`SKILL.md` và các tệp liên quan). 4. Hợp đồng các mục nêu trong plan (chỉ đọc). 5. Mã `ui/` ở Việc 0 của plan.

**Không đọc** `.reviews/audits/`, `bench/`, `scripts/`, `packaging/`, mã `engine/`. Cầu nối được mô tả ở plan và hợp đồng.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Cầu nối xuất hiện **trễ** (sự kiện `pywebviewready`); đừng đọc `window.pywebview` một lần lúc khởi động rồi đóng băng.
2. Lỗi của cầu nối là đối tượng **được trả về** có khóa `code`, không phải ngoại lệ; hủy hộp thoại là `{path: null}` và **không** phải lỗi.
3. Không hiện `message` thô của cầu nối cho người dùng.
4. Một mã nguồn, hai đường; không cờ build, không dò User-Agent.
5. Không đổi diện mạo màn hình.

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `bench/`, `scripts/`, `packaging/`, tệp `results/` cũ.
- Không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint theo skill iWCA/`07`, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U005`.

## 8. Báo cáo cuối phiên

Theo mục "Ghi chú bàn giao và báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
