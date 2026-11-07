# U-007c — báo cáo (TRÊN MÁY, Windows)

Soạn: coding agent ui, 07/11/2026. Hợp đồng 2.0.0. Chạy cục bộ trong `E:\LiveTranslate`, một mình, không engine thật. Ghi trong `ui/**` và `results/ui/u007c_*`.

## Kết luận một dòng

Nút "Mở trang Gói ngôn ngữ" nay mở Cài đặt → Nâng cao (hiện khi thiếu gói nhận dạng), test Space đỏ ngẫu nhiên do nghe phím gắn muộn (sửa ở mã, 9/1680 đỏ → 0/1680), 12 chuỗi English chỉnh theo bảng + "recognized", số nhiều English cho 4 chuỗi; `npm run check` ×3 xanh (85 tệp, **1449 test**), 7/7 phép cắn đỏ; **chưa kiểm với engine thật / trình duyệt thật**.

## Việc 1 — nút "Mở trang Gói ngôn ngữ"

| | Cũ | Mới |
|---|---|---|
| Điều kiện hiện | `isEnabled('packs')` (trang tắt nên không bao giờ hiện) | `isEnabled('settings')`, và chỉ khi không có gói nhận dạng (`noLanguageText !== null`, như cũ) |
| Bấm | `goTo('packs')` | `goTo('settings', 'advanced')` |
| Cách mở mục | — | `goTo(pageKey, section?)` ở `NavigationContext`; AppRoot giữ `requestedSection` (null khi vào từ menu); `SettingsPage` truyền `defaultOpen` cho `Disclosure` (kit, prop mới) |

Không thêm điểm giao tiếp hay trường hợp đồng. Chữ tiếng Việt của nút không đổi.

Lưu ý: "thiếu gói cho cặp ngôn ngữ đã chọn" — giao diện chỉ liệt kê cặp có gói (`GET /packs/languages`), nên trạng thái thiếu thật chỉ là "không có gói nhận dạng nào"; giữ điều kiện này.

Test: `page.test.tsx` (hai test cũ đổi sang Cài đặt: không hiện khi Cài đặt không bật; hiện và gọi `goTo('settings','advanced')`); `main_u007b.test.tsx` thêm 2 test qua Main: thiếu gói → bấm → Nâng cao mở, `GET /packs` gọi 1 lần, thấy "Thêm gói"; vào lại từ menu thì Nâng cao đóng; đủ gói → không có nút.

## Việc 2 — test Space (`u007b_listen`)

**Nguyên nhân:** `PageKeys` gắn nghe phím trong effect thụ động (`useEffect`). Khi trang dựng không từ một sự kiện người dùng, React chạy effect đó ở tác vụ sau; `findBy…` đã thấy nút, test bắn phím ngay, listener chưa gắn → `pressNext` 0 lần. Tải càng nặng (cả bộ test) cửa sổ càng rộng. Không phải thiếu `await` hay phụ thuộc thời gian của test; là khe thật (rất nhỏ) ở mã.

**Tái hiện** (`results/ui/u007c_repro_space.py`: lặp cả tệp 40 lần = 560 test mỗi lượt, 3 lượt):

| Mã | Đỏ / 1680 |
|---|---|
| trước (`useEffect`) | lượt 1: 4, lượt 2: 2, lượt 3: 3 → **9** (cả hai test Space/phím, đều "gọi 0 lần") |
| sau (`useLayoutEffect`) | **0** (hai lần chạy riêng: 3×560 xanh mỗi lần, tức 0/3360) |

Sửa: `ui/src/kit/components/PageKeys/PageKeys.tsx` dùng `useLayoutEffect` (cả hai effect). Không đổi khẳng định nào của test.

## Việc 3 — English

12 khóa theo đúng bảng của plan (`conn.failure.unauthorized`, `.contract_violation`, `.engine_stopped`, `conn.fact.round_trip`, `.violations`, `diag.explain.no_text`, `packs.remove.confirm`, `packs.error.pack_invalid`, `session.lane.error.validation`, `.not_found`, `.internal`, `session.lane.group_aria`); khóa nào cũng tồn tại. "recognised" → "recognized" cả ở `settings.recording_warning`. Chỉ đổi `texts_en.ts`; `texts_vi.ts` **không đổi** (`git diff` rỗng). Test quét chuỗi: không chuỗi English nào còn `recognis`. Test cũ so khóa/placeholder xanh.

## Việc 4 — số nhiều

