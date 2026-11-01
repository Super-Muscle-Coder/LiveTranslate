# Prompt mở đầu — U-006b (Cài đặt gọn, xuất báo lỗi một bước, lớp phủ mất kết nối, câu chữ)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 19, một làn U-006b**: `.plans\lanes\wave19.toml`. Dự kiến 3-5 giờ. Không cần micro thật, không cần máy yên.
> - Trước khi dán: U-006a đã audit và commit; `git status --short` trống; đã chụp snapshot đợt 19.
> - Có thể mở bản dựng nhanh của giao diện (`npm run dev` hoặc `build`) trong trình duyệt để tự nhìn.

## 1. Vai trò

Bạn là coding agent giao diện (layer ui) của Live Translate, làm việc theo **iWCA** (ba phân khu: logic, kit, màn hình, cùng một Main). Hợp đồng **1.2.0, không đổi**. Phiên này là phần 2 của đợt cải tạo giao diện (phần 1 U-006a đã xong: nền kit tối, thanh trái, trang Mở phiên, ẩn trang không dùng). Phần 2: Cài đặt gọn, "Lưu tệp báo lỗi" một bước, lớp phủ mất kết nối, đổi câu chữ.

## 2. Phạm vi

Làm Việc 0-5 của `.plans/ui/session007_plan.md` (và đọc `session006_plan.md`, `results/ui/u006a_report.md`) (đọc toàn bộ trước). **Chỉ ghi** trong `ui/**` (trừ `node_modules`, `dist`) và tệp **mới** `results/ui/u006b_*`. Bản thiết kế nằm ở `.plans/ui/u006_design/` (đọc README rồi cả bốn tệp `.dc.html` như văn bản).

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4, 5, 6); plan; `.plans/lanes.md` mục 2; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`) và WCA `07`; bản thiết kế; mã `ui/src` theo Việc 0 của plan. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Q1-Q10 của U-006a và R1-R6 của plan này đã chốt. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Thanh trượt cỡ chữ lưu khi thả**, không lưu ở mỗi sự kiện kéo; dải 0,5-3,0 chỉ ở `manage_settings_ui/configs.ts` và chỉ một hàm kẹp (test `no_engine_ranges`).
2. **"Lưu tệp báo lỗi…" = đúng một `POST /diagnostics/export` mỗi lần bấm**, cả đường cửa sổ lẫn trình duyệt; hủy hộp thoại (`path: null`) không phải lỗi.
3. **Câu mô tả gói báo lỗi phải đúng sự thật**, kể cả khi `measurementMode` đang bật; không xác minh được từ hợp đồng thì dừng và báo.
4. **Chốt an toàn R2**: chế độ ghi chữ đang bật thì Cài đặt có hàng cảnh báo kèm công tắc tắt; chỉ hiện khi đang bật.
5. **Lớp phủ mất kết nối không chớp ở lúc khởi động**; tự tắt khi nối lại; nền `inert`, tiêu điểm vào nút.
6. Không tải phông/CSS/script ngoài; không `localStorage`; không số đo cứng ngoài `tokens.css`.
7. Không để chuỗi kỹ thuật (`ERR_…`, `seq`, `rtf`, đường dẫn) ở tầng mặc định.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hoặc ngưỡng cho qua: test chỉ đổi để theo giao diện mới, mỗi cái ghi trong bảng cũ → mới và không nới điều khẳng định.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp bạn sửa có khối ấy: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U006b`; ghi quyết định liên quan và bằng chứng thật.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, vào `results/ui/u006b_report.md` và dán cho Orchestrator: kết luận một dòng; `npm run check` ×3 (kèm mốc đầu phiên), `npm run build`, quét URL ngoài; bảng phép cắn (a)-(g); bảng test cũ → mới; và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave19.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
