# Plan phiên 010 — engine (E-009: `export_diagnostics`, sửa phép gộp hiệu chuẩn, hoàn tất đường báo lỗi micro qua web)

Mã trong roadmap: E-009 · Soạn: Orchestrator, 24/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:**
- Hợp đồng 1.1.0: `export_diagnostics` (`export_bundle`, `download_bundle`; kiểu `export_request`, `bundle_ref`, `diagnostic_bundle`, `diagnostic_file`, `log_event`); `capture_notice`, `session_notice`, `notice_code`.
- `audit_engine_session009.md`: điều kiện C1 và các phát hiện F1, F3, F4. Agent **không** đọc biên bản; mọi điều cần làm đã chép vào plan này.
- Tài liệu 02: Bảng 7.1 tiêu chí 7 và 8, Bảng 7.2.
- `CLAUDE.md`: quy ước 4, 6, 7, 13, 14; điều cấm 3, 4, 11, 12.

## Bối cảnh và phạm vi

Sau E-008, engine web chạy được phiên dịch thật. Audit E-008 cho thấy hiệu chuẩn gộp số đo bằng **trung vị**, trong khi Bảng 7.2 dùng **p95**. Mỗi đoạn 10 s chỉ có 2 câu, nên mức máy đổi theo cách gộp: trung vị cho `minimum`, giá trị lớn nhất cho `below_minimum`. Lần dịch đầu còn chậm hơn hẳn vì mô hình nguội. Đây là lỗi của plan E-008, không phải lỗi agent. Phiên này sửa nó, làm workflow cuối cùng còn thiếu của engine web (`export_diagnostics`), và khóa đường báo lỗi micro tới giao diện.

| Thành phần | Làm |
|---|---|
| `translate_live` (hiệu chuẩn) | **C1:** một lần dịch khởi động, bỏ đi, trước khi đo mỗi đoạn; gộp trong đoạn bằng **giá trị lớn nhất** (với ≤ 19 mẫu, p95 = max) cho `finalize_ms` và `translate_ms`; đoạn có < `calibration_min_sentences` (Configs: 3) câu chốt → `422 ERR_PACK_INVALID` (đoạn mẫu không đủ để đo) |
| `export_diagnostics` (workflow mới) | `POST /diagnostics/export`, `GET /diagnostics/download` |
| Đường lỗi micro | Kiểm đầu-cuối qua WebSocket: `mic_lost`, `mic_recovered`, `mic_silent`, `audio_dropped`, `low_quality_microphone` tới giao diện đúng hình `session_notice`; sửa chỗ hở nếu có |
| Dọn | F3 (test adapter đoạn mẫu với tệp thật), F4 (đánh dấu test cần API Windows) |

**Không làm:**
- `partials_paused_overload` và `mt_fallback_active` (cần đo tải và mục backlog 1.2.0 số 1): để phiên độ bền sau.
- Chế độ `desktop` và `native_dialogs` (E-010).
- Đổi hợp đồng.

## Làn và phạm vi ghi

- **Làn:** E-009. **Làn song song:** U-002 (layer `ui/`, không có tệp chung).
- **Cấu hình làn:** `.plans/lanes/wave6.toml`. Chụp snapshot **một lần** trước khi mở cả hai phiên.
- **Được ghi** (`allow`):
  - `engine/workflows/export_diagnostics/**`, `engine/tests/export_diagnostics/**`, `engine/tests/contract/test_export_diagnostics*.py`
  - `engine/workflows/translate_live/**`, `engine/tests/translate_live/**`, `engine/tests/contract/test_translate_live*.py`
  - `engine/tests/assess_machine/**`, `engine/tests/inspect_hardware/**`, `engine/tests/contract/test_assess_machine*.py`, `engine/tests/contract/test_inspect_hardware*.py`. Chỉ để đánh dấu và sửa test; mã của hai workflow này chỉ sửa khi test chứng minh lỗi.
  - `engine/tests/capture_audio/**`, chỉ để thêm test; mã `capture_audio` chỉ sửa khi test chứng minh lỗi.
  - `engine/cross_cutting/web_server/**`, `engine/tests/web/**`, `engine/tests/e2e/**`, `engine/tests/main/**`
  - `engine/main.py`, `engine/README_dev.md`, `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/engine.toml`
