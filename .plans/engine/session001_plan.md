# Plan phiên 001 — engine (E-001: khung engine)

Mã trong roadmap: E-001 · Soạn: Orchestrator, 22/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng `data_schema` 1.0.0 và `api_contract` 1.0.0 (approved, locked); CLAUDE.md mục 2 (bố cục engine chốt 22/10); tài liệu 02 mục 3.3, 4.9, 5.1-5.2; tài liệu 04 Phần 1-2; roadmap 1.1 (Cổng 0a đạt).

## Bối cảnh và phạm vi

Đây là phiên code sản phẩm đầu tiên. `engine/` hiện chỉ có khung Visual Studio (`engine.py` rỗng, `engine.pyproj`). Phiên này dựng **bộ khung mà mọi phiên engine sau dựa vào**:

1. Main của layer engine (chế độ `cli` trước), đọc cấu hình, kiểm cấm PyTorch, ráp nối, mã thoát.
2. Workflow nền tảng `prepare_runtime` và tài nguyên `event_log` mà 9 workflow khác sẽ dùng.
3. Cấu hình cấp layer (`engine.toml`, `shared_values.toml`).
4. Môi trường ảo sạch, danh sách thư viện ghim.
5. Khung kiểm thử, kể cả bộ đối chiếu hình dạng với hợp đồng mà các phiên sau dùng lại.

Phiên này **không** có workflow nghiệp vụ nào, không có máy chủ web, không nạp mô hình, không thu âm. Không cần máy yên.

Một phiên khác (S-003, `scripts/dataset_tools/`) có thể chạy song song: không đọc, không sửa thư mục đó.

**Được ghi:** chỉ `engine/` — trừ `engine/engine.py` và `engine/engine.pyproj` (khung Visual Studio, không động tới).

## Thông tin đã chốt (không hỏi lại, không tự đoán)

### Bố cục (CLAUDE.md mục 2)

```
engine/
  main.py
  configs/engine.toml
  configs/shared_values.toml
  workflows/__init__.py
  workflows/prepare_runtime/{__init__.py, configs.toml, entities.py, adapters.py, services.py}   # không có routers.py
  tests/{conftest.py, contract/, main/, prepare_runtime/}
  requirements.txt
  requirements-dev.txt
  pytest.ini
  README_dev.md
  .venv/
```

Cấu hình dạng TOML, đọc bằng `tomllib` (thư viện chuẩn Python 3.11). Main là nơi duy nhất đọc tệp cấu hình (skill 04, Bước 4.1 và 4.5).

### Môi trường

| Mục | Giá trị |
|---|---|
| Python | 3.11; `py -3.11 -m venv engine\.venv` |
| `requirements.txt` | Thư viện **chạy** của engine, ghim chính xác. Ở phiên này engine **không có thư viện ngoài nào**: tệp chỉ có dòng chú thích nói vậy. Phiên sau thêm khi cần (sherpa-onnx, ctranslate2...) |
| `requirements-dev.txt` | `pytest`, `pyyaml`, ghim chính xác phiên bản đã cài. Không vào bộ cài |
| Lệnh chạy | `engine\.venv\Scripts\python engine\main.py [--mode cli|web|desktop] [--data-root DIR] <lệnh_con> ...` |
| `pytest.ini` | `testpaths = tests`, `pythonpath = .` (gốc là `engine/`) |

### Giá trị `environment_config` (đặt trong `configs/engine.toml`, Main dựng thành một đối tượng cấu hình)

| Tên | Mặc định | Dùng bởi (hợp đồng) |
|---|---|---|
| `data_root` | `%LOCALAPPDATA%\LiveTranslate`; `--data-root` ghi đè | mandatory_rules |
| `log_dir` | `<data_root>\logs` | prepare_runtime, export_diagnostics |
| `log_max_total_mb` | `100` | prepare_runtime |
| `packs_dir` | `<data_root>\packs` | manage_packs |
| `profile_file` | `<data_root>\machine_profile.json` | assess_machine |
| `settings_file` | `<data_root>\settings.json` | manage_settings |
| `glossary_file` | `<data_root>\glossary.json` | manage_glossary |
| `exports_dir` | `<data_root>\exports` | export_diagnostics |
| `engine_version`, `app_version` | `"0.1.0"` | manage_packs, translate_live |
| `calibration_clips_dir` | `<thư mục chứa main.py>\calibration` | translate_live |

Phiên này chỉ **tạo** `data_root` và `log_dir`; các thư mục khác do workflow sở hữu chúng tạo ở phiên sau. Cổng, token, origin phát triển: **chưa làm** (E-007).

