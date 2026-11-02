# U-006d — báo cáo cuối phiên

**Kết luận:** H1-H4 và H6 sửa xong và có bằng chứng (test + trình duyệt thật cho đường "Thử micro"); H5 **không tái hiện được** "mở mà vẫn báo chặn", đã làm điều kiện xóa; `npm run check` ×3 xanh (1327 test, mốc đầu 1300), build xanh, `check_scope` ok. Không đụng hợp đồng, engine, packaging.

## 1. Mốc và kiểm
| Việc | Kết quả |
|---|---|
| Mốc đầu phiên (`npm run check`, trước khi sửa; `u006d_check0.txt`) | 73 tệp, **1300** test, qua |
| `npm run check` sau khi sửa, 3 lần liên tiếp | 74 tệp, **1327** test, exit 0 cả ba lần (typecheck, eslint, check_deps, stylelint sạch) |
| `npm run build` | xanh (`tsc --noEmit && vite build`) |
| URL ngoài trong `dist` | chỉ không gian tên XML (`w3.org`) và chuỗi lỗi của React (`react.dev/errors/`); không có tải từ ngoài |
| Kích thước `dist` | 437 KB → 433 KB (`du -sk`) |
| `check_scope --lanes-file .plans\lanes\wave21.toml check` | `{"ok": true, "per_lane": {"U-006d": 41}, "outside_lanes": [], "forbidden": [], "ambiguous": [], "orchestrator_zone": []}` |

Tiến trình tôi tự sinh: engine web PID **42224** (bộ chuyển tiếp venv) và **29784** (python thật); đã dừng đúng hai PID đó. Không `taskkill /IM`. Một lần gõ `engine main.py --help` ở chế độ web lại chạy máy chủ (không có cờ trợ giúp); tôi dừng đúng tác vụ nền của nó (`TaskStop`). Thư mục dữ liệu tạm `ui/node_modules/.u006d_data` (git bỏ qua) đã xóa. Không có tệp tạm ngoài repo.

## 2. Thiết kế (Việc 1) — nơi giữ sự thật
`ui/src/screens/pages/session/mic_access.ts` (mới, hàm thuần, không React): hai **sự thật** `probe` và `start`, một `micFactsReducer` với sáu sự kiện (`probe_done`, `start_done`, `stop_begun`, `device_changed`, `direction_changed`, `devices_refreshed`), và các hàm suy ra: `micIssueOf` (đúng một thẻ hoặc không), `startNoticeOf`, `probeNoticeOf`. **Lý do đặt ở phân khu màn hình:** đây là quy tắc "trang này nói gì", không phải việc của engine; hook chỉ gọi Router và đưa sự kiện vào. Không còn chỗ nào tự `setXxx(null)` thông báo của nơi khác. Chỉ thêm phía logic một giá trị tĩnh `SetupView.micBlocked` (câu + hướng dẫn) để thẻ của "Bắt đầu" dùng chung nội dung với "Thử micro"; không trường hợp đồng mới.

### Bảng sự thật → điều kiện xóa (cuối cùng, đúng như mã)
| Sự thật | Bị xóa/thay khi |
|---|---|
| `probe` bất kỳ | Thử micro lần sau trả kết quả (thay); **Bắt đầu thành công** (xóa hết, kể cả mức đo cũ); **đổi micro**; làm mới danh sách (chỉ xóa kết quả thất bại: `open_failed`, `digital_silence`, bị từ chối do thiết bị; kết quả tốt giữ lại) |
| `start` thất bại do micro (`ERR_DEVICE_UNAVAILABLE`) | Thử micro lần sau **mở được** (`ok` hoặc `too_quiet`); Bắt đầu lại (thay); Bắt đầu thành công; **đổi micro**; làm mới danh sách. **Không** xóa khi đổi chiều dịch |
| `start` thất bại lý do khác (xung đột, gói, chưa sẵn sàng, nội bộ, nhập sai…) | Bắt đầu lại (thay); Bắt đầu thành công; đổi micro **hoặc** đổi chiều dịch; Dừng. Thử micro và làm mới **không** xóa |