- **Chỉ đọc:** mọi workflow khác (gọi qua Router); `ui/`; `bench/`.
- L1-L10 của `.plans/lanes.md` áp dụng. **L10:** chỉ dừng tiến trình theo PID do chính test khởi động.

## Ràng buộc

- Điều cấm 3, 4, 11 nguyên văn:
  - Phép gộp mới **không** phải là nới ngưỡng: ngưỡng Bảng 7.2 giữ nguyên, phép gộp mới chặt hơn.
  - Không tạo âm thanh.
- Quy ước 6 cho gói chẩn đoán: **không âm thanh, không chữ**. Mọi trường `text` của `log_event` thành `null` khi đóng gói, kể cả với phiên đo (`log_text = true`). Gói chẩn đoán là để gửi đi, chữ của người nói không đi theo. Ghi rõ trong README.
- Quy ước 13: `GET /diagnostics/download` dùng đúng cổng kiểm `http_download` đã có của E-007a (token trong query). Không thêm đường vòng.
- Không ghi ra ngoài `exports_dir` ở chế độ `web`.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2.
2. Skill WCA: `SKILL.md`, `04`, `05`, `06`, `07`.
3. Hợp đồng: các mục ở "Căn cứ"; `mandatory_rules` về nhật ký.
4. Khối checkpoint của `translate_live/services.py`, `web_server/app.py` (bảng ROUTES, cổng `http_download`), `main.py`, `capture_audio/services.py`.
5. README_dev mục "Máy và hiệu chuẩn".

## Việc 1 — Quyết định của plan

