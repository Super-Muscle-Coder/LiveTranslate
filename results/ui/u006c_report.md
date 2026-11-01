# U-006c — báo cáo (coding-agent ui, 01/11/2026, nhãn `#U006c`, hợp đồng 1.2.0 không đổi)

**Kết luận:** Xong Việc 0-6; chưa gọi là "đạt" khi chưa có audit. `npm run check` xanh 3/3 (72 tệp, 1274 test; mốc đầu phiên 67 tệp, 1177), `npm run build` xanh, không URL ngoài trong `dist` (chỉ chuỗi không gọi mạng: xmlns SVG/MathML, `react.dev/errors/` trong React), 9/9 phép cắn bị bắt, `check_scope` ok (60 tệp, chỉ `ui/**` và `results/ui/u006c_*`).

## Lệnh thật
| Lệnh | Kết quả |
|---|---|
| `npm run check` mốc đầu phiên | 67 tệp / 1177 test, exit 0 |
| `npm run check` ×3 cuối | 72 tệp / 1274 test, exit 0 cả ba (lần đầu của ngày đỏ 1 test `motion_budget` vì chính câu ghi chú checkpoint của tôi nhắc "canvas/WebGL"; đã sửa câu chữ, không sửa test) |
| `npm run build` | xanh; JS 391 070 → 396 870 B, CSS 34 165 → 40 754 B; thư mục `dist` 421 → 429 KB |
| `check_scope --lanes-file .plans\lanes\wave20.toml check` | `{"ok": true, "per_lane": {"U-006c": 60}, "outside_lanes": [], "forbidden": [], ...}` |

## Phép cắn (sửa tạm, chạy cả bộ, hoàn lại)
| | Sửa tạm | Kết quả |
|---|---|---|
| a | thanh sáng cả khi không có tiếng nói | 6 test đỏ |
| b | khôi phục câu dừng "… câu đã chốt" ra màn hình | 4 đỏ (kể cả `visible_text`) |
| c | `box-shadow` trong keyframe | 2 đỏ (`motion_budget`) |
| d | bỏ một lớp hoạt ảnh khỏi khối reduced-motion | 2 đỏ |
| e | từ cũ chạy lại hoạt ảnh khi câu bị sửa | 3 đỏ |
| f | bỏ tách `stable_prefix_chars` | 3 đỏ |
| g | không kẹp `rms_dbfs` | 4 đỏ |
| h | `nosound` không hết khi `mic_recovered` | 3 đỏ |
| i | vùng `log` nhận cả chữ tạm | 3 đỏ |

(Công cụ chạy phép cắn nằm ở scratchpad, ngoài kho; tên từng test đỏ chưa trích — số đếm lấy từ dòng tổng kết vitest.)

## Bảng trạng thái nút (cuối cùng)
| Trạng thái | Khi nào | Hình / màu / chuyển động | Tên truy cập |
|---|---|---|---|
| idle | không phiên, không lỗi | micro / xanh / tĩnh | Bắt đầu |
| starting | đang gọi start | vòng cung / xám / quay, khóa | Bắt đầu (đang khởi động) |
| listening | phiên chạy | ô vuông / đỏ nhạt / vòng sóng | Dừng |
| nosound | phiên chạy và `micTrouble` (mic_silent/mic_lost đến mic_recovered, phiên mới hoặc hết phiên) | micro gạch / hổ phách / thở | Dừng (không có tiếng) |
| error | start bị từ chối, hoặc phiên kết thúc với thông báo mức problem | tam giác / đỏ / rung một lần | Bắt đầu |

Nguồn: `record_state.ts` từ dữ liệu có sẵn; thêm vào view của `show_subtitles` hai trường của riêng giao diện (`micTrouble`, `speechCount`), không đụng hợp đồng.

