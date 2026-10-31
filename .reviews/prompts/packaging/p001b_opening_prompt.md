# Prompt mở đầu — P-001b (làm chắc script dựng bản chạy di động)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 15, làn P-001b** chạy song song với E-010: `.plans\lanes\wave15.toml`. Dự kiến 2-4 giờ. Không cần máy yên. Cần `py -3.11`, `git`, `node`/`npm` và mạng cho `pip`/`npm` (vào venv dựng và `ui/node_modules`).
> - Trước khi dán: `git status --short` trống và đã chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent của Live Translate (WCA; hợp đồng **1.2.0**, không đổi). Phiên này **làm chắc script dựng** `packaging/build_portable.py` theo bốn điểm yếu đã biết: `--clean` xóa quá tay (F3), mất lịch sử BUILD_INFO (F4), DLL VC++ lấy từ PATH máy dựng (F5), `npm run build` chưa nằm trong script (N3). Không thêm tính năng, không đổi engine.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-5 của `.plans/packaging/p001b_plan.md`. **Chỉ ghi** trong `packaging/**` và tệp **mới** `results/packaging/p001b_*`. Đầu ra dựng ở `E:\LiveTranslate_build\p001b\`. `engine/**` **chỉ đọc** (làn E-010 đang sửa nó).

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave15.toml snapshot
```
(chỉ chạy nếu chưa chụp cho đợt 15.)

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan (toàn bộ). 2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2n. 3. `results/packaging/p001a_report.md`, `p001a_facts.json`, toàn bộ `packaging/`. 4. Skill WCA `SKILL.md`, `07`.

**Không đọc** `.reviews/audits/`, `bench/`, `scripts/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Mọi xóa phải đi qua **một** hàm có test, so tiền tố `--out` đã giải quyết `..`/symlink; từ chối gốc ổ đĩa, thư mục người dùng, kho và cha của kho.
2. Lấy đường dẫn tuyệt đối của `git`, `py`, `node` **trước** khi thu hẹp PATH cho PyInstaller.
3. Nguồn DLL VC++ hợp lệ chỉ là `System32` hoặc thư mục DLL của chính Python dựng; nguồn khác (Visual Studio, Insiders) → dừng, không tạo zip.
4. Engine có thể đang bị sửa dở bởi làn kia: dựng hỏng do việc đó thì chạy lại sau ít phút; zip của phiên này luôn `dirty_tree: true`, không phải bản giao.
5. Không giết tiến trình theo tên; chỉ tiến trình do script mở.
6. Không làm N2 (đóng gói `cal_*.wav`) và không viết README người dùng (thuộc P-002).

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `ui/`, `bench/`, `scripts/`, tệp `results/` cũ.
- `pip install` **chỉ** vào venv dựng bằng pip của Python hệ thống (quy ước 16). Không `--onefile`, không UPX. Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint ở mọi tệp mã mới (kể cả test), `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#P001b`.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave15.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