Thêm so với bảng của plan: bấm Dừng xóa kết quả Bắt đầu (hành vi cũ giữ nguyên). Nút "Bắt đầu" ở `error` chỉ khi sự thật `start` thất bại còn hiệu lực (`record_state.ts` không đổi, nhận chính sự thật đó). Thứ tự ưu tiên thẻ: không mở được > im lặng; `too_quiet` vẫn là ghi chú nhẹ. `aria-live`: thông báo đọc là câu của thẻ khi thẻ còn hiệu lực, rồi mới tới câu probe tốt; hết hiệu lực thì không đọc nữa.

## 3. Bảng H1-H6 trước / sau
| # | Trước (mô tả của plan, đã tái hiện bởi Orchestrator) | Sau | Bằng chứng |
|---|---|---|---|
| H1 | Thử micro → Bắt đầu: mất thẻ cam, còn khối đỏ; đảo thứ tự: cả hai | **Một thẻ** cả hai thứ tự, không khối đỏ, nút `error` | test `u006d.test.tsx` "Thử micro then Bắt đầu, and Bắt đầu then Thử micro: ONE card both ways" + ma trận thuần (mục 4); phép cắn (a), (c), (e) làm đỏ |
| H2 | Thử micro thành công không xóa khối đỏ của Bắt đầu | thẻ mất, nút về bình thường | test "permission turned on again"; phép cắn (b) đỏ 3 |
| H3 | "Chi tiết kỹ thuật / Mã lỗi / PortAudioError" luôn hiện cho lỗi micro | lỗi micro: không mã, không chi tiết; lỗi **khác** vẫn có chi tiết | test "a refusal of another kind keeps its technical details"; **trình duyệt thật (Edge)**: probe trả 424 `ERR_DEVICE_UNAVAILABLE` kèm `details` → `technical_details: 0`, `code_on_page: false` (`u006d_mic_probe_output.json`) |
| H4 | hai câu thừa trong thẻ cam | thẻ: tiêu đề, **một** câu, nút, "Làm thủ công" (4 bước) | trình duyệt thật: "Không mở được micro \| Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra. \| Mở cài đặt quyền micro \| Làm thủ công"; ảnh `u006d_mic_card_after.png` |
| H5 | "Bị chặn" hiện dù cửa sổ mở, không tự mất | điều kiện xóa; **nguyên nhân gốc chưa tái hiện** | mục 6 |
| H6 | ba thẻ một hàng, Xem trước bị bóp, chữ khuất | hai hàng; Xem trước một mình trọn ngang; không cắt, không cuộn ở 300% | mục 5, ảnh `u006d_settings_after_{1920,1280,900,480}.png` |

Chưa có ảnh "trước" của từng dòng từ bản dựng cũ (không dựng lại bản cũ vì cấm `git stash/checkout`): "trước" của H1-H3 lấy từ plan và được tái tạo bằng chính các phép cắn (a), (b), (e) — mỗi phép đưa lại đúng hành vi cũ và làm test đỏ.

## 4. Ma trận thứ tự (Việc 5.1)
`u006d.test.tsx`, nhóm "the facts and what clears them" (hàm thuần: thẻ + trạng thái nút) và "the microphone card on the page" (trang thật với Router giả). Đã khẳng định: cùng tập sự thật → cùng thẻ và cùng nút bất kể thứ tự; từng thất bại một mình; cannot-open thắng silent; cấp quyền lại (probe `ok`/`too_quiet`) xóa lỗi Bắt đầu do micro, `digital_silence` thì không; H8 (xung đột sống sót sau probe); Bắt đầu thành công xóa thẻ probe, Bắt đầu bị từ chối giữ nguyên probe; đổi micro/chiều dịch/làm mới/Dừng; probe đang chạy giữ kết luận cũ tới khi có kết quả (không nhấp nháy); `aria-live`.

