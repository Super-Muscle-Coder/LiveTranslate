# Plan phiên 021 — ui, TRÊN MÁY (U-015: dòng thu gọn đúng một hàng, bỏ bung khi chạy, chuyển động Start/Stop theo vũ đạo đã chốt)

Mã: U-015 (v4, nhóm D) · Soạn: Orchestrator, 18/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (không đổi) · Làn U-015 (`.plans/lanes/wave54.toml`) · Ước 4-6 giờ · Trên máy (Windows), micro thật cắm sẵn, không cần mạng.
**Điều kiện mở:** `git status --short` trống; snapshot wave54. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), skill `iwca-implementation`, `.plans/ui/session020_plan.md` và `results/ui/u014_report.md` (U-014), `.reviews/audits/ui/audit_ui_u014.md`, `ui/src/screens/pages/session/SessionPage.tsx`, `use_config_peek.ts`, `ui/src/kit/components/{CompactBar,ChoiceToggles,RecordButton,LevelMeter}/`, `ui/src/kit/tokens/tokens.css` (nhóm motion), `bench/README_dev.md` mục Playwright/Edge (chỉ đọc).

## Nguồn gốc
Chủ dự án thử U-014 (18/11): chức năng đúng nhưng (a) không có chuyển tiếp, phần tử nhảy thẳng; (b) ở Hội thoại các phần tử của dòng thu gọn bị bóp nhỏ và nút Dừng rơi xuống hàng dưới; (c) bung cấu hình khi đang chạy là thừa. Orchestrator đọc mã, xác nhận nguyên nhân: `SessionPage` render `running ? <CompactBar…> : <ba dòng>` (gỡ cây cũ, gắn cây mới; chỉ có mờ 120 ms của `CompactBar`); `ListenStrip` là `Stack` dọc (nút + câu "Đang nghe" + cảnh báo) đặt trong hàng `flex-flow: row wrap` với `min-inline-size: 0`.

## Thiết kế đã chốt (chủ dự án duyệt 18/11; làm đúng, không tự đổi)
**A. Một cây phần tử.** Khối cấu hình là **một** bố cục với trạng thái `expanded` / `compact` (class hoặc thuộc tính dữ liệu), không render hai nhánh. Ba phần tử **bền** (micro, thanh âm lượng, nút Start/Stop) là cùng một thể hiện React ở hai trạng thái (không gỡ, không gắn lại; thanh âm lượng chạy liên tục).
**B. Dòng thu gọn đúng một hàng.**
- Một chiều: micro (ô chọn ở trạng thái khóa) · thanh âm lượng · cặp ngôn ngữ (`pairSummary`, ví dụ `VI → EN`) · nút Dừng.
- Hội thoại: micro · thanh âm lượng · các nút làn (**cùng kích thước** như khi chưa thu; Space và 1-9 như cũ; làn đang nghe nổi bằng trạng thái nhấn) · nút Dừng.
- Phần tử con **không co** (`flex-shrink: 0`). Chỉ khi cửa sổ quá hẹp mới xuống hàng, và nút Dừng **luôn ở cuối hàng đầu**.
- **Bỏ câu "Đang nghe: …"** (cả chữ hiện và chữ ẩn); trạng thái làn cho trình đọc màn hình nằm ở `aria-pressed` và `aria-label` của nút làn (đã có). Ô cảnh báo từ chối đổi làn (nếu có) hiện **dưới** dòng thu gọn, không nằm trong hàng.
**C. Bỏ bung khi đang chạy.** Bỏ `use_config_peek.ts`, nút mũi tên, chế độ chỉ đọc, chữ i18n `session.config.show/hide` nếu không còn dùng, và các test của chúng.
**D. Vũ đạo Start** (khi phiên **đã chạy thật**, không phải lúc bấm; trong lúc chờ nút vẫn hiện trạng thái chờ như nay). Các pha **gối nhau**, tổng ~380 ms, đường cong `cubic-bezier(0.2, 0, 0, 1)`, không nảy, không vượt đà, không làm nhòe:
| Thời điểm | Chuyển động |
|---|---|
| 0-150 ms | Dòng 2-3 và hai nút "làm mới", "thử micro": mờ đi, dịch lên ~6 px |
| 0-240 ms | Micro, thanh âm lượng, nút Start **trượt** tới vị trí trên hàng duy nhất (FLIP bằng Web Animations API) |
| 0-150 ms | Nút Start **biến hình** tại chỗ thành Dừng (màu nền, icon, nhãn), cùng một nút |
| 80-260 ms | Phần mới (`VI → EN` hoặc các nút làn) mờ vào, trượt nhẹ ~8 px; nút làn so le 30 ms mỗi nút |
| 100-380 ms | Khối co chiều cao bằng `grid-template-rows` (`1fr` → `0fr`) của phần bị ẩn; vùng Phụ đề giãn theo bố cục (không có hiệu ứng riêng) |
**E. Vũ đạo Dừng** (~300 ms, nhanh hơn Start): khối giãn trước; dòng 2 rồi dòng 3 mờ vào so le từ trên xuống; ba phần tử bền trượt về; Dừng biến lại thành Start. Áp dụng cho **mọi** lý do kết thúc phiên; thông báo lý do (nếu có) hiện sau cùng.
**F. Không trì trệ.** Chỉ `transform` và `opacity` cộng một `grid-template-rows`; không đổi `height` từng khung bằng JS. Phụ đề neo câu mới nhất ở đáy suốt lúc chuyển, chữ phụ đề không trượt. Ngắt giữa chừng (Dừng khi đang thu, Start khi đang bung) thì **quay ngược từ vị trí hiện tại**, không chờ xong; bấm dồn không chồng hiệu ứng. Focus sang nút Dừng **ngay** khi phiên chạy. Phiên và micro **không bao giờ chờ** hiệu ứng.
**G. Không có hiệu ứng khi:** `prefers-reduced-motion` (đổi ngay; được giữ một lần mờ ≤ 100 ms không dịch chuyển); tải lại trang giữa phiên (vào thẳng `compact`, trạng thái từ `session_state`).
**H. Token.** Thời lượng và đường cong là token có tên trong `tokens.css` (nhóm motion), không số rời trong mã. Được chỉnh mỗi thời lượng trong ±20 % sau khi xem đoạn quay; ghi số cuối cùng và lý do.