Cách ít đổi nhất: `fillParams` hiểu thêm `{số|dạng một|dạng nhiều}` (dạng một khi số = 1, còn lại — kể cả 0 — dạng nhiều). Chỉ `texts_en.ts` dùng; `texts_vi.ts` vẫn `{count}`.

| Khóa | Cũ | Mới (1 / 2) |
|---|---|---|
| `diag.files` | {count} files | 1 file / 2 files |
| `packs.verify.pack_ok` | Intact ({checked} files checked). | Intact (1 file checked). / (2 files checked). |
| `packs.verify.pack_failed` | Damaged: {failed} files do not match. | Damaged: 1 file does not match. / 2 files do not match. |
| `packs.verify.some_failed` | {count} packs are damaged. Remove them and add them again. | 1 pack is damaged. Remove it and add it again. / 2 packs are damaged. Remove them… |

Test (`logic/shared/tests/i18n.test.ts`): 0, 1, 2 cho cả bốn khóa, vi không đổi ("N tệp"), số dạng chuỗi, token thiếu số giữ nguyên, và mọi `{count}`/`{checked}`/`{failed}` trong English phải đi cùng một token số nhiều.

## Kiểm

- `npm run check` ×3 liên tiếp, giống nhau: typecheck, eslint, check_deps, stylelint qua; vitest **85 tệp, 1449 test, 0 đỏ** (+14 so với 1435). Chạy thêm một lần sau khi phép cắn khôi phục: cùng kết quả.
- `npm run build` thành công (`index-*.js` 423,76 kB). Quét URL trong `dist`: chỉ `www.w3.org` (namespace SVG/MathML/XLink/XML) và `react.dev/errors/`; không URL gọi ra ngoài.
- Không `localStorage`, không thêm thư viện, không đổi `package*.json`.

## Phép cắn (`results/ui/u007c_mutate.py`, kết quả thô `u007c_mutate_results.json`)

Mỗi phép sửa mã thật, chạy **toàn bộ** vitest, xác nhận đỏ, khôi phục.

| Việc | Phép cắn | Kết quả | Số test đỏ |
|---|---|---|---|
| 1a | nút xin trang Gói đã ẩn (`goTo(packs)`) | RED | 2 |
| 1b | nút chỉ hiện khi trang Gói bật (không bao giờ) | RED | 4 |
| 1c | Cài đặt bỏ qua mục được yêu cầu mở | RED | 1 |
| 1d | AppRoot giữ mục cũ khi vào từ menu | RED | 1 |
| 2 | `useEffect` thay `useLayoutEffect` | thống kê: 9/1680 đỏ (bảng Việc 2); không có test xác định vì cửa sổ phụ thuộc lịch React | — |
| 3 | "recognised" quay lại | RED | 1 |
| 4a | token số nhiều bị bỏ qua | RED | 4 |
| 4b | `diag.files` viết lại chỉ cho số nhiều | RED | 2 |

Ghi chú: lần đầu 1d **xanh** (phép cắn viết sai: sửa trong `goTo` nhưng `goTo` bắt giá trị cũ của state nên vô hiệu); đã viết lại ở chỗ `show` rồi mới đỏ.

## `check_scope`

`snapshot` chụp đầu phiên khi cây sạch; `check`: `ok: true`, 19 tệp, `outside_lanes`/`forbidden`/`ambiguous`/`orchestrator_zone` đều rỗng. Mã sửa (16 tệp `ui/src/**`): `kit/components/{Disclosure,PageKeys}`, `kit/index.ts`, `logic/shared/i18n/{texts_en,translator}.ts`, `logic/shared/tests/i18n.test.ts`, `screens/{app_root.tsx,navigation.ts,navigation_context.ts,page_keys.ts}`, `screens/pages/session/{SessionPage.tsx,use_session_setup.ts,tests/page.test.tsx,tests/support.tsx}`, `screens/pages/settings/SettingsPage.tsx`, `tests/main_u007b.test.tsx`. Khối checkpoint đã cập nhật ở `kit/index.ts`, `screens/navigation.ts`, `i18n/translator.ts`. Không `git add/commit/push`.

## Chưa kiểm

- Engine thật, Chromium/WebView2 thật: luồng Session → Cài đặt → Nâng cao chỉ kiểm bằng jsdom qua Main với engine giả (không cuộn tới mục Nâng cao khi mở).
- Bản English vẫn cần chủ dự án rà sau khi chỉnh (117 khóa U-007b + 12 khóa này).
- Sửa Space chứng minh bằng thống kê (0/3360 sau, 9/1680 trước), không có test xác định cho khe thời gian đó.
- Máy yếu, micro thật, đọc màn hình thật: không thuộc phiên này.
