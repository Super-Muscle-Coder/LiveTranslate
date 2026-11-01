# Phân quyền tệp cho các làn (engine)

Orchestrator · Bản 1.0 · 23/10/2026 · Căn cứ: `lanes.md`, `lanes.toml`, bố cục engine ở CLAUDE.md mục 2.

## 1. Nguyên tắc

- Mặc định **mỗi workflow là của một làn**: `engine/workflows/<tên>/**`, `engine/tests/<tên>/**`, `engine/tests/contract/test_<tên>*.py`.
- Tệp **dùng chung** (không thuộc workflow nào) có **một chủ** cho mỗi đợt song song. Chủ đổi theo đợt, ghi ở mục 3.
- Cấu hình của workflow nằm ở `workflows/<tên>/configs.toml` (của làn), nên hầu như không có lý do sửa `engine/configs/engine.toml`: tệp này chỉ chứa `environment_config` của hợp đồng và mã thoát, **không làn nào sửa** trừ khi plan nêu từng giá trị.
- `engine/configs/shared_values.toml` và `engine/tests/contract/` (khung dùng chung của E-001: `conftest`, bộ đối chiếu hợp đồng) là **chỉ đọc** với mọi làn. Cần fixture mới: đặt trong thư mục test của làn mình.

## 2. Bảng chủ — đợt E-002 ∥ E-003

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/workflows/manage_packs/**`, `engine/tests/manage_packs/**`, `engine/tests/contract/test_manage_packs*.py` | E-002 | |
| `engine/workflows/prepare_runtime/**`, `engine/tests/prepare_runtime/**` | E-002 | Làm F1, F2 (audit E-001). E-003 chỉ **dùng** `event_log` do Main trao, không import mã của `prepare_runtime` |
| `engine/main.py`, `engine/tests/main/**` | E-002 | Thêm lệnh con `import-pack`, ráp `manage_packs`. E-003 **không** cần Main: `capture_audio` và `inspect_audio_input` được ráp ở E-004/E-006 khi có nơi gọi |
| `engine/README_dev.md` | E-002 | |
| `engine/workflows/capture_audio/**`, `engine/workflows/inspect_audio_input/**`, test tương ứng | E-003 | |
| `engine/requirements.txt`, `engine/requirements-dev.txt`, `pip install` vào `engine\.venv` | E-003 | `sounddevice`, `soxr`, `numpy` nếu cần; E-002 chỉ dùng thư viện chuẩn (`zipfile`, `hashlib`, `json`) |
| `engine/configs/engine.toml`, `engine/configs/shared_values.toml`, `engine/tests/conftest.py`, `engine/tests/contract/` (khung chung), `engine/pytest.ini` | **Không làn nào** | Chỉ đọc |
| `.contracts/**`, `.docs/**`, `.plans/**`, `.reviews/**`, `CLAUDE.md`, `.claude/**`, `results/**`, `ui/**`, `bench/**`, `scripts/**` | **Không làn engine nào** | Vùng Orchestrator hoặc layer khác |

Kiểm: `py -3.11 .reviews\tools\check_scope.py lint` → `ok: true`.

## 2b. Bảng chủ — các đợt soạn ngày 23/10 (cấu hình: `.plans/lanes/wave<N>.toml`)

| Đợt | Làn | Ghi | Chủ tệp dùng chung | Ghi chú |
|---|---|---|---|---|
| 1 | B-001 | `bench/**` | `bench/requirements*.txt`, `bench/main.py` | Layer bench lần đầu; tạo bốn gói ngoài kho |
| 1 | E-004 | `recognize_speech` + test; `engine/requirements*.txt`; `engine/configs/shared_values.toml` | `requirements*.txt`, `shared_values.toml` | Cập nhật `shared_values.toml` theo hợp đồng 1.1.0 (giá trị chép trong plan); Main **không** ráp |
| 2 | E-005 | `translate_text`, `manage_glossary` + test; `engine/requirements*.txt` | `requirements*.txt` | Main không ráp |
| 2 | B-002 | `bench/**` | `bench/main.py`, `bench/requirements*.txt` | Engine giả chỉ trong `bench/tests/` |
| 3 | E-006 | `translate_live`, `publish_subtitles` + test; `engine/main.py`; `engine/tests/main/**`, `engine/tests/e2e/**`; `engine/README_dev.md` | `engine/main.py`, `README_dev.md` | Ráp toàn bộ chuỗi xử lý; không sửa `requirements*.txt` |
| 3 | B-003 | `bench/**` | `bench/main.py`, `bench/requirements*.txt` | COMET có thể ở venv riêng `bench/comet/.venv` |

Giữa hai đợt không có tệp chung nào đổi chủ giữa chừng: đợt sau chỉ mở khi đợt trước đã audit và commit. Lệnh của người vận hành cho đợt N: `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave<N>.toml snapshot` (rồi `check`, `paths --lane <mã>` cũng với `--lanes-file`). `.plans/lanes.toml` trỏ đợt 1.

## 2c. Bảng chủ — đợt 3b: B-003b ∥ E-007a (cấu hình: `.plans/lanes/wave3b.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `bench/workflows/run_replay/**`, `bench/workflows/summarize_runs/**`, `bench/tests/**`, `bench/README_dev.md` | B-003b | Sửa `engine_version`, khóa COMET CPU, cảnh báo người nói |
| `engine/workflows/manage_settings/**`, `engine/tests/manage_settings/**`, `engine/tests/contract/test_manage_settings*.py` | E-007a | Workflow mới |
| `engine/cross_cutting/web_server/**`, `engine/tests/web/**` | E-007a | Hạ tầng cắt ngang chế độ `web` |
| `engine/main.py`, `engine/tests/main/**`, `engine/tests/e2e/**`, `engine/README_dev.md` | E-007a | |
| `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/engine.toml` | E-007a | Thêm `fastapi`, `uvicorn`, `python-multipart`, `httpx`; bảng `[web]` |
| `engine/workflows/translate_live/**`, `engine/tests/translate_live/**` | E-007a | Chỉ Việc 6 (test C5, C6; sửa mã chỉ khi test chứng minh lỗi) |
| Hai làn không có tệp chung; B-003b không đọc `engine/`, E-007a không đọc `bench/` | | `bench` gọi engine bằng tiến trình con nên vẫn dùng bản engine trên đĩa: B-003b chỉ chạy test của bench (engine giả), không gọi `engine replay` thật |

## 2d. Bảng chủ — đợt 5: E-008 ∥ U-001 (cấu hình: `.plans/lanes/wave5.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/workflows/inspect_hardware/**`, `engine/workflows/assess_machine/**`, test tương ứng | E-008 | Workflow mới |
| `engine/workflows/translate_live/**`, `engine/tests/translate_live/**` | E-008 | Chỉ `run_calibration` và loại trừ phiên/hiệu chuẩn |
| `engine/cross_cutting/web_server/**`, `engine/tests/web/**`, `engine/tests/e2e/**`, `engine/tests/main/**` | E-008 | Thêm 4 tuyến; e2e phiên thật |
| `engine/main.py`, `engine/README_dev.md`, `engine/requirements*.txt`, `engine/configs/engine.toml` | E-008 | Sửa README dòng 12-14 (F1 audit E-007b) |
| `ui/**` | U-001 | Layer ui lần đầu |
| Hai làn không có tệp chung; U-001 không đọc `engine/workflows/**`, E-008 không đọc `ui/` | | |

## 2e. Bảng chủ — đợt 6: E-009 ∥ U-002 (cấu hình: `.plans/lanes/wave6.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/workflows/export_diagnostics/**` + test | E-009 | Workflow mới |
| `engine/workflows/translate_live/**` + test (kể cả `tests/contract/test_translate_live*.py`) | E-009 | Sửa phép gộp hiệu chuẩn, đường lỗi micro |
| `engine/tests/assess_machine/**`, `engine/tests/inspect_hardware/**`, `engine/tests/capture_audio/**` (+ test hợp đồng của hai workflow đầu) | E-009 | Chỉ test (đánh dấu Windows, thêm test); mã chỉ sửa khi test chứng minh lỗi |
| `engine/cross_cutting/web_server/**`, `engine/tests/{web,e2e,main}/**`, `engine/main.py`, `engine/README_dev.md`, `engine/requirements*.txt`, `engine/configs/engine.toml` | E-009 | Thêm 2 tuyến chẩn đoán |
| `ui/**` | U-002 | Chạy engine thật nhưng không sửa `engine/` |

## 2f. Bảng chủ — đợt 7: U-003 ∥ S-002 (cấu hình: `.plans/lanes/wave7.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `ui/**` | U-003 | Chạy engine thật nhưng không sửa `engine/` |
| `scripts/survey/s002_*.py`, `scripts/survey/tests/test_s002_*.py`, `scripts/survey/README_s002.md`, `scripts/survey/requirements-survey.txt` | S-002 | Tệp S-001/S-001b chỉ đọc (dùng lại bằng `import`) |
| `results/survey/s002_*` (tệp mới) | S-002 | `results/**` không còn là "cấm tuyệt đối" trong `wave7.toml`; tệp `results/` khác bị đổi hiện là "ngoài mọi làn" |

Hai làn không chung tệp nào. S-002 có thể mở muộn hơn U-003 (khi D-1a thu xong); snapshot vẫn chỉ chụp một lần.

## 2g. Bảng chủ — đợt 8: E-009b ∥ U-004 ∥ B-004 (cấu hình: `.plans/lanes/wave8.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-009b | Làn duy nhất của engine trong đợt, nên là chủ mọi tệp dùng chung của engine, **kể cả** `engine/configs/shared_values.toml` (chép 1.2.0). Khung test chung (`tests/conftest.py`, `tests/contract/contract_types.py`) chỉ sửa khi không đọc được kiểu của 1.2.0 |
| `ui/**` | U-004 | Không sửa `engine/`. Chạy engine thật chỉ theo Việc 6 của plan (engine đang được E-009b sửa) |
| `bench/**` | B-004 | Không sửa `engine/`, `ui/`. Chủ `bench/main.py`, `bench/requirements*.txt` (thêm `playwright`) |
| `scripts/survey/s002_*`, `results/survey/s002_*` (tệp mới) | S-002 | Chép từ đợt 7: S-002 chờ D-1a và không chặn đợt 8. Mở theo `wave8.toml` nếu chưa mở; đang chạy dở theo `wave7.toml` thì chưa chụp ảnh đợt 8 |
| `results/**` khác | **Không làn nào** | Đổi là "ngoài mọi làn" |

Bốn làn không chung tệp nào. Giao diện giữa E-009b và B-004 là lệnh `engine replay-web`: hành vi chốt ở plan E-009b (R1-R7) và chép nguyên vào plan B-004. Bên nào cần đổi thì ghi "Cần Orchestrator biết", không tự đổi.

## 2h. Bảng chủ — đợt 9: E-009c ∥ S-002 ∥ P-000 (cấu hình: `.plans/lanes/wave9.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-009c | Làn duy nhất của engine, chủ mọi tệp dùng chung của engine (kể cả `configs/engine.toml`, `README_dev.md`) |
| `results/engine/e009c_*` (tệp mới) | E-009c | Số đo thí nghiệm và báo cáo phân tích |
| `scripts/survey/s002_*`, `scripts/survey/tests/test_s002_*`, `README_s002.md`, `requirements-survey.txt`, `results/survey/s002_*` (tệp mới) | S-002 | Như đợt 7-8 |
| `results/packaging/p000_*` (tệp mới) | P-000 | Dựng ngoài kho `E:\LiveTranslate_build\p000\` từ `git archive HEAD engine`, không từ cây làm việc |
| `results/**` khác | **Không làn nào** | |

Ba làn không chung tệp nào. Ràng buộc thứ tự (không phải chia tệp): E-009c mở trước và một mình; S-002, P-000 mở sau dòng `CỔNG YÊN LẶNG: XONG` (thí nghiệm cần máy yên, `lanes.md` mục 1 điều 3). Ba làn cùng lúc là ngoại lệ có chủ đích với "tối đa hai làn" (như đợt 8, chủ dự án đồng ý 30/10).

## 2i. Bảng chủ — đợt 10: E-009d (một làn; cấu hình: `.plans/lanes/wave10.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-009d | Làn duy nhất của engine, chủ mọi tệp dùng chung (kể cả `configs/engine.toml`, `README_dev.md`, `main.py`) |
| `results/engine/e009d_*` (tệp mới) | E-009d | Số đo thí nghiệm che cửa sổ, xác nhận, phiên thật và báo cáo |
| `results/**` khác | **Không làn nào** | |

Một làn nên không có tệp dùng chung nào để chia. Chạy một mình vì thí nghiệm phủ cửa sổ toàn màn hình lên màn hình chính và cần máy yên (hai khối, ~90 và ~50 phút); mở xong đợt 9 (đã commit) mới chụp snapshot.

## 2j. Bảng chủ — đợt 11: E-009e (một làn; cấu hình: `.plans/lanes/wave11.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-009e | Làn duy nhất của engine, chủ mọi tệp dùng chung (`main.py`, `configs/engine.toml`, `README_dev.md`) |
| `results/engine/e009e_*` (tệp mới) | E-009e | Dự phòng; phiên này không đo |
| `results/**` khác | **Không làn nào** | |

Một làn nên không có tệp dùng chung để chia. Không cần máy yên.

## 2k. Bảng chủ — đợt 12: P-001a (một làn; cấu hình: `.plans/lanes/wave12.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | P-001a | Làn duy nhất; chủ mọi tệp dùng chung (`main.py`, `requirements.txt`, `configs/engine.toml`, `README_dev.md`). Việc 1-2: `sys.frozen`, ghim PyYAML |
| `packaging/**` (thư mục mới, ngoài ba layer) | P-001a | Script dựng, spec, kiểm khói, bộ chạy thử (`portable_kit/`), `requirements-build.txt` |
| `results/packaging/p001a_*` (tệp mới) | P-001a | Báo cáo, facts |
| `ui/**` | **Không làn nào** | Chỉ đọc; `npm run build` ghi `ui/dist` (bị ignore) |
| Đầu ra dựng | Ngoài kho | `E:\LiveTranslate_build\p001a\` |

Một làn nên không có tệp dùng chung để chia. Không cần máy yên (không đo thời gian, không chạy `POST /machine/assess`).

## 2l. Bảng chủ — đợt 13: E-009f ∥ S-005 ∥ S-006 (cấu hình: `.plans/lanes/wave13.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-009f | Làn duy nhất của engine; chủ mọi tệp dùng chung của engine |
| `results/engine/e009f_*` (tệp mới) | E-009f | |
| `scripts/log_tools/**` (thư mục mới) | S-005 | Chỉ thư viện chuẩn, không venv |
| `results/log_tools/s005_*` (tệp mới) | S-005 | |
| `scripts/survey/s006_*.py`, `scripts/survey/tests/test_s006_*.py`, `scripts/survey/README_s006.md` | S-006 | `requirements-survey.txt` chỉ đọc (không làn nào sửa) |
| `results/survey/s006_*` (tệp mới, kể cả `s006_license/`) | S-006 | |
| `bench/**`, `ui/**`, `scripts/` khác, `results/**` khác | **Không làn nào** | S-005 đọc `bench/workflows/score_run/` và `E:\LiveTranslateData\b004_functional\` |
| Dữ liệu LibriSpeech | Ngoài kho | `E:\LiveTranslateData\public\librispeech\` |

Ba làn không có tệp dùng chung. **Điều kiện chặn chung:** không làn nào sửa hay kết luận về bộ nhớ engine (chờ số đo của chủ dự án → E-009g). **Phối hợp CPU:** E-009f chạy e2e mô hình thật trước (báo `E-009f: E2E XONG`); S-006 chỉ chạy bước nặng khi chủ dự án gõ `chạy`. S-005 nhẹ, không cần phối hợp.


## 2m. Bảng chủ — đợt 14: S-007 (cấu hình: `.plans/lanes/wave14.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `scripts/soak/**` (thư mục mới) | S-007 | Chỉ thư viện chuẩn, không venv |
| `results/soak/s007_*` (tệp mới) | S-007 | |
| `bench/**`, `engine/**`, `ui/**`, `scripts/` khác, `results/**` khác | **Không làn nào** | S-007 chỉ gọi `bench validate`, `bench run` |
| Bộ dữ liệu dài, kết quả chạy | Ngoài kho | `E:\LiveTranslateData\soak\`, `soak_dry\` |

## 2n. Bảng chủ — đợt 15: E-010 ∥ P-001b (cấu hình: `.plans/lanes/wave15.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-010 | Chủ mọi tệp dùng chung của engine, gồm `requirements.txt`; được `pip` vào `engine/.venv` |
| `results/engine/e010_*` (tệp mới) | E-010 | |
| `packaging/**` | P-001b | Gồm `packaging/tests/` mới |
| `results/packaging/p001b_*` (tệp mới) | P-001b | |
| `ui/**`, `bench/**`, `scripts/**`, `results/**` khác | **Không làn nào** | U-005 (ui) chờ E-010, đợt 16 |
| Đầu ra dựng | Ngoài kho | `E:\LiveTranslate_build\p001b\` |

Hai làn không có tệp dùng chung. P-001b **đọc** `engine/**` lúc dựng (không ghi); zip của đợt này luôn `dirty_tree: true` và không phải bản giao. E-010 thêm `pywebview` vào engine: `engine.spec` (làn packaging) chưa biết, việc ẩn import là của P-002.

## 2o. Bảng chủ — đợt 16: U-005 ∥ P-002 ∥ E-009g (cấu hình: `.plans/lanes/wave16.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `ui/**` (trừ `ui/node_modules`, `ui/dist`) | U-005 | |
| `results/ui/u005_*` (tệp mới) | U-005 | |
| `packaging/**` (gồm `packaging/installer/` mới) | P-002 | |
| `results/packaging/p002_*` (tệp mới) | P-002 | |
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-009g | Chủ mọi tệp dùng chung của engine |
| `results/engine/e009g_*` (tệp mới) | E-009g | |
| `bench/**`, `scripts/**`, `results/**` khác | **Không làn nào** | |
| Đầu ra dựng | Ngoài kho | `E:\LiveTranslate_build\p002\` |

Ba làn không có tệp dùng chung. P-002 **đọc** `engine/**` và `ui/**` lúc dựng (không ghi); bộ cài dựng trong đợt này luôn `dirty_tree: true`. Cầu nối `native_dialogs`: E-009g chỉ thêm kiểm nguồn bên trong, **không đổi tên hay hình dạng ba lối vào** (U-005 dựa vào đó).

## 2p. Bảng chủ — đợt 17: E-011 (cấu hình: `.plans/lanes/wave17.toml`)

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) | E-011 | Thực tế chỉ `capture_audio` và test |
| `results/engine/e011_*` (tệp mới) | E-011 | |
| `ui/**`, `packaging/**`, `bench/**`, `scripts/**`, `results/**` khác | **Không làn nào** | |

## 2q. Bảng chủ — đợt 18: U-006a (cấu hình: `.plans/lanes/wave18.toml`) và đợt 19: U-006b (`.plans/lanes/wave19.toml`)

Hai đợt tuần tự, mỗi đợt một làn, cùng phạm vi ghi.

| Đường dẫn | Chủ | Ghi chú |
|---|---|---|
| `ui/**` (trừ `ui/node_modules`, `ui/dist`) | U-006a (đợt 18); U-006b (đợt 19) | Không chạy song song hai làn ui |
| `results/ui/u006a_*` / `results/ui/u006b_*` (tệp mới) | U-006a / U-006b | |
| `engine/**`, `packaging/**`, `bench/**`, `scripts/**`, `results/**` khác | **Không làn nào** | |

## 3. Giao diện giữa hai làn (bàn giao, không sửa chéo)

| Từ → Đến | Nội dung | Cách xử lý |
|---|---|---|
| E-003 → E-002 | Cần thêm dòng vào Main (nếu sau này phát sinh) | Ghi NOTES "Cần từ làn khác"; Orchestrator giao cho E-004/E-006 hoặc phiên tích hợp |
| E-002 → E-003 | Cần thư viện ngoài | Ghi NOTES; E-003 chỉ thêm khi plan E-003 đã nêu (hiện không có) |
| Cả hai → Orchestrator | Mâu thuẫn hợp đồng, nghi ngờ giá trị | Dừng và báo (mục "Dừng và báo" của plan) |

Hai workflow này **không gọi nhau** theo hợp đồng (`manage_packs` được `translate_live` gọi; `capture_audio` được `translate_live` gọi), nên không có giao diện hàm giữa hai làn.

## 4. Ai sở hữu việc nào khi audit

Audit làn E-002: các tệp theo `check_scope.py paths --lane E-002`. Audit làn E-003: tương tự. Bước tích hợp (Orchestrator): chạy cả bộ test 3 lần trên cây gộp, kiểm Main ráp `manage_packs` đúng và không ráp gì thừa, kiểm `requirements.txt` đủ cho cả hai làn, `check_contract.py` 0 lỗi, `engine import-pack` chạy được từ dòng lệnh thật.

## 5. Khi thêm đợt song song mới

1. Liệt kê workflow của từng làn và tệp dùng chung mà **ít nhất một** làn cần.
2. Gán mỗi tệp dùng chung cho đúng một làn (làn cần nó nhiều nhất); làn còn lại nhận yêu cầu qua bàn giao.
3. Ghi vào mục 2 của tệp này (bảng mới, giữ bảng cũ làm lịch sử) và `lanes.toml`; chạy `lint`.
4. Nếu tệp dùng chung cần sửa bởi cả hai làn cho phần việc lõi (ví dụ cả hai đều cần thêm lệnh con vào Main) thì **không song song**: chạy tuần tự hoặc tách một phiên tích hợp nhỏ trước.
