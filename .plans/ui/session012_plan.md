# Plan phiên 012 — ui, CLOUD (U-007b: màn phiên hội thoại, ngôn ngữ đọc, sao chép, nhập gói trong Cài đặt, dịch trang ẩn)

Mã: U-007b · Soạn: Orchestrator, 05/11/2026 · Bản 1.0 · Hợp đồng **2.0.0** (làm rõ 05/11, cùng số phiên bản) · Quy tắc cloud: `.plans/cloud_run.md` · Ước 6-8 giờ. Chạy song song với E-014b-code và B-006 (`.plans/lanes/wave25c.toml`, làn U-007b). Engine **chưa** có `POST /session/lane` thật: code theo hợp đồng, kiểm bằng engine giả đúng hợp đồng.
Nguồn: roadmap v2 (U-007b, mục 6 và 7), audit ui 011c (C3), audit R-001 (R1-02), `results/ui/u007a_report.md`.

## Điểm quan trọng khi chạy cloud

Credits hết hạn **14:59 (GMT+7) 05/11**. Sau **mỗi Việc**: `npm run check` xanh, commit (`CAC: U-007b step N ...`), `git push origin cloud/u007b` (kể cả nhánh `claude/...` môi trường giao). Việc chưa xong khi hết giờ vẫn nằm trên nhánh; báo cáo nói rõ làm tới đâu. Ưu tiên theo thứ tự việc; **cắt trước** theo danh sách cắt (mục cuối) nếu trễ.

## Đọc trước

