# Plan phiên 009 — ui (U-006d: vòng đời thông báo micro/cửa sổ, bố cục Cài đặt)

Mã trong roadmap: U-006d · Soạn: Orchestrator, 02/11/2026 · Bản 1.0 · Trạng thái: chính thức
**Chạy sau khi U-006c đã audit (Đạt) và commit (đã xong 02/11 sáng).** Phiên nhỏ, ước 2-4 giờ, **một phiên là đủ**. Hợp đồng **1.2.0, không đổi**; không engine, không packaging.

> **Đợt 21:** một làn (U-006d), `.plans/lanes/wave21.toml`.

**Nguồn:** thử tay của chủ dự án trên bản dựng `8f2c5b4` (02/11 sáng) và Orchestrator **tự tái hiện** hai lỗi trên engine thật (micro bị tắt quyền). Hai việc phát hiện: (1) trạng thái thông báo lộn xộn, (2) bố cục Cài đặt làm khung Xem trước bị khuất chữ. Cả hai **chỉ nằm trong `ui/`**.

## Chẩn đoán đã có (đọc kỹ, đừng làm lại từ đầu, nhưng kiểm lại bằng mắt và dán bằng chứng)

Đọc `screens/pages/session/use_session_setup.ts`, `SessionPage.tsx` (`ControlStrip`, `ProbeBlock`, `BoardNotices`, `WindowNotice`), `record_state.ts`, `logic/workflows/choose_session/configs.ts` (`probeTexts`, `probeGuides`, `errorMessages`), `configs/layer_configs.ts` (`guides.micPermission`, `ERR_DEVICE_UNAVAILABLE`), `screens/shared/MicBlockedAlert.tsx`, `OperationNotice.tsx`, `show_subtitles` (`openSubtitlesOnlyWindow`, `windowBlockedText`).

| # | Hiện tượng (đã tái hiện) | Nguyên nhân thấy trong mã |
|---|---|---|
| H1 | **Thử micro → Bắt đầu**: thẻ cam "Không mở được micro" biến mất, chỉ còn khối đỏ. **Bắt đầu → Thử micro**: hiện cả hai | `start()` gọi `setProbeResult(null)`; `probe()` không động tới `startResult`. Hai khối là hai trạng thái rời nhau, mỗi cái tự xóa theo thao tác, không theo **sự thật** |
| H2 | Cấp lại quyền, bấm Thử micro **thành công** → thẻ cam mất nhưng **khối đỏ của lần Bắt đầu vẫn còn** | `probe()` thành công không xóa `startResult` |
| H3 | Lần Bắt đầu thất bại hiện câu "Hãy chọn micro khác hoặc rút ra cắm lại" kèm "Chi tiết kỹ thuật / Mã lỗi: ERR_DEVICE_UNAVAILABLE / cannot open input stream: PortAudioError" | câu `errorMessages.ERR_DEVICE_UNAVAILABLE` chỉ nói nguyên nhân thiết bị; `OperationNotice` luôn mở chi tiết |
| H4 | Thẻ cam có hai câu thừa: "Không mở được micro này. Hãy chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới. Nếu micro nào cũng không mở được, hãy kiểm tra quyền micro của Windows." và "Quyền micro của trình duyệt không liên quan…" | `probeTexts.open_failed.text`; `guides.micPermission.note` |
| H5 | Chế độ web, "Mở cửa sổ phụ đề lớn": hiện "Trình duyệt đã chặn cửa sổ mới…" **dù cửa sổ vẫn mở**, và dòng chữ **không tự mất** | **Hai lỗi:** (a) nhận biết "bị chặn" có thể sai (cửa sổ mở mà vẫn báo `opened=false`) — **chưa tái hiện được, phải điều tra**; (b) `windowResult` không có điều kiện xóa: không xóa khi mở lại thành công, khi cửa sổ đã mở, hay khi người dùng rời trang |
| H6 | Trang Cài đặt: Phụ đề, Xem trước, Hỗ trợ cùng một hàng; Xem trước bị bóp, chữ mẫu khuất từ cỡ chữ ~100% trở lên | bố cục lưới ba cột |

## Quyết định

