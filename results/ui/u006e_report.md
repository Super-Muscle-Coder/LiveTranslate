# U-006e — báo cáo cuối phiên (ui, 02/11/2026)

**Kết luận:** Việc 0-4 xong. Gỡ cửa sổ phụ đề lớn, đo máy ngầm hoàn toàn, giữ-đọc lại-sao chép cả phiên. `npm run check` xanh ×3 (74 tệp, 1289 test), build xanh. Chưa kiểm: engine thật (E-012 chưa xong), bản đóng gói (WebView2), Edge thật.

## Số kiểm
- **Mốc đầu:** `npm run check` = 74 tệp, 1327 test, **8 đỏ** (đúng 8 test ghim hợp đồng 1.2.0; đỏ có chủ đích ở 1.3.0). Đã đổi pin thành 1.3.0 (`contract_support.ts`, `frames_conformance`, `connect_engine/contract_conformance`).
- **Cuối:** `npm run check` ×3: exit 0, 74 tệp, 1289 test mỗi lượt (tsc, eslint 0 cảnh báo, check_deps, stylelint sạch). `npm run build` xanh.
- **Quét URL ngoài trong `dist`:** chỉ có chuỗi namespace XML (w3.org) và `react.dev/errors/` (chuỗi thông báo lỗi của React, không có yêu cầu mạng).
- **Kích thước `dist`:** 433 KB → 421 KB (JS 400 003 → 388 247 B, CSS 40 960 → 40 662 B).
- `check_scope --lanes-file .plans\lanes\wave22.toml check`: `ok: true`, làn U-006e 81 tệp, không tệp ngoài làn, không vùng cấm.

## Quyết định cần Orchestrator biết
1. **Nạp transcript ở `connect_engine`** trước MỌI lần mở luồng (nối lần đầu, nối lại, `replaced`), mở luồng với `last_seq` của bản chụp. Chọn nạp lại cả khi nối lại ngắn (một đường duy nhất; phép cắn (h) yêu cầu). Nạp lỗi thì mở luồng như cũ.
2. **Bỏ toàn bộ `visibleLines`** (bảng từng chỉ vẽ 6 dòng cuối): bảng vẽ mọi dòng, trần bộ nhớ 20000 dòng.
3. **Sao chép:** hai cổng mới ở `scaffold_ui` (`createClipboard`). `eslint.config.js` (trong `ui/`) cho phép `navigator` ở đúng `scaffold_ui/adapters.ts` (trước cấm; cần cho `navigator.clipboard`). Không đụng ngưỡng nào khác.
4. **Nút chờ:** `RecordButton` thêm prop `interruptible` (kit); khi chờ nút vẫn bấm được để hủy, chữ thấy là "Dừng" (chữ sẵn có), tên truy cập "Bắt đầu (đang chuẩn bị)". Plan nói "bấm Dừng → hủy": đã hiểu là bấm chính nút này.
5. **Thử lại khi Bắt đầu:** nếu lúc bấm đo máy đã `failed` → bấm chính là lần thử lại; nếu đang đo mà hỏng → `reassess` đúng một lần; vẫn hỏng → thẻ "Thiếu tệp của ứng dụng. Hãy cài lại Live Translate." (cả `ERR_PACK_MISSING` lẫn `ERR_PACK_INVALID`) kèm "Chi tiết kỹ thuật". Kết quả lỗi khác đi đường lỗi Bắt đầu sẵn có.
6. **CSS hiệu năng:** `SubtitleStage` bản `bare` đổi từ flex sang block (khoảng cách bằng margin). `content-visibility` đã thử và **bỏ** (không lợi thêm, làm lệch cuộn về cuối).
7. **Dọn mã chết cùng gỡ:** `GuideBlock` + test (chỉ dùng cho khối thông báo của cửa sổ phụ đề), icon `window` → `copy`, `LayoutKey 'bare'`, `ProgressNote`/`Alert` ở trang phiên, `set_tier`/`getHardware` client, `MachineDetailView`…