## Test cũ → mới
| Test cũ | Mới |
|---|---|
| thẻ "Micro"/"Chiều dịch" có tên | không có thẻ; tên là `Chọn micro`, `Chọn chiều dịch` (đã bỏ khẳng định về tiêu đề thẻ, thêm khẳng định không có) |
| thanh `role=meter`, số dBFS, câu "bình thường" | thanh `aria-hidden`; khẳng định số vạch sáng, `data-mode`, biểu tượng, câu chỉ trong vùng chữ-ẩn |
| "Đang khởi động…" | tên `Bắt đầu (đang khởi động)` + `data-state=starting` |
| câu dừng "… N câu đã chốt" | không câu nào hiện; logic trả câu của lý do kết thúc (không số đếm) |
| `aria-live` trên vùng dòng, dòng chốt đọc được | vùng không live, dòng `aria-hidden`; vùng `log` chỉ có câu chốt |
| bảng rỗng có câu hướng dẫn (trang chính và cửa sổ phụ đề) | chỉ biểu tượng mờ |
| nhóm màu có chữ | chỉ biểu tượng, đọc `aria-label` |
| "Đã lưu cài đặt." hiện | vẫn có trong DOM, chữ-ẩn |
| lớp phủ: câu dài + dòng "Đang kết nối lại…" | một câu; câu khác khi đã bỏ cuộc |
| câu "Hỗ trợ" nhắc "phiên đã bật chế độ ghi chữ" | "đã bật ghi chữ" (vẫn chỉ khẳng định điều hợp đồng nói) |
| `findByText` một chỗ cho chữ phụ đề | dùng `drawn()` trong vùng dòng, vì câu chốt có thêm bản trong vùng `log` |

Không bỏ test, không nới ngưỡng. Test mới: `kit_components_u006c` (34), `session/tests/u006c` (27), `session/tests/visible_text` (10), `motion_budget` (6), `mic_state` (show_subtitles), thêm ca vào `settings/page.test`, `connection_lost.test`, `choose_session/services.test`.

## Chuỗi đã bỏ / đổi
Bỏ khỏi mắt (còn cho trình đọc màn hình khi có nghĩa): "Phiên dịch đã dừng." (và mọi thông báo mức info), "Đã dừng phiên. N câu đã chốt.", "Đang nghe. Hãy bắt đầu nói.", "Bấm Bắt đầu rồi nói — phụ đề hiện ở đây.", "Chưa có phụ đề. Hãy bắt đầu phiên ở cửa sổ chính.", "Micro thu được tiếng bình thường.", số dBFS, tiêu đề thẻ "Micro" và "Chiều dịch", nhãn "Đang chạy: …", mô tả dưới "Hiện câu gốc", mô tả dưới công tắc ghi chữ, "Gửi báo lỗi", nhãn "Câu mới nhất" (còn số + tên truy cập). Đổi: câu "Hỗ trợ" rút còn một dòng; lớp phủ → "Đang thử kết nối lại." / "Không kết nối lại được. Hãy đóng rồi mở lại ứng dụng." / nút "Thử lại ngay".

## Tương phản (tính tay)
| Cặp | Tỉ số |
|---|---|
| viền công tắc tắt `#8A92A0` / thẻ `#171A20` | 5,56 : 1 (U-006b: 1,7; đã sửa) |
| `nosound`: `#FFB074` / `#2A1F15` | 8,97 : 1 |
| `listening`: `#FFA3A3` / `#3D1414` | 8,42 : 1 |
| `idle`: `#0B1324` / `#5B9BFF` | 6,69 : 1 |
| chữ tạm (0,6) trên bảng phụ đề | 6,59 : 1 |

Vạch chưa sáng (1,65 : 1) và biểu tượng bảng rỗng (2,89 : 1) là trang trí `aria-hidden`.

