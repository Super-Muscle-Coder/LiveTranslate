# Việc còn mở sau bản giao ứng viên 70147a1 (rà soát 01/11/2026)

Soạn: Orchestrator, 01/11/2026. Nguồn: các audit đợt 15-16, `audit_release_candidate_20261101.md`, `ui_ux_polish_backlog.md`, `common_cases.md`, roadmap. Thứ tự làm do chủ dự án chốt 01/11: **vá lỗi (đợt 17) → cải tạo giao diện (U-006, theo bản thiết kế của chủ dự án) → dựng lại, kiểm lại → rà soát toàn bộ mã (tiêu chí soạn sau)**. Không mục nào dưới đây chặn bản giao; nguyên tắc: không để thứ gì gây phiền khi dùng.

## A. Đợt 17 — vá lỗi (đã có plan)

| # | Việc | Nguồn | Phiên |
|---|---|---|---|
| A1 (**ĐÃ SỬA, audit Đạt có điều kiện → đóng 01/11**) | Sau khi máy ngủ/thức, cảnh báo "micro im lặng + quyền micro" hiện sai và không tự gỡ. Nguyên nhân đã xác minh bằng nhật ký (`notice:mic_silent` 1,8 s sau khi thức, không có notice nào sau đó). Sửa: engine phát `mic_recovered` khi tiếng trở lại | F-1 audit bản giao | **E-011** (`session018_plan.md`) |

Chỉ một lỗi thật được xác định trong kiểm tay; các điểm còn lại là giao diện (B) hoặc chưa kiểm (E). Gom chúng vào U-006 để mỗi màn hình chỉ bị sửa một lần.

## B. Chuyển vào U-006 (bản thiết kế đã chốt 01/11; plan U-006a `session006_plan.md`, U-006b `session007_plan.md`)

Phân việc: B1 → U-006b (R6, câu "Micro đã hoạt động trở lại."); B2 → **bỏ** (trang Gói ngôn ngữ bị ẩn); B3 → **chưa quyết, không làm** (nút "cửa sổ phụ đề lớn" giữ hành vi cũ; chủ dự án quyết sau); B4 → U-006b (R4); B5 → U-006a/b (bố cục co giãn, hai tầng thông tin); B6 → A1, A3, A5 ở U-006b, A2 ở U-006a, A4 chờ hợp đồng (trang đo máy bị ẩn); B7 → P2 giữ `rem` (Q5), độ phân giải: Orchestrator chụp 900/1280/1920/2560.

| # | Việc | Nguồn |
|---|---|---|
| B1 | Câu của `mic_recovered` ("Micro đã kết nối lại.") lệch nghĩa khi dùng cho trường hợp hết im lặng → câu trung tính, ví dụ "Micro đã nhận tiếng trở lại." | F-1 |
| B2 | Tab gói ngôn ngữ không tự kiểm khi mở, phải bấm "Kiểm tra gói" | kiểm tay 01/11 |
| B3 | "Mở cửa sổ chỉ phụ đề" mở trình duyệt mặc định thay vì cửa sổ của ứng dụng. Cần quyết: giữ (tiện kéo sang màn hình khác) hay mở cửa sổ pywebview thứ hai (cần engine `desktop` + có thể cần hợp đồng `native_dialogs`) | kiểm tay 01/11 |
| B4 | Xuất chẩn đoán hai bước (tạo rồi "Tải về máy"), ở đường cửa sổ gọi export hai lần | audit U-005 |
| B5 | Bố cục lãng phí bề ngang (trang 720 px), thông tin chỉ dành cho phát triển hiện ở tầng mặc định; nguyên tắc P1-P6 | `ui_ux_polish_backlog.md` mục 2-4 |
| B6 | A1-A5 của backlog: câu 404 đo máy nói rõ thiếu gì; bỏ ▲ ở "Phiên đã dừng"; viết hoa tên ngôn ngữ; nhãn `asr_rtf` (chờ hợp đồng); test nhãn "Đang ghi chữ để đo" | backlog mục 8 |
| B7 | Quyết P2 (giữ `rem` hay cấm cả px và rem); độ phân giải màn hình hay gặp | backlog mục 5 |

## C. Gói hợp đồng 1.2.1 / 1.3.0 (gom một lần, chỉ khi U-006 cần)

| # | Việc | Nguồn |
|---|---|---|
| C1 | Khai 400/`ERR_VALIDATION` cho ba lối vào `native_dialogs` (hiện chỉ khai 200/500) | F2 audit E-010 |
| C2 | Nghĩa của `asr_rtf` (tải CPU cả tiến trình, không phải hệ số nhận dạng): đổi tên/mô tả | backlog A4 |
| C3 | Mọi nhu cầu dữ liệu mới từ engine do bản thiết kế U-006 đặt ra (nếu có) | U-006 |

## D. Đóng gói và giao

| # | Việc | Nguồn |
|---|---|---|
| D1 | Sau U-006: dựng lại `--release`, cài thử tự động, kiểm tay rút gọn (mục bị ảnh hưởng + ngủ/thức) | kế hoạch 01/11 |
| D2 | Thời gian cài trên máy yếu chưa đo | F6 audit P-002 |
| D3 | Chủ dự án dọn tệp ngoài kho: hai bộ cài `-dirty` cũ trong `E:\LiveTranslate_build\p002\`; `aud16_engine.tgz`, `aud17_pkg.tgz`, `aud18.tgz` trong `E:\LiveTranslate_build\`; `unin_test.log` | Orchestrator |

## E. Chưa kiểm (chờ người dùng thật, không mở phiên)

Máy sạch chưa có WebView2; Defender/SmartScreen và diệt virus doanh nghiệp; Windows 10; máy 8 GB (ngưỡng Bảng 7.2 mức tối thiểu); `created_by_installer=0` trên thư mục mặc định thật; B-005 phần còn lại (nhiễu, hai thanh RAM); D-1b thêm người nói (O-3 mới chắc cho một giọng); xác minh lại giấy phép Zipformer-vi và envit5 trước phát hành cho doanh nghiệp.

## F. Ghi nhận cho đợt rà soát mã (tiêu chí soạn sau)

| # | Ghi nhận | Nguồn |
|---|---|---|
| F1 | Bản chạy thứ hai tạo `data_root`, thư mục log và một tệp nhật ký rỗng trước khi mutex chặn | F3 audit E-010 |
| F2 | Mỗi lần cài tạo 4 tệp nhật ký engine nhỏ (một lần `import-pack` mỗi gói) | chẩn đoán 01/11 |
| F3 | Nhật ký không ghi tên sự kiện riêng cho thông báo; hiện chỉ đọc được qua `publish.message_sent` detail `notice:<mã>` (đủ dùng, đã kiểm 01/11) | F-1 |

## G. Việc của Orchestrator

Sửa tài liệu 02/04 theo O-3 (ghi chú dưới Bảng 4.1, bảng chia luồng R1-R6, tài liệu 04 Phần 5 số 14) và đồng bộ Project; cập nhật roadmap/`CLAUDE.md` mỗi đợt; viết báo cáo tổng hợp vào `.reviews/orchestrator_reports/` khi chủ dự án đóng phiên Orchestrator.
