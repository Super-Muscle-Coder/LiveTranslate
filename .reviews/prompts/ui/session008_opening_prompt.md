# Prompt mở đầu — U-006c (chuốt giao diện: bớt chữ, trạng thái trực quan, component động)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 20, một làn U-006c**: `.plans\lanes\wave20.toml`. Dự kiến 4-6 giờ. Không cần micro thật, không cần máy yên.
> - Trước khi dán: U-006b đã audit và commit; `git status --short` trống; đã chụp snapshot đợt 20.
> - Có thể mở bản dựng nhanh của giao diện (`npm run dev` hoặc `build`) trong trình duyệt để tự nhìn.

## 1. Vai trò

Bạn là coding agent giao diện (layer ui) của Live Translate, làm việc theo **iWCA** (ba phân khu: logic, kit, màn hình, cùng một Main). Hợp đồng **1.2.0, không đổi**. Phiên này là phần 3 của đợt cải tạo giao diện (U-006a: khung và trang Mở phiên; U-006b: Cài đặt, báo lỗi, lớp phủ). Phần 3: **bớt chữ thừa, nói bằng hình (icon, trạng thái, chuyển động), thêm các thành phần động nhẹ**, giữ nguyên khung và mẫu hiện có.

## 2. Phạm vi

Làm Việc 0-6 của `.plans/ui/session008_plan.md` (đọc toàn bộ trước, cùng `session006_plan.md`, `session007_plan.md`, `results/ui/u006a_report.md`, `u006b_report.md`). **Chỉ ghi** trong `ui/**` (trừ `node_modules`, `dist`) và tệp **mới** `results/ui/u006c_*`. Bản thiết kế ở `.plans/ui/u006c_design/` (đọc README rồi bốn tệp `.dc.html` như văn bản).

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4, 5, 6); plan; `.plans/lanes.md` mục 2; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`) và WCA `07`; bản thiết kế; mã `ui/src` theo Việc 0. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

S1-S10 của plan và Q1-Q10 (U-006a), R1-R6 (U-006b) đã chốt. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Không thêm thư viện.** Chuyển động chỉ bằng CSS `transform`/`opacity` + JS nhỏ; không canvas/WebGL; React không render lại theo từng khung hình.
2. **Hợp đồng không có luồng mức tiếng trong phiên.** Thanh trong phiên là **chỉ báo có tiếng nói** (theo `display_item` nguồn đến), không phải mức to nhỏ; "Thử micro" mới dùng `rms_dbfs`. Cần dữ liệu mức tiếng sống: **dừng và báo, không bịa**.
3. **Bớt chữ nhìn thấy, không bớt tên truy cập** (`aria-label`, `title`, vùng `aria-live`/`log` chữ-ẩn).
4. **Mỗi trạng thái khác nhau cả hình, màu và chuyển động** (không chỉ màu); có `prefers-reduced-motion`.
5. **Từ cũ của phụ đề không bao giờ chạy lại hoạt ảnh** khi câu bị sửa; khung câu hiện tại cao cố định, không giật bố cục.
6. Câu dừng không còn số đếm "câu đã chốt" và không hiện chữ nào (S8).
7. Câu mô tả gói báo lỗi còn phải đúng sự thật (U-006b).
8. Không tải phông/CSS/script ngoài; không `localStorage`; không số đo thô ngoài `tokens.css`; thiết kế gọi `lt.css`/`support.js` của công cụ thiết kế: không đưa vào.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hoặc ngưỡng cho qua: test chỉ đổi để theo giao diện mới, mỗi cái ghi trong bảng cũ → mới và không nới điều khẳng định.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp bạn sửa: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U006c`; ghi quyết định liên quan và bằng chứng thật.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, vào `results/ui/u006c_report.md` và dán cho Orchestrator: kết luận một dòng; `npm run check` ×3 (kèm mốc đầu phiên), `npm run build`, quét URL ngoài, kích thước `dist` trước/sau; bảng phép cắn (a)-(i); bảng test cũ → mới; bảng trạng thái nút; và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave20.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
