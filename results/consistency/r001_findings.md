# R-001 — Rà soát nhất quán, layer engine (chỉ đọc)

Phiên: R-001 (wave 45) · Ngày: 16/11/2026 · Hợp đồng 2.2.0 · Commit gốc: `4ecfd33` (cây sạch lúc bắt đầu) · Bảng đầy đủ: `results/consistency/r001_findings.csv` (30 phát hiện, `R1-001`..`R1-030`).
Không sửa tệp nào ngoài hai tệp đầu ra. Không chạy test (chỉ `--collect-only`), không cài gì, không git ghi.

## 1. Kết luận ba dòng

1. **Mã engine khớp hợp đồng 2.2.0 rất chặt về hình dạng**: 55/55 điểm giao tiếp engine có phương thức Router đúng tên; 25 điểm HTTP + 2 WebSocket khớp địa chỉ, form, nhãn và `called_by` (đối chiếu bằng script); 89/90 hằng `*_KEYS` khớp trường kiểu; `shared_values` khớp 7/7; không có `torch`/GPU, không bind khác 127.0.0.1, không import chéo giữa workflow.
2. **Lệch nằm ở tài liệu, không ở mã**: cả 13 workflow engine còn `đang_chờ_triển_khai` trong hợp đồng (A); CLAUDE.md, roadmap v3/v4, `.plans/README.md`, README_dev đều cũ so với trạng thái 16/11 (B); mô tả cross_cutting, `calibration/` ngoài git, Sec-Fetch-Site, `--port`/`--no-browser` chưa có trong tài liệu nào (B-C).
3. **Không có chỗ nào mã mâu thuẫn trực tiếp với hợp đồng** theo cách buộc `CẦN_QUYẾT` về hành vi; chỗ cần quyết là cách *ghi* (vị trí kiểm token, ngoại lệ ghi chữ của `translate-text`, Sec-Fetch-Site, ngưỡng bổ sung RTF). Chưa chạy test nên không xác nhận số test qua.

## 2. Bảng độ phủ

| Mục | Đã kiểm | Khớp | Lệch / mơ hồ | Ghi chú |
|---|---|---|---|---|
| C1 trạng thái workflow | 26 (13 workflow × {trạng thái, mã có thật}) | 13 | 13 | 13 `status` lỗi thời (R1-001); 12 có `routers.py`, `prepare_runtime` nền tảng không có (đúng). Không đọc checkpoint cuối từng phiên (R1-002) |
| C2 điểm giao tiếp | 58 tên (55 engine + 3 `native_dialogs`); 27 lối http/ws (địa chỉ, form, nhãn, `called_by`); 14 phương thức `translate_live` đọc nhãn tay; 4 lệnh cli | 57 tên + 27 + 14 + 4 | 1 (R1-003, chỉ cách đặt tên) | Nhãn lỗi của 41 phương thức in-process khác không đọc từng dòng, chỉ tên |
| C3 kiểu dữ liệu | 90 hằng `*_KEYS` so với kiểu; 14 kiểu đọc tay (hàm dựng dict của `manage_packs`, `session_state`, `session_started`, `pack_route`...) | 103 | 2 (R1-024, R1-023) | 46 kiểu object của hợp đồng không có hằng `*_KEYS` (phần lớn bench, và `log_event`, `subscribe_request`, `web_ready_info`, `pack_manifest`): chỉ 14 đọc tay, còn lại chưa |
| C4 `shared_values` | 7 giá trị so bằng yaml/tomllib; 256 khóa cấu hình đọc-bởi-mã; 3 grep số ghi cứng | 7 + 255 + 3 | 2 (R1-020, R1-021) + 1 ghi nhận (R1-025) | Chú thích `shared_values.toml:1` ghi 2.0.0; `engine_version` 0.1.0; khóa `cli_exit_codes.502` |
| C5 luật bắt buộc | 10 (torch, `forbidden_modules`, GPU, bind, token/Host/Origin, import chéo, ghi âm thanh, `text` null, ngôn ngữ ghi cứng, `localStorage`) | 8 | 2 (R1-004, R1-005) | Dùng `time.time()` ở 6 chỗ cho `wall_ms` hợp đồng: đã đọc, không phân tích từng chỗ |
| C6 số, khẳng định tài liệu | 14 (CLAUDE.md mục 1, 2, 4, 5, 6; `.docs` 02 Bảng 2.1, 5.2, 7.2; README_dev; 41 pin `requirements`) | 8 | 6 (R1-007..R1-011, R1-019) | Ghim 41/41 khớp venv; Bảng 5.2 sáu phiên bản tối thiểu khớp; Bảng 7.2: 4 ngưỡng của `assess_machine` khớp |
| C7 lộ trình | 8 (số test, audit E-014a/E-015/G1/E-016 có tệp, roadmap v3/v4, `.plans/README.md`) | 3 | 5 (R1-012..R1-016) | `translate_text` 206 khớp; tổng 2554 so với 2508 |
| C8 mồ côi | 8 (cross_cutting ngoài hợp đồng, cờ Main, config không ai đọc, sự kiện không ai phát, TODO/FIXME, route mồ côi) | 4 | 4 (R1-006, R1-022, R1-025, R1-026) | 0 `TODO`/`FIXME` trong mã và test; 0 route mồ côi |
| C9 tài liệu ↔ tài liệu | 6 | 0 | 6 (R1-017, R1-018, R1-027..R1-030) | Xem CSV, các dòng `check=C9` |

