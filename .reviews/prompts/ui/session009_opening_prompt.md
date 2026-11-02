# Prompt mở đầu — U-006d (vòng đời thông báo micro/cửa sổ phụ đề, bố cục Cài đặt)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 21, một làn U-006d**: `.plans\lanes\wave21.toml`. Dự kiến 2-4 giờ. Không cần micro thật, không cần máy yên.
> - Trước khi dán: U-006c đã audit và commit; `git status --short` trống; đã chụp snapshot đợt 21.
> - Có thể mở bản dựng web trong trình duyệt thật để tự nhìn và đo.

## 1. Vai trò

Bạn là coding agent giao diện (layer ui) của Live Translate, làm việc theo **iWCA**. Hợp đồng **1.2.0, không đổi**. Phiên này vá các lỗi chủ dự án tìm thấy khi thử tay bản dựng `8f2c5b4`: (1) trạng thái thông báo micro và cửa sổ phụ đề lộn xộn (lúc có lúc không, phụ thuộc thứ tự bấm, không tự tắt); (2) bố cục Cài đặt làm khung Xem trước bị khuất chữ.

## 2. Phạm vi

Làm Việc 0-5 của `.plans/ui/session009_plan.md` (đọc toàn bộ trước, và mục "Chẩn đoán đã có": đã chỉ sẵn tệp và nguyên nhân thấy trong mã; **kiểm lại bằng mắt, đừng tin lời tôi**). **Chỉ ghi** trong `ui/**` (trừ `node_modules`, `dist`) và tệp **mới** `results/ui/u006d_*`.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4, 5, 6); plan; `session008_plan.md` và `results/ui/u006c_report.md`; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`) và WCA `07`; các tệp ở "Chẩn đoán". **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

T1-T5 của plan đã chốt (một thẻ, câu chữ chừng mực, bỏ chi tiết kỹ thuật ở lỗi micro, Cài đặt hai hàng). Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Đừng vá triệu chứng.** Thêm một dòng `setStartResult(null)` vào `probe()` là sai: nó xóa nhầm lỗi khác. Làm theo bảng "sự thật → điều kiện xóa" (Việc 1).
2. **Không khẳng định "app bị chặn quyền".** Engine chỉ biết `ERR_DEVICE_UNAVAILABLE`; giao diện gợi ý hai khả năng (T3). Không thêm trường hợp đồng.
3. **Chỉ nhánh micro bỏ chi tiết kỹ thuật** (T4); lỗi khác giữ.
4. `aria-live` chữ-ẩn phải đọc đúng thông báo hiện hành, không đọc cái đã hết hiệu lực.
5. **jsdom không có layout:** bố cục và chữ bị cắt phải đo trong trình duyệt thật; không đo được thì ghi "chưa kiểm".
6. **Lỗi H5 (cửa sổ phụ đề báo bị chặn dù đã mở) chưa tái hiện được.** Điều tra bằng trình duyệt thật và dán bằng chứng; không tái hiện được thì nói thẳng, vẫn làm điều kiện xóa.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hoặc ngưỡng cho qua: test chỉ đổi để theo giao diện mới, mỗi cái ghi trong bảng cũ → mới và không nới điều khẳng định.

**Ba điều từ sự cố U-006c:** (a) **không để tiến trình nền ngoài repo** (không `python -m http.server`, không `start` thả nổi); chạy máy chủ thử thì dừng **đúng PID** của bạn khi xong; (b) **cấm `taskkill /IM <tên>`**; chỉ `taskkill /PID` của tiến trình bạn tự sinh, ghi PID trong báo cáo; (c) **không tệp/thư mục tạm ngoài repo**; dọn trước khi kết thúc.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp bạn sửa: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U006d`; ghi quyết định liên quan và bằng chứng thật.

## 8. Báo cáo cuối phiên

Vào `results/ui/u006d_report.md` và dán cho Orchestrator: kết luận một dòng; mốc đầu phiên và `npm run check` ×3, `npm run build`, quét URL ngoài, kích thước `dist` trước/sau; bảng H1-H6 trước/sau (kèm bằng chứng); bảng sự thật → điều kiện xóa cuối cùng; ma trận thứ tự (Việc 5.1); bảng phép cắn (a)-(h); bảng test cũ → mới; danh sách chuỗi đã bỏ/đổi; kết quả điều tra H5 (nguyên văn); và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave21.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
