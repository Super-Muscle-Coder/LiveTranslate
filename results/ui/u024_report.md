# U-024 — dọn dẹp ui (wave 94) và biểu tượng tab của bản web

Ngày 27/11/2026 · hợp đồng 2.8.0 · không đổi hành vi · không `git add/commit/push` · không đụng `results/` ngoài tệp `u024_*`.

## 1. Bảng kiểm kê

| Đường dẫn | Loại | Bằng chứng | Đề xuất / xử lý |
|---|---|---|---|
| `ui/src/configs/layer_configs.ts` `LayerConfigs` | export kiểu | `grep -rn "LayerConfigs\b" src` → chỉ dòng định nghĩa | **Xóa** (đã xóa) |
| `tokens.css`: `--border-width-marker`, `--size-main-basis`, `--opacity-backdrop`, `--duration-slow`, `--color-surface-selected` (tối + sáng), `--color-line-frame` (tối + sáng), `--color-segment-selected` (tối + sáng) | token | `grep -rn -- "--<tên>" src ../packaging ../engine` → chỉ dòng khai báo; không tên động | **Xóa** |
| `tokens.css`: `--base-border-4`, `--base-width-main`, `--base-motion-3`, `--base-opacity-backdrop`, `--base-opacity-muted` | token nền | chỉ token vừa xóa tham chiếu chúng (`--base-opacity-muted`: 0 tham chiếu) | **Xóa** |
| Chú thích `data_schema.yaml v2.3.0` / `api_contract.yaml v2.3.0` (61 chỗ, 19 tệp logic) | chú thích lỗi thời | hợp đồng hiện **2.8.0**; test `contract_*` đối chiếu 2.8.0 xanh | **Sửa** thành 2.8.0 (`sed` đúng mẫu; 0 chỗ còn lại). Chú thích `(v2.0.0)` nêu thời điểm thêm kiểu: giữ |
| Khối checkpoint `main.tsx`, `kit/index.ts` | checkpoint | cập nhật cuối 20/11, thiếu U-019..U-023 | **Sửa nhẹ**: thêm mục EXP-U024, cập nhật mốc. Phần thiếu chi tiết U-019..U-023: xem K3 |
| 16 khóa i18n `error.ERR_*`, `input.*` (script: không xuất hiện nguyên văn) | khóa i18n | `messages.ts:63-64` ghép `` `error.${code}` `` / `` `input.${code}` `` theo `ERROR_CODES`, `INPUT_CODES` | **Giữ** (dùng động) |
| 288 khóa `texts_en` / 288 `texts_vi` | i18n | script so hai tệp: khác biệt 0 hai chiều; khóa còn lại đều có trong mã | Không có khóa thừa |
| `.tentative`, `.fresh`, `.lang0..3` (CSS module) | lớp CSS | `Chunked.tsx:57,64` dùng `styles.tentative/fresh`; `TurnCard.tsx:46` dùng `styles[`lang${n}`]` | Giữ (dùng) |
| 54 giá trị xuất ở `kit/index.ts` | export | mọi component có ≥1 nơi dùng ngoài kit; kiểu `*Props` không dùng ngoài kit | Giữ (giao diện công khai của kit). `Icon` (giá trị) và `LANGUAGE_COLORS` chỉ dùng trong kit/test: giữ, nghi ngờ |
| `translator.ts` `initialLanguage` | hàm | chỉ test `i18n.test.ts` gọi, mã chạy không gọi | **Giữ, nghi ngờ** (xóa phải xóa test; báo Orchestrator) |
| `console.error` ở `readers.ts`, `connect_engine/adapters.ts` | log | báo lỗi vi phạm hợp đồng, không chứa chữ phụ đề (test `main_boot`) | Giữ (không phải log gỡ lỗi) |
| `console.log`, `*.bak`, `*.orig`, thư mục rỗng, khối mã bị chú thích | — | `grep`; không thấy | Không có |
| Chú thích `subtitle_theme`, vàng kim, thanh mép trái | chú thích | `subtitle_theme` còn là trường thật của hợp đồng và adapters (`manage_settings_ui`), chú thích đúng; không thấy "vàng kim" / "thanh mép" | Giữ |
| `package.json` | phụ thuộc | đối chiếu import: mọi gói đều có chỗ dùng; `@testing-library/dom` không import trực tiếp nhưng là peer của `@testing-library/react` | **Không thừa** |

## 2. Rà khung K1–K12

