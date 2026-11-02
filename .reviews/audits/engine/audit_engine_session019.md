# Audit phiên 019 — engine (E-012: nội dung phiên, đo máy lại một lần)

Orchestrator · 02/11/2026 · Đối chiếu `.plans/engine/session019_plan.md`, `results/engine/e012_report.md`, hợp đồng 1.3.0.

**Kết luận: Đạt.** Số tôi nhìn tận nơi khớp lời báo cáo; hai điểm lệch plan đều là lệch của plan, không phải của agent.

## 1. Tự chạy lại

| Việc | Báo cáo | Kết quả tôi nhận |
|---|---|---|
| `pytest engine\tests` | 2197 passed, 38 skipped (×3) | chủ dự án chạy 13:15: **2197 passed, 38 skipped**, 1 cảnh báo, 117 s |
| Mốc đầu | 2154 + 37 skipped + 2 đỏ có chủ đích | khớp (2 test ghim hợp đồng 1.2.0, đổi theo 1.3.0) |
| `check_scope` | ok, E-012 16 tệp | chủ dự án chạy lại ở lượt thử (xem mục 5) |
| Engine thật + giao diện thật | — | chủ dự án thử 13:41, **mọi kịch bản đạt** (mục 4) |

## 2. Đối chiếu mã (đọc `git diff`)

- **Kho nội dung phiên.** `_transcript` là kho riêng, không dùng chung `_history`. `_record_transcript` chạy trong `_publish` ngay sau khi tăng `_seq`, cùng khóa; `get_transcript` chụp kho và `_seq` trong một lần giữ khóa nên `last_seq` luôn khớp `messages`. Chỉ giữ `source_final` và `translation`; bản tin hay notice của `session_id` khác làm kho xóa; dừng phiên không xóa. Trần `transcript_max_messages = 20000` là Config có tên; vượt thì bỏ bản cũ nhất và `truncated = true`. Không đụng `_history`, `_resume_messages`, `subscribe`.
- **Quy ước 6.** Kho chỉ ở RAM; route và Service không ghi sự kiện mới. Có test khóa: số sự kiện nhật ký không đổi sau `get_transcript` và quét nhật ký sau 29 câu không thấy chữ.
- **Route.** `GET /subtitles/transcript` nằm trong `ROUTES`; các test guard đã tham số hóa theo `ROUTES` nên 401/Host/Origin được phủ cho route mới.
- **Đo lại.** `_needs_remeasure` đúng ba điều kiện (`below_minimum`, `calibration`, chưa đánh dấu theo `pack_fingerprint`). Giữ hồ sơ mức cao hơn, bằng nhau lấy hồ sơ mới. Đo lại lỗi (`PortFailure`) giữ hồ sơ cũ, **không đánh dấu**, `assess` vẫn 200. Dấu đo lại ở tệp riêng cạnh hồ sơ (`RemeasureMarker`, hậu tố `.remeasured` là Config), ghi nguyên tử; **không đổi** `machine_profile` hay hình dạng tệp hồ sơ. Chạy trong lời gọi `assess` nên không chặn `start_session`.
- **Phép cắn.** 9/9 bị bắt. Phép (d) là phép đua, agent tự ghi chưa lặp để đo tỷ lệ bắt (trung thực).
- **RAM.** 10000 bản tin ≈ 7,8 MB (`tracemalloc`); 20000 ≈ 16 MB là ngoại suy, đã ghi rõ.
- **e2e gói thật.** Phiên 343 s: 75 câu chốt = 75 `final_emitted` trong nhật ký, `truncated = false`.

## 3. Nhận xét

| # | Nội dung | Mức | Xử lý |
|---|---|---|---|
| N-1 | Plan viết "query lạ thì bỏ qua"; lớp HTTP hiện có trả 400 cho mọi GET không có input. Agent giữ hành vi thật và báo | thấp | **chấp nhận, sửa plan chứ không sửa mã**; hợp đồng nói input none |
| N-2 | Hiệu chuẩn lại hỏng kiểu ngoài 404/409/422 (ví dụ kết quả đọc lỗi) làm `assess` trả 500 thay vì giữ hồ sơ cũ | thấp | ghi vào danh sách rà mã toàn bộ |
| N-3 | Đo lại chưa chạy trên máy bận thật; e2e thật chỉ ở mức `recommended`, nhánh đo lại dùng cổng giả | — | chưa kiểm, ghi mục 5 |
| N-4 | Agent lỡ ghi `results/engine/_tmp_base_tail.txt` rồi xóa ngay | thấp | `check_scope` ok, cây sạch; không xử lý thêm |

## 4. Quan sát thật (chủ dự án, engine `web` thật, 13:41)

Bắt đầu phiên, nói, F5 → còn đủ phụ đề, nối tiếp đúng; Dừng → nội dung còn; sao chép; Xóa phụ đề rồi F5 → trống; phiên mới → sạch. Chủ dự án đánh giá "rất ổn, đúng ý".

## 5. Chưa kiểm

1. Nhánh đo lại trên máy bận thật (diệt virus quét sau khi cài); chỉ có test cổng giả.
2. Bản đóng gói; máy yếu thật; phiên rất dài (trên 20000 bản tin).
3. Tôi chưa tự chạy `check_scope` (máy của tôi không có Python 3.11): chủ dự án chạy lại trước khi commit và dán cho tôi nếu khác `ok: true`.

## 6. Việc kế

Gộp commit `CAC:` với U-006e. Bản `--release` kế tiếp là bản đầu tiên có E-012; nhánh đo lại sẽ chạy thật lần đầu ở lần mở app sau khi cài, nếu hồ sơ ra `below_minimum`.