| # | Điểm | Quyết định |
|---|---|---|
| K1 | Phép gộp trong một đoạn | `finalize_ms = ceil(max(...))`, `translate_ms = ceil(max(...))` của các câu đã đo. Gộp giữa hai đoạn giữ như cũ (đoạn xấu hơn). `asr_rtf` giữ định nghĩa hiện tại (backlog 1.2.0 mục 14). |
| K2 | Khởi động | Trước khi thu mỗi đoạn, gọi `translate_sentence` một lần với một câu cố định trong Configs (`calibration_warmup_text`, theo ngôn ngữ nguồn của đoạn). Kết quả bỏ đi, không đo, không ghi chữ. Nhận dạng không cần khởi động riêng, vì `begin_recognition` đã nạp mô hình trước khi thu. |
| K3 | Đủ mẫu | Một đoạn cho < 3 câu chốt có chữ → `ClipInvalid` → `422 ERR_PACK_INVALID`, `details` nói "đoạn mẫu cần ít nhất 3 câu". README hướng dẫn chủ dự án thu đoạn mẫu: 10-12 s, **4-5 câu ngắn** cách nhau khoảng lặng ~1 s, giọng tự nhiên, micro gần. Test e2e dùng `test_wavs` ghép đủ câu (vi: `0.wav` + `1.wav` + `2.wav`; en: `0.wav` + `1.wav`, cắt 160 000 mẫu đầu nếu dài hơn). Nếu không đủ 3 câu trong 10 s thì cho phép đoạn tới 15 s: đổi `CLIP_SAMPLES` của test, **không** đổi ngưỡng. Ghi NOTES. |
| K4 | Tệp đoạn mẫu (F3) | Test adapter `CalibrationClips` với thư mục tạm thật: tệp thiếu → `ClipMissing`; tệp không phải WAV → `ClipInvalid`; WAV hợp lệ → `duration_ms` đúng. Kiểm thêm 16 kHz một kênh 16 bit; sai thì `ClipInvalid` (adapter chưa kiểm điều này). |
| K5 | Test cần Windows (F4) | Test gọi API Windows thật (`ctypes.WinDLL`, `winreg`, `creationflags`, probe thật qua Main) đánh dấu `@pytest.mark.skipif(sys.platform != "win32", reason=...)`. Test hình dạng và logic dùng probe giả phải chạy được mọi nơi. Cả bộ engine trên Linux phải xanh (Orchestrator kiểm lại). |
| D1 | Nội dung gói chẩn đoán | Một zip gồm: (a) mọi tệp nhật ký `*.jsonl` trong `log_dir`, mỗi dòng parse JSON rồi đặt `text = null`; dòng không parse được thành đối tượng JSON thì **bỏ** (không chép chữ thô; số dòng bỏ in một dòng stderr); (b) `settings.json` lấy từ `manage_settings` qua Router (`get_settings_local`). **Chỉ hai loại nội dung đó** (hợp đồng `input_expected` không có hồ sơ máy hay phần cứng). Tên trong zip: `logs/<tên tệp gốc>`, `settings.json`. `files_included` = số tệp trong zip. |
| D2 | Giới hạn | Gom nhật ký **mới nhất trước** tới khi tổng (chưa nén) đạt `max_bundle_bytes` (Configs: 200 MB). Nếu một tệp đơn lẻ đã vượt giới hạn thì lấy **phần cuối** của nó (các dòng cuối, cắt ở ranh giới dòng). Ghi NOTES cách cắt. |
| D3 | Nơi lưu và tên | Chế độ `web`: `target_path` phải là `null`. Khác `null` → `400 ERR_VALIDATION` "target_path is only accepted in desktop mode". Main trao cờ `accept_target_path` (false ở `web`/`cli`; E-010 bật ở `desktop`). Zip ghi vào `exports_dir`, tên `diagnostics-<yyyymmddThhmmss UTC>-<4 hex>.zip`, ghi nguyên tử (tệp tạm + `os.replace`). Giữ `keep_bundles` (5) gói mới nhất, xóa gói cũ hơn sau mỗi lần xuất. `zip_path` trả về là đường đầy đủ trên máy. |
| D4 | `GET /diagnostics/download` | `bundle_ref.file_name` phải khớp đúng mẫu tên ở D3 (regex trong Configs). Có `/`, `\`, `..` hay không khớp → `400`. Không có tệp → `404 ERR_NOT_FOUND`. Trả `diagnostic_file`: tải về dạng `application/zip`, `Content-Disposition: attachment; filename="<file_name>"`. Đọc theo khối, không nạp cả tệp vào bộ nhớ nếu khuôn `http_download` của E-007a cho phép trả tệp; nếu khuôn chỉ nhận `bytes` thì ghi NOTES (giới hạn 200 MB ở D2 giữ đỉnh bộ nhớ chấp nhận được). |
| D5 | Nhật ký đang ghi | Phiên đang chạy vẫn xuất được. Đọc tệp nhật ký đang mở bằng chế độ chia sẻ mặc định của Python. Dòng cuối có thể dở: bỏ như mọi dòng hỏng (D1). `log_event_names` của hợp đồng không có tên cho việc xuất chẩn đoán, nên **không ghi sự kiện mới** (điều cấm 3), chỉ một dòng stderr không có nội dung. Ghi vào backlog qua NOTES. |
| M1 | Lỗi micro qua web | Test đầu-cuối trong tiến trình: phiên với cổng `capture_audio` giả phát lần lượt `mic_silent`, `mic_lost`, `mic_recovered`, `audio_dropped`, `low_quality_microphone`. Một client WebSocket thật (máy chủ web thật như `tests/web/ws_support.py`) phải nhận đủ, đúng thứ tự, đúng `level` (bảng `CAPTURE_NOTICE_LEVELS`), đúng hình `session_notice`, phiên **không** dừng vì `mic_lost`. Hở chỗ nào thì sửa ở `translate_live` (trong `allow`) và ghi NOTES. |
| M2 | Kiểm tay trên Windows | README thêm mục "Kiểm tay micro" để chủ dự án làm: rút micro USB giữa phiên → giao diện nhận `mic_lost`, cắm lại → `mic_recovered`, phụ đề chạy tiếp; tắt quyền micro trong Windows → `POST /audio/probe` trả `open_failed`. Agent chạy được phần nào trên máy thật thì dán kết quả; phần còn lại ghi "chủ dự án kiểm". |

## Việc 2 — C1 hiệu chuẩn

Làm K1-K4 trong `translate_live`. Cập nhật README mục "Hiệu chuẩn" (định nghĩa số đo mới, hướng dẫn thu đoạn mẫu).

Test:
- Phép gộp chọn max: hai câu 900/1600 → 1600.
- Khởi động được gọi trước khi thu và không được tính vào số đo.
- < 3 câu → 422.
- Tệp thật ở K4.

Chạy lại e2e hiệu chuẩn thật hai lần; dán `calibration_result` của cả hai lần và máy đo.

## Việc 3 — `export_diagnostics` (năm lớp)

- **Configs:** `max_bundle_bytes`, `keep_bundles`, `bundle_name_pattern`, `bundle_prefix`.
- **Entities:** hình chặt `export_request` và `bundle_ref`; hàm làm sạch dòng nhật ký (thuần túy).
- **Adapters:** đọc thư mục nhật ký; ghi zip nguyên tử; xóa gói cũ.
- **Services:** D1-D5.
- **Routers:** hai điểm với nhãn đúng hợp đồng. Cổng ra `manage_settings` qua Router do Main trao.

Test:
- Zip chứa đúng các tệp.
- **Mọi `text` là `null`**, kể cả khi nhật ký gốc có chữ.
- Dòng hỏng bị bỏ.
- Cắt theo giới hạn, cắt đuôi tệp lớn.
- Giữ 5 gói.
- `target_path` khác `null` → 400.
- Tên tải về chứa `..`, `/`, `%2f` đã giải mã, hoặc sai mẫu → 400; không có tệp → 404.
- Xuất được khi phiên đang chạy (dòng cuối dở).
- Token không có trong zip.

## Việc 4 — Máy chủ web và Main

- Thêm 2 dòng ROUTES (`POST /diagnostics/export` FORM_HTTP; `GET /diagnostics/download` FORM_DOWNLOAD).
- Tập "hoãn" của `test_contract_coverage.py` thành **rỗng**: mọi điểm `external` của hợp đồng đều có tuyến.
- Main dựng `export_diagnostics` với `log_dir`, `exports_dir`, cờ `accept_target_path`, và Router `manage_settings` dùng chung.

Test máy chủ thật:
- Xuất rồi tải về bằng URL có `token` trong query: 200, zip mở được.
- Không token → 401.
- Origin lạ → bị chặn như mọi điểm khác.

## Việc 5 — M1, M2

Làm như bảng quyết định. Test M1 nằm ở `tests/e2e/` hoặc `tests/web/`.

## Việc 6 — Bàn giao

- README_dev: mục "Chẩn đoán" (nội dung gói, những gì **không** có trong gói, giới hạn, tên tệp, tải về) và mục "Kiểm tay micro".
- Bảng cho U-004: các nhãn lỗi của hai điểm chẩn đoán.
- Checkpoint của `services.py` hai workflow, `main.py`, `app.py`.
- `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#010`.

