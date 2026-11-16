# R-005 — Rà soát nhất quán layer packaging (chỉ đọc), 16/11/2026

Hợp đồng 2.2.0 · HEAD `4ecfd33` · Cây sạch khi mở · Chỉ ghi hai tệp này và `r005_findings.csv` (22 phát hiện, id `R5-001`..`R5-022`).

## 1. Kết luận (ba dòng)
1. Mã packaging **tuân thủ** các điều cấm cốt lõi (onedir, không UPX/onefile, không torch, cài theo người dùng, chỉ 127.0.0.1) và các số trong CLAUDE.md mục 7 về bộ cài 3.0.0 **khớp tệp thật**: tên, 1 069 658 255 B, SHA-256 `af54cd51…90c2` tự tính lại; 131 test (đếm tĩnh 131).
2. Sai lệch chủ yếu nằm ở **tài liệu cũ** (doc 02 mục 4.12: WebView2 "bản độc lập", Inno Setup 6, "hai họ native", gỡ cài "hỏi"), ở **trạng thái lộ trình** (roadmap_v3 còn ghi S5 và G "chưa") và ở **lời khai quá tay** (CLAUDE.md: "cài đè PASSED", "ui/dist khớp", "1.0.0" trong khi bộ cài mang `app_version` 0.1.0).
3. Ba điểm cần Orchestrator quyết: bộ cài **không hoàn toàn offline** (bootstrapper WebView2) trong khi tài liệu nói "không cần mạng" (R5-001/002); `ui/dist` của bản phát hành chưa chứng minh khớp commit (R5-007); packaging chưa có chỗ đứng trong hợp đồng dù gọi `engine import-pack` (R5-008).

## 2. Bảng độ phủ
"Mục" = một khẳng định/số/điểm đã đối chiếu thật với mã hoặc tệp (không tính phát hiện trùng).

| Mục | Đã kiểm | Khớp | Lệch/mơ hồ | Ghi chú |
|---|---|---|---|---|
| C1 trạng thái workflow | 1 | 1 | 0 | Packaging không phải workflow trong hợp đồng (grep `packaging|installer|portable|PyInstaller|onedir|frozen` trong hai YAML: không có trong 20 workflow; chỉ nhắc chế độ desktop). Không có `status` để đối chiếu; vấn đề chỗ đứng → R5-008 (C8) |
| C2 điểm giao tiếp | 8 | 6 | 2 | `engine import-pack` (địa chỉ, `--archive_path` ở `engine/main.py:445`), `GET /settings`, `GET /machine/hardware`, `GET /audio/devices`, `WS /ws/subtitles` khớp; lệch: `called_by` của import-pack (R5-008), `GET /` không có trong hợp đồng (R5-020) |
| C3 kiểu dữ liệu | 10 | 10 | 0 | Trường manifest `installer_logic.py` đọc: `pack_id, version, kind, languages, directions{source_lang,target_lang}, files[].size_bytes, license{name, attribution_text, license_text_file, upstream_url, upstream_revision}` khớp `data_schema.yaml:188,266-267,274`; `app_version` (`data_schema.yaml:791` ↔ `engine.toml`) |
| C4 shared_values | 2 | 2 | 0 | Bố cục zip gói (một thư mục gốc `<pack_id>-<version>/`, `manifest.json` ở gốc: `data_schema.yaml:174` ↔ `installer_logic.py:read_pack_zip`); tên đoạn hiệu chuẩn đọc từ `translate_live/configs.toml`, không ghi cứng (`build_portable.py:calibration_names`). **Không kiểm** mã thoát cli của import-pack với `shared_values` (xem mục 5) |
| C5 luật bắt buộc | 9 | 9 | 0 | grep: `upx=False` x3 (`engine.spec:65,82,96`), không onefile, không `trusted-host` (quy ước 16), không `taskkill` (0 hit), `PrivilegesRequired=lowest` (1 hit) và `.iss` chỉ đọc HKLM (không ghi), không bind `0.0.0.0`, smoke chỉ kết thúc tiến trình `Popen` của chính nó, kiểm sạch chặn torch/whisper/nvidia/cuda, không `localStorage` |
| C6 số và khẳng định trong tài liệu | 22 | 10 | 12 | Khớp: onedir, PyInstaller ≥ 6.22 (ghim 6.22.3), ba DLL VC++ cạnh tệp chạy, cài `%LOCALAPPDATA%\Programs\LiveTranslate`, không admin, không ký số, bản mới cài đè, dữ liệu tách ở `%LOCALAPPDATA%\LiveTranslate`, chế độ lùi web, quy ước 16, pywebview 6.2.1/sherpa 1.13.8/ctranslate2 4.8.3 (≥ Bảng 5.2). Lệch: R5-001, 003, 009, 010, 011, 012, 013, 014, 015, 022 và phần chữ của R5-002 |
| C7 lộ trình/số ghi trong CLAUDE.md mục 7 | 9 | 5 | 4 | Khớp: tên bộ cài 3.0.0, kích thước, SHA-256 (tính lại bằng `sha256sum`), 4 gói và `mt-envit5 1.1.0`, `index.jsonl` (commit `5ab7fc9`, `dirty_tree=false`, `release=true`), "packaging 131 x3" (p005_unittest_1: Ran 131; đếm `def test_`: 62+7+30+18+6+8=131), `app_version` 3.0.0. Lệch: R5-004, 005, 006, 007 |
| C8 mồ côi | 9 | 4 | 5 | Khớp: không `TODO/FIXME` trong `packaging/`; `.gitignore` bỏ `__pycache__`; `engine.spec` không hidden-import thừa ngoài pywebview; mọi tệp `portable_kit/` có người dùng. Lệch: R5-008, 016, 017, 018, 019 |
| C9 mâu thuẫn tài liệu | 5 | 3 | 2 | Cặp đã so: doc 02 4.12 ↔ 5.1 (PyInstaller 6.22) khớp; doc 02 ↔ doc 03 về "không ký số" khớp; doc 02:366 ↔ doc 03:17 về "độc lập"/"không cần mạng" (R5-002); CLAUDE.md:154 ↔ doc 03:3 (R5-021); roadmap_v3 ↔ CLAUDE.md (R5-006) |

