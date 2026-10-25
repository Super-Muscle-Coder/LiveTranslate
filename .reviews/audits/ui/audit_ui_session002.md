# Audit phiên U-002 — ui (màn hình phụ đề, chuẩn bị phiên, cửa sổ chỉ phụ đề, hồ sơ máy khi khởi động)

Orchestrator · 25/10/2026 · Bản cuối · **Kết luận: Đạt.**
- Việc 4 trên Windows (phiên micro thật, Edge/Chrome, rút micro) chưa làm được vì engine chưa có đoạn hiệu chuẩn thật. Đây là phụ thuộc phía chủ dự án, không phải lỗi của agent. Phần chạy được không cần micro, Orchestrator đã chạy trong Chromium thật (audit tích hợp đợt 6).
- Ba phép cắn sống: D1-D3 chuyển sang U-003.

Nguyên tắc: lời báo cáo của agent là lời khai. Orchestrator tự chạy với 118 tệp của `ui/src` cùng `eslint.config.js`, trên Linux, Node 22.

## 1. Số tự chạy lại

| Phép đo | Kết quả |
|---|---|
| `npm ci` (lockfile không đổi so với U-001) | thành công |
| `npm run check` ×3 (typecheck → eslint → `check_deps` → stylelint → vitest) | **exit 0 cả 3 lần; 22 tệp, 507 test** (khớp lời khai) |
| `npm run build` | 296 kB JS (90 kB gzip), 11 kB CSS |
| Phạm vi | Chỉ `ui/**` |

Lưu ý khi tái hiện: test đối chiếu hợp đồng đọc `../.contracts/*.yaml`, nên cây `ui/` phải nằm đúng trong kho.

## 2. Đọc mã theo quyết định của plan

| # | Kết quả |
|---|---|
| Q1 | `use_subtitle_view` gộp board theo khung hình. Nó ack `paintTarget.seq` lớn nhất, sau hai `requestAnimationFrame` kể từ lúc commit; `acknowledgeOnReceipt` mặc định `false`. Trong Chromium thật đo được 22-51 ms từ lúc engine gửi tới lúc báo đã vẽ (audit tích hợp) |
| Q2 | Khóa dòng `session_id:segment_id`. Chữ tạm không ghi đè chữ chốt. Bản dịch gắn vào đúng dòng. Bỏ khung có `seq` không lớn hơn khung cuối. Giữ 50 dòng trong bộ nhớ, hiện 6 |
| Q3 | Chiều suy từ gói: bỏ gói `integrity = failed`; gói `asr` cho chiều "chỉ phụ đề"; `mt` cho các chiều có nguồn được nghe |
| Q4 | `GET /machine/profile`; 404 thì hiện "Đang đo máy (khoảng 20-60 giây)…" rồi gọi `assess`. Cửa sổ chỉ phụ đề không đo máy |
| Q5 | Hạn chờ theo từng điểm: assess 180 s, start 60 s, stop 30 s, còn lại 10 s |
| Q6 | `client_id` mới khi thẻ được mở bằng fragment. Lệch plan đã khai: không dùng `noopener` mà tự đặt `opener = null`, vì `noopener` làm `window.open` luôn trả `null`, không phân biệt được bị chặn. **Chấp nhận** |
| Q7 | Đủ 11 `notice_code`, mỗi mã có câu, mức và tác động lên trạng thái phiên |
| Q8 | F1 (cấm `localStorage` trong adapters) có. F3 có. N2 có. **F2 không có test** (mục 3) |

Lệch luật phủ I6 đã khai: `rejected_input` của start/probe không có bước walkthrough (ô là danh sách đóng). **Chấp nhận**, đã chứng minh ở test trang.

## 3. Phép cắn (18 + 3 biến thể, Orchestrator tự viết)

**15/18 bị bắt.**
- Bị bắt ở test: ack ngay khi nhận; ack sau một khung; khóa dòng bỏ `session_id`; chữ tạm muộn ghi đè chữ chốt; cửa sổ phụ đo máy; gói `failed` vẫn cho chiều; `translation_failed` không kết thúc phiên; hạn chờ assess 60 s; 404 hồ sơ thành lỗi; chữ phụ đề ra console; không cắt `opener`.
- Bị bắt ở lint: `localStorage` trong `scaffold_ui/adapters.ts` (F1).
- Bị bắt ở typecheck: chép lại khung đã nhận, dùng lại `client_id` ở cửa sổ phụ, trạng thái phiên không lấy từ khung. Ba phép này được chạy lại với biến thể qua mặt cả typecheck lẫn lint: cả ba **bị vitest bắt**.

Ba phép sống:

| Mã | Phép cắn | Phân loại |
|---|---|---|
| V12 | Bỏ `window.location.reload()` khi `hashchange` có fragment | **Thiếu test.** Báo cáo khai "F2 (test cho `hashchange`)" đã làm, nhưng không có test nào nhắc tới `hashchange` → F1 |
| V18 | `assessRequest` thành `force_recalibration: true` | **Thiếu test.** Mỗi lần mở giao diện sẽ đo lại máy 20-60 s mà không test nào đỏ → F2 |
| V03 | Bỏ phép bảo vệ `seq` bên trong `requestAnimationFrame` | Có thể thừa, vì phép bảo vệ bên ngoài đã chặn. Chưa chứng minh → F3 |

## 4. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Nhẹ (lời khai sai) | F2 của U-001 khai đã có test, thực tế chưa có. Mã đúng (`main.tsx` tải lại khi `hashchange` có fragment) | U-003 D1. Prompt U-003 nhắc: chỉ ghi "đã có test" khi đã làm hỏng mã và thấy test đỏ |
| F2 | Nhẹ | Không test nào khóa `force_recalibration: false` của đường khởi động | U-003 D2 |
| F3 | Ghi chú | V03 | U-003 D3 |
| N1 | Ghi chú | Danh sách micro có thiết bị không phải micro (`Stereo Mix`, loa) và tên thô của trình điều khiển Bluetooth | Backlog mục 19 (engine) |
| N2 | Ghi chú | Thử micro ở −54,7 dBFS vẫn `ok` khi người dùng im lặng: `too_quiet` là ngưỡng của engine. Lời khuyên trên trang nên nói "hãy nói trong lúc thử" | U-004 |
| N3 | Ghi chú | Người dùng bấm Dừng thì không có thông báo trong luồng; giao diện đọc lại `GET /session/current` mỗi 30 s | Backlog mục 17 |
| N4 | Ghi chú | Dải `subtitle_font_scale` không có trong hợp đồng | Backlog mục 16; U-003 P7 làm không cần |
| N5 | Ghi chú | `rAF` dừng khi thẻ bị ẩn: board và ack chỉ cập nhật khi thẻ hiện. Đúng nghĩa "đã vẽ". B-004 cần thẻ đang hiện | Ghi vào plan B-004 |

## 5. Chưa kiểm

- Việc 4 bước 2-7 trên Windows: chọn và thử micro thật, phiên micro, hai thẻ trong Edge/Chrome, chỉ phụ đề vi→vi, rút micro.
- Khi chủ dự án đặt `cal_vi.wav`/`cal_en.wav`, chủ dự án tự làm theo `walkthrough.yaml` của ba trang.
- `window.open` trong Edge/Chrome thật. Trong Chromium của Orchestrator, nó mở thẻ mới đúng.
