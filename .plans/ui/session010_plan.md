# Plan phiên 010 — ui (U-006e: gỡ cửa sổ phụ đề lớn, đo máy ngầm hoàn toàn, đọc lại và sao chép toàn bộ phiên)

Mã trong roadmap: U-006e · Soạn: Orchestrator, 02/11/2026 · Bản 2.0 (thay bản 1.0 cùng ngày, chưa chạy) · Trạng thái: chính thức
**Hợp đồng 1.3.0** (chủ dự án duyệt 02/11). Chạy **song song** với E-012 (đợt 22, `.plans/lanes/wave22.toml`, làn U-006e). Ước 4-6 giờ, một phiên.

## Quyết định của chủ dự án (02/11 11:15-11:39)

| # | Quyết định |
|---|---|
| Q1 | **Gỡ hẳn "Mở cửa sổ phụ đề lớn"** (mở phụ đề trong trình duyệt): một tính năng chỉ để đổi lấy khung to hơn 10-20% là không đáng. Gỡ luôn hai lỗi đi kèm (thông báo "bị chặn" sai trong bản đóng gói; cửa sổ mở sau thiếu câu cũ) |
| Q2 | **Đo máy chạy ngầm, giao diện không hiện gì về nó** — không lúc đang đo, không kết quả, không cảnh báo máy yếu, không lời khuyên. Người dùng không làm được gì với thông tin đó, và phép đo chỉ tương đối. Engine tự lo phần đo sai (E-012) |
| Q3 | **Giữ và đọc lại mọi câu từ lúc bắt đầu phiên**, thay cho 50 dòng. Mang ra ngoài bằng **một nút sao chép** (không lưu tệp) |

**Nguyên tắc chung của phiên** (chủ dự án): giao diện đã sạch, gọn; chỉ hiện thông tin người dùng **làm được gì đó**. Không thêm chữ mới ngoài đúng các câu plan cho phép ở dưới.

## Chẩn đoán (đã đọc mã, kiểm lại)

- Q1: vỏ desktop đặt `OPEN_EXTERNAL_LINKS_IN_BROWSER = True` → `window.open` trả `null` → `createWindowOpener` báo "bị chặn" (`scaffold_ui/adapters.ts`). Cửa sổ mới đăng ký `last_seq = 0` nên không có câu cũ.
- Q2: `MachineWarning` (`SessionPage.tsx`) hiện `ProgressNote(progressText)` lúc `checking` và `Alert(tierText, adviceTexts)` khi có cảnh báo; trang ẩn `machine_check` có chọn mức tay (`set_tier`) và lời khuyên. `use_app_startup.ts` gọi kiểm tra máy một lần mỗi lần mở (engine trả hồ sơ cũ ngay hoặc hiệu chuẩn 20-60 s). Bắt đầu khi chưa có hồ sơ → `ERR_NOT_READY`.
- Q3: `show_subtitles/configs.ts` `maxLinesInMemory: 50` (`lines.slice` ở `services.ts`). Hợp đồng 1.3.0 thêm `GET /subtitles/transcript` → `session_transcript { session_id, last_seq, truncated, messages }` (đọc nguyên văn kiểu và chú thích trong `data_schema`).

## Việc 0 — Đọc và đo mốc