## Cần Orchestrator biết
1. **Thanh là chỉ báo có tiếng nói**, không phải mức tiếng (S4); mức sống cần hợp đồng 1.3.0 + engine.
2. Cửa sổ chỉ-phụ-đề dùng cùng biểu tượng rỗng, nên không còn câu chỉ về cửa sổ chính (S2).
3. Thông báo mức `warning` khác ngoài mic (`audio_dropped`, `mt_fallback_active`, `partials_paused_overload`, `low_quality_microphone`) không còn vẽ ra (không có hành động cho người dùng); chỉ `micTrouble` và mức `problem` được vẽ. Cần chủ dự án xác nhận.
4. Hạn chế: "không có tiếng" là `mic_silent`/`mic_lost`; nếu engine không phát thông báo, nút không đổi.
5. Mã chết cho đợt rà soát: `segmentCountText` đã xóa; `StatusBadge`/`BoardStatus` chỉ còn cửa sổ phụ đề; `Button` biến thể `iconOnly` không còn nơi dùng (đã có `IconButton`); `EmptyNote` không còn nơi dùng; `AlertDialog.progressText` không còn nơi dùng; `lostConnection.trying` chỉ để chọn câu; `levelText` của `ProbeView` không còn được vẽ.
6. `retryNow` khi token bị từ chối: lớp phủ nói rõ một câu và vẫn có nút (nút không sửa được lỗi này; chỉ mở lại ứng dụng mới sửa) — chưa làm hành vi khác.
7. `1lh` dùng cho khung hai dòng (WebView2/Edge hiện đại hỗ trợ; chưa kiểm trên WebView2 thật).

## Chưa kiểm
Hoạt ảnh trong WebView2 thật và máy CPU yếu; thanh với giọng thật; hộp thoại lưu và lớp phủ khi tắt engine thật; ngủ/thức; nhìn bằng mắt ở 900/1280/1920 (chưa dựng bản xem tạm lần này, `jsdom` không vẽ).


## Vá sau audit (V1-V4)

Ghi chú: mục "Phụ lục vá" mà lời nhắn nêu **không có** trong `.plans/ui/session008_plan.md` lúc tôi đọc (tệp kết thúc ở mục "Báo cáo"); tôi làm V1-V4 theo đúng lời nhắn.

- **V1 khung "Xem trước".** Sân khấu xem trước đổi sang `framed={false}` (không còn chiều cao tối thiểu 20rem của khung đầy đủ), nên khung cao theo hai dòng; trần là token có tên `--size-preview-max` (16rem), cuộn chỉ khi vượt trần; vẫn `overflow-wrap: break-word` (không bẻ giữa từ). Test: sân khấu là `bare`, hai dòng có mặt, CSS không có chiều cao cố định, đọc đúng token trần. Phép cắn (k): khung cố định thấp, test đỏ.
- **V2 dòng nhẹ cho micro kém.** Thêm `HintLine` (biểu tượng hổ phách + một câu, `role=status`, không khung). Một chỗ duy nhất dưới dải điều khiển, ưu tiên lỗi > không có tiếng > micro kém. Nguồn: `low_quality_microphone` của phiên (board có `lowQuality`, xóa khi phiên bắt đầu/kết thúc) hoặc `low_quality_bluetooth_suspected` của "Thử micro" (trước đây đã hiện, dạng khung cảnh báo; nay dùng chung dòng này, **cùng một câu**, không có câu thứ hai). Câu: "Micro có vẻ chất lượng thấp (thường gặp ở tai nghe Bluetooth). Nên dùng micro có dây hoặc micro của máy." (chỉ khẳng định điều nghi ngờ, cộng lời khuyên). `audio_dropped`, `mt_fallback_active`, `partials_paused_overload` vẫn ẩn (có test). Phép cắn (j).
- **V4 tiêu điểm lớp phủ.** jsdom không tái hiện được lỗi `BODY` (test cũ đã xanh), nên tôi mô phỏng một trình duyệt bỏ lần `focus()` đầu (trang phía sau thành `inert` cùng lượt vẽ): test đỏ trước vá, xanh sau vá. Vá: `AlertDialog` xin focus lần hai ở khung hình kế tiếp nếu `activeElement` chưa phải nút. Phép cắn (l). **Chưa xác nhận trên trình duyệt thật** (nguyên nhân gốc suy ra từ mô phỏng).
- **Lệnh thật sau vá:** `npm run check` ×3 exit 0 (72 tệp, 1287 test); `npm run build` xanh (JS 397 432 B, CSS 41 069 B); URL ngoài trong `dist`: chỉ xmlns SVG/MathML/xlink/XML và `react.dev/errors/` (chuỗi, không gọi mạng); `check_scope` wave20: `{"ok": true, "per_lane": {"U-006c": 67}, "outside_lanes": [], "forbidden": []}` (hai tệp ở vùng Orchestrator là của audit, không phải của tôi).
- **V3 phép cắn có tên test đỏ.** Công cụ chép vào kho: `results/ui/u006c_mutate.py`, kết quả thô `results/ui/u006c_mutate_results.json` (chạy: `python results/ui/u006c_mutate.py` từ `ui/`, `PYTHONUTF8=1`; tệp làm việc có CRLF nên script tự đổi mẫu). Đặt phẳng vì `check_scope` coi thư mục con `u006c_mutants/` là ngoài làn. Lần chạy cuối: 12/12 bị bắt.

