# U-019 pha B: báo cáo (ui, wave 84, làn U-019B)

Ngày 25/11/2026. Hợp đồng 2.8.0. Giá trị màu lấy duy nhất từ `results/ui/u019_final_tokens.txt`. **Chờ chủ dự án nghiệm thu bằng mắt** (app thật, engine thật).

## 1. Mốc trước khi sửa

- `npx vitest run`: **1615 passed, 8 failed** (1623). 8 test đỏ đều là test ghim hợp đồng 2.6.0 (và kiểu `UserSettings` thiếu `ui_theme`), đúng như plan nói. Log: `u019b_baseline_tests.log`.
- `npm run build`: exit 0 (`u019b_baseline_build.log`).
- Test ghim phiên bản: `contract_support.ts` (dùng bởi 5 workflow: check_machine_ui, choose_session, export_diagnostics_ui, manage_packs_ui, manage_settings_ui), `frames_conformance.test.ts`, `connect_engine/tests/contract_conformance.test.ts`.

## 2. Ghim đã đổi (2.6.0 → 2.8.0)

`ui/src/logic/shared/tests/contract_support.ts`, `ui/src/logic/shared/tests/frames_conformance.test.ts`, `ui/src/logic/workflows/connect_engine/tests/contract_conformance.test.ts`. Không còn chỗ nào ghim 2.6.0/2.7.0 trong test (còn lại chỉ là chú thích lịch sử ở `choose_session/services.ts`, `manage_packs_ui/services.ts`). Kiểu `UserSettings` thêm `ui_theme`; test đối chiếu `UserSettings <-> user_settings` xanh.

## 3. Tệp token và logic

- `ui/src/kit/tokens/tokens.css`: viết lại phần màu. Hai bộ: `:root, [data-theme='dark']` (tối) và `[data-theme='light']` (sáng), giá trị chép nguyên từ tệp xuất. Khối cuối (`--page-light`, `--rim-*`, `--color-record`) dẫn xuất từ token của chế độ. Bỏ tầng `--base-*` màu cũ, bảng `[data-theme='system']` và `@media (prefers-color-scheme)`. Không còn token vàng kim, không còn token thanh mép trái. `--color-lang-4/5` bỏ; `LANGUAGE_COLORS` 6 → 4.
- Token ngoài tệp xuất mà component đang dùng (hover, busy, nền trạng thái, scrim, bóng hộp thoại, viền cảnh báo...) **tôi tự dẫn xuất** từ token đã duyệt (trộn sRGB: nền trạng thái = chữ trạng thái 14 % (tối) / 12 % (sáng) trên nền thẻ; hover = nền control 8 % về phía chữ), ghi thành hex trong tokens.css. Đây là giá trị mới, **chủ dự án nên liếc**.
- `ui/src/apply_theme.ts` (mới, thuộc Main): đặt `data-theme="light|dark"` lên `<html>`; trước khi tải xong cài đặt theo `prefers-color-scheme`; `system` đổi ngay khi Windows đổi. Gọi trong `main.tsx`. Không dùng localStorage.
- `manage_settings_ui` (`entities`, `adapters`, `services`): `ui_theme` đọc/ghi; PUT đủ **13 khóa**; `setTheme` ghi `ui_theme`; `subtitle_theme` đọc và gửi lại nguyên giá trị, không dùng vào việc gì. `SettingsView.theme` = `ui_theme`.
- Giao diện: `SubtitleBoard` và xem trước ở Cài đặt không còn `ThemeScope` theo `subtitle_theme` (khung đi theo chế độ của app); `ThemeScope.theme` thành tùy chọn. Cài đặt: điều khiển 3 biểu tượng **Sáng / Tối / Theo Windows**, nhãn "Chế độ màu" / "Color mode" (`texts_vi.ts`, `texts_en.ts`). Khung phụ đề (`SubtitleStage.module.css`): nền gradient `subtitle-top → subtitle-bottom`, chữ lấy `subtitle-text/muted`, vạch `subtitle-bar` ở đầu khung (không phải thanh mép trái).
- Viền nhấn (`--color-accent-edge`) áp lên mọi mảng nhấn navy: Button chính, nút của AlertDialog/ConfirmDialog, FilePicker, FollowScroll, RecordButton, Switch bật.

## 4. Ba component chưa theo chủ đề (nợ v5)

1. **ConfirmDialog**: lớp phủ dùng `--color-text` kèm `opacity` (ở chế độ tối thành lớp ngà); đổi sang `--color-scrim`; thêm `--shadow-dialog`; nút chính có viền nhấn.
2. **AlertDialog**: nút hành động thêm viền nhấn (nền, viền cảnh báo, scrim đã theo token).
3. **DropdownChecklist**: đã dùng token nhưng `hover`, `disabled`, danh sách chưa có giá trị ở chế độ sáng; nay token có đủ ở hai chế độ (`control-hover`, `disabled`, `list`, `shadow-list`).

Sửa thêm vì màu nhấn đổi sang navy (chữ navy trên nền tối không đọc được): `ExternalLink` dùng `--color-accent-text`; `ChoiceToggles` viền ô chọn dùng `--color-accent-text`.

## 5. Bảng tương phản và ΔE (tính từ token, `u019b_table.txt`)

Ngưỡng: chữ ≥ 4,5; thành phần điều khiển ≥ 3. Tất cả đạt, trong test `u019b_theme.test.ts` (đủ mọi cặp chữ/nền, mọi nền; bảng dưới là các cặp chính).

