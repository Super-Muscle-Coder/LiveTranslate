# Plan phiên 013 — ui, TRÊN MÁY (U-007c: dọn sau U-007b)

Soạn: Orchestrator, 07/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 · Làn U-007c (`.plans/lanes/wave30.toml`) · Ước 2-3 giờ · **Trên máy** (một số test ui chỉ đỏ trên Windows). **Điều kiện mở:** `git status --short` trống; chụp `snapshot`. Chạy một mình (không phiên khác, không engine thật).

## Việc
1. **Nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên** (`ui/src/screens/pages/session/SessionPage.tsx`, `use_session_setup.ts`): đang gắn với trang Gói đã tắt nên không bao giờ hiện. Gắn lại để mở **Cài đặt → Nâng cao** (nơi trang Gói nay nằm), hiện đúng khi thiếu gói cho cặp ngôn ngữ đã chọn. Test hành vi (hiện khi thiếu gói; bấm thì tới Nâng cao và mở mục Gói; không hiện khi đủ gói).
2. **Test `src/screens/pages/session/tests/u007b_listen.test.tsx` "Space on the focused language button..."**: đỏ 1 lần trên Windows khi chạy cả bộ (14/14 xanh khi chạy riêng, `npm run check` x3 xanh sau đó). Tìm cách làm xác định (tiêu điểm, thứ tự sự kiện, `await` thiếu, phụ thuộc thời gian); tái hiện bằng vòng lặp nặng (chạy cả bộ lặp nhiều lần, hoặc tăng tải); sửa test hoặc mã. Không nới khẳng định.
3. **Chỉnh bản English** (bảng dưới): chỉ đổi `texts_en.ts`; kiểm `texts_vi.ts` không đổi; test so khóa/placeholder vẫn xanh; "recognised" thống nhất thành "recognized" ở mọi chuỗi English của dự án (kể cả khóa cũ như `settings.recording_warning`), kiểm bằng quét chuỗi.
4. **Số nhiều** cho các chuỗi có `{count}` ("{count} files", "{count} packs are damaged", ...): English hiện sai ngữ pháp với 1 ("1 files"). Thêm cơ chế số nhiều **nhỏ** trong i18n hiện có (hai dạng: một/nhiều, ngôn ngữ vi không đổi) hoặc dùng cách diễn đạt trung tính ("Files: {count}"); chọn cách ít thay đổi nhất, kèm test cho 0, 1, 2.
5. **Kiểm:** `npm run check` x3 xanh, `npm run build`; quét URL ngoài; phép cắn mỗi việc 1-4 (ít nhất một test đỏ, khôi phục); `check_scope ... check`.

## Bảng chỉnh English (Orchestrator rà bản của U-007b; áp dụng nếu khóa tồn tại)
| Khóa | Hiện tại | Đổi thành |
|---|---|---|
| `conn.failure.unauthorized` | The engine refused the session code. Open the interface again with the new address the engine prints. | The engine rejected the session token. Open the interface again using the new address the engine prints. |
| `conn.failure.contract_violation` | The engine returned data that breaks the contract. This is a software error. | The engine sent data in an unexpected format. This is a software error. |
| `conn.failure.engine_stopped` | The engine has shut down. Open Live Translate again; a restarted engine has a new address, so this page cannot find it by itself. | The engine has shut down. Reopen Live Translate. A restarted engine uses a new address, so this page cannot reconnect on its own. |
| `conn.fact.round_trip` | Round-trip delay | Round-trip time |
| `conn.fact.violations` | Frames that break the contract | Invalid frames received |
| `diag.explain.no_text` | The log in the bundle has no recognised text or translation: the engine removed them when it made the bundle. | The log in the bundle contains no recognized text or translations. The engine removes them when it creates the bundle. |
| `packs.remove.confirm` | Remove the pack {name}? The translations that use it will not be available until you add it again. | Remove {name}? Translation directions that use this pack will be unavailable until you add it again. |
| `packs.error.pack_invalid` | This file is not a valid language pack, or the pack is damaged. Get the pack file again. | This file is not a valid language pack, or the pack is damaged. Get a fresh copy of the pack file. |
| `session.lane.error.validation` | Could not change the language being heard because of a format error. This is a software error. | Could not change the listening language because the request was malformed. This is a software error. |
| `session.lane.error.not_found` | The session has ended, so the language being heard cannot be changed. | The session has ended, so the listening language cannot be changed. |
| `session.lane.error.internal` | The engine reported an internal error while changing the language being heard. | The engine reported an internal error while changing the listening language. |
| `session.lane.group_aria` | Language being heard | Listening language |

## Giao
`results/ui/u007c_report.md`: kết luận một dòng; bảng việc 1-4 (cũ → mới); nguyên nhân test Space; `npm run check` x3 (dòng tổng); phép cắn; `check_scope`; chưa kiểm. Khối checkpoint ở mỗi tệp mã sửa. Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không `npm install` (dùng `npm ci` nếu cần), không thêm thư viện, không `localStorage`. Không nới khẳng định của test. Không đổi nghĩa chuỗi tiếng Việt.

## Dừng và báo khi
Việc 1 cần điểm giao tiếp/trường ngoài hợp đồng; test Space không tái hiện được sau 300 lần chạy lặp (khi đó ghi rõ và để nguyên).
