# Audit tích hợp — đợt 6 (E-009 ∥ U-002)

Orchestrator · 25/10/2026 · **Kết luận: Đạt.**

Lần đầu chạy được, trên cùng một cây gộp:
- engine web thật (E-009);
- giao diện đã biên dịch (U-002) trong Chromium thật, hai thẻ: trang Phụ đề và cửa sổ chỉ phụ đề;
- hiệu chuẩn thật, phiên dịch thật, xuất chẩn đoán trong lúc phiên chạy.

Máy thử: Linux 2 nhân, 8 GB. Probe phần cứng Linux chỉ ở lớp bọc `run_web.py` của Orchestrator; phần còn lại là mã thật, gói thật, mô hình thật. Kịch bản: `integ9.py`.

## 1. Cây gộp

| Phép đo | Kết quả |
|---|---|
| Engine, cả bộ | 1852 + 27 skipped. Còn 1 đỏ chỉ do Linux (audit E-009 F1) và 1 test chập chờn cũ (N3) |
| Ui | `npm ci`; `npm run check` ×3 xanh (507 test); `npm run build` thành công (296 kB JS, 90 kB gzip) |
| Hợp đồng | `check_contract.py` 0 lỗi |
| Phạm vi | E-009 có 29 tệp, đều trong `allow`. U-002 chỉ ghi `ui/**` (chép toàn bộ `ui/src` để thử). Hai làn không giao nhau. Riêng tệp rỗng `%DT%` ở gốc kho không thuộc làn nào: chủ dự án xóa |

## 2. Chạy đầu-cuối

| Bước | Kết quả |
|---|---|
| Nhập 4 gói thật qua `POST /packs/import` | 200 ×4 |
| Đo máy: không có đoạn mẫu / đoạn 2 câu / đoạn 15 s | 404 / 500 (port 422) / 200 sau 42 s, `minimum` |
| Mở giao diện bằng địa chỉ engine in ra | Fragment đã bị xóa. `localStorage` rỗng. `sessionStorage` có `lt.api`, `lt.client_id`, `lt.token`, `lt.view` |
| Trang Chuẩn bị phiên | Tự hiện mức máy ("Mức tối thiểu · Đã đo trên máy này"), lời khuyên `use_light_mode`, bốn chiều suy từ gói (Anh→Việt, Việt→Anh, hai "Chỉ phụ đề") |
| Nút "Mở cửa sổ chỉ phụ đề" | Mở **thẻ mới**: fragment bị xóa, `client_id` khác thẻ chính, không thẻ nào báo bị thay |
| Phiên tệp vi→en, `log_text = true`, theo thời gian thực | 23 `message_sent`. Cả hai thẻ hiện cùng 3 câu chốt kèm bản dịch, không dòng trùng, trạng thái "Phiên đã dừng · Nguồn âm thanh đã kết thúc." |
| `ui_rendered` theo `client_id` | **23 / 23** cho mỗi thẻ. Thời gian từ khi engine gửi tới khi thẻ báo đã vẽ: 22-42 ms và 23-51 ms (trung vị 29-30 ms) |
| Xuất chẩn đoán trong lúc phiên chạy | Mọi `text` trong gói là `null` (nhật ký gốc có 42 dòng có chữ). Không có token |
| Console trình duyệt | 0 dòng; token không có trong console hay nhật ký |
| Dừng engine | thoát mã 0 |

Thời gian 22-51 ms ứng với 2-3 khung hình ở 60 Hz. Đây là bằng chứng trong **trình duyệt thật** rằng `render_ack` được gửi sau khi vẽ, không phải khi nhận (U-001 gửi ngay khi nhận, mất vài ms). U-002 chỉ chứng minh điều này trong jsdom. B-004 có thể dùng mốc này.

## 3. Chưa kiểm

| Hạng mục | Vì sao | Ai làm |
|---|---|---|
| Phiên **micro** thật qua trang Chuẩn bị phiên | Máy thử Linux không có micro. Trên Windows thì engine chưa có đoạn hiệu chuẩn nên chưa bắt đầu được phiên | Chủ dự án, sau khi đặt `cal_vi.wav`/`cal_en.wav` |
| Edge/Chrome thật trên Windows: `window.open`, hai thẻ, rút micro | Như trên | Chủ dự án |
| Số đo phần cứng Windows | Probe Windows | Đã có số của agent; chưa tái hiện |
