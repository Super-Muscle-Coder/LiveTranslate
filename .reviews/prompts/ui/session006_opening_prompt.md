# Prompt mở đầu — U-006a (nền kit tối, thanh trái, trang "Mở phiên" gộp, ẩn trang không dùng)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 18, một làn U-006a**: `.plans\lanes\wave18.toml`. Dự kiến 5-8 giờ. Không cần micro thật, không cần máy yên.
> - Trước khi dán: E-011 đã audit và commit; `git status --short` trống; đã chụp snapshot đợt 18.
> - Có thể mở bản dựng nhanh của giao diện (`npm run dev` hoặc `build`) trong trình duyệt để tự nhìn.

## 1. Vai trò

Bạn là coding agent giao diện (layer ui) của Live Translate, làm việc theo **iWCA** (ba phân khu: logic, kit, màn hình, cùng một Main). Hợp đồng **1.2.0, không đổi**. Phiên này là phần 1 của đợt cải tạo giao diện theo thiết kế **chủ dự án đã chốt**: nền tối, thanh điều hướng bên trái, gộp "Chuẩn bị phiên" và "Phụ đề" thành một trang "Mở phiên", ẩn (không xóa) các trang không dùng.

## 2. Phạm vi

Làm Việc 0-7 của `.plans/ui/session006_plan.md` (đọc toàn bộ trước). **Chỉ ghi** trong `ui/**` (trừ `node_modules`, `dist`) và tệp **mới** `results/ui/u006a_*`. Bản thiết kế nằm ở `.plans/ui/u006_design/` (đọc README rồi cả bốn tệp `.dc.html` như văn bản).

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4, 5, 6); plan; `.plans/lanes.md` mục 2; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`) và WCA `07`; bản thiết kế; mã `ui/src` theo Việc 0 của plan. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Mười quyết định Q1-Q10 trong plan đã chốt. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Không tải phông, CSS hay script ngoài** (bản thiết kế gọi Google Fonts và `support.js`: đừng đưa vào). Ứng dụng chạy không cần mạng. Dùng bộ phông hệ thống qua token.
2. **Tự cuộn phụ đề** chỉ dựa vào vị trí cuộn và cửa sổ đánh dấu cuộn tự động; không bắt sự kiện chuột/chạm để đoán. Đọc đúng khối script của `Main.dc.html`. 10 giây là cấu hình có tên.
3. **Ẩn trang** bằng `enabledPages` do Main đọc và đưa xuống; `goTo` từ chối trang ẩn; test mức Main của trang ẩn dựng với danh sách đầy đủ. Không xóa trang, logic hay test của chúng.
4. **Không để lại câu nhắc tới trang đã ẩn** ("ở trang Gói ngôn ngữ"…); nút sang trang chỉ khi `isEnabled`.
5. **Danh sách thả tự dựng** phải thao tác được bằng bàn phím và đúng ARIA; giữ props của `Select` cũ.
6. **Nút Bắt đầu** đổi trạng thái theo lệnh gọi thật (`busy === 'start'`), không hẹn giờ cứng; **không tự chuyển trang** sau khi bắt đầu.
7. Hai hook hiện có (`use_session_setup`, `use_subtitle_view`) được dùng lại, không sao chép logic. Hook không chứa nghiệp vụ.
8. Không đụng ngoài `ui/**`. Chữ 150%, 900/1280/1920/2560 px: bố cục co giãn bằng token và `flex-wrap`, không số cứng ngoài `tokens.css`.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hoặc ngưỡng cho qua: test chỉ đổi để theo giao diện mới, mỗi cái ghi trong bảng cũ → mới và không nới điều khẳng định.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp bạn sửa có khối ấy: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U006a`; ghi quyết định liên quan và bằng chứng thật.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, vào `results/ui/u006a_report.md` và dán cho Orchestrator: kết luận một dòng; `npm run check` ×3 (kèm mốc đầu phiên), `npm run build`, quét URL ngoài; bảng phép cắn (a)-(f); bảng test cũ → mới; và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave18.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