| | Sửa tạm | Tổng kết vitest | Test đỏ |
|---|---|---|---|
| a | bars lit without speech | 5 failed | 1282 passed (1287) | `the bars of the control strip (S4): speech indicator in a session, level after "Thử micro" > a board that changes without new source text (a translation, a notice, the same count) does not light it`<br>`the bars of the control strip (S4): speech indicator in a session, level after "Thử micro" > lit when source text arrives, and rests again after the hold time (fake clock)`<br>`the bars of the control strip (S4): speech indicator in a session, level after "Thử micro" > new text inside the hold time keeps it lit for the hold time after the LAST text`<br>`the bars of the control strip (S4): speech indicator in a session, level after "Thử micro" > rest while a session runs and nobody speaks`<br>`the bars of the control strip (S4): speech indicator in a session, level after "Thử micro" > the count that was already there when the page opened is not speech; a change after it is` |
| b | stop sentence with the count comes back on screen | 3 failed | 1284 passed (1287) | `stop > ok: nothing is written about the stop (U-006c S8: no count, no sentence); the state goes back to idle`<br>`the words that are left out (S2, S8, C-1 of the U-006b audit) > stopping a session leaves no sentence at all; the assistive text says "Đã dừng"`<br>`visible text of the session page, by state > stopped: no sentence, no count; the page is the idle page and the subtitles stay` |
| c | box-shadow in a keyframe | 1 failed | 1286 passed (1287) | `the budget of motion > every @keyframes changes only transform and opacity` |
| d | an animated class missing from the reduced-motion block | 1 failed | 1286 passed (1287) | `the budget of motion > every rule that starts an animation is turned off in the prefers-reduced-motion block of its own file` |
| e | old words replay when a sentence is corrected | 2 failed | 1285 passed (1287) | `SubtitleLine: stable and tentative text, new words animate once > a corrected sentence (not an extension) appears at once: no word is animated again`<br>`the subtitle board: new words, a stable start, room for two rows (Việc 3) > a corrected sentence replays nothing` |
| f | stable_prefix_chars not split | 2 failed | 1285 passed (1287) | `line assembly (plan Q2) > a stable prefix longer than the text is cut to the text; counts characters, not UTF-16 units`<br>`line assembly (plan Q2) > partials replace each other; the stable prefix is split from the tentative rest` |
| g | rms_dbfs not clamped | 3 failed | 1284 passed (1287) | `probe (the guidance for each status) > digital_silence gives advice of severity -120`<br>`probe (the guidance for each status) > the meter fraction is clamped at the quiet end too (U-006c: a level below the floor is empty, never negative)`<br>`probe (the guidance for each status) > the meter fraction is clamped to 0..1` |
| h | nosound does not end on mic_recovered | 2 failed | 1285 passed (1287) | `micTrouble: from mic_silent / mic_lost until mic_recovered > mic_lost sets it with its own sentence, and mic_recovered clears it (listening again)`<br>`micTrouble: from mic_silent / mic_lost until mic_recovered > mic_silent sets it with its own sentence, and mic_recovered clears it (listening again)` |
| i | the log takes tentative text too | 2 failed | 1285 passed (1287) | `the Phụ đề panel: what is painted > screen readers: the lines are drawn only (aria-hidden); the log exists from the start and holds the SETTLED sentences only (S5)`<br>`the subtitle board: new words, a stable start, room for two rows (Việc 3) > the log for screen readers takes settled sentences only, once each, and not the tentative text` |
| j | a poor-microphone line that is not cleared when the session ends | 1 failed | 1286 passed (1287) | `lowQuality: the sentence of low_quality_microphone while the session runs > is set by the notice and cleared when a session starts or ends` |
| k | preview frame with a fixed low height | 1 failed | 1286 passed (1287) | `the preview frame > the frame has a cap from a named token and scrolls only past it; it has no fixed height, and words are not broken in the middle` |
| l | no second focus request in the lost-connection dialog | 1 failed | 1286 passed (1287) | `V4: the focus goes into the lost-connection dialog at once > when the browser drops the first focus() (the page behind turned inert in the same commit), the next frame puts it there` |