## 3. Mười phát hiện nặng nhất (kèm lệnh tái tạo)

1. **R1-001 (A, C1)** — 13 workflow engine `status: đang_chờ_triển_khai`.
   `grep -n "status:" .contracts/data_schema.yaml | head -14` → các dòng 577-871; `ls engine/workflows/*/routers.py` → 12 tệp; `engine\.venv\Scripts\python -m pytest engine\tests --collect-only -q | tail -2` → 2554.
2. **R1-004/R1-005 (B, C5)** — Quy ước 13 và hợp đồng nói kiểm token/Host/Origin "ở Routers"; mã kiểm ở middleware ngoài cùng và kiểm thêm Sec-Fetch-Site.
   `sed -n 35,70p engine/cross_cutting/web_server/guard.py`; `grep -n "Sec-Fetch\|fetch_site" engine/cross_cutting/web_server/*.py`.
3. **R1-008 (B, C6)** — `engine/calibration/*.wav` bắt buộc nhưng bị `.gitignore:64`; CLAUDE.md không nêu.
   `git check-ignore -v engine/calibration/cal_en.wav`; `git ls-files engine/calibration | wc -l` → 0.
4. **R1-006 (B, C8)** — Bốn thành phần `cross_cutting` không có trong hợp đồng hay CLAUDE.md.
   `ls engine/cross_cutting`; `grep -n "cross_cutting" CLAUDE.md`.
5. **R1-010 (B, C6)** — Quy ước 6 "không ghi chữ bản dịch ra đĩa" vs `engine translate-text` ghi bản dịch vào `output_path`.
   `sed -n 194,225p engine/workflows/translate_live/adapters.py`; `sed -n 55,56p .contracts/api_contract.yaml`.
6. **R1-012 (B, C7)** — Tổng test 2554 vs 2508 trong CLAUDE.md:152.
   `engine\.venv\Scripts\python -m pytest engine\tests --collect-only -q | tail -1`.
7. **R1-013 (B, C7)** — CLAUDE.md mục 7 và roadmap_v4 chưa phản ánh B-011 đã xong/audit đạt.
   `git log --oneline -8 | cat`; `sed -n 31,37p .plans/roadmap_v4.md`.
8. **R1-014/R1-015 (B, C7)** — roadmap_v3 chặng T-set/S5/G và `.plans/README.md` "Đang dùng (v3)".
   `sed -n 15,19p .plans/roadmap_v3.md`; `sed -n 5,8p .plans/README.md`.
9. **R1-009 (B, C6)** — README_dev:29 liệt kê hai lệnh con, mã có bốn.
   `grep -n 'CLI_COMMANDS\[' engine/main.py`; `sed -n 29p engine/README_dev.md`.
10. **R1-018/R1-019 (B-C, C6/C9)** — "Bốn mức máy" so với ba giá trị `tier_name`; ngưỡng RTF của `assess_machine` không có trong Bảng 7.2.
    `grep -n "Bốn mức" .docs/LiveTranslate_02_KyThuat.md`; `sed -n 5,12p engine/workflows/assess_machine/configs.toml`.

## 4. Câu hỏi cho Orchestrator