### Mã thoát dạng `cli` (đặt trong `configs/engine.toml`, bảng `cli_exit_codes`)

Hợp đồng: mã thoát 0 ứng với nhãn 200, khác 0 ứng với nhãn lỗi; đúng một dòng JSON ra stdout. Bảng cố định: `200→0`, `500→1`, `400→2`, `404→3`, `409→4`, `422→5`, `424→6`, `502→7`, `503→8`, `401→9`.

### `shared_values.toml`

Bản sao **đúng nguyên văn** `clause_a_common.shared_values` của `data_schema.yaml` (`audio_pcm_format`, `log_schema_version`, `log_event_names`), không thêm, không bớt. Có test đối chiếu.

### Tài nguyên `event_log` (đầu ra của `prepare_runtime`)

Hợp đồng chỉ ghi "bộ ghi nhật ký nhận `log_event` và ghi ra tệp JSONL của phiên hiện hành", dùng bởi 9 workflow. Giao diện Python của tài nguyên chốt như sau để các phiên sau dùng thống nhất. Workflow tiêu thụ **nhận đối tượng từ Main**, không import mã của `prepare_runtime` (quy ước 3).

| Phương thức | Hành vi |
|---|---|
| `emit(stage, event, *, session_id=<phiên đang mở hoặc None>, segment_id=None, stream_ms=None, value_ms=None, count=None, text=None, detail=None, peer_wall_ms=None, clock_offset_ms=None, client_id=None) -> None` | Tự điền `v` (`log_schema_version`), `wall_ms` (`time.time_ns() // 1_000_000`), `mono_ms` (`time.monotonic_ns() // 1_000_000`). Kiểm rồi ghi **đúng 15 khóa** của `log_event`, theo thứ tự của hợp đồng |
| `begin_session(session_id, log_text) -> str` | Mở tệp `<log_dir>\<session_id>.jsonl` (tạo ngay), từ đó mọi sự kiện vào tệp này; trả đường dẫn (dùng cho `session_summary.log_path`). Đang có phiên mở thì báo lỗi |
| `end_session() -> None` | Đóng tệp phiên, quay về tệp tiến trình |
| `current_path() -> str | None` | Đường dẫn tệp đang ghi (None nếu chưa có) |
| `dropped_count -> int` (thuộc tính) | Số sự kiện bị bỏ do vượt giới hạn dung lượng |
| `close() -> None` | Xả và đóng; gọi nhiều lần không lỗi |

**Kiểm khi `emit`** (sai thì ném `EventShapeError`, lớp con của `ValueError`; đây là lỗi lập trình, test phải bắt được):

- `stage` thuộc 10 giá trị của hợp đồng; `event` thuộc `log_event_names[stage]`.
- `session_id` là None hoặc đúng `formats.id` (`^s\d{8}T\d{6}-[0-9a-f]{4}$`); `segment_id` None hoặc số nguyên ≥ 1; `stream_ms` None hoặc số nguyên ≥ 0; `count`, `clock_offset_ms`, `peer_wall_ms` None hoặc số nguyên; `value_ms` None hoặc số.
- `text` khác None **chỉ** khi đang có phiên mở với `log_text=True` (mandatory_rules: chế độ bình thường `text` luôn null).
- `detail` None hoặc chuỗi tối đa `max_detail_chars` ký tự.

**Tệp:** UTF-8, mỗi dòng một đối tượng JSON (`ensure_ascii=False`, phân cách gọn), `\n`, xả sau mỗi dòng. Khi không có phiên, sự kiện vào tệp tiến trình `engine-<yyyymmddThhmmssZ UTC>-<pid>.jsonl`, **tạo khi có sự kiện đầu tiên** (không tạo tệp rỗng). An toàn đa luồng (một khóa).

**Giới hạn và dọn** (giá trị nội bộ, đặt tên trong `workflows/prepare_runtime/configs.toml`):

| Tên | Giá trị | Ý nghĩa |
|---|---|---|
| `max_age_days` | 30 | Xóa tệp nhật ký cũ hơn |
| `prune_target_ratio` | 0.8 | Sau khi dọn, tổng dung lượng ≤ 0,8 × `log_max_total_mb` |
| `active_file_max_ratio` | 0.5 | Tệp đang ghi vượt 0,5 × `log_max_total_mb` thì bỏ sự kiện mới, tăng `dropped_count` |
| `max_detail_chars` | 200 | Độ dài tối đa của `detail` |

