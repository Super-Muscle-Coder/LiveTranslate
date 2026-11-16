# R-003 — Rà soát nhất quán layer ui (chỉ đọc)

Ngày 16/11/2026. Hợp đồng 2.2.0. Không chạy test, không sửa mã.

## 1. Kết luận
1. Mã ui khớp hợp đồng ở phần chính: 25 điểm giao tiếp `external` có lời gọi thật, mọi nhãn mã khớp, trường kiểu dữ liệu đều có trong `ui/src/logic`, không `localStorage`, token trong `X-LT-Token`/query.
2. Lệch chính nằm ở tài liệu: `ui/docs/i1_decomposition.md` còn nêu `manage_glossary_ui`, trang glossary và machine_check đã xóa; hợp đồng giữ `GET/PUT /glossary`, `/machine/hardware`, `/machine/tier` là `external` nhưng ui không còn gọi.
3. Cần Orchestrator quyết: used_by của `shared_values` (ui giữ bản sao), "giấy phép" ở CLAUDE.md khi trang packs đang ẩn, và `max_lanes` cho U-013 (3 làn).

## 2. Bảng độ phủ
| Mục | Đã kiểm | Khớp | Lệch/Mơ hồ | Ghi chú |
|---|---|---|---|---|
| C1 | 9 workflow ui (thư mục) so i1_decomposition | 8 | 1 (R3-003/004) | Hợp đồng không có Điều khoản ui; từ vựng trạng thái ui không đối chiếu |
| C2 | 35 điểm `external`: 3 js_bridge + 24 http/ws + 8 cli bench | 25 có lời gọi ui; 8 cli bench không thuộc ui | 4 không có lời gọi (R3-001, 002), nhãn 401/500 (R3-010) | Địa chỉ/method/nhãn 13 endpoint HTTP của choose_session, manage_packs_ui khớp; settings, diagnostics, check_machine_ui khớp theo grep địa chỉ |
| C3 | 40 kiểu hướng ui | 36 | 0 sai thật; `hardware_report` 12 trường không đọc (ui không gọi); 3 kiểu glossary/new_settings không có dạng chuỗi để tách | Chỉ kiểm sự có mặt tên trường, **không** kiểm `|null`/trường thừa |
| C4 | 3 giá trị shared_values ui giữ (close codes, max_lanes, font 0.5-3.0) | 3 khớp giá trị | 1 (R3-005, used_by) | Có test đối chiếu YAML ở ui |
| C5 | 6 luật (localStorage, sessionStorage guard, token header/query, apiPattern 127.0.0.1/localhost, pywebview bọc tùy chọn, không import torch) | 6 | 0 | Bằng grep; không đọc hết main.tsx |
| C6 | CLAUDE.md mục 2, 4 (ui), 7 (số test ui); package.json | 1 | 3 (R3-006, 007, 009) | Phiên bản thư viện ghim chính xác, khớp mô tả React+Vite |
| C7 | roadmap_v4 các dòng ui, git log ui | 2 | 1 (R3-008) | |
| C8 | TODO/FIXME trong ui/src: 0; cấu hình không dùng chưa quét hết; hợp đồng không có mã: glossary, hardware, tier | — | R3-001, 002 | |
| C9 | i1_decomposition vs main.tsx vs configs | — | 2 (R3-003, 011) | |

## 3. 10 phát hiện nặng nhất (CSV có thêm 1 mục nhẹ)
1. **R3-001 glossary mồ côi** — `grep -rn "/glossary" ui/src --include=*.ts --include=*.tsx | grep -v tests` rỗng; `git show 0956e56 --stat | grep glossary`; `.contracts/api_contract.yaml:335,343`.
2. **R3-003 i1_decomposition lệch mã** — đọc `ui/docs/i1_decomposition.md:14-19` và `ui/src/screens/page_keys.ts:3-9`.
3. **R3-004 bảng workflow i1 sai** — đọc `ui/docs/i1_decomposition.md:33-34`; `ls ui/src/logic/workflows`.
4. **R3-005 used_by** — `.contracts/data_schema.yaml:526-538` và `ui/src/logic/workflows/connect_engine/configs.ts:61`.
5. **R3-006 "giấy phép" ở CLAUDE.md** — `CLAUDE.md:24` và `ui/src/configs/layer_configs.ts:6`.
6. **R3-002 hardware/tier** — `.contracts/api_contract.yaml:150,207`; `grep -rn "machine/hardware" ui/src | grep -v "//"` rỗng.
7. **R3-008 max_lanes 2 vs U-013** — `.plans/roadmap_v4.md:25`; `ui/src/logic/workflows/choose_session/configs.ts:84`.
8. **R3-007 số test** — `grep -rEo "^\s*(it|test)(\.each)?\(" ui/src --include=*.test.ts --include=*.test.tsx | wc -l` (1179 + 59 each).
9. **R3-010 nhãn 401/500** — `grep -n "'401'" ui/src/logic/workflows/*/configs.ts`.
10. **R3-009 chú thích v1.2.0/v2.0.0** — `grep -n "v1.2.0\|v2.0.0" ui/src/logic/workflows/*/configs.ts | wc -l` (46).

## 4. Câu hỏi cho Orchestrator
- Điểm `external` mà ui không còn gọi (glossary, hardware, tier): giữ nguyên hay ghi bên gọi thật?
- `shared_values` mà ui giữ bản sao: thêm ui vào `used_by`?
- "Giấy phép" ở mục 2 CLAUDE.md: trang ẩn có tính là tính năng đã giao?

## 5. Chưa kiểm
- Không chạy test, `npm run lint:deps`, `tsc`; số 1508 không đối chiếu.
- C3 chỉ kiểm tên trường có mặt, không kiểm `|null`, trường thừa, cũng không đọc từng `adapters.ts`; luật bắt buộc bên gửi (quy ước 4) chưa kiểm.
- Không đọc `.docs` 01-03 phần ui, `iwca-implementation` (chỉ dựa vào tên thư mục), kit/screens chi tiết, i18n; không đối chiếu quy tắc import iWCA (R1-R14) ngoài việc có `check_deps.mjs`.
- 8 điểm cli bench `external` thuộc R-002, không tính cho ui.
- Không đọc audit.

## 6. Khối checkpoint (giao thức 07)
Phiên R-003: chỉ đọc. Ghi: `results/consistency/r003_findings.md`, `r003_findings.csv`. Phát hiện: 11 (A: 3, B: 5, C: 3). Chưa kiểm: xem mục 5. Không commit, không sửa mã.