## Phạm vi ghi
`ui/**`, `results/ui/u015_*`. Script chụp/quay đặt ở `results/ui/u015_capture.py`, chạy bằng `bench\.venv\Scripts\python` (đã có Playwright; **không** `playwright install`, dùng Edge cài sẵn, kênh `msedge`). Không sửa `bench/`, engine, hợp đồng.

## Việc
1. Dựng lại khối theo A-C; sửa `CompactBar`/`ListenStrip` cho B (nút làn không bọc trong `Stack` dọc trong hàng).
2. Chuyển động theo D-H; một hook hoặc tiện ích FLIP trong `screens/pages/session/` (hoặc `kit` nếu dùng chung), đo trước/sau bằng `getBoundingClientRect`, chạy bằng `element.animate`, hủy/đảo bằng `Animation` đang chạy.
3. **Test** (vitest): một cây phần tử (cùng nút DOM của micro, thanh âm lượng, nút Start/Stop trước và sau khi chạy); dòng thu gọn ở hai chế độ có đúng phần tử, không còn câu "Đang nghe", không còn nút bung; nút làn trong dòng thu gọn đổi làn và `aria-pressed` đúng; Space vòng các làn; bung ở mọi lý do kết thúc; tải lại vào thẳng `compact` không gọi `animate`; `prefers-reduced-motion` không gọi FLIP; thứ tự các pha (kiểm thứ tự/độ trễ khai báo cho `animate`, dùng `animate` giả); ngắt giữa chừng gọi đảo/hủy; focus về Dừng ngay. Phép cắn: render hai nhánh lại → test "một cây" đỏ; cho phần tử co (`flex-shrink` mặc định) không bắt được bằng jsdom → thay bằng kiểm ảnh ở việc 5; bỏ đảo khi ngắt → test ngắt đỏ.
4. Test cũ bị đổi do C và B (câu "Đang nghe", nút bung, `use_config_peek`): sửa hoặc gỡ có lý do, giữ ý kiểm còn hiệu lực; bảng trong báo cáo (tên · khẳng định cũ · mới · lý do).
5. **Bằng chứng thị giác** (bắt buộc, `u015_capture.py`, engine `--mode web --data-root E:\LiveTranslate_work\try_ru`, cửa sổ 1280×800 và một cửa sổ hẹp 800×700): ảnh `results/ui/u015_shot_<mode>_<state>.png` cho một chiều và hội thoại (3 làn) ở `expanded` và `compact`, cộng ảnh cửa sổ hẹp ở `compact` hội thoại; đoạn quay (`record_video_dir`) Start và Dừng ở hai chế độ; **đo khung hình** trong lúc chuyển bằng `requestAnimationFrame` chèn vào trang: ghi số khung, khung dài nhất, số khung > 32 ms. Phiên chạy bằng micro thật của máy (im lặng cũng được).
6. `npm run check` ×3 (dòng tổng, 0 failed), `npm run build`.

## Giao
`results/ui/u015_report.md`: kết luận một dòng; bảng A-H đã làm; số thời lượng cuối cùng (token); bảng test cũ đổi/gỡ; test mới và phép cắn; dòng tổng ×3; build; danh sách ảnh và đoạn quay; số đo khung hình; **chưa kiểm** (máy tối thiểu). Checkpoint theo iWCA.

## Không làm
Không thêm thư viện (`npm install`), không `playwright install`, không đổi hành vi ngoài mục A-H, không ghi cứng ngôn ngữ, không `localStorage`, không sửa ngoài phạm vi ghi, không `git add/commit/push`, không `git worktree`.

## Dừng và báo khi
Không giữ được một cây phần tử mà không viết lại trang; khung hình > 32 ms quá 5 % số khung trong lúc chuyển (báo kèm số, không tự giảm hiệu ứng); Playwright không mở được Edge; cần đổi engine.