Dọn khi `prepare_runtime` chạy và khi `begin_session`: chỉ xét tệp trực tiếp trong `log_dir` có tên dạng `engine-*.jsonl` hoặc `s<...>.jsonl` đúng định dạng mã phiên; xóa tệp quá tuổi, rồi xóa tệp cũ nhất (theo thời gian sửa) tới khi đạt mục tiêu; **không bao giờ** xóa tệp đang ghi hay tệp không đúng mẫu tên.

### Kiểm cấm PyTorch (tài liệu 02 mục 5.2)

Main, **trước khi** ráp nối bất cứ gì, kiểm `importlib.util.find_spec(<tên>)` cho danh sách `forbidden_modules = ["torch", "faster_whisper", "whisper"]` (trong `engine.toml`). Tìm thấy bất kỳ tên nào: chế độ `cli` in `error_body` (`ERR_INTERNAL`, `message` nêu tên module) và thoát mã 1; chế độ khác in ra stderr và thoát mã 1. Kiểm luôn chạy, không cần cờ.

### Hành vi Main ở phiên này

1. Đọc tham số: `--mode` (mặc định `web`), `--data-root`, lệnh con và phần còn lại.
2. Kiểm cấm PyTorch.
3. Đọc `engine.toml`, `shared_values.toml`; dựng cấu hình; tạo `data_root`, `log_dir`.
4. Gọi `prepare_runtime` → `event_log`.
5. Chế độ `cli`: tra bảng lệnh con. Bảng **rỗng** ở phiên này (`import-pack` thuộc E-002, `replay` thuộc E-006). Thiếu lệnh con hoặc lệnh con lạ → `error_body` `ERR_VALIDATION`, mã thoát 2. Chế độ `web`, `desktop` → stderr "chưa có ở bản này (E-007, E-010)", mã thoát 1.
6. Luôn đóng `event_log` khi thoát (kể cả lỗi, Ctrl+C).
7. Lỗi không lường trước ở chế độ `cli` → `error_body` `ERR_INTERNAL`, mã thoát 1, không in traceback ra stdout (traceback ra stderr).

Ở chế độ `cli`, stdout chỉ có **đúng một dòng JSON**; mọi thứ khác ra stderr.

## Ràng buộc

- Hợp đồng là nguồn sự thật: không thêm điểm giao tiếp, lệnh con, mã lỗi, trường hay tên sự kiện nhật ký nào. Cần thì dừng và báo.
- Không thư viện chạy ngoài thư viện chuẩn ở phiên này. Không cài vào Python toàn cục.
- Không sửa `engine/engine.py`, `engine/engine.pyproj`, `LiveTranslate.slnx`, và mọi thứ ngoài `engine/`.
- Test không được ghi vào `%LOCALAPPDATA%` thật: luôn dùng thư mục tạm của pytest qua `--data-root` hoặc tham số.
- Không viết logic nghiệp vụ trong Main (skill 04, Bước 4.5). Không comment rải rác giải thích vấn đề: mọi điều đáng lưu ghi vào khối checkpoint (skill 04, Bước 4.3).
- Không `git add`, `git commit`, `git push`.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (đặc biệt mục 2 bố cục, mục 5 quy ước, mục 6 điều cấm).
2. Tệp này.
3. `.claude/skills/wca-implementation/SKILL.md`, rồi `wca_theory_compressed.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md`.
4. `.contracts/data_schema.yaml`: `clause_a_common` (mandatory_rules, formats, kiểu `log_event`, `shared_values`), `clause_b_engine.prepare_runtime`.
5. `.contracts/api_contract.yaml`: Clause A (`endpoint_forms`, `error_codes`, `error_body`); chú thích đầu Clause B về `prepare_runtime`.
6. `.docs/LiveTranslate_02_KyThuat.md` mục 3.3, 4.9, 5.1, 5.2; `.docs/LiveTranslate_04_PhanRaWorkflow.md` Phần 1-2.
7. Sau khi tạo venv ở Việc 1: chạy `engine\.venv\Scripts\python .contracts\tools\check_contract.py .contracts` (chỉ đọc; cần pyyaml) và xác nhận 0 lỗi, `schema_version`/`api_version` 1.0.0.

## Việc cần làm, theo thứ tự

### Việc 1 — Môi trường và khung test

Tạo venv, cài `pytest`, `pyyaml`, ghim `requirements-dev.txt`; tạo `requirements.txt` (chỉ chú thích), `pytest.ini`, `tests/conftest.py` (đường dẫn gốc kho, thư mục dữ liệu tạm).

Viết `tests/contract/contract_types.py`: đọc `.contracts/data_schema.yaml` bằng pyyaml (chỉ đọc), tách khóa cấp ngoài của một chuỗi `object { ... }` (tính đúng ngoặc nhọn, ngoặc vuông, dấu nháy đơn lồng nhau) và trả danh sách khóa theo thứ tự. Các phiên sau dùng lại hàm này để đối chiếu Entities với hợp đồng.