`CLAUDE.md` (2, 4, 5, 6); plan này; hợp đồng 1.3.0 (changelog 1.3.0, `session_transcript`, `get_transcript`, luật fragment); `session009_plan.md`, `results/ui/u006d_report.md`; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`), WCA `07`. Mã: `screens/pages/session/`, `screens/pages/subtitles_only/`, `screens/pages/machine_check/`, `screens/shared/SubtitleBoard.tsx`, `screens/use_app_startup.ts`, `screens/app_root.tsx`, `main.tsx`, `screens/navigation*.ts`, `page_keys.ts`, `logic/workflows/scaffold_ui/`, `show_subtitles/`, `check_machine_ui/`. **`npm run check` trước khi sửa**, dán tổng kết (mốc 1327). Engine chạy song song (E-012) nên `GET /subtitles/transcript` **chưa có** trên engine thật đến cuối đợt: code theo hợp đồng, test bằng adapter giả đúng hình dạng; kiểm thật ghi "chưa kiểm" nếu engine chưa xong.

## Việc 1 — Gỡ cửa sổ phụ đề lớn (Q1)

1. Gỡ sạch, không mã chết: nút, `WindowNotice`, `openWindow`, `windowResult`; `openSubtitlesOnlyWindow` (Router, Service), cổng `WindowOpener`, `createWindowOpener`, `windowBlockedText`; trang `subtitles_only` (trang, `walkthrough.yaml`, test); nhánh `view=subtitles_only` ở `main.tsx`/`app_root.tsx`; Config chỉ phục vụ nó.
2. Luật fragment 1.3.0: khóa lạ (kể cả `view=subtitles_only`) **bị bỏ qua**, mở giao diện chính bình thường (có test).
3. Giữ nguyên `client_id`, cách đăng ký luồng của cửa sổ chính, `SubtitleBoard`, `use_subtitle_view`.

## Việc 2 — Đo máy ngầm hoàn toàn (Q2)

1. Bỏ **mọi** chữ về đo máy khỏi giao diện: `MachineWarning` (đang đo, mức máy, lời khuyên), trang `machine_check` cùng mục điều hướng/khóa trang (nếu còn), client `set_tier`, `adviceTexts`, `tierText`, `tierChoiceLabels`, `progressText`… và test của chúng. Phần `check_machine_ui` còn lại chỉ: gọi kiểm tra máy lúc mở (như hiện nay) và cho trang Mở phiên biết **đã sẵn sàng / đang đo / thất bại**. Hợp đồng và engine **giữ** `set_tier`, `advice` (bench và engine dùng); ui chỉ không gọi.
2. **Bắt đầu trong lúc đang đo:** bấm được; nút chuyển sang hình chờ của `starting` (không chữ mới), tên truy cập "Bắt đầu (đang chuẩn bị)"; khi đo xong → **tự gọi `start_session`** với lựa chọn lúc bấm. Bấm Dừng hoặc đổi chiều dịch/micro trong lúc chờ → hủy yêu cầu chờ. Không bao giờ để người dùng thấy `ERR_NOT_READY` do đo chưa xong.
3. **Đo thất bại** (lỗi gọi `run_assessment`): không hiện gì lúc đó. Khi người dùng bấm Bắt đầu: gọi kiểm tra máy lại **một lần** (chờ như mục 2); vẫn thất bại với `ERR_PACK_MISSING`/`ERR_PACK_INVALID` → một thẻ lỗi Bắt đầu: **"Thiếu tệp của ứng dụng. Hãy cài lại Live Translate."**, giữ "Chi tiết kỹ thuật" như lỗi không phải micro (T4 của U-006d); lỗi khác → đường lỗi Bắt đầu hiện có.
4. `aria-live` chữ-ẩn: lúc chờ đọc "Đang chuẩn bị"; không đọc mức máy.
5. Test: mọi trạng thái đo (`checking`, `ready` cả ba mức, có/không lời khuyên, `failed`) → **không có chữ nhìn thấy nào** về đo máy (allowlist `visible_text`); Bắt đầu lúc `checking` → chờ rồi tự bắt đầu đúng lựa chọn; hủy chờ; thất bại → thử lại một lần → thẻ "cài lại".

## Việc 3 — Đọc lại toàn bộ phiên và sao chép (Q3)

1. **Không còn giới hạn 50:** giao diện giữ mọi câu chốt và bản dịch của phiên trong RAM. Giữ một giới hạn an toàn có tên (≥ 20000 bản tin, ngang giới hạn engine) chỉ để không phình vô hạn; không ghi đĩa, không localStorage.
2. **Nạp lại từ engine** khi mở trang, tải lại trang, hoặc nối lại sau mất kết nối: gọi `GET /subtitles/transcript`, dựng bảng từ `messages`, rồi mở luồng với `last_seq` = `last_seq` của bản chụp (không hụt, không trùng; bỏ trùng theo `seq` phòng hờ). Nối lại ngắn đang dùng `last_seq` cũ vẫn giữ như hiện nay nếu đơn giản hơn — ghi lựa chọn.
3. **Vòng đời:** dừng phiên → nội dung **còn**, đọc và sao chép được; bắt đầu phiên mới → bảng xóa (theo `session_id` mới); "Xóa phụ đề" → xóa khung và **không hiện lại khi nạp lại**: nhớ `seq` đã xóa tới theo `session_id` trong `sessionStorage` (trạng thái xem của thẻ, không phải cài đặt; quy ước 12 vẫn đúng). `truncated = true` → không hiện gì thêm.
4. **Cuộn lại:** người dùng cuộn lên đọc được tới câu đầu phiên; đang cuộn lên thì dòng mới **không kéo** khung xuống; về cuối thì theo dõi lại (dùng `FollowScroll` hiện có, sửa nếu cần). Bố cục, cỡ chữ, cách hiện dòng mới giữ như U-006c/d.
5. **Nút sao chép:** một nút biểu tượng cạnh "Xóa phụ đề", tên truy cập và tooltip "Sao chép toàn bộ". Chép mọi câu chốt (và bản dịch) đang có trong khung, đúng thứ tự, **không chữ tạm**, không giờ: chế độ dịch mỗi câu hai dòng (gốc, dịch) cách nhau một dòng trống; chế độ chỉ phụ đề mỗi câu một dòng. Câu chưa có bản dịch → chỉ dòng gốc. Khóa nút khi khung rỗng. Phản hồi: biểu tượng đổi thành dấu tích ~2 giây và `aria-live` "Đã sao chép"; thất bại → "Không sao chép được." một lần (chữ ngắn, biến mất sau vài giây). `navigator.clipboard.writeText`, dự phòng `execCommand('copy')` (WebView2 trên 127.0.0.1 là ngữ cảnh an toàn; kiểm thật trong bản đóng gói là việc của chủ dự án).
6. **Hiệu năng:** phiên dài phải mượt. Đo trong trình duyệt thật: dựng 3000 câu kèm bản dịch rồi đẩy chữ tạm 5 lần/giây trong 30 giây — thời gian vẽ mỗi bản tin (Performance API), không giật cuộn. Chỉ dòng đang thay đổi được vẽ lại (memo); dùng ảo hóa danh sách **chỉ khi** đo thấy cần, không thêm thư viện. Dán số đo; không đo được thì "chưa kiểm".

## Việc 4 — Test, phép cắn, checkpoint

1. **Phép cắn** (mỗi phép đỏ ≥ một test): (a) khôi phục nút cửa sổ phụ đề lớn; (b) `checking` hiện chữ đo máy; (c) `ready` + `caution` hiện cảnh báo; (d) Bắt đầu lúc `checking` gọi `start_session` ngay; (e) không tự bắt đầu sau khi đo xong; (f) URL có `view=subtitles_only` làm hỏng ứng dụng; (g) giới hạn 50 dòng trở lại; (h) không nạp transcript khi nối lại; (i) subscribe bằng `last_seq = 0` sau khi nạp (hụt câu); (j) sao chép gồm chữ tạm; (k) "Xóa phụ đề" bị nạp lại; (l) dừng phiên xóa nội dung.
2. Test đối chiếu hợp đồng phía ui cho `session_transcript` (adapter đọc đúng kiểu, bỏ trường thừa của output theo quy ước 4). Bảng test cũ → mới; test của phần bị gỡ ghi từng cái.
3. Khối checkpoint `last_updated_by: coding-agent@<ngày>#U006e`.
4. `npm run check` **xanh 3 lần liên tiếp**; `npm run build`; quét URL ngoài; kích thước `dist` trước/sau.