| # | Quyết định | Nguồn |
|---|---|---|
| T1 | **Thông báo sinh ra từ SỰ THẬT, không từ sự kiện.** Có **một** nơi giữ "tình trạng truy cập micro" và một hàm thuần suy ra thông báo từ đó. Không còn chỗ nào tự `setXxx(null)` một thông báo của nơi khác | chủ dự án; Orchestrator |
| T2 | **Một thẻ duy nhất** cho "không mở được micro", thay hai khối. Hiện **bất kể thứ tự** Thử micro/Bắt đầu | chủ dự án (02/11 09:38) |
| T3 | **Câu chữ chừng mực** (engine không phân biệt chặn quyền với micro bận/rút ra; hợp đồng chỉ có `ERR_DEVICE_UNAVAILABLE`): giao diện **không khẳng định** "app không có quyền", mà gợi ý hai khả năng. Không thêm trường hợp đồng | chủ dự án; Orchestrator |
| T4 | Với lỗi micro này **bỏ** mã lỗi và "Chi tiết kỹ thuật" khỏi mắt nhìn. Các lỗi khác (xung đột, gói hỏng, nội bộ…) **giữ** chi tiết (hỗ trợ cần) | chủ dự án |
| T5 | Cài đặt: **hai hàng**. Hàng 1: Phụ đề và Hỗ trợ cạnh nhau; hàng 2: Xem trước **một mình**. Màn hẹp: xếp dọc, Xem trước vẫn đứng riêng | chủ dự án |

## Việc 0 — Đọc và đo mốc

`CLAUDE.md` (mục 2, 4, 5, 6); plan này; plan U-006c (`session008_plan.md`) và `results/ui/u006c_report.md` (mục "Cần Orchestrator biết"); skill iWCA (I3-I6) và WCA `07`; các tệp ở "Chẩn đoán". **`npm run check` trước khi sửa, dán dòng tổng kết** (mốc: 1300 test).

## Việc 1 — Mô hình trạng thái "tình trạng truy cập micro" (H1, H2, H3)

1. **Sự thật được giữ** (đặt ở một nơi theo iWCA: hàm thuần có test, logic tier hay hook màn hình tùy bạn quyết, **nêu lý do trong báo cáo**):
   - `probe`: kết quả **Thử micro gần nhất** (`status` ∈ ok / digital_silence / too_quiet / open_failed) hoặc chưa có;
   - `start`: kết quả **Bắt đầu gần nhất**: thành công, bị từ chối với mã nào, hay chưa có.
2. **Điều kiện xóa** (mỗi sự thật chỉ bị xóa/thay bởi **sự kiện làm nó hết đúng**, không bởi thao tác của việc khác):

| Sự thật | Bị xóa/thay khi |
|---|---|
| `probe` thất bại (`open_failed`, `digital_silence`) | Thử micro lần sau cho kết quả khác; Bắt đầu **thành công**; **đổi micro**; **làm mới danh sách micro** |
| `start` thất bại do micro (`ERR_DEVICE_UNAVAILABLE`) | Thử micro lần sau **mở được** (`ok` hoặc `too_quiet`); Bắt đầu thành công; đổi micro; làm mới danh sách; Bắt đầu lại (thay bằng kết quả mới) |
| `start` thất bại do lý do khác (xung đột, gói, chưa sẵn sàng, nội bộ…) | Bắt đầu lại; đổi micro **hoặc** chiều dịch; Bắt đầu thành công |

   **Thử micro không được xóa kết quả Bắt đầu thất bại do lý do khác, và Bắt đầu không được xóa kết quả Thử micro**, trừ các dòng của bảng. (Thao tác "bắt đầu thử micro" chỉ đặt trạng thái bận, không xóa sự thật cũ cho tới khi có kết quả mới.)
3. **Một thẻ.** Khi `probe` hoặc `start` cho thấy **không mở được micro** → đúng **một** `MicBlockedAlert`; thứ tự thao tác không đổi kết quả. `digital_silence` vẫn dùng chỗ thẻ đó với câu riêng của nó (thu được nhưng im lặng); thứ tự ưu tiên khi cả hai: không mở được > im lặng. `too_quiet` giữ là ghi chú nhẹ như hiện nay.
4. **Nút Bắt đầu** ở trạng thái `error` **chỉ khi** sự thật `start` thất bại còn hiệu lực; hết hiệu lực theo bảng thì về `idle`. Cập nhật `record_state.ts` và bảng trạng thái (báo cáo nêu bảng cuối).
5. **`aria-live` chữ-ẩn** (`useAnnouncement`) đọc đúng thông báo hiện hành và **không còn đọc thông báo đã hết hiệu lực**.