## Danh sách tệp (xóa / sửa / mới)
- **Xóa:** `pages/subtitles_only/*` (3 tệp: trang, test, walkthrough), `pages/machine_check/*` (4 tệp), `check_machine_ui/tests/machine_page.test.ts`, `shared/GuideBlock.tsx`, `shared/tests/guide_block.test.tsx`.
- **Mới:** `connect_engine/tests/transcript.test.ts`, `show_subtitles/tests/{support.ts,transcript_copy.test.ts}`, `pages/session/tests/u006e.test.tsx`, `shared/tests/subtitle_board.test.tsx`, `results/ui/u006e_fake_engine.mjs`, báo cáo này.
- **Sửa (chính):** `scaffold_ui` (bỏ opener/`view`, thêm clipboard), `show_subtitles` (toàn bộ), `connect_engine` (transcript), `check_machine_ui` (thu gọn), `main.tsx`, `app_root`, `use_app_startup`, `navigation*`, `page_keys`, `SessionPage`, `use_session_setup`, `use_subtitle_view`, `SubtitleBoard`, kit (`Icon`, `RecordButton`, `SubtitleStage.css`), `layer_configs`, `layer_settings`, walkthrough của trang phiên (S1, S12 mới, S13, S14), tệp test liên quan.

## Phép cắn (a)-(l) và thêm — 19/19 bị bắt
(mỗi phép: sửa tạm một chỗ, chạy test liên quan, khôi phục; tệp nguồn đã khôi phục, `npm run check` ×3 chạy sau đó)

| | Phép cắn | Kết quả (test đỏ đầu tiên) |
|---|---|---|
| a | khôi phục nút "Mở cửa sổ phụ đề lớn" | bắt: Q1 (a) |
| b | trạng thái `checking` hiện chữ đo máy | bắt: Q2 (3 trạng thái) |
| c | hiện cảnh báo khi máy yếu/lỗi | bắt: Q2 |
| d | Bắt đầu lúc `checking` gọi `start_session` ngay | bắt: (d)(e) chờ rồi tự bắt đầu |
| e | không tự bắt đầu sau khi đo xong | bắt: cùng test |
| f | `view=subtitles_only` làm hỏng khởi động | bắt: launch.test + main_boot |
| g | giới hạn 50 dòng trở lại | bắt: 3000 dòng (service + copyAll) |
| h | không nạp transcript khi nối lại | bắt: transcript.test (h) |
| i | mở luồng bằng `last_seq=0` sau khi nạp | bắt: 5 test |
| j | sao chép gồm chữ tạm | bắt: copyAll (j) |
| k | "Xóa phụ đề" bị nạp lại | bắt: marker theo phiên |
| l | dừng phiên xóa nội dung | bắt: board follows session |
| m1 | bỏ `memo` ở dòng của bảng | bắt: subtitle_board (3 test) |
| m2 | nút chờ không bấm được | bắt (3) |
| m3 | đổi chiều dịch không hủy chờ | bắt |
| m4 | đo hỏng lúc Bắt đầu không thử lại | bắt (2) |
| m5 | transcript không đặt chốt `seq` | bắt |
| m6 | phiên mới không làm sạch bảng | bắt (3) |
| m7 | transcript tính là "đang nói" | bắt |
| m8 | thẻ thiếu tệp nói câu khác | bắt |

Lệnh chạy: `results` không lưu; bộ chạy nằm ở scratchpad của phiên (không vào repo).

## Bảng test cũ → mới
| Cũ | Mới |
|---|---|
| `subtitles_only/tests/page.test.tsx` (8) | xóa cùng trang |
| `machine_check/tests/page.test.tsx` + `check_machine_ui/tests/machine_page.test.ts` (M1-M8: phần cứng, số đo, đo lại, chọn mức) | xóa cùng trang/tính năng; `main_u004`: bỏ 2 mô tả (M6 + trang máy) |
| `shared/tests/guide_block.test.tsx` | xóa cùng `GuideBlock` (mã chết) |
| `page.test.tsx`: "machine profile (Q9)" (4), 3 test nút cửa sổ lớn; `u006d`: "window blocked (H5)" (3) | xóa; thay bằng `u006e.test.tsx` Q1/Q2/Việc 2/Việc 3 (25 test) |
| `app_root.test` (trang subtitles_only), `connection_lost.test` (cửa sổ phụ đề) | bỏ phần cửa sổ; thêm "khóa lạ bị từ chối" |
| `launch.test` ("view" 3 test) | 2 test: khóa lạ/`view=subtitles_only` bị bỏ qua; client_id mới |
| `scaffold_ui/adapters.test` `createWindowOpener` (2) | xóa |
| `show_subtitles.test`: "visibleLines", "window" (3), phiên xen kẽ | "toàn bộ 3000 dòng"; phiên khác làm sạch bảng |
| `machine.test.ts` (đường khởi động, tên clip) | viết lại theo view chỉ có `status`; thẻ một câu cho PACK_MISSING/INVALID |
| `main_boot.test` 3 test `view=subtitles_only` | (f) khóa lạ mở app thường; transcript trước luồng; hai cửa sổ client_id |
| `main_u003` menu có "Kiểm tra máy" | bỏ mục |
| `connect_engine` services/retry_now | thêm `advanceAsync`/flush vì luồng mở sau khi đọc transcript; `transcript.test.ts` mới (18) |
| mới: `transcript_copy.test.ts` (17), `subtitle_board.test.tsx` (4), conformance `session_transcript` (UI + frames) | |

