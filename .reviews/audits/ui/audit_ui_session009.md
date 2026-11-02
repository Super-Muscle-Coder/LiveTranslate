# Audit phiên 009 — ui (U-006d: vòng đời thông báo micro/cửa sổ, bố cục Cài đặt)

Orchestrator · 02/11/2026 · Đối chiếu `.plans/ui/session009_plan.md`, `results/ui/u006d_report.md`.

**Kết luận: Đạt.** Mọi điều tôi tự chạy lại và tự quan sát khớp lời báo cáo. Phần còn lại là việc chỉ kiểm được ngoài đời thật (mục 6), không phải thiếu sót của phiên.

## 1. Tự chạy lại

| Việc | Báo cáo | Orchestrator tự chạy (chủ dự án chạy, tôi đọc) |
|---|---|---|
| `npm run check` ×3 | 74 tệp, 1327 test | 74 tệp, **1327 test**, qua cả ba lần (10:19, 10:20, 10:23) |
| Mốc đầu | 1300 | khớp với mốc U-006c |
| `npm run build` | xanh | xanh (`index-DU_7Tmbp.css`, `index-Cmk09RXQ.js`; bản dựng mới, tên khác bản `8f2c5b4`) |
| `check_scope` đợt 21 | ok, 41 tệp | `ok: true`, U-006d 41, ngoài làn/cấm/mơ hồ/vùng Orchestrator: trống |
| `git status --short` | chỉ `ui/**` và `results/ui/u006d_*` | khớp danh sách, không có `engine/`, `packaging/`, `.contracts/` |

## 2. Đối chiếu mã (đọc tận tệp)

- **T1 đạt.** `mic_access.ts` là hàm thuần: hai sự thật (`probe`, `start`), `micFactsReducer` sáu sự kiện, thẻ suy ra bằng `micIssueOf`. Không còn nơi nào của một thao tác xóa thông báo của thao tác kia: `start()` không còn `setProbeResult(null)`, `probe()` không xóa lỗi Bắt đầu khác loại.
- **Bảng điều kiện xóa đúng plan.** Khác biệt hợp lý, đã ghi trong báo cáo: Dừng xóa kết quả Bắt đầu (hành vi cũ); làm mới danh sách chỉ xóa kết quả thất bại.
- **T2-T4 đạt.** Một thẻ, câu chừng mực hai khả năng, thêm bước 4 vào "Làm thủ công", bỏ `note` khỏi kiểu `GuideContent` (khôi phục là lỗi biên dịch). Mã lỗi và "Chi tiết kỹ thuật" bỏ ở nhánh micro, **giữ** ở lỗi khác (test riêng).
- **Không bịa hợp đồng.** Thêm `SetupView.micBlocked` là giá trị tĩnh phía logic của ui (câu + hướng dẫn), không phải trường hợp đồng. Nằm trong phạm vi plan.
- **Phép cắn.** 12 phép (a)-(k + f2) làm test đỏ; hai phép (d), (i) lúc đầu sống sót, agent **tự thêm test rồi chạy lại cho đỏ**, ghi trung thực trong báo cáo.

## 3. Tự quan sát trong trình duyệt thật (engine `web` của chủ dự án, quyền micro Windows **tắt**)

| Kịch bản | Kết quả quan sát |
|---|---|
| Thử micro → Bắt đầu (thứ tự từng làm mất thẻ) | **Một** thẻ "Không mở được micro" + câu một dòng + "Mở cài đặt quyền micro" + "Làm thủ công"; nút Bắt đầu ở trạng thái lỗi; **không** khối đỏ, không mã lỗi, không "Chi tiết kỹ thuật" |
| Bắt đầu → Thử micro | **Cùng kết quả**, cùng một thẻ |
| Cài đặt, 1280 px | Phụ đề và Hỗ trợ một hàng, Xem trước một mình trọn ngang |
| Cài đặt, cỡ chữ 300% (phím End) | Xem trước cao ra, hai hàng trên đứng yên, "Xin chào các bạn." và "Hello, everyone." **đủ, không cắt, không bẻ giữa từ** (cuộn trang để thấy hết) |

Ghi chú: câu thẻ xuất hiện hai lần trong văn bản trang là vùng `aria-live` chữ-ẩn, không phải thẻ thứ hai.

## 4. Đánh giá trung thực của agent

Báo cáo nói rõ điều chưa tái hiện: H5 "mở mà vẫn báo chặn" **không tái hiện được** (Edge headless không cho kịch bản bị chặn), đưa giả thuyết, đã làm phần điều kiện xóa. Đường Bắt đầu bị từ chối chỉ có jsdom ở máy agent (thiếu gói) — **tôi đã kiểm bù** trên engine của chủ dự án (mục 3). Tiến trình nền: dừng đúng PID, không `taskkill /IM`, không tệp tạm ngoài repo. Đúng ràng buộc rút từ U-006c.

## 5. Nhận xét và tồn đọng nhỏ

| # | Nội dung | Mức | Xử lý |
|---|---|---|---|
| N-1 | Điều kiện "cửa sổ đang mở thì không báo chặn" chỉ xấp xỉ qua "tab hiện lại", vì giao diện không giữ tay cầm cửa sổ; tín hiệu đi vòng qua `manageSettings` | thấp | chấp nhận; nếu kiểm tay vẫn thấy dòng dính, mở lại |
| N-2 | 300% và khung hẹp ≤ ~900 px: từ dài vẫn bị bẻ giữa từ | thấp | chấp nhận (như cửa sổ phụ đề thật ở cỡ đó); đã ghi trong walkthrough |
| N-3 | Smoke cài đặt ghi cứng `unins000.exe`; thư mục thử bẩn cho 13 FAIL gây hiểu nhầm (ghi nhận ở lần smoke 02/11) | thấp | việc `packaging/` sau: smoke báo "thư mục thử không sạch" ngay đầu |
| N-4 | `aria-live` đọc câu thẻ khi thẻ còn hiệu lực rồi mới tới câu probe tốt | — | đúng thiết kế |

## 6. Chưa kiểm (chủ dự án kiểm trên bản dựng mới)

1. **Cấp quyền lại ngoài đời thật**: bật quyền micro, bấm Thử micro → thẻ mất **và** nút Bắt đầu về bình thường (đã có test và phép cắn (b); chưa thấy bằng micro thật).
2. **H5 thật**: mở "Mở cửa sổ phụ đề lớn" khi trình duyệt chặn pop-up, rồi cho phép từ thanh địa chỉ; dòng chữ phải tự mất khi quay lại tab hoặc khi bấm mở lại.
3. WebView2 trong bản đóng gói; bố cục Cài đặt ở độ phân giải thật của máy chủ dự án.
4. Khả năng engine phân biệt chặn quyền với micro bận: thuộc hợp đồng 1.3.0, ngoài phiên.

## 7. Việc kế

Chủ dự án commit `CAC:` (ui, results) rồi `OAC:` (plan, lane, prompt, audit, roadmap, CLAUDE.md). Sau đó **dựng lại `--release` một lần** từ cây sạch, smoke cài đặt trên máy sạch (gỡ bản đang cài trước; thư mục thử phải sạch), kiểm tay các mục ở mục 6, rồi giao ITM.