## Việc 2 — Câu chữ và thẻ (H3, H4, T3, T4)

1. Thẻ "không mở được micro" (cả từ Thử micro lẫn Bắt đầu): tiêu đề **"Không mở được micro"**; **một** câu ngắn, chừng mực, ví dụ: *"Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra."* (đổi chữ được nếu ngắn hơn và vẫn đúng hai khả năng); nút **"Mở cài đặt quyền micro"**; phần **"Làm thủ công"**: ba bước quyền hiện có **cộng một bước cho khả năng thứ hai** (ví dụ "Nếu quyền đã bật: chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới").
2. **Bỏ** câu dài của `probeTexts.open_failed.text` (chỉ còn câu một dòng ở mục 1) và **bỏ** `guides.micPermission.note` ("Quyền micro của trình duyệt không liên quan…"). Không còn khối đỏ riêng cho lỗi micro, không "Chi tiết kỹ thuật", không mã lỗi (T4) ở nhánh này.
3. Câu `errorMessages.ERR_DEVICE_UNAVAILABLE` của **các nơi khác** (nếu còn dùng ngoài trang Mở phiên) sửa cho chừng mực tương tự; liệt kê trong báo cáo từng chuỗi đổi.
4. Cập nhật allowlist `visible_text` theo chuỗi mới; test nay phải thấy **không còn** các chuỗi cũ ở trạng thái "micro bị chặn".

## Việc 3 — Thông báo cửa sổ phụ đề (H5)

1. **Điều tra bằng chứng thật.** Mở bản dựng web trong trình duyệt thật (Chromium của Playwright hoặc trình duyệt trong máy), bấm "Mở cửa sổ phụ đề lớn", cả khi pop-up **được phép** lẫn **bị chặn**. Ghi: `window.open` trả về gì, `opened` là gì, cửa sổ có mở không. Đọc `scaffold_ui createWindowOpener` và chú thích ở `main.tsx` (dòng ~142) và `show_subtitles/services.ts` (dòng ~49). **Nếu tái hiện được "mở mà vẫn báo chặn": sửa nguyên nhân gốc. Nếu không tái hiện được: nói thẳng, và vẫn làm mục 2.**
2. **Điều kiện xóa cho `windowResult`:** xóa khi (a) bấm mở lại, **trước** khi có kết quả mới; (b) mở thành công; (c) cửa sổ đã mở (và đang mở) thì không hiện cảnh báo "bị chặn"; (d) chuyển trang rồi quay lại. Thông báo "bị chặn" chỉ tồn tại khi **sự thật** là cửa sổ chưa mở.
3. Test: kết quả `opened=false` → thông báo; mở lại thành công → mất; chuyển trang và quay lại → mất.

## Việc 4 — Bố cục Cài đặt (H6, T5)

1. Đọc `SettingsPage.tsx`, `SupportCard.tsx`, `PreviewFrame` và CSS. **Hàng 1:** `Phụ đề` và `Hỗ trợ`, hai cột bằng nhau, khoảng cách token; **Hàng 2:** `Xem trước` một mình, chiều ngang trọn hàng. Màn hẹp (ngưỡng là token có tên, theo U-006a): một cột, thứ tự Phụ đề, Hỗ trợ, Xem trước.
2. **Xem trước đủ chỗ ở mức chữ lớn nhất** của thanh trượt (lấy từ cấu hình, không số cứng): hai dòng Vi và En **không bị cắt, không bẻ giữa từ, không làm khung nhảy bố cục** khi kéo thanh trượt (chiều cao hợp lý hoặc cuộn trong khung; chọn cách đơn giản nhất, nêu trong báo cáo). Giữ `fit` của U-006c.
3. Giữ hành vi các điều khiển, bốn bảng, hàng cảnh báo R2 khi `measurementMode` bật.
4. Test: Xem trước **không** chung vùng/hàng với Phụ đề và Hỗ trợ (cấu trúc DOM + quy tắc CSS qua `tests/css_support.ts`); ở cỡ chữ lớn nhất khung chữ mẫu không có `overflow` cắt (đo trong trình duyệt thật; jsdom chỉ kiểm cấu trúc).

## Việc 5 — Test, phép cắn, checkpoint