Tệp đã đọc hết: `packaging/*.py` (build_guard, build_portable, build_installer, installer_logic, launcher_desktop, smoke_installer — đọc phần đầu, rm/kill/URL/trình gỡ, smoke_portable — grep), `engine.spec`, `requirements-build.txt`, `installer/LiveTranslate.iss` (toàn bộ), `portable_kit/*` (toàn bộ), plan P-000..P-005 (P-000, P-001a/b đọc tiêu đề), BUILD_INFO của 3 bộ cài, `index.jsonl`, báo cáo `results/packaging/p005_report.md`, `p005_overinstall.txt`, `p004_upgrade_from_100.txt`.

## 3. Mười phát hiện nặng nhất (kèm lệnh tái tạo)

1. **R5-001 (A, LỆCH) — WebView2 "bản cài độc lập" so với Evergreen Bootstrapper.** Doc 02 mục 4.12 nói kèm bản độc lập; thực tế kèm bootstrapper tải lúc dựng (cần mạng khi chạy).
   `grep -n "WebView2 | Kèm" .docs/LiveTranslate_02_KyThuat.md` · `grep -n "WEBVIEW2_BOOTSTRAPPER_URL" packaging/build_installer.py` · `sed -n 290,311p packaging/installer/LiveTranslate.iss` · `grep -n "Standalone" .plans/packaging/p002_plan.md`.
2. **R5-007 (A, LỆCH) — `ui/dist` của 3.0.0.** CLAUDE.md:154 ghi "P-005: khớp"; báo cáo P-005 ghi "Chưa chứng minh dist khớp".
   `grep -n "ui_dist" "E:/LiveTranslate_build/p002/LiveTranslate-Setup-5ab7fc9-20261115.exe.BUILD_INFO.json"` · `grep -n "ui_dist\|Chưa chứng minh" results/packaging/p005_report.md` · `sed -n 265,275p packaging/build_portable.py` · `git log -1 --format=%ad%n%s -- ui`.