## 5. Bố cục Cài đặt (Việc 4)
- `SettingsPage.tsx`: hàng 1 = `Phụ đề` + `Hỗ trợ` (cùng `CardRow`, mỗi thẻ `flex: 1 1 var(--size-card-basis)` nên bằng nhau); hàng 2 = `Xem trước` trong `CardRow` riêng. Màn hẹp tự xuống một cột theo thứ tự DOM Phụ đề, Hỗ trợ, Xem trước (không thêm điểm gãy; dùng `flex-wrap` có sẵn).
- **Chọn cách đơn giản nhất: bỏ trần chiều cao** của `PreviewFrame` (`max-block-size` + `overflow:auto` + token `--size-preview-max`/`--base-height-preview-max`). Khung cao đúng bằng nội dung, nằm ở hàng cuối nên lớn lên không đẩy gì khác. Giữ `fit` của U-006c.
- **Đo trong Edge thật** (`results/ui/u006d_layout_probe.py` → `u006d_layout_after.json`; quét 40 bước ở `u006d_sweep.py`): hàng trên Phụ đề 801 + Hỗ trợ 801 px (1920), 482 + 482 (1280); Xem trước 1619 / 980 px. Khung xem trước `clientHeight == scrollHeight` ở mọi cỡ (không cắt): 1920 → 184…412; 1280 → …610; 1024 → …754; 480 → 1636 ở 300%. Không cuộn ngang trang. Trước khi bỏ trần, ở 300%/1920 tôi đo thấy `scroll 412 > client 254` (bị cắt) — đó là lỗi H6 còn lại sau khi tách hàng.
- **Giới hạn đã thấy:** ở 300% và khung hẹp (≈ 900 px trở xuống) chữ mẫu "everyone." rộng hơn khung nên bị bẻ giữa từ (như cửa sổ phụ đề thật ở cỡ đó); ở 1280 và 1920 bẻ theo từ, không giữa từ (ảnh 1280). Phép đo "có từ rộng hơn khung" bằng canvas báo dương tính giả ở 1280 (ảnh cho thấy "Hello," / "everyone." hai dòng), nên không dùng làm bằng chứng. Ghi vào walkthrough.

## 6. H5 — điều tra (nguyên văn)
- Bản dựng web + engine thật, Edge (headless, Playwright, `results/ui/u006d_h5_probe.py`, kết quả `u006d_h5_probe_output.json`): bấm "Mở cửa sổ phụ đề lớn" khi pop-up **được phép**: `window.open` trả về `object`, `closed:false`, một cửa sổ mới, **không** có cảnh báo chặn. Bấm hai lần liên tiếp: hai lần đều `object`, hai cửa sổ, không cảnh báo. Cờ `--block-new-web-contents` **không chặn được** trong Edge headless (vẫn mở), nên kịch bản "bị chặn" thật **không đo được** ở đây.
- Trình duyệt trong khung của ứng dụng (`mcp__Claude_Browser`) chuyển thẻ hiện tại sang `view=subtitles_only` thay vì mở cửa sổ mới; không dùng được để đo.
- Đọc mã: `createWindowOpener` coi `open()` trả `null` là bị chặn, nếu không thì cắt `opener`; không có đường nào trả `false` khi đã mở. Mỗi lần bấm gọi `open` đúng một lần (`IconButton onClick={onPress}`).
- **Kết luận: không tái hiện được "mở mà vẫn báo bị chặn" (a).** Lỗi (b) chắc chắn có: dòng chữ chỉ mất khi bấm lại. **Giả thuyết chưa kiểm** cho trường hợp chủ dự án thấy: pop-up bị chặn lần đầu, người dùng bấm biểu tượng chặn ở thanh địa chỉ và cho phép, trình duyệt mở cửa sổ đã chặn, còn dòng chữ ở trang cũ vẫn đứng đó.
- **Đã làm:** nhận biết "bị chặn" chỉ tồn tại như sự thật của lần thử cuối: bấm mở lại thay kết quả (mở được → mất); mất khi thẻ trình duyệt được hiện lại (qua đăng ký `manageSettings.subscribe`, logic phát khi tab hiện lại; phân khu màn hình không được dùng `window`/`document`); rời trang thì mất theo hook. Điều kiện "(c) cửa sổ đang mở thì không báo chặn" **không** làm riêng được: UI không giữ tay cầm cửa sổ mở; ghi rõ đây là xấp xỉ qua "quay lại tab".