1. **Test bất biến thứ tự (Việc 1):** ma trận thao tác — với lần lượt (Thử micro thất bại, Bắt đầu thất bại, Thử micro thất bại rồi Bắt đầu thất bại, Bắt đầu thất bại rồi Thử micro thất bại, các chuỗi có "cấp quyền lại": Thử micro thành công, Bắt đầu thành công, đổi micro, làm mới) — khẳng định **thẻ hiện đúng bao nhiêu** (một hoặc không) và **nút ở trạng thái nào**, và kết quả **không phụ thuộc thứ tự** khi cùng tập sự thật.
2. **Bảng phép cắn** (sửa tạm, chạy, hoàn lại, mỗi phép làm đỏ ≥ một test): (a) `start()` lại `setProbeResult(null)`; (b) Thử micro thành công không xóa lỗi Bắt đầu do micro; (c) thẻ thứ hai quay lại (hai thẻ cùng lúc); (d) khôi phục câu dài / `note` cũ; (e) lỗi micro lại hiện "Chi tiết kỹ thuật"; (f) `windowResult` không xóa khi mở lại thành công; (g) Xem trước quay về cùng hàng với Phụ đề; (h) lỗi **khác** (xung đột) bị Thử micro xóa nhầm.
3. Test cũ đổi theo giao diện mới: bảng cũ → mới, không nới điều khẳng định. `walkthrough.yaml` của `session` và `settings` cập nhật (I6). Khối checkpoint `last_updated_by: coding-agent@<ngày>#U006d`.
4. `npm run check` **xanh 3 lần liên tiếp**; `npm run build`; quét URL ngoài; kích thước `dist` trước/sau.

## Điểm dễ sai

1. **Vá triệu chứng:** thêm `setStartResult(null)` vào `probe()` là sai hướng (sẽ xóa nhầm lỗi khác, H8). Phải theo bảng "sự thật → điều kiện xóa".
2. **Khẳng định "app bị chặn quyền":** T3 cấm, vì engine không biết.
3. **Bỏ chi tiết kỹ thuật ở mọi lỗi:** chỉ nhánh micro (T4); lỗi khác giữ.
4. **Mất thông báo cho người đọc màn hình** khi thẻ đổi: `aria-live` phải đúng (Việc 1.5).
5. **Chỉ đo bằng jsdom** với bố cục: jsdom không có layout; phải đo trình duyệt thật hoặc ghi "chưa kiểm".
6. Thêm trường, mã lỗi, điểm giao tiếp mới (điều cấm 3): **dừng và báo**.

## Ràng buộc nối tiếp (bài học U-006c)

- **Không tiến trình nền ngoài repo** (không `python -m http.server`, không `start` thả nổi); chạy máy chủ thử thì **dừng đúng PID** của chính mình khi xong.
- **Cấm `taskkill /IM <tên>`** (đã từng giết mọi `node.exe`); chỉ `taskkill /PID` của tiến trình bạn tự sinh, ghi PID trong báo cáo.
- **Không để tệp/thư mục tạm ngoài repo** (không `E:\LiveTranslate_tmp_*`); dùng thư mục dưới `ui/` đã bị git bỏ qua hoặc xóa trước khi kết thúc.
- Ghi đủ kết quả thật từ tệp (không dựng lại từ trí nhớ); `results/ui/u006d_*` là tệp **mới**.

## Dừng và báo khi

Cần trường/điểm giao tiếp mới để phân biệt "bị chặn quyền" với "bận" (đó là việc hợp đồng 1.3.0, **không** làm ở đây); test cũ mâu thuẫn trực tiếp mà không chuyển được; không thể điều tra H5 mà không mở trình duyệt (báo, đừng bịa).

## Tiêu chí hoàn tất

- Mọi dòng H1-H6 có bằng chứng "trước/sau" (văn bản trang hoặc ảnh, từ trình duyệt thật khi làm được).
- Ma trận thứ tự (Việc 5.1) xanh; bảng phép cắn (a)-(h) đỏ đúng chỗ rồi hoàn lại.
- `npm run check` ×3 xanh (nêu mốc đầu và số cuối), build xanh, không URL ngoài.
- `check_scope --lanes-file .plans\lanes\wave21.toml check`: chỉ `ui/**` và `results/ui/u006d_*`.
- **Chưa kiểm, ghi thẳng:** WebView2 trong bản đóng gói; bố cục Cài đặt ở các độ phân giải thật của máy chủ dự án; khả năng engine thật phân biệt chặn quyền (không thuộc phiên này).