1. Đặt `status` thành `đã_hoàn_thiện` cho cả 13 workflow, hay chỉ những workflow mà checkpoint cuối không còn `UNSOLVED_PROBLEMS`? (R1-001, R1-002)
2. Sec-Fetch-Site là bắt buộc của hợp đồng (làm rõ luật dòng 155) hay bỏ khỏi mã? (R1-004)
3. Chữ "ở Routers" của quy ước 13 và hợp đồng nên đổi thành "ở cổng kiểm ngoài cùng của máy chủ cục bộ"? (R1-005)
4. Ngoại lệ cho `translate-text` vào quy ước 6 chấp nhận không? (R1-010)
5. `engine_version` 0.1.0: quy tắc tăng là gì? (R1-021)
6. `--port`, `--no-browser`: đưa vào hợp đồng/README hay bỏ? (R1-022)
7. `rtf_*_max = 1.0` là ngưỡng bổ sung của Orchestrator: ghi vào `.docs` 02? (R1-019)
8. Mã `R-001` đã dùng ở v1: đổi mã wave 45? (R1-028)

## 5. Chưa kiểm (và vì sao)

- **Không chạy test**: số `passed/failed` của 2554 test là chưa kiểm; chỉ thu thập.
- **Checkpoint cuối từng workflow** (`services.py`): không đọc, nên không xác nhận được `UNSOLVED_PROBLEMS` rỗng (R1-002).
- **Nhãn lỗi của 41 phương thức in-process** ngoài `translate_live`: chỉ kiểm tên và vị trí trong `main.py`, không đọc từng nhánh trả nhãn.
- **46 kiểu object** của hợp đồng không có hằng `*_KEYS`: chỉ đọc tay 14; còn lại (kể cả `log_event`, `subscribe_request`, `web_ready_info`, `pack_manifest`, kiểu bench) chưa đối chiếu trường với mã.
- **Bản tin thật** (JSON qua WebSocket/HTTP): không chạy máy chủ nên không so trường thừa/thiếu lúc chạy (C3 ở mức bản tin).
- **`|null` và miền giá trị** của từng trường (số âm, rỗng): chỉ so tên trường, không so ràng buộc.
- **Số ghi cứng trong mã**: chỉ dò 3 mẫu (16000, 480, mã đóng WS) và xác nhận cấu hình được đọc; không rà từng hằng số trong 13 workflow.
- **Luật cli `replay-web`**: thứ tự in stdout/ready-file và hành vi tắt không kiểm bằng chạy.
- **Bảng 6.1 giấy phép (`.docs` 02) và nội dung `requirements` so giấy phép thư viện**: ngoài phạm vi thời gian; không đọc.
- **Phiên bản thư viện trong bộ cài** (`packaging`) thuộc làn R-005.
- **Audit của E-017**: không thấy tệp audit riêng; chưa tìm trong các biên bản `audit_wave*` khác.

## 6. Khối checkpoint (giao thức 07)

```
# ===WCA-CHECKPOINT-START===
# workflow: (rà soát) engine — 13 workflow + cross_cutting + Main
# clause: clause_b_engine
# component: review (chỉ đọc)
# last_updated_by: coding_agent@2026-11-16#R-001
# last_updated_at: 2026-11-16T00:00:00Z
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS:
#   - id: R001-PROB-001
#     content: >
#       Các mục ở mục 5 "Chưa kiểm" chưa làm; đặc biệt: đối chiếu trường 46 kiểu còn lại,
#       nhãn lỗi 41 phương thức in-process, checkpoint cuối từng workflow, kết quả pass/fail của 2554 test.
#
# EVIDENCE:
#   - claim: "pytest thu thập 2554 test (translate_text 206)"
#     ref: "engine\.venv\Scripts\python -m pytest engine\tests --collect-only -q"
#   - claim: "25 HTTP + 2 WS khớp hợp đồng (địa chỉ, form, nhãn, called_by)"
#     ref: "script so engine/cross_cutting/web_server/routes.py với .contracts/api_contract.yaml"
#   - claim: "shared_values 7/7 khớp; 41/41 ghim khớp venv"
#     ref: "yaml + tomllib; importlib.metadata so requirements*.txt"
#
# NOTES:
#   - "Không sửa tệp nào ngoài r001_findings.md/.csv; không git add/commit."
# ===WCA-CHECKPOINT-END===
```