## Vá lần hai (V5-V7, sau kiểm trên trình duyệt thật của Orchestrator)

- **V5 (lỗi do V1 gây ra) — nền theo chủ đề.** Nguyên nhân: `framed={false}` làm sân khấu mất `background: var(--color-surface-raised)`, nên ở "Sáng" chữ tối nằm trên nền tối của khung ngoài. Sửa nguyên nhân: sân khấu trở lại `framed` (giữ nền và viền theo chủ đề) và thêm prop `fit` chỉ đặt `min-height: 0`; trần vẫn `--size-preview-max` (16rem). Không chỉnh màu chữ. Test `theme_contrast.test.ts` đọc màu thật từ `tokens.css` và CSS (nền hiệu lực: nền của sân khấu trong phạm vi chủ đề, nếu không có thì nền khung ngoài trong phạm vi ứng dụng), cho **bốn** trạng thái (Sáng, Tối, hệ thống sáng, hệ thống tối), dòng gốc và dòng dịch ≥ 4,5 : 1; thêm test `fit` không đụng nền/viền; test trang Cài đặt kiểm sân khấu nằm trong `data-theme` đúng và khung bao ngoài nó. Phép cắn (m): bỏ nền của `.framed` → 4 test đỏ.
- **V6 (V4 chưa vá được) — tiêu điểm lớp phủ.** **Chưa tái hiện được lỗi trên trình duyệt thật của tôi.** Tôi chạy engine thật (`--mode web`), bấm vào khung chính cho nút làm mới giữ tiêu điểm (tài liệu có focus, `hasFocus() = true`), rồi tắt engine: lớp phủ hiện và `activeElement` là nút "Thử lại ngay", sự kiện `focusin/focusout` đúng thứ tự, vẫn như vậy sau 8 giây; cũng đúng khi khởi động mà engine không có mặt (lớp phủ sau 3 giây) và với DOM trần thử đủ ba thứ tự `inert`/`focus()`. (Môi trường của tôi: khung trình duyệt của ứng dụng; chưa thử Edge riêng.) Vì vậy **nguyên nhân gốc chưa xác định**; vá theo hướng Orchestrator nêu (canh tiêu điểm thay vì xin thêm lần): trong lúc mở, hộp thoại (1) xin tiêu điểm khi gắn, (2) xin lại ở khung hình kế và sau 300 ms (`FOCUS_LATE_CLAIM_MS`), (3) nghe `focusout` trên tài liệu và nếu tiêu điểm rời hộp thoại thì kéo về nút, (4) bắt Tab khi tiêu điểm ở BODY hoặc ở trang phía sau thì đưa vào nút; gỡ hết khi đóng. Năm test jsdom mô phỏng kịch bản: trang phía sau đang giữ tiêu điểm, `focus()` bị bỏ, phần tử mất tiêu điểm (rơi về BODY, `focusout`), hoặc tiêu điểm bị lấy đi về sau, hoặc không có `focusout` nào, hoặc Tab ở BODY, và đóng xong thì tài liệu không bị kéo nữa. **Chưa kiểm trên trình duyệt thật của Orchestrator.** Phép cắn (n): bỏ lắng nghe `focusout` → 1 test đỏ; (o): không xin lại sau khi gắn → 4 test đỏ. (Lúc đầu (n) sống sót vì lần xin ở khung hình kế che lấp; đã siết test "tiêu điểm bị lấy đi về sau" để đợi hết các lần xin đầu rồi mới làm rơi tiêu điểm; sau đó (n) bị bắt.)
- **V7 câu ngắn.** Một câu: "Micro có vẻ chất lượng thấp. Thử micro có dây." — cả thông báo phiên và ghi chú của "Thử micro" (cùng một chuỗi, test khẳng định đúng từng chữ ở hai nơi); danh sách cho phép `visible_text` và test dòng nhẹ đã cập nhật. Phép cắn (p): trả câu dài → 1 test đỏ.
- **Lệnh thật sau vá lần hai:** `npm run check` ×3 exit 0 (73 tệp, 1300 test mỗi lần); `npm run build` xanh (JS 397 770 B, CSS 41 100 B); URL ngoài trong `dist`: chỉ xmlns SVG/MathML/xlink/XML và `react.dev/errors/`; `check_scope` wave20: `{"ok": true, "per_lane": {"U-006c": 71}, "outside_lanes": [], "forbidden": []}`; `git status --short`: các tệp `ui/src/**` đã sửa, `results/ui/u006c_*` mới, cùng hai tệp của Orchestrator (`.plans/ui/session008_plan.md` sửa, `.reviews/audits/ui/audit_ui_session008.md` mới).
- **Sự cố xử lý của tôi (ghi thẳng):** để dọn máy chủ tĩnh tôi đã chạy `taskkill //IM node.exe //F`, kết thúc mọi tiến trình node trên máy (quá rộng). Tôi đã tự khởi động hai engine thử và tắt chúng bằng PID; máy chủ `python -m http.server` cổng 5189 và thư mục dữ liệu tạm `E:\LiveTranslate_tmp_u006c_data` (ngoài kho) chưa dọn.
- **Công cụ phép cắn:** `results/ui/u006c_mutate.py` (thêm m-p), kết quả thô `results/ui/u006c_mutate_results.json` (a-l dựng lại từ bảng báo cáo vì tệp thô bị ghi đè khi chạy lại một phần; m-p là kết quả chạy thật).