## 7. Bảng phép cắn (Việc 5.2)
Chạy `node ../results/ui/u006d_mutate.mjs` từ `ui/` (sửa tạm, chạy `src/screens` + `choose_session`, hoàn lại trong `finally`); kết quả thô `u006d_mutate_results.json`. Sau chạy, `git diff` chỉ còn thay đổi chủ ý.

| | Phép cắn | Test đỏ |
|---|---|---|
| (a) | `start()` lại xóa probe (probe := null mỗi lần có kết quả Bắt đầu) | 2 |
| (b) | probe mở được không xóa lỗi Bắt đầu do micro | 3 |
| (c) | thẻ thứ hai quay lại (hai thẻ cùng lúc) | 14 |
| (d) | khôi phục câu dài cũ của `open_failed` | 2 (sau khi thêm test ở logic; lần đầu 0, đã bổ sung `mic_guide.test.ts`) |
| (e) | lỗi micro lại hiện khối đỏ + "Chi tiết kỹ thuật" | 4 |
| (f) | `windowResult` không xóa khi mở lại thành công | 1 |
| (f2) | `windowResult` không xóa khi tab hiện lại | 1 |
| (g) | Xem trước quay về cùng hàng với Phụ đề | 1 |
| (h) | lỗi **khác** (xung đột) bị Thử micro xóa nhầm | 2 |
| (i) | `aria-live` đọc câu probe trước câu của thẻ | 1 (sau khi thêm test; lần đầu 0) |
| (j) | đổi chiều dịch xóa lỗi do micro | 1 |
| (k) | làm mới danh sách không xóa kết quả về micro | 1 |

(`guides.micPermission.note` đã bị **xóa khỏi kiểu** `GuideContent`, nên khôi phục nó là lỗi biên dịch; test `guide_block` khẳng định không còn câu "trình duyệt".)

## 8. Test cũ → mới (không nới điều khẳng định)
| Tệp / test cũ | Mới | Lý do |
|---|---|---|
| `page.test.tsx` "its advice is shown as an alert" (3 trường hợp, có `open_failed` "Không mở được micro này.") | còn 2 (`too_quiet`, `digital_silence`) | `open_failed` chuyển thành thẻ một câu, test riêng ở dưới |
| `page.test.tsx` probe "rejected (system): the sentence of the code" (khối đỏ có câu của mã) | "open_failed and a probe refused with ERR_DEVICE_UNAVAILABLE: the ONE microphone card, no code, no technical details" (cả hai đường) | T2, T4 |
| `page.test.tsx` start "rejected (system)…" khẳng định `alert.textContent === câu của engine` | thẻ chứa câu mới; không "Chi tiết kỹ thuật"; nút vẫn `error`, lựa chọn còn nguyên | T2, T4; ba điều khẳng định còn lại giữ nguyên |
| `page.test.tsx` "digital_silence/open_failed: one warning…" `toHaveLength(3)` và `getByText(guide.note)` | `toHaveLength(guide.steps.length)` (4) và **không** có câu "trình duyệt" | thêm bước, bỏ `note` |
| `visible_text.test.tsx` "error: a refused start shows the sentence of the refusal" (danh sách cho phép có câu engine + "Chi tiết kỹ thuật") | danh sách cho phép: tiêu đề thẻ, câu thẻ, nút, "Làm thủ công"; khẳng định thêm: không "Chi tiết kỹ thuật", mã lỗi, "Mã lỗi" | allowlist `visible_text` theo chuỗi mới |
| `guide_block.test.tsx` "the steps and the note are still there" | "the steps are still there, and no closing note about the browser" | bỏ `note` |
| `settings/page.test.tsx` "the frame has a cap from a named token and scrolls only past it…" | "the frame has no cap and no fixed height… (cap cut the sample at large sizes)"; token `--base-height-preview-max` không còn | H6: trần chính là lỗi cắt chữ (đo ở 300%) |
| Thêm mới | `u006d.test.tsx` (24 test), 2 test trong `settings/page.test.tsx`, 2 test trong `choose_session/mic_guide.test.ts` | Việc 1-5 |
| Fixture | `support.tsx` (`guide` bỏ `note`, thêm bước 4, `micBlocked`), `connect_engine/tests/services.test.ts` (bỏ `note`) | đổi kiểu |