| Cặp | Sáng | Tối |
|---|---|---|
| chữ / nền trang | 13,19 | 17,23 |
| chữ / thẻ | 14,03 | 14,52 |
| chữ nhạt / thẻ | 7,52 | 10,72 |
| chữ mờ / thẻ | 5,44 | 6,59 |
| chữ nhấn / thẻ | 5,62 | 8,26 |
| chữ trên nút nhấn | 5,88 | 10,65 |
| info / ok / warning / danger trên thẻ | 6,36 / 6,05 / 6,47 / 6,86 | 8,28 / 8,42 / 8,21 / 8,02 |
| chữ khung phụ đề (trên / dưới) | 18,10 / 17,49 | 17,19 / 17,84 |
| chữ nhạt khung phụ đề | 7,78 | 10,56 |
| màu ngôn ngữ vi, en, ru, de trên đáy khung phụ đề | 5,41 / 5,19 / 5,73 / 8,69 | 13,94 / 14,66 / 13,83 / 14,36 |
| màu ngôn ngữ trên thẻ | 5,22 / 5,00 / 5,53 / 8,38 | 12,49 / 13,14 / 12,39 / 12,87 |

ΔE OKLab giữa màu ngôn ngữ (6 cặp): **sáng** nhỏ nhất **0,215** (cặp en-de; ngưỡng 0,18); **tối** nhỏ nhất 0,073 (vi-ru; giá trị tối giữ nguyên như đã duyệt, test chỉ đòi > 0,05).

## 6. Số test và phép cắn

- Toàn bộ ui sau lần sửa cuối, **3 lần liên tiếp**: `u019b_final_test_4.log`, `_5.log`, `_6.log`: mỗi lần **100 files, 1681 passed, 0 failed** (trước: 1623 test; thêm 58). Lint: `tsc`, `eslint --max-warnings 0`, `check_deps`, `stylelint` đều sạch (`u019b_final_lint2.log`). `npm run build` exit 0 (`u019b_final_build2.log`).
- `u019b_final_test_1..3.log` là ba lần chạy **đỏ** (4 test còn nhắc nhãn cũ "Màu khung phụ đề"/thứ tự lựa chọn cũ) trước khi sửa; giữ nguyên, không ghi đè.
- Test mới: `u019b_theme.test.ts` (tương phản, ΔE, không vàng/không thanh mép/không `mix-blend-mode`), `u019b_apply_theme.test.tsx` (applyTheme + Main với engine giả: ui_theme, `system` theo `prefers-color-scheme` và đổi ngay, trước khi tải xong cài đặt, không localStorage), mở rộng `changes.test.ts` (13 khóa, `subtitle_theme` giữ nguyên với mọi thao tác, `setTheme` chỉ ghi `ui_theme`), `adapters.test.ts` (`ui_theme` sai/thiếu bị từ chối). Cài đặt cũ thiếu `ui_theme`: ui giữ chặt (từ chối), việc bổ sung mặc định là của engine theo hợp đồng 2.7.0; **không có test cùng engine thật**.
- **Phép cắn** (`u019b_mutations.txt`; mỗi lần sửa mã, test đỏ, rồi khôi phục):
  1. PUT bỏ `subtitle_theme`: 26 test đỏ.
  2. màu `lang-0` sáng tụt dưới AA (`#d96bb3`): 3 test đỏ.
  3. `system` không nghe thay đổi của Windows: 3 test đỏ.
  4. màu `lang-1` sáng sát `lang-0` (ΔE < 0,18): 1 test đỏ.

## 7. mtime

- Tệp sửa cuối trong `ui/src`: `screens/pages/settings/walkthrough.yaml` 25/11/2026 09:59:32.
- Log toàn bộ test cuối (`u019b_final_test_6.log`): 10:02:07. Log build cuối (`u019b_final_build2.log`): 10:02:53. Cả hai mới hơn mọi tệp đã sửa.

## 8. Ảnh (chỉ trên máy, `.gitignore` đã loại `results/**/*.png`)

`results/ui/u019b_shots/`: 12 ảnh: sáng và tối × 2 cỡ (1366×768, 480×900) × (tab "Mở phiên", tab "Cài đặt", khung phụ đề với hai câu dài có dấu câu). Chạy bằng `u019b_shots.mjs` (Edge headless qua DevTools) với `u019b_fake_engine.mjs` (engine giả, `subtitle_theme` cố ý để `dark` để chứng tỏ khung đi theo `ui_theme`). `observed.json` ghi `data-theme` thật trên `<html>`. **Menu hiện chỉ có 2 tab** (Mở phiên, Cài đặt); plan ghi "4 tab" nhưng trang Gói và giấy phép đang ẩn (CLAUDE.md mục 2), nên tôi chụp 2 tab và không bật lại trang ẩn.

## 9. Chưa kiểm

- Chưa chạy với **engine thật**: chưa xác nhận engine trả `ui_theme` mặc định cho `settings.json` cũ, và chưa PUT thật 13 khóa.
- Chưa nghiệm thu bằng mắt: chế độ **Theo Windows** khi Windows đổi sáng/tối lúc app đang mở (có test tự động, chưa thử tay); hộp thoại AlertDialog/ConfirmDialog/DropdownChecklist ở hai chế độ chưa có ảnh (chỉ qua test token và đọc CSS).
- Ảnh chỉ chụp màn "Mở phiên" một chiều; **chế độ hội thoại** (thẻ TurnCard với màu ngôn ngữ của từng làn) chưa chụp.
- Thanh trượt cỡ chữ ở chế độ tối vẽ phần chưa tô màu trắng (do `accent-color` navy của trình duyệt); chưa xử lý, cần chủ dự án quyết định.
- Các giá trị dẫn xuất (mục 3) và `--glow-nav` (chế độ sáng `none`, tối lấy lapis-light 60 %) là lựa chọn của tôi, ngoài tệp xuất.
- Không đo hiệu năng đổi chế độ; không dùng `mix-blend-mode`/`will-change` (test quét).
- Không `git add/commit/push`; không dùng git worktree.