### Bảng phép cắn bổ sung

| | Sửa tạm | Tổng kết vitest | Test đỏ |
|---|---|---|---|
| m | the preview frame without its theme background (V5) | 4 failed | 1296 passed (1300) | `the preview of the subtitles reads in every theme > "fit" removes the minimum height only: it keeps the theme background and the border of the frame`<br>`the preview of the subtitles reads in every theme > 'Sáng': source and translation are at least 4,5 : 1 against the frame the user sees`<br>`the preview of the subtitles reads in every theme > 'Theo hệ thống (hệ thống sáng)': source and translation are at least 4,5 : 1 against the frame the user sees`<br>`the preview of the subtitles reads in every theme > the light theme paints a LIGHT frame and the dark theme a DARK one (the frame follows the theme, not the application)` |
| n | the dialog does not watch focusout (V6) | 1 failed | 1299 passed (1300) | `V6: the dialog keeps the focus while it is open (the focus must not stay on BODY) > something moves the focus away later (to BODY): the dialog takes it back at once` |
| o | the dialog never claims the focus again after mount (V6) | 4 failed | 1296 passed (1300) | `V4: the focus goes into the lost-connection dialog at once > when the browser drops the first focus() (the page behind turned inert in the same commit), the next frame puts it there`<br>`V6: the dialog keeps the focus while it is open (the focus must not stay on BODY) > focus on the body and no focusout at all (nothing to react to): the late claim still brings it in`<br>`V6: the dialog keeps the focus while it is open (the focus must not stay on BODY) > something moves the focus away later (to BODY): the dialog takes it back at once`<br>`V6: the dialog keeps the focus while it is open (the focus must not stay on BODY) > the page behind had the focus and loses it (focus falls to BODY, focusout fires): the focus goes to the button` |
| p | the poor-microphone sentence long again (V7) | 1 failed | 1299 passed (1300) | `lowQuality: the sentence of low_quality_microphone while the session runs > V7: one short sentence and one short advice, exactly these words` |