## Đo trong trình duyệt thật (built-in browser, Chromium, `ui/dist`, fake engine của phiên)
Fake engine `results/ui/u006e_fake_engine.mjs` (Node, không thư viện; **không phải engine sản phẩm**; dừng đúng PID 24432). 3000 câu có bản dịch + 5 lần/giây chữ tạm, 30 giây:

| | Trước (flex) | Sau (block, bản cuối) |
|---|---|---|
| tác vụ dài (long task) | 34 (≈95-110 ms) | **0** |
| khoảng cách khung: p95 / p99 / max | 67,9 / 136 / 155 ms | **52,7 / 66,6 / 84 ms** |
| khung > 100 ms | 28 | **0** |
| DOM thay đổi mỗi giây | — | 8 (chỉ dòng đổi) |
| layout sau khi đổi chữ ở dòng mới nhất (3000 dòng) | 24 ms | 13,7 ms |

(Nhịp khung trung vị ≈ 34 ms là của khung nhìn trong ứng dụng, không phải của trang.) Không cần ảo hóa danh sách.
Cũng thấy thật: tải lại với 3000 câu → 3000 dòng, 0 trùng, hiện sau ≈ 3 s, cuộn về cuối; cuộn lên tới câu 1, 2 câu mới không kéo khung, nút "Câu mới nhất (2)" rồi về cuối; sao chép 3064 câu (314 142 ký tự, đúng định dạng 2 dòng + dòng trống, không chữ tạm, dấu tích ≈ 2 s, "Đã sao chép"); dừng phiên giữ chữ, tải lại vẫn thấy; "Xóa phụ đề" rồi tải lại → trống (engine vẫn giữ 6128 bản tin); phiên mới → bảng chỉ có câu mới; Bắt đầu lúc đo (8 s) → nút xoay, tự bắt đầu; đo hỏng → không hiện gì, Bắt đầu → đúng một thẻ "Thiếu tệp…" + "Chi tiết kỹ thuật" đóng.

## Chữ đã bỏ / thêm
- **Bỏ:** "Mở cửa sổ phụ đề lớn", "Mở lại cửa sổ", "Trình duyệt đã chặn cửa sổ mới…", "Đang kiểm tra máy…", "Đang đo máy (khoảng 20-60 giây)…", mọi tên mức máy / lời khuyên / "Chưa kiểm tra được máy" / "Kiểm tra máy lại", trang "Kiểm tra máy" và "Chỉ phụ đề", "Chưa đo máy", "Đo lại máy"…
- **Thêm (đúng các câu plan cho phép):** "Sao chép toàn bộ" (tên + tooltip), "Đã sao chép" (chỉ cho trình đọc), "Không sao chép được.", "Đang chuẩn bị" (chỉ cho trình đọc), "Bắt đầu (đang chuẩn bị)" (tên truy cập), "Thiếu tệp của ứng dụng. Hãy cài lại Live Translate."

## Chưa kiểm (ghi thẳng)
- Engine thật với `GET /subtitles/transcript` (E-012 chạy song song, chưa xong): mới kiểm bằng adapter giả đúng hình dạng và fake engine; cần chạy lại khi E-012 xong (bản tin thật, `last_seq`, `truncated`, nối lại).
- Bản đóng gói/WebView2: sao chép (`navigator.clipboard` bị từ chối trong khung nhìn này vì không có tiêu điểm; đường `execCommand` dự phòng chưa chạy thật; nội dung chép kiểm bằng cách bắt lời gọi `writeText`), Bắt đầu sớm lúc đo máy lần đầu, cổng chặn.
- Edge/Windows thật, chữ 150%, `prefers-reduced-motion`.
- Cuộn mượt về cuối với phiên rất dài sau khi tải lại: thấy đúng ở 3000 câu; chưa thử >20000.
- `truncated = true` (không hiện gì thêm — có test đơn vị, không thấy ở trình duyệt).
