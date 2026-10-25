# Prompt mở đầu — phiên U-003, ui (gói ngôn ngữ, giấy phép, cài đặt, thuật ngữ)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy theo `.plans\lanes\wave7.toml`, sau khi đợt 6 đã commit. Có thể chạy song song với S-002. Dự kiến 5-7 giờ.
>
> Cần: Node ≥ 20, npm, Edge hoặc Chrome, gói thật ở `E:\LiveTranslate_models\packs`.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **ui** của Live Translate (iWCA; hợp đồng 1.1.0 đã duyệt).

Đã có từ U-001 và U-002:
- `connect_engine`;
- trang Phụ đề, trang Chuẩn bị phiên, cửa sổ chỉ phụ đề;
- hồ sơ máy khi khởi động.

Audit tích hợp đợt 6 chạy được cả chuỗi trong Chromium thật. Phiên **U-003** làm các trang quản trị, để người dùng không cần dòng lệnh nữa: tải gói lên và gỡ gói, xem giấy phép, chỉnh cài đặt hiển thị, sửa bảng thuật ngữ.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-4 của `.plans/ui/session003_plan.md`. **Chỉ ghi** trong `ui/**`.

Snapshot chỉ chụp một lần cho cả đợt. Nếu người vận hành chưa chụp, chạy:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave7.toml snapshot
```

## 3. Đọc trước khi viết

Theo thứ tự:
1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan U-003.
3. `.plans/lanes.md` mục 2.
4. Skill **iWCA** đầy đủ; skill WCA phần liên quan (`04`, `07`).
5. Hợp đồng 1.1.0: các mục ở "Căn cứ" của plan.
6. `ui/docs/i1_decomposition.md` và các khối checkpoint trong `ui/src`.
7. `engine/README_dev.md`: mục "Chế độ web", "manage_packs", "manage_glossary".

**Không đọc** `.reviews/audits/` và `engine/workflows/**`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và iWCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. **Không chép giá trị của engine vào giao diện.** Dải cỡ chữ, cỡ tệp tải lên tối đa, số dòng thuật ngữ tối đa không có trong hợp đồng: engine trả 400, giao diện hiện câu dễ hiểu. Đọc chúng trong README của engine để hiểu thì được, ghi vào mã thì không.
2. `PUT /settings` gửi **đủ 9 khóa**. Khóa không có trên trang (`glossary_enabled`, `direction`, thiết bị, `ui_language`) giữ nguyên giá trị đã đọc.
3. Tải gói lên: dùng `XMLHttpRequest` trong Adapters (`fetch` không có tiến trình tải lên); hạn chờ dài; có hai pha "tải lên" rồi "kiểm và cài".
4. Thêm hoặc gỡ gói xong thì danh sách chiều ở trang Chuẩn bị phiên phải đổi, mà không import chéo workflow (R2).
5. Chế độ đo ghi chữ ra đĩa: bật phải xác nhận, có cảnh báo, có nhãn khi phiên chạy.
6. Không `localStorage`/`indexedDB`; không chữ nào ra console.
7. Chỉ ghi "đã có test" khi bạn đã tự làm hỏng mã và thấy test đó đỏ. Bài học U-002: báo cáo nói việc tải lại khi `hashchange` đã có test, nhưng thực tế chưa có test nào.

## 6. Điều không làm

- Không sửa: `engine/`, `bench/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không chạy `git add/commit/push/stash/checkout/reset/clean`.
- Chỉ dừng tiến trình theo PID do chính bạn khởi động (L10).
- Không đưa `node_modules/`, `dist/` vào git.

## 7. Ghi chú bàn giao và báo cáo

Khối checkpoint theo iWCA §8, với `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U003`. Báo cáo theo khuôn của plan.

Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave7.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