`CLAUDE.md` (2, 4, 5, 6, 9); `.plans/cloud_run.md`; plan này; hợp đồng 2.0.0: luật "Nhiều làn trong một phiên", "Thứ tự và định danh", `lane_info`, `lane_switch_request/result`, `display_item`, `session_notice` + `lane_ready`/`lane_switched`, `user_settings` (`read_language`), `POST /session/lane`; `.plans/ui/session011_plan.md`, `results/ui/u007a_report.md`, `results/ui/u007a_fake_engine.mjs`; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`), WCA `07`. `cd ui && npm ci`; `npm run check` mốc (kỳ vọng 0 đỏ trên `master`).

## Quyết định đã chốt (Q3-Q7 roadmap v2 §6; chi tiết bổ sung của Orchestrator)

| # | Quyết định |
|---|---|
| D1 | Nút làn gắn **tên ngôn ngữ** của làn (không "Làn 1/2"); làn đang nghe nổi rõ; **không** hiện chữ "làn" cho người dùng ở bất kỳ đâu (nhãn trợ năng dùng "Nghe tiếng Việt"/"Listen to Vietnamese") |
| D2 | Làn `ready = false`: nút **khóa** + hiệu ứng chờ (vòng quay), bỏ qua cả Space và phím số; không gọi API cho tới khi `ready` (409 chỉ để chặn lời gọi sai) |
| D3 | **Space** xoay vòng qua các làn `ready` (từ trạng thái không làn nào nghe → làn đầu); **phím 1-9** chọn thẳng làn thứ N (`ready`); bấm lại phím số (hoặc nút) của làn **đang nghe** → trạng thái **không làn nào nghe** (`lane_id = null`). Phím tắt không hoạt động khi tiêu điểm ở ô nhập/hộp thoại/danh sách chọn; Space không được kích hoạt nút đang có tiêu điểm hai lần (chặn mặc định khi xử lý toàn cục). Trạng thái hiện cả bằng chữ (đọc màn hình): "Đang nghe: Tiếng Việt"/"Không nghe" |
| D4 | **Dòng thời gian chung**: mỗi câu (theo `segment_id`) là một khối; sắp theo **thời điểm câu bắt đầu** (`stream_ms` của bản tin đầu của câu), không theo thứ tự bản tin đến (câu chốt muộn của làn cũ đến sau chữ tạm của làn mới phải về đúng chỗ) |
| D5 | **Ngôn ngữ đọc** (`read_language`, lưu qua `PUT /settings`): mỗi khối hiện câu bằng ngôn ngữ đọc: nếu ngôn ngữ nói = ngôn ngữ đọc thì hiện câu gốc, nếu không thì hiện bản dịch sang ngôn ngữ đọc; chưa có bản dịch thì hiện chữ gốc kèm dấu chờ (không để trống); `show_source_line` (cài đặt có sẵn) hiện thêm dòng gốc nhỏ. `read_language = null` → mặc định là ngôn ngữ giao diện nếu có trong phiên, không thì ngôn ngữ của làn đầu. Hiển thị ngôn ngữ của khối bằng nhãn ngắn (mã hoặc tên) |
| D6 | **Sao chép toàn bộ**: theo thứ tự thời gian, mỗi câu một khối `[hh:mm:ss] <Tên ngôn ngữ>: <chữ theo ngôn ngữ đọc>` (hh:mm:ss = thời gian trôi qua từ đầu phiên theo `stream_ms`), các khối cách một dòng trống; chỉ câu chốt (không chữ tạm) |
| D7 | Một chiều (một làn): giữ hành vi U-007a (không nút làn) |
| D8 | R1-02: hạn chờ `stop_session` của giao diện ≥ hạn xả của engine (đọc từ hằng số có tên, ≥ 70 s); khi hết hạn: hiện trạng thái "đang dừng" thay vì tuyên bố mất kết nối, hỏi lại `GET /session/current` rồi mới kết luận |

## Việc 1 — Cổng, kiểu, khung cho đổi làn

`POST /session/lane` (`setActiveLane`), `lane_switch_*` đã khai kiểu ở U-007a: thêm Configs/Adapters/Services/Routers đúng iWCA (token, nhãn 200/400/404/409 theo hợp đồng, mọi nhánh lỗi có câu trong từ điển vi/en). Xử lý notice `lane_ready` (làn thành `ready`) và `lane_switched` (làn đang nghe đổi) từ khung WebSocket đến trạng thái phiên; `GET /session/current` dựng lại trạng thái làn khi mở lại trang. Test đối chiếu hợp đồng, adapter thử (lỗi 409/404/mạng).

## Việc 2 — Màn phiên hội thoại

Nút làn, Space, phím số, trạng thái không làn (D1-D3, D7). Hiệu ứng chờ dùng CSS có sẵn/`ProgressNote`-kiểu nhẹ; tôn trọng `prefers-reduced-motion`. Thứ tự tiêu điểm, vai trò ARIA (`radiogroup`/`aria-pressed`, `aria-live` cho "Đang nghe: …"). Không thêm chữ ngoài các câu mới ghi cả hai ngôn ngữ trong từ điển.

## Việc 3 — Dòng thời gian, ngôn ngữ đọc, sao chép

D4-D6; chọn ngôn ngữ đọc ở thanh phiên (nhóm chọn gọn, chỉ các ngôn ngữ có trong phiên); `show_subtitles` giữ tính năng của U-006e (toàn bộ phiên trong bộ nhớ, cuộn, nhảy tới mới nhất, xóa). Test: câu chốt muộn của làn cũ về đúng chỗ; hai làn xen kẽ; sao chép đúng định dạng (kể cả câu chưa có bản dịch, và `read_language` đổi giữa chừng); hiệu năng hiển thị 3000 khối không tệ hơn U-006e.

## Việc 4 — Dừng phiên (D8) và nối lại

Hạn dừng và trạng thái "đang dừng"; mất kết nối giữa phiên hội thoại: nối lại rồi dựng lại làn từ `GET /session/current` (không mất trạng thái nút).

## Việc 5 — Nhập/gỡ gói trong Cài đặt → Nâng cao và dịch trang ẩn

1. Cài đặt có mục **Nâng cao** (thu gọn mặc định) chứa trang Gói ngôn ngữ (nhập gói bằng tải tệp lên ở chế độ web, gỡ gói; `native_dialogs` ở chế độ desktop như hiện có). Menu chính vẫn hai trang. Giữ hành vi nhập/gỡ/hỏi xác nhận/tiêu điểm đã kiểm ở U-005/U-006.
2. **Dịch en/vi** các trang đang ẩn nay hiện ra hoặc còn lại: Gói ngôn ngữ, Chẩn đoán, Kết nối: đưa mọi chữ vào từ điển; **xóa** tệp tương ứng khỏi `HIDDEN_PAGE_FILES` của test quét (`src/tests/i18n_source_scan.test.ts`): sau phiên này danh sách đó phải **rỗng hoặc chỉ gồm tệp có lý do ghi rõ**. Lời nhắc: trang Chẩn đoán/Kết nối nếu vẫn không nằm trên menu, vẫn phải dịch (mã chết thì xóa, nhưng "Lưu tệp báo lỗi" ở Cài đặt phải còn).
3. Bản English: ngắn, tự nhiên; bảng chuỗi vi/en trong báo cáo cho chủ dự án rà.

## Việc 6 — Kiểm và báo cáo

1. `npm run check` **×3 xanh hoàn toàn**; `npm run build`; quét URL ngoài; kích thước `dist` trước/sau.
2. Phép cắn (mỗi phép đỏ ≥ một test, khôi phục sau): (a) Space cho phép làn chưa ready; (b) phím số chọn làn khóa; (c) bấm lại làn đang nghe không về "không nghe"; (d) dòng thời gian theo thứ tự đến thay vì thời điểm bắt đầu; (e) sao chép có chữ tạm; (f) sao chép sai định dạng giờ; (g) `read_language` bỏ qua; (h) phím tắt chạy khi tiêu điểm ở ô nhập; (i) hạn dừng 30 s; (j) mở lại trang làm mất trạng thái làn; (k) chữ Việt lọt ngoài từ điển.
3. Kiểm bằng trình duyệt thật (Playwright/Chromium) với engine giả **mở rộng** `results/ui/u007b_fake_engine.mjs` (hai làn, `lane_ready` trễ, `POST /session/lane` 200/409, câu chốt muộn của làn cũ, `GET /session/current`): ảnh chụp trang hội thoại EN và VI, làn khóa, xoay vòng Space, sao chép. **Chưa kiểm với engine thật.**
4. Báo cáo `results/ui/u007b_report.md`: một dòng; tiến độ từng Việc; mốc và ×3; bảng phép cắn; bảng test cũ → mới; bảng chuỗi vi/en mới; kiểm kê chuỗi; `git diff --name-only origin/master...HEAD`; chưa kiểm; việc cần Orchestrator quyết. Nhánh `cloud/u007b`.

## Danh sách cắt (nếu trễ, theo thứ tự cắt trước)

(1) Phím số chọn thẳng (chỉ giữ Space và nút); (2) Sao chép theo ngôn ngữ đọc (chỉ định dạng cố định, ngôn ngữ nói); (3) Việc 5.1 mở lại nhập gói (giữ 5.2 dịch); **Không cắt:** khóa làn chưa ready, thứ tự theo thời điểm bắt đầu, D8, quét chuỗi (mọi chữ qua từ điển).

## Điều không làm

Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không `npm install`, không thêm thư viện, không đổi `package*.json`. Không `localStorage`. Không sửa test cho qua (đổi theo giao diện mới thì ghi bảng cũ → mới). Không thêm trường/điểm giao tiếp ngoài hợp đồng.

## Dừng và báo khi

Cần trường, mã lỗi, điểm giao tiếp ngoài hợp đồng; hợp đồng mâu thuẫn với một quyết định D1-D8; không đủ thông tin để sắp theo thời điểm bắt đầu (nêu lý do và dữ liệu `display_item` có).