**Xong khi:** test của chính `contract_types` qua: khóa của `log_event` (15 khóa đúng thứ tự), `dataset_clip`, `pack_manifest`, `session_summary` khớp đọc tay.

### Việc 2 — Cấu hình cấp layer

`configs/engine.toml` (giá trị ở bảng environment_config, `cli_exit_codes`, `forbidden_modules`, phiên bản), `configs/shared_values.toml`.

**Xong khi:** test so `shared_values.toml` với `data_schema.yaml` khớp hoàn toàn; test mọi nhãn kết quả trong `api_contract.yaml` (200, 400, 401, 404, 409, 422, 424, 500, 502, 503) đều có mã thoát.

### Việc 3 — Workflow `prepare_runtime`

Bốn lớp (không Routers). Entities: hình dạng `log_event` và các lỗi. Adapters: thao tác tệp (liệt kê, kích thước, xóa, mở, ghi một dòng, xả). Services: quyết định tên tệp, khi nào dọn, kiểm sự kiện, giới hạn dung lượng, chuyển tệp phiên; trả đối tượng `event_log`. Configs: bảng giá trị nội bộ ở trên.

**Xong khi:** các test ở mục "Tiêu chí hoàn tất" phần `prepare_runtime` qua.

### Việc 4 — Main

`engine/main.py` theo đúng "Hành vi Main ở phiên này" và thứ tự ráp nối của skill 04, Bước 4.5. Bảng lệnh con là một từ điển rỗng mà các phiên sau đăng ký vào.

**Xong khi:** các test ở mục "Tiêu chí hoàn tất" phần Main qua (chạy `main.py` bằng tiến trình con với Python của venv).

### Việc 5 — README_dev và tự kiểm

`engine/README_dev.md` (tiếng Việt, ngắn): tạo venv, chạy test, chạy Main, cách phiên sau đăng ký một lệnh con và nhận `event_log`. Tự kiểm theo `06-self-check.md`.

## Điểm dễ sai

| Bẫy | Cách tránh |
|---|---|
| Workflow khác import `EventLog` từ `prepare_runtime` | Giao diện chốt ở trên; đối tượng do Main trao. README_dev nhắc rõ |
| Tệp nhật ký lẫn dòng khi nhiều luồng cùng ghi | Một khóa quanh ghi + xả; test 8 luồng |
| `print` lạc ra stdout ở chế độ `cli` | Một hàm duy nhất in kết quả; test đếm đúng một dòng |
| `find_spec("torch")` dương tính giả do Python toàn cục | Main luôn chạy bằng Python của `engine\.venv`; test giả lập `torch` bằng thư mục tạm trên `PYTHONPATH` |
| Dọn nhầm tệp không phải nhật ký trong `log_dir` | Chỉ xét đúng hai mẫu tên; test đặt tệp `notes.txt` và `foo.jsonl` không đúng mẫu, phải còn nguyên |
| `wall_ms`/`mono_ms` bị ghi số thực | Dùng `*_ns() // 1_000_000`; test kiểu |
| `%LOCALAPPDATA%` thật bị ghi khi chạy test | Mọi test truyền thư mục tạm |

## Dừng và báo khi

- Hợp đồng thiếu hoặc mâu thuẫn ở chỗ phiên này cần (ví dụ không có tên sự kiện nào phù hợp cho việc cần ghi): **không thêm**, báo.
- `check_contract.py` báo lỗi hoặc phiên bản hợp đồng khác 1.0.0.
- Cần thư viện chạy ngoài thư viện chuẩn.
- Cần ghi ngoài `engine/` hoặc sửa `engine.py`/`engine.pyproj`.

## Tiêu chí hoàn tất

Chạy bằng `engine\.venv\Scripts\python -m pytest -q` từ thư mục `engine`, **3 lần liên tiếp đều qua**; dán kết quả cả 3 lần (số test, thời gian).

**Hợp đồng và cấu hình**

- [ ] `contract_types` tách đúng khóa của `log_event`, `dataset_clip`, `pack_manifest`, `session_summary`.
- [ ] `shared_values.toml` khớp hợp đồng; mọi nhãn kết quả có mã thoát.

**`prepare_runtime`**