## Dừng và báo khi

- Cần sửa ngoài `allow`.
- Hợp đồng thiếu thứ cần, ví dụ tên sự kiện cho xuất chẩn đoán: **không** thêm.
- Khuôn `http_download` của E-007a không trả được tệp lớn mà không sửa ngoài `web_server`.
- Đoạn `test_wavs` không cho đủ 3 câu kể cả khi dài 15 s: báo, đừng hạ ngưỡng số câu.

## Tiêu chí hoàn tất

- **Test làn:** `translate_live`, `export_diagnostics`, `assess_machine`, `inspect_hardware`, `capture_audio`, `web`, `main`, `contract`, `e2e` không có mô hình. Xanh **3 lần liên tiếp** (dán số). Thêm cả bộ engine một lần.
- **e2e mô hình thật trên Windows:**
  - Hiệu chuẩn chạy hai lần, dán số.
  - Qua máy chủ web thật: phiên dịch, xuất chẩn đoán trong khi phiên chạy, tải về. Mở zip kiểm không có chữ; dán danh sách tệp và kết quả kiểm.
- **Cắn thử tối thiểu:**
  - Phép gộp quay về trung vị.
  - Bỏ lần dịch khởi động.
  - Bỏ ngưỡng 3 câu.
  - Không xóa `text`.
  - Nhận `target_path` ở chế độ web.
  - Cho tên tệp có `..`.
  - Không giữ giới hạn kích thước.
  - Không xóa gói cũ.
  - Không ghi nguyên tử.
  - `mic_lost` làm dừng phiên.
- **Công cụ:** `check_contract.py` 0 lỗi; `check_scope.py --lanes-file .plans\lanes\wave6.toml check` không có tệp ngoài `allow`.

## Báo cáo

Theo khuôn các phiên trước, cộng:
- `calibration_result` thật trước và sau K1-K2 trên cùng máy.
- Danh sách tệp trong một gói chẩn đoán thật.
- Kết quả M1, và M2 phần agent làm được.
- Mục "Cần Orchestrator biết".
