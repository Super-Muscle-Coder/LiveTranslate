# Prompt mở đầu — U-006e (gỡ cửa sổ phụ đề lớn, đo máy ngầm hoàn toàn, đọc lại và sao chép toàn bộ phiên)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 22, làn U-006e**, chạy **song song** với E-012 (engine): `.plans\lanes\wave22.toml`. Dự kiến 4-6 giờ. Không cần micro thật.
> - Trước khi dán: đã commit OAC hợp đồng 1.3.0 và plan đợt 22; `git status --short` trống; đã chụp snapshot đợt 22.

## 1. Vai trò

Bạn là coding agent giao diện (layer ui) của Live Translate, làm theo **iWCA**. Hợp đồng **1.3.0** (chủ dự án duyệt 02/11). Ba quyết định của chủ dự án: (1) **gỡ hẳn** "Mở cửa sổ phụ đề lớn"; (2) **đo máy ngầm hoàn toàn**, giao diện không hiện gì về nó, kể cả kết quả và cảnh báo máy yếu; (3) **giữ, đọc lại và sao chép** mọi câu từ lúc bắt đầu phiên. Nguyên tắc: chỉ hiện thông tin người dùng làm được gì đó; không thêm chữ ngoài các câu plan cho phép.

## 2. Phạm vi

Làm Việc 0-4 của `.plans/ui/session010_plan.md` **bản 2.0** (đọc toàn bộ, kể cả "Chẩn đoán"; kiểm lại bằng mắt). **Chỉ ghi** trong `ui/**` (trừ `node_modules`, `dist`) và tệp **mới** `results/ui/u006e_*`. Một phiên engine (E-012) đang chạy song song và **sẽ** thêm `GET /subtitles/transcript`: code theo hợp đồng, test bằng adapter giả đúng hình dạng; **không sửa `engine/`**.

## 3. Đọc trước khi viết

`CLAUDE.md` (2, 4, 5, 6); plan; hợp đồng 1.3.0 (changelog 1.3.0, kiểu `session_transcript` và chú thích, `publish_subtitles.get_transcript`, luật fragment); `session009_plan.md` và `results/ui/u006d_report.md`; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`), WCA `07`. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Q1-Q3 đã chốt. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. Gỡ phải sạch: cổng, entity, config, chuỗi, test, walkthrough, khóa trang, nhánh `view=subtitles_only`. Không đụng `client_id` và cách đăng ký của cửa sổ chính.
2. Ẩn mọi chữ đo máy **và** xử lý Bắt đầu lúc đang đo: chờ bằng hình rồi tự bắt đầu. Đo thất bại chỉ lộ ra khi bấm Bắt đầu, sau một lần thử lại.
3. Nạp transcript rồi mở luồng với đúng `last_seq` của bản chụp; không hụt, không trùng.
4. "Xóa phụ đề" không bị nạp lại; dừng phiên không xóa nội dung.
5. Sao chép không gồm chữ tạm; định dạng đúng plan.
6. Phiên dài (3000 câu) phải mượt: đo trong trình duyệt thật, không đo được thì "chưa kiểm".

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hoặc ngưỡng cho qua: test đổi theo giao diện mới ghi trong bảng cũ → mới; test của phần bị gỡ xóa cùng phần đó, ghi từng cái.

**Từ sự cố các phiên trước:** (a) không tiến trình nền ngoài repo; máy chủ thử dừng **đúng PID**; (b) **cấm `taskkill /IM <tên>`** (một phiên engine đang chạy song song trên cùng máy); (c) không tệp/thư mục tạm ngoài repo.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp sửa: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U006e`; ghi quyết định và bằng chứng thật.

## 8. Báo cáo cuối phiên

Vào `results/ui/u006e_report.md` và dán cho Orchestrator: kết luận một dòng; mốc đầu và `npm run check` ×3, `npm run build`, quét URL ngoài, kích thước `dist` trước/sau; danh sách tệp xóa/sửa; bảng phép cắn (a)-(l); bảng test cũ → mới; số đo hiệu năng phiên dài; danh sách chữ đã bỏ/thêm; và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave22.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