## Điểm dễ sai

1. Để mã chết sau khi gỡ (cổng, entity, config, chuỗi, khóa trang).
2. Ẩn chữ đo máy mà không xử lý Bắt đầu sớm (người dùng gặp lỗi khó hiểu).
3. Thêm chữ mới ngoài các câu plan cho phép.
4. Nạp transcript rồi subscribe sai `last_seq` → hụt hoặc trùng câu.
5. Vẽ lại cả 3000 dòng mỗi chữ tạm.
6. Bịa trường/điểm giao tiếp ngoài 1.3.0 (điều cấm 3): dừng và báo.

## Ràng buộc nối tiếp

Không tiến trình nền ngoài repo; máy chủ thử dừng **đúng PID**; cấm `taskkill /IM`; không tệp tạm ngoài repo. Không sửa `engine/` (làn E-012 đang chạy song song). `results/ui/u006e_*` là tệp mới.

## Dừng và báo khi

Cần đổi engine hoặc hợp đồng ngoài 1.3.0; mã khác phụ thuộc phần sắp gỡ mà không gỡ sạch được; test cũ mâu thuẫn trực tiếp.

## Tiêu chí hoàn tất

- Danh sách tệp xóa/sửa; không còn chuỗi/mã của phần đã gỡ.
- Bảng phép cắn (a)-(l); số đo hiệu năng; bảng test cũ → mới.
- `npm run check` ×3 xanh, build xanh, không URL ngoài.
- `check_scope --lanes-file .plans\lanes\wave22.toml check`: làn U-006e chỉ `ui/**` và `results/ui/u006e_*`.
- **Chưa kiểm, ghi thẳng:** với engine thật (nếu E-012 chưa xong); bản đóng gói (sao chép trong WebView2, đo máy lần đầu, Bắt đầu tự chạy sau khi đo).