| # | Áp | Cách rà | Kết quả |
|---|---|---|---|
| K1 | không (ui) | — | — |
| K2 | có | `npm run lint:deps` (`scripts/check_deps.mjs`, kiểm hướng import kit/screens/logic) + eslint | `check_deps: ok`. N7 (logic trong screens: `mic_access.ts`, `session_clock.ts`, `record_state.ts`) đã được chấp nhận là nợ, chỉ liệt kê, không chuyển |
| K3 | có | đọc khối checkpoint 10 `services.ts`, `main.tsx`, `kit/index.ts` | Cả 10 workflow logic có khối. Mốc `last_updated` 20–22/11. Đã thêm EXP-U024 vào `main.tsx` và `kit/index.ts`, mốc 27/11. **Đề xuất (không sửa):** khối kit/main chưa có chi tiết U-019..U-023, các `services.ts` chưa nhắc hợp đồng 2.8.0 trong khối; cần viết từ báo cáo từng phiên, Orchestrator quyết |
| K4 | có | test hợp đồng hiện có (`contract_conformance`, `frames_conformance`, 2.8.0) xanh; sửa chú thích 2.3.0→2.8.0 | Xanh, không thấy lệch. Chưa tìm thêm chỗ test chưa phủ |
| K5 | có | `layer_configs.ts`, `configs.ts` từng workflow: xóa kiểu `LayerConfigs` thừa | Không thấy khóa thừa khác (đối chiếu bằng mắt, không bằng script) |
| K6 | có | `grep -E "(===\|!==\|case) ?['\"](vi\|en\|ru\|de)['\"]"` ngoài test | 2 chỗ: `translator.ts:66` và `SettingsPage.tsx:71` đều là **ngôn ngữ giao diện** (vi/en của chính ui, không phải ngôn ngữ nghe/dịch) → dữ liệu của giao diện, không vi phạm |
| K7, K8 | không (engine) | — | — |
| K9 | có | `grep localStorage src` ngoài test: chỉ chú thích; i18n: script so khóa hai tệp (288/288, 0 lệch); màu cứng: test `u017_no_raw_colors` + `grep "#hex"` ngoài test | Đạt |
| K10 | có | `grep it.skip/describe.skip/todo/xit` | 0 test bị bỏ qua. Chú thích test nhắc "contract 2.3.0" ở `main_u007a.test.tsx:279`: nói đúng là mốc lúc `max_lanes` thành 3, giữ |
| K11 | có | ui không có README riêng (chỉ `ui/docs/`); lệnh test ở `package.json` | **Đề xuất:** thêm `ui/README_dev.md` (lệnh, node ≥ 20); ngoài vùng sửa nhỏ, chưa làm |
| K12 | có | quét 3 byte đầu `package.json`, `tsconfig.json`, `index.html`, `*.yaml/*.json` trong `src` | Không có BOM |

## 3. Đã làm

| Lô | Việc | Test sau lô |
|---|---|---|
| 1 | Biểu tượng tab: `ui/public/favicon.ico` (copy từ `.plans/v5/brand/livetranslate.ico`, 9 cỡ), `<link rel="icon" href="/favicon.ico" sizes="any">` trong `ui/index.html` (vite ghi thành `./favicon.ico` vì `base './'`), không CDN. Test mới `src/tests/u024_favicon.test.ts` (3 test: có khai, tệp tồn tại và không phải URL ngoài, đầu tệp ICO ≥ 3 cỡ). `dist/index.html` chứa liên kết, `dist/favicon.ico` có sau build. Engine đã phục vụ `.ico` (`static.py`), không cần sửa | — |
| 2 | Xóa `LayerConfigs`; xóa 8 token + 5 token nền | 1721 xanh |
| 3 | Chú thích 2.3.0 → 2.8.0 (61 chỗ); thêm EXP-U024 ở `main.tsx`, `kit/index.ts` | 1721 xanh |

## 4. Test bị xóa

Không có. Thêm 3 test (u024_favicon).

## 5. Mốc test và số cuối

- Mốc: **105 tệp, 1718 passed** (trước khi sửa).
- Cuối: **106 tệp, 1721 passed** = 1718 + 3 mới, ×3 lần liên tiếp (log `results/ui/u024_final_test_run1..3.log`), exit 0.
- `npm run lint`, `lint:style`, `lint:deps`, `npm run build` (tsc + vite): exit 0 (`results/ui/u024_final_lint_build.log`).

## 6. mtime

Lần sửa cuối `ui/src/main.tsx` 09:57:53; `ui/index.html` 09:57:11 (27/11). Log kiểm cuối 10:00–10:02:38, mới hơn mọi tệp đã sửa (`find ... -newer` log lần 1 = rỗng ngoài `main.tsx`, đã sửa trước log đó).

## 7. Chưa kiểm

- Không mở trình duyệt thật để xem biểu tượng tab; mới kiểm bằng test và `dist/`.
- Không kiểm engine phục vụ `/favicon.ico` qua cổng kiểm token ở chạy thật (chỉ đọc `static.py`: `.ico` có kiểu MIME).
- Ngoài vùng ghi của làn: bộ cài P-011 phải `npm run build` lại để `favicon.ico` vào `dist`.
- K5 chỉ rà bằng mắt, không bằng script đối chiếu khóa.

## 8. Khối checkpoint

Đã ghi mục `main-EXP-U024` và `kit-index-EXP-U024` vào khối checkpoint của `ui/src/main.tsx` và `ui/src/kit/index.ts`.