## 9. Chuỗi đã bỏ / đổi
- `probeTexts.open_failed.text`: "Không mở được micro này. Hãy chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới. Nếu micro nào cũng không mở được, hãy kiểm tra quyền micro của Windows." → "Có thể Windows đang chặn quyền micro, hoặc micro đang bận hay đã rút ra."
- `choose_session.errorMessages.ERR_DEVICE_UNAVAILABLE`: "Không mở được micro đã chọn. Hãy chọn micro khác hoặc rút ra cắm lại." → cùng câu mới (không còn hiện ở trang Mở phiên: nhánh micro bỏ khối đỏ, nhưng giữ cho đủ mã).
- `layer_configs.resultMessages.errors.ERR_DEVICE_UNAVAILABLE` (các nơi khác): "…Hãy chọn thiết bị khác hoặc rút ra cắm lại." → "Không mở được micro hoặc nguồn âm thanh. Có thể quyền micro đang bị chặn, hoặc thiết bị đang bận hay đã rút ra."
- `guides.micPermission`: thêm bước 4 "Nếu quyền đã bật: chọn micro khác, hoặc rút ra cắm lại rồi bấm làm mới."; **bỏ** `note` "Quyền micro của trình duyệt không liên quan: micro do engine thu, không phải trang này." (kiểu `GuideContent`, `MicBlockedAlert`, `GuideBlock`).
- Bỏ token `--base-height-preview-max` / `--size-preview-max`.
- Walkthrough `session` (S3, S12) và `settings` (S1) cập nhật.

## 10. Chưa kiểm
- Bắt đầu bị từ chối do micro **trong trình duyệt thật**: máy thử không có gói ngôn ngữ nên nút "Bắt đầu" khóa; đường này chỉ có test jsdom (Router giả). Đường "Thử micro" (200 `open_failed`, 424, rồi ok) đã chạy thật trong Edge với `/audio/probe` giả bằng route (máy không có micro để tắt quyền), nên **không** chứng minh được engine thật trả mã đó.
- H5 thật (pop-up bị chặn rồi cho phép từ thanh địa chỉ): không tái hiện được; giả thuyết chưa kiểm.
- Bố cục Cài đặt chỉ đo ở 1920/1280/900/480 px trong Edge headless; WebView2 trong bản đóng gói và độ phân giải thật của máy chủ dự án: chưa kiểm. Bẻ giữa từ ở 300% khung ≤ ~900 px: còn (xem mục 5).
- Khả năng engine thật phân biệt chặn quyền với micro bận: ngoài phạm vi (hợp đồng 1.3.0).

## 11. Tệp
Sửa: `ui/src/{configs/layer_configs.ts, kit/components/PreviewFrame/*, kit/tokens/tokens.css, logic/shared/results.ts, logic/workflows/choose_session/{configs,entities,services}.ts, screens/pages/session/{SessionPage.tsx,use_session_setup.ts,use_subtitle_view.ts,walkthrough.yaml}, screens/pages/settings/{SettingsPage.tsx,walkthrough.yaml}, screens/shared/{GuideBlock,MicBlockedAlert}.tsx}` và các test kể trên. Mới: `screens/pages/session/mic_access.ts`, `screens/pages/session/tests/u006d.test.tsx`, `results/ui/u006d_*`. Khối checkpoint `last_updated_by: coding-agent@2026-11-02#U006d` ở `choose_session/services.ts` (EXP-007) và `mic_access.ts` (EXP-001, 002).
