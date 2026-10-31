# Prompt mở đầu — P-002 (bộ cài `.exe`, Inno Setup, gói mô hình đi cùng)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 16, làn P-002** song song với U-005 và E-009g: `.plans\lanes\wave16.toml`. Dự kiến 4-6 giờ. Không cần máy yên.
> - Cần: `py -3.11`, `git`, `node`/`npm`, mạng cho `pip`/`npm`, **Inno Setup 7.1.1** (`C:\Program Files\Inno Setup 7\ISCC.exe`) đã cài, và thư mục gói `E:\LiveTranslate_models\packs\` (ba tệp `.zip`, ~970 MB; chỉ đọc). Trống ~6 GB ổ `E:`.
> - Trước khi dán: `git status --short` trống và đã chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent đóng gói của Live Translate (WCA; hợp đồng **1.2.0**, không đổi). Phiên này tạo **bộ cài `LiveTranslate-Setup-….exe`** cho người dùng lạ: bấm đúp là cài xong, không hỏi gì, không admin, không mạng; gói tiếng Anh/Việt và dịch hai chiều đi cùng bộ cài và tự nạp; ứng dụng mở bằng cửa sổ riêng (`--mode desktop`, đã có từ E-010). Không ký số.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-8 của `.plans/packaging/p002_plan.md`. **Chỉ ghi** trong `packaging/**` (gồm `packaging/installer/` mới) và tệp **mới** `results/packaging/p002_*`. `engine/**` và `ui/**` **chỉ đọc** (hai làn khác đang sửa). Đầu ra dựng ở `E:\LiveTranslate_build\p002\`.

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml snapshot
```
(chỉ chạy nếu chưa chụp cho đợt 16.)

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6), plan (toàn bộ), `.plans/owner/common_cases.md`. 2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2o. 3. `results/packaging/p001a_report.md`, `p001b_report.md`, `results/engine/e010_licenses.md`; toàn bộ `packaging/`; `engine/README_dev.md` mục "Chế độ desktop" và "Cho P-001 / E-010". 4. Skill WCA `SKILL.md`, `07`.

**Không đọc** `.reviews/audits/`, `bench/`, `scripts/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" (thiếu `ISCC.exe`, hoặc chỉ thị Inno 6 không còn trong Inno 7, là hai trong số đó).

## 5. Điểm dễ sai

1. **Không bao giờ chạy bộ cài thử với tham số mặc định** trên máy này: nó ghi vào `%LOCALAPPDATA%\LiveTranslate` thật của chủ dự án. Luôn `/DIR=<tạm có dấu cách>` và `/DataRoot=<tạm>`.
2. `LiveTranslate.exe` không console: `sys.stdout/stderr` có thể là `None`.
3. Một bộ DLL VC++ **nhất quán** (một nguồn), phiên bản ghi vào BUILD_INFO.
4. Bộ cài chính thức: cây git sạch, không `--from-head`. Bản thử có cờ `-dirty`.
5. Mọi xóa đi qua hàm xóa an toàn đã có (`build_guard.py`), và gỡ cài đặt chỉ xóa hai thư mục của nó.
6. Không giết tiến trình theo tên (chủ dự án có thể đang chạy ứng dụng).
7. Gói thiếu hoặc SHA-256 lệch giữa các lần dựng: dừng, không đoán.
8. Máy có **Inno Setup 7.1.1**, plan viết theo kiến thức Inno 6: kiểm từng chỉ thị bằng tài liệu đi kèm bản cài, ghi chỗ khác vào báo cáo.
9. Clip `cal_vi.wav`/`cal_en.wav` là dữ liệu thay được (thư mục nguồn + `--calibration-dir`), không viết cứng vào `.iss`.
10. Giấy phép: tạo `THIRD_PARTY_NOTICES` từ dữ liệu có thật, mục không tra được ghi "không tra được".

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `ui/`, `bench/`, `scripts/`, tệp `results/` cũ.
- `pip` chỉ vào venv dựng (quy ước 16). Không `--onefile`, không UPX. Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint ở mọi tệp mã mới (kể cả `.iss` dưới dạng chú thích và test), `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#P002`.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
