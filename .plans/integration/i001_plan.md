# Plan I-001: tích hợp, TRÊN MÁY (G11: chạy test toàn kho trên một cây sạch dựng từ commit)

Mã: I-001 (v5, cổng G11) · Soạn: Orchestrator, 26/11/2026 · Hợp đồng **2.8.0** · Làn I-001 (`.plans/lanes/wave90.toml`).

**Phiên này không sửa mã sản phẩm.** Phiên chỉ chạy, đếm và báo. Đỏ ở đâu thì ghi lại; Orchestrator mở phiên sửa cho đúng layer đó.

Căn cứ: `.plans/v5/release_5_0_plan.md`, đợt 90–91. Bài học cấp dự án ở `CLAUDE.md` mục 9: "audit trên cây lấy thẳng từ máy không thấy tệp bị `.gitignore` bỏ qua". Vì vậy phải dựng cây từ commit.

## Chuẩn bị (chủ dự án)
- Commit mọi thứ; `git status --short` phải trống.
- Ghi `git rev-parse HEAD` vào báo cáo.
- Không cần máy yên.

## Việc

1. **Dựng cây sạch:**
   - `git archive HEAD` → giải nén vào `E:\LiveTranslate_g11\<commit>\`, ngoài kho;
   - **không** sao chép tệp nào từ cây làm việc vào cây này, trừ cách nối môi trường ở bước 2.
2. **Môi trường:** dùng lại các venv và `node_modules` đã có của từng layer trong cây làm việc. Tìm vị trí từng venv theo `README_dev.md` của mỗi layer và theo `CLAUDE.md` mục 4.
   - Python: gọi đúng `python.exe` của venv layer đó, chạy pytest với `rootdir` là cây sạch.
   - ui: tạo **junction** `node_modules` trỏ về `ui\node_modules` của cây làm việc. **Khi xong, gỡ junction bằng `rmdir` trước khi đụng thư mục cây sạch** (quy tắc an toàn của dự án). Không xóa gì trong cây làm việc.
   - Không `pip install`, không `npm install`. Thiếu môi trường thì dừng và báo.
3. **Chạy test trên cây sạch.** Mỗi lượt ghi log riêng ở `results/integration/i001_*`, không ghi đè:

   | Bộ | Biến môi trường | Lần |
   |---|---|---|
   | engine toàn bộ | `LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models` | 1 |
   | engine toàn bộ | `LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5`, `LT_MODELS_DIR` như trên | 1 |
   | ui: test toàn bộ, lint, `npm run build` (đầu ra vào cây sạch) | — | 1 |
   | bench toàn bộ | không đặt `LT_PACKS_DIR` | 1 |
   | bench `tests/models/test_installed_packs.py` | `LT_PACKS_DIR` trỏ tới thư mục các gói `packs_release_v5` đã giải nén ngoài kho, như B-021 đã làm | 1 |
   | `scripts/punct_survey/tests`, `scripts/log_tools`, `scripts/a0_data/tests` | — | 1 |
   | `packaging/tests` | — | 1 |
   | `.reviews/tools/test_check_scope.py` | — | 1 |
   | `.contracts/tools/check_contract.py .contracts` | — | 1 |

4. **Đối chiếu:**
   - **Bảng tổng:** passed, failed, skipped, errors của từng lượt.
   - **So với số mới nhất các agent đã khai:**

     | Bộ | Số đã khai |
     |---|---|
     | engine | 2767 + 8 (E-031) |
     | ui | 1714 (U-022) |
     | bench | 906 + 8 (B-021) |
     | `punct_survey` | 133 (S-029) |
     | `a0_data` | 33 (S-028) |
     | packaging | 159 (P-009) |

     Lệch thì ghi rõ và tìm nguyên nhân: có tệp bị `.gitignore` bỏ qua, tệp chưa commit, hay test cần dữ liệu ngoài kho.
   - **Test bị bỏ qua của engine:** liệt kê test bị bỏ qua ở mỗi lượt, kèm lý do. Mọi test phải **chạy ít nhất một lần** qua hai lượt engine. Test nào bị bỏ qua ở cả hai lượt thì ghi tên và lý do.
   - **Ghim hợp đồng:** tìm mọi chuỗi phiên bản hợp đồng trong test của cả kho; tất cả phải là 2.8.0.
5. **Dọn:** gỡ junction bằng `rmdir`. Giữ nguyên cây sạch để Orchestrator kiểm.

## Giao

`results/integration/i001_report.md`, gồm:
- commit;
- bảng tổng;
- đối chiếu với số đã khai;
- danh sách test bị bỏ qua;
- danh sách lỗi (nếu có), mỗi lỗi kèm layer, tên test và dòng lỗi đầu;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `results/integration/i001_*` và `E:\LiveTranslate_g11\`.
- Không sửa tệp nào trong kho ngoài `results/integration/`.
- Không sửa test, không đổi ngưỡng, không chạy lại vì kết quả. Được chạy lại **một lần** nếu lỗi do môi trường (đường dẫn, junction), và phải ghi rõ.
- Không `pip install` hay `npm install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không xóa thư mục khi junction còn gắn.