- [ ] Một sự kiện hợp lệ ghi ra đúng 15 khóa, đúng thứ tự, đúng kiểu; `v` = `log_schema_version`.
- [ ] Mỗi điều kiện kiểm ở mục "Kiểm khi emit" có ít nhất một test sai bị bắt (`EventShapeError`), gồm: stage lạ, event không thuộc stage, `session_id` sai định dạng, `segment_id` = 0, `stream_ms` âm, `text` khi không có phiên, `text` khi phiên `log_text=False`, `detail` quá dài.
- [ ] `text` được ghi khi phiên `log_text=True`.
- [ ] Không có sự kiện thì không có tệp tiến trình; `begin_session` tạo tệp phiên ngay và trả đúng đường dẫn; `end_session` quay về tệp tiến trình; `begin_session` khi đang có phiên → lỗi.
- [ ] Dọn: tệp quá tuổi bị xóa; tổng vượt giới hạn thì xóa cũ nhất tới ≤ 0,8 × giới hạn; tệp đang ghi và tệp sai mẫu tên còn nguyên (dùng `log_max_total_mb` nhỏ trong test).
- [ ] Tệp đang ghi vượt 0,5 × giới hạn: sự kiện mới bị bỏ, `dropped_count` tăng, không ném lỗi.
- [ ] 8 luồng × 1000 sự kiện: đúng 8000 dòng, mỗi dòng là JSON hợp lệ.
- [ ] 10 000 sự kiện ghi xong dưới 5 giây trên máy phát triển (ghi thời gian thật vào báo cáo; không phải phép đo hiệu năng chính thức).
- [ ] `close()` gọi hai lần không lỗi; sau `close()` gọi `emit` → lỗi rõ ràng.

**Main** (chạy `main.py` bằng tiến trình con)

- [ ] `--mode cli --data-root <tạm>` không lệnh con → stdout đúng một dòng `error_body` (`code`, `message`, `details` — đúng 3 khóa), `ERR_VALIDATION`, mã thoát 2; `log_dir` đã được tạo.
- [ ] Lệnh con lạ (`import-pack` ở phiên này cũng là lạ) → như trên.
- [ ] Không có `--mode` (mặc định `web`), có `--data-root <tạm>` → mã thoát 1, stdout rỗng, stderr có thông báo.
- [ ] **Phép cắn:** thêm thư mục tạm chứa `torch/__init__.py` vào `PYTHONPATH` → `--mode cli` in `ERR_INTERNAL` nêu `torch`, mã thoát 1. Bỏ thư mục đó → hành vi bình thường.
- [ ] Sau khi chạy Main ở chế độ `cli`, `sys.modules` của tiến trình chỉ chứa module thư viện chuẩn và module của `engine/` (kiểm bằng `sys.stdlib_module_names`); không có `torch`.
- [ ] Không test nào ghi vào `%LOCALAPPDATA%\LiveTranslate` (kiểm thư mục đó không đổi trước/sau khi chạy test, hoặc không tồn tại).

**Khác**

- [ ] `engine\.venv\Scripts\python -m pip list` không có `torch`, `faster-whisper`, `whisper` (dán kết quả).
- [ ] `git status --short` chỉ thấy tệp mới trong `engine/` (không `.venv/`, không `__pycache__/`, không tệp nhật ký); `engine.py`, `engine.pyproj` không đổi.
- [ ] Khối checkpoint ở đầu `engine/main.py` và đầu `engine/workflows/prepare_runtime/services.py`, đúng khuôn giao thức 07 (giá trị trường ở mục Ghi chú bàn giao).

## Ghi chú bàn giao

Hai khối checkpoint theo giao thức 07: `main.py` (`workflow: main`, `clause: clause_b_engine`, `component: main`) và `workflows/prepare_runtime/services.py` (`workflow: prepare_runtime`, `clause: clause_b_engine`, `component: services`). `last_updated_by: coding-agent@<ngày từ đồng hồ>#001`; thời điểm lấy từ đồng hồ máy bằng lệnh. NOTES của Main ghi: cách phiên sau đăng ký lệnh con, nhận `event_log`, mở rộng `environment_config`; NOTES của `prepare_runtime` ghi giao diện `event_log` đã chốt.

Thời gian dự kiến: 2-3 giờ; không cần máy yên.

## Báo cáo

Ngắn, không kể lại các bước:

1. **Kết luận một dòng.**
2. **Quyết định nội bộ đã chọn mà plan chưa chốt** (tối đa 5 dòng, kèm lý do).
3. **Bảng đối chiếu tiêu chí hoàn tất**, mỗi ô kèm lệnh đã chạy và kết quả thật dán nguyên văn.
4. **Câu hỏi và điều chưa chắc**, kể cả chỗ hợp đồng có vẻ thiếu.
5. **Đường dẫn các tệp đã tạo.**
6. **Điều đã thử nhưng không thành công.**