3. **R5-006 (A, LỆCH) — roadmap_v3 chưa đóng chặng.** `sed -n 15,19p .plans/roadmap_v3.md` (T-set "đang làm", S5 và G "chưa") so `sed -n 153p CLAUDE.md`.
4. **R5-008 (B, CẦN_QUYẾT) — import-pack có bên gọi ngoài hợp đồng.** `sed -n 269,274p .contracts/api_contract.yaml` · `sed -n 353,356p packaging/installer/LiveTranslate.iss` · `sed -n 15p packaging/portable_kit/import_packs.cmd`.
5. **R5-002 (B, MƠ_HỒ) — "không cần mạng".** `sed -n 63p packaging/installer/LiveTranslate.iss` · `sed -n 303,311p packaging/installer/LiveTranslate.iss` · `sed -n 17p .docs/LiveTranslate_03_QuyTrinh.md`.
6. **R5-016 (B, THIẾU_MÃ) — `DEFAULT_PACKS` còn `packs\`.** `sed -n 61p packaging/build_installer.py` · `sed -n 155p CLAUDE.md`; tái tạo bằng cách đọc `compare_pack_hashes` (`packaging/installer_logic.py`): chỉ so cùng tên tệp, nên `mt-envit5-1.0.0.zip` lọt qua.
7. **R5-012 (B, LỆCH) — "chỉ hai họ native".** `find "E:/LiveTranslate_build/p002/dist/engine/_internal" -iname "*.dll" | grep -i -E "webview2loader|Python.Runtime|ClrLoader|libportaudio|libiomp"` so `sed -n 363p .docs/LiveTranslate_02_KyThuat.md`.
8. **R5-004 (B, LỆCH) — "1.0.0" nhưng `app_version` 0.1.0.** `python -c "import json;print(json.load(open('E:/LiveTranslate_build/p002/LiveTranslate-Setup-9e9f46e-20261102.exe.BUILD_INFO.json',encoding='utf-8'))['app_version'])"` · `sed -n 5,13p results/packaging/p004_upgrade_from_100.txt`.
9. **R5-005 (B, LỆCH) — "cài đè từ 2.0.0 PASSED".** `grep -n "FAIL\|OVERINSTALL" results/packaging/p005_overinstall.txt` · `grep -n "Chưa kiểm" -A8 results/packaging/p005_report.md`.
10. **R5-013 (B, MƠ_HỒ) — bản zip dự phòng không còn trên đĩa.** `ls "E:/LiveTranslate_build" "E:/LiveTranslate_build/p002"` (không có `*.zip`, không có `p001b`) · `grep -c '"zip"' "E:/LiveTranslate_build/p002/index.jsonl"` (0) · `sed -n 369p .docs/LiveTranslate_02_KyThuat.md`.

Còn lại (R5-003, 009, 010, 011, 014, 015, 017-022) xem CSV.

## 4. Câu hỏi cho Orchestrator
1. WebView2: chấp nhận Evergreen Bootstrapper (cần mạng khi thiếu runtime, lùi về web) và sửa tài liệu, hay đổi sang Standalone ~170 MB để bộ cài thật sự offline? Chuỗi chào của bộ cài ("no internet connection is needed") phải theo quyết định này.
2. Packaging có là "bên gọi" khai trong hợp đồng 3.0 (import-pack) và có hàng riêng ở CLAUDE.md §2 không?
3. Bản zip chạy trực tiếp (doc 02:369, doc 03 Bảng 8.1 #8) còn là sản phẩm hay chỉ công cụ máy thử? Hiện không có zip nào trên đĩa.
4. Nhãn "1.0.0" cho bộ cài 9e9f46e: giữ (nhãn lịch sử) hay ghi kèm số nhúng 0.1.0?
5. `build_installer.py` nên chặn gói không phải phiên bản mới nhất (R5-016) hay đổi mặc định `--packs-dir`?

## 5. Chưa kiểm (và vì sao)
- **Không chạy** test, ISCC, PyInstaller hay bộ cài (đúng quy định): chỉ đếm tĩnh `def test_`; không xác nhận được 131 test đỏ/xanh hôm nay, chỉ số khai ở `p005_unittest_1.txt`.
- **Không đọc kỹ từng dòng** `smoke_portable.py` (344 dòng) và `smoke_installer.py` (530 dòng): chỉ đọc đầu tệp và grep (xóa, kill, địa chỉ, `127.0.0.1`); không kiểm từng ca C2 ba ca trong smoke.
- **Không kiểm** mã thoát cli của `engine import-pack` (nonzero = lỗi trong `.iss`) với `shared_values` (thuộc R-001).
- **Không đối chiếu** nội dung `THIRD_PARTY_NOTICES.txt` thật trong bộ cài với Bảng 6.1 doc 02 (cần giải nén/chạy bộ cài; chỉ đọc mã sinh `installer_logic.render_notices`).
- **Không xác minh** `ui/dist` hiện tại có khớp nguồn `ui/src` (cần dựng; ngoài quyền): chỉ xác nhận sha256 `index.html` hiện tại trùng BUILD_INFO (`56a9d365…9557`).
- **Không đọc** biên bản audit `.reviews/audits/packaging/` (cho phép nhưng không cần), và không đọc `p000/p001a/p001b` ngoài tiêu đề.
- **Không kiểm** `.docs` Bảng 6.1 giấy phép từng dòng (thuộc làn khác hoặc cần đọc gói); không kiểm `.plans/lanes*.toml` về phạm vi ghi packaging.
- Phát hiện R5-020 (`GET /`) cần đối chiếu chéo với R-001/R-003; tôi không đọc thư mục ghi của làn kia.

## 6. Khối checkpoint (giao thức 07)

```
===WCA-CHECKPOINT-START===
workflow: packaging
clause: clause_b_engine
component: review
last_updated_by: coding-agent@2026-11-16#R-005
last_updated_at: 2026-11-16T00:00:00+07:00

EXPERIENCES: []

UNSOLVED_PROBLEMS:
  - R5-001, R5-002, R5-007, R5-008, R5-013, R5-016, R5-019, R5-020, R5-022: cần Orchestrator quyết (xem CSV cột needs_decision=Y)

EVIDENCE:
  - sha256sum LiveTranslate-Setup-5ab7fc9-20261115.exe = af54cd517ca3d913f7d84e1018106bd4278ecef4ffa2eef0bd258f40783890c2 (khớp CLAUDE.md:150)
  - kích thước tệp 1069658255 B (khớp CLAUDE.md:150)
  - grep -c "def test_" packaging/tests/*.py: 62+7+30+18+6+8 = 131 (đếm tĩnh, không chạy test)

NOTES:
  - content: Phiên chỉ đọc; chỉ ghi r005_findings.md và r005_findings.csv. Không sửa mã, tài liệu, hợp đồng; không git add/commit.
    written_at: 2026-11-16
===WCA-CHECKPOINT-END===
```
