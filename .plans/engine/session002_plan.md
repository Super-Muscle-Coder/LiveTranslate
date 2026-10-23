# Plan phiên 002 — engine (E-002: manage_packs, F1-F2 của prepare_runtime, `engine import-pack`)

Mã trong roadmap: E-002 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng `data_schema` 1.0.0 và `api_contract` 1.0.0 (approved, locked); audit E-001 (`audit_engine_session001.md`, F1-F2); tài liệu 02 mục 4.10, 5.1; tài liệu 04 Phần 1-2; `.plans/lanes.md`, `lanes.toml`, `ownership.md`.

## Bối cảnh và phạm vi

E-001 xong (audit Đạt): Main chế độ `cli`, `prepare_runtime` + `event_log`, cấu hình, khung test (69 test). Phiên này làm ba việc:

1. **Workflow nghiệp vụ `manage_packs`** (Clause B): kho gói trong `packs_dir`: đọc và kiểm `pack_manifest`, kiểm SHA-256, nhập zip nguyên tử (theo đường dẫn và theo nội dung tải lên), gỡ, liệt kê, kiểm lại, chọn đường dịch (kể cả chế độ chỉ phụ đề), liệt kê giấy phép.
2. **F1, F2 của audit E-001** ở `prepare_runtime`: nhật ký không làm sập chuỗi xử lý khi lỗi ghi đĩa; test khóa luồng.
3. **Lệnh con `engine import-pack`** trong Main (điểm gặp với bench B-001).

Phiên này **không có** máy chủ HTTP (E-007), không nạp mô hình (E-004/E-005), không có gói thật (B-001 tạo). Test dùng gói giả do chính test dựng trong thư mục tạm. Chạy **song song** với E-003 (`capture_audio` + `inspect_audio_input`).

## Làn và phạm vi ghi

- **Làn:** E-002 · **Làn song song:** E-003 (ghi `capture_audio`, `inspect_audio_input`, `requirements*.txt`; agent **không đọc, không sửa**).
- **Được ghi** (`allow`, chép từ `.plans/lanes.toml`):
  - `engine/workflows/manage_packs/**`
  - `engine/tests/manage_packs/**`
  - `engine/tests/contract/test_manage_packs*.py`
  - `engine/workflows/prepare_runtime/**`
  - `engine/tests/prepare_runtime/**`
  - `engine/main.py`
  - `engine/tests/main/**`
  - `engine/README_dev.md`
- **Tệp dùng chung mà làn này là chủ:** `engine/main.py`, `engine/tests/main/**`, `engine/README_dev.md`.
- **Tệp dùng chung của làn kia (chỉ đọc):** `engine/requirements.txt`, `engine/requirements-dev.txt`. Chỉ dùng thư viện chuẩn (`zipfile`, `hashlib`, `json`, `pathlib`, `shutil`, `uuid`, `re`, `threading`...). Cần thư viện ngoài thì ghi NOTES, không tự cài.
- **Chỉ đọc với mọi làn:** `engine/configs/engine.toml`, `engine/configs/shared_values.toml`, `engine/tests/conftest.py`, `engine/tests/contract/` (khung dùng chung: `contract_types.py`, `test_contract_*.py`), `engine/pytest.ini`.
- Mười luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng nguyên văn. Ba luật dễ vi phạm nhất: pytest chỉ trên thư mục test của làn mình (L2); không `pip` (L3: không phải chủ `requirements`); không dọn dẹp cả kho (L4).

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 áp dụng đủ. Nhắc: không tự bịa trường, mã lỗi, điểm giao tiếp (cấm 3); không sửa test hay ngưỡng cho qua (cấm 11); không `git add/commit/push` (cấm 9); không gửi gì ra ngoài máy (cấm 12); không tải gì từ mạng.
- Quy ước 3: không import mã nội bộ của workflow khác. `manage_packs` nhận `event_log` từ Main qua Configs/constructor, **không** `import` gì từ `workflows.prepare_runtime`.
- Quy ước 4: input thừa trường thì **từ chối** (`ERR_VALIDATION`); output đúng từng trường của `type`, không thừa.
- Quy ước 5: ngôn ngữ, chiều dịch, mô hình là dữ liệu của gói. Trong code **không** xuất hiện chuỗi `"vi"`, `"en"`, `"envit5"`, `"parakeet"`... (trừ trong test, nơi gói giả được dựng). Ngoại lệ duy nhất, vì hợp đồng ghi rõ "dịch qua tiếng Anh làm trung gian": mã ngôn ngữ trung gian là **một hằng có tên** `pivot_language = "en"` trong `workflows/manage_packs/configs.toml`.
- Quy ước 6: không ghi chữ nhận dạng ra nhật ký. Nhật ký `pack` chỉ ghi `detail` (id gói, mã lỗi), không ghi nội dung tệp.
- Quy ước 9, 16: không đụng venv ngoài việc chạy test bằng `engine\.venv`.

## Việc 0 — Đọc tài liệu

Theo thứ tự:

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2, `.plans/ownership.md` mục 2-3.
2. Skill `.claude/skills/wca-implementation/` — `SKILL.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md` (đọc trước khi viết code; điều cấm 1).
3. Hợp đồng: `.contracts/api_contract.yaml` (workflow `manage_packs`, `mandatory_rules`, `error_codes`, mô tả form `cli`); `.contracts/data_schema.yaml` (các kiểu `pack_*`, `installed_pack`, `pack_runtime_info`, `route_hop`, `pack_route`, `import_order`, `pack_upload`, `removal_order`, `license_entry`, `direction`, `tier_name`, `pack_kind`, `engine_type`, `commit_mode`, `log_event_names.pack`). Xác nhận phiên bản hai hợp đồng là `1.0.0` và trạng thái `approved` trước khi viết dòng code nào; khác thì dừng và báo.
4. `.docs/LiveTranslate_02_KyThuat.md` mục 4.10 (gói ngôn ngữ).
5. Mã E-001: `engine/main.py`, `engine/configs/*.toml`, `engine/workflows/prepare_runtime/*`, `engine/tests/conftest.py`, `engine/tests/contract/contract_types.py`, một workflow test mẫu `engine/tests/main/`, `engine/tests/prepare_runtime/`. Học khuôn: bảng `CLI_COMMANDS`, `EngineContext`, `EngineConfig`, cách test dùng thư mục tạm (không đụng `%LOCALAPPDATA%` thật; `conftest.py` có fixture tự động khẳng định).
6. Audit E-001 **không đọc** (CLAUDE.md mục 4); F1-F2 đã nhắc đủ ở Việc 1.

## Việc cần làm, theo thứ tự

### Việc 1 — F1, F2 ở `prepare_runtime` (làm trước, nhỏ, độc lập)

**F1. Nhật ký không bao giờ làm sập chuỗi xử lý.** Trong `EventLog`, lỗi `OSError` khi mở, ghi hay xả tệp (`_write` và nơi mở tệp) **không** truyền lên bên gọi: bỏ sự kiện, tăng `dropped_count`, ghi **một** dòng cảnh báo ra stderr cho mỗi *loại* lỗi (khóa = tên lớp lỗi + `errno`; không lặp ở mỗi sự kiện). `EventShapeError` (lỗi lập trình) vẫn ném như cũ — chỉ `OSError` được nuốt. Ngoài ra: sau lỗi, sự kiện kế tiếp vẫn thử ghi lại (đĩa có thể hồi phục); handle hỏng được bỏ và mở lại ở lần ghi sau.
Test (bằng bộ chứa tệp giả `LogFiles` ném `OSError`): (a) `emit` không ném; (b) `dropped_count` tăng đúng số sự kiện bị bỏ; (c) stderr có đúng 1 cảnh báo cho 5 lỗi cùng loại, và 2 cảnh báo khi có hai loại lỗi khác nhau; (d) khi bộ giả hết lỗi thì sự kiện sau được ghi; (e) `EventShapeError` vẫn ném. Dùng `capsys`.

**F2. Test khóa luồng.** Thêm test: 8 luồng, mỗi luồng ghi N sự kiện; sau khi xong, (a) mỗi dòng trong tệp là JSON hợp lệ đủ 15 khóa, (b) tổng số dòng = 8×N − `dropped_count`, (c) **kích thước tệp thật trên đĩa bằng bộ đếm byte nội bộ của `EventLog`** (nếu chưa có bộ đếm đó thì dùng cùng đại lượng mà dịch vụ dùng để so ngưỡng `active_file_max_ratio`; không thêm trường mới vào hợp đồng). Thêm kịch bản thứ hai: `begin_session`/`end_session` gọi xen giữa các luồng `emit` — không dòng nào bị mất hay lạc sang tệp khác một cách không giải thích được (mỗi sự kiện phải nằm đúng một trong hai loại tệp: tệp tiến trình hoặc tệp phiên; tổng vẫn bằng số đã phát trừ số bỏ).
**Phép cắn tự kiểm (bắt buộc, ghi kết quả vào báo cáo):** tạm bỏ khóa trong `emit`/`_write`, chạy hai test mới, **phải thấy chúng đỏ** (nếu xanh thì test không chứng minh được gì, viết lại), rồi khôi phục khóa. Nếu bỏ khóa mà test vẫn xanh nhờ GIL, tăng số luồng/ngắt chủ động (`sys.setswitchinterval` rất nhỏ) tới khi phép cắn bắt được; nếu vẫn không bắt được, ghi trung thực vào báo cáo thay vì giả vờ.
Xong khi: `engine\.venv\Scripts\python -m pytest engine\tests\prepare_runtime -q` xanh, 3 lần liên tiếp.

### Việc 2 — Workflow `manage_packs`

Bố cục (WCA, năm lớp; `routers.py` có vì workflow có điểm giao tiếp):

```
engine/workflows/manage_packs/
  __init__.py  configs.toml  entities.py  adapters.py  services.py  routers.py
engine/tests/manage_packs/...
engine/tests/contract/test_manage_packs_contract.py
```

Khối checkpoint ở đầu `services.py` theo skill 07. `last_updated_by` ghi `coding-agent@<ngày từ đồng hồ>#002`.

#### 2.1 Quyết định của plan (trong phạm vi hợp đồng cho phép — không hỏi lại)

Hợp đồng không nói chi tiết các điểm dưới; plan chốt như sau để hai bên (engine, bench) khớp nhau. Ghi từng điểm vào khối checkpoint (mục "Quyết định nội bộ") **kèm lý do**. Điểm nào đụng hợp đồng thật sự thì dừng và báo, không tự chế.

| # | Điểm | Quyết định |
|---|---|---|
| D1 | Cấu trúc zip | **Theo hợp đồng** (`data_schema` `mandatory_rules`, dòng 84): zip có **đúng một thư mục gốc** tên `<pack_id>-<version>/` và `manifest.json` nằm ngay trong thư mục đó. Mọi mục zip nằm dưới thư mục gốc ấy; tên thư mục gốc phải bằng đúng `<pack_id>-<version>` lấy từ manifest. Có mục ở ngoài thư mục gốc, hơn một thư mục gốc, thiếu `manifest.json` ở đó, hoặc tên không khớp → `ERR_PACK_INVALID`. (Bản 1.0 của plan ghi manifest ở gốc zip là **sai**; sửa 23/10 sau khi agent E-002 phát hiện.) Thư mục gốc **không** được lưu lại: thư mục cài vẫn là `<packs_dir>\<pack_id>\` (D3), nội dung là phần bên dưới thư mục gốc |
| D2 | Tệp của gói | Tập tệp trong zip, tính theo đường dẫn tương đối so với thư mục gốc (trừ `manifest.json`) phải **bằng đúng** tập `files[].path` + `license.license_text_file` + `glossary_file` (nếu khác null) — hai đường dẫn sau cũng phải có trong `files` (có hash). Tệp thừa hoặc thiếu → `ERR_PACK_INVALID`. `files` không rỗng |
| D3 | Thư mục cài | `<packs_dir>\<pack_id>\` (mỗi `pack_id` một thư mục, một phiên bản duy nhất; nhập bản mới của cùng `pack_id` thay bản cũ, `replaced_version` ghi phiên bản cũ; nhập phiên bản **thấp hơn hoặc bằng** vẫn cho phép — bench cần nạp lại gói), `manifest.json` nằm trong đó |
| D4 | Tên `pack_id` | Theo `formats.id` của hợp đồng: chỉ gồm `a-z`, `0-9`, `.`, `_`, `-`, dài 1-64 (đặt `pack_id_pattern = ^[a-z0-9._-]{1,64}$` trong configs), **cộng một ràng buộc của engine**: không bắt đầu bằng `.` (tên bắt đầu bằng `.` dành cho `.staging`). Sai → `ERR_PACK_INVALID` ở nhập zip; `ERR_VALIDATION` ở `removal_order`. Tên thư mục gốc trong zip: `<pack_id>-<version>` |
| D5 | Nhập nguyên tử | Giải nén vào `<packs_dir>\.staging\<uuid>\`, kiểm toàn bộ (manifest, từng tệp: có mặt, `size_bytes`, SHA-256 tính **khi ghi**), rồi mới đổi tên sang `<packs_dir>\<pack_id>`. Thay bản cũ: đổi bản cũ sang `.staging\<uuid>.old`, đổi bản mới vào, xóa bản cũ; nếu bước giữa lỗi thì khôi phục bản cũ. **Không bao giờ** có thư mục gói nửa vời ngoài `.staging`. `.staging` còn sót khi khởi tạo workflow thì xóa (kể cả `.old` mồ côi: nếu `<pack_id>` không tồn tại mà có `.old` của nó thì khôi phục, ngược lại xóa) |
| D6 | An toàn giải nén | Không dùng `extractall`. Từng mục (kiểm trên đường dẫn đầy đủ trong zip, rồi trên phần tương đối dưới thư mục gốc): từ chối đường dẫn tuyệt đối, có `..`, có ký tự ổ đĩa/`:`, có `\`, rỗng, trùng tên (kể cả khác hoa/thường — Windows), mục thư mục thừa, mục mã hóa, liên kết tượng trưng (kiểm `external_attr`), tên dành riêng của Windows (`CON`, `NUL`...). Giới hạn có tên trong configs: `max_entries` (200), `max_total_uncompressed_mb` (4096), `max_file_mb` (2048), `max_compression_ratio` (200). Vượt → `ERR_PACK_INVALID`. Đọc từng khối (`chunk_bytes`), kiểm giới hạn trên số byte **thực đọc**, không tin `file_size` khai trong zip |
| D7 | Hình dạng manifest | Đúng các khóa của `pack_manifest` (thừa/thiếu khóa → `ERR_PACK_INVALID`), đúng kiểu và enum hợp đồng. Thêm các ràng buộc suy ra từ chú thích hợp đồng: `manifest_version` bằng `supported_manifest_version = 1` (configs); `kind`↔`engine_type` (`vad`↔`silero_vad`; `asr`↔`sherpa_offline_transducer`/`sherpa_streaming`; `mt`↔`ct2_seq2seq`); `vad`: `languages=[]`, `directions=[]`, `commit_mode=null`; `asr`: `directions=[]`, `languages` không rỗng, `commit_mode` khác null; `mt`: `directions` không rỗng, `languages` = đúng tập mọi ngôn ngữ trong `directions`, `commit_mode=null`; `source_lang != target_lang` trong mỗi direction; mã ngôn ngữ khớp `^[a-z]{2}$`; `recommended_threads >= 1`; `size_bytes >= 0`; `sha256` là 64 ký tự hex thường; `files[].path` theo quy tắc D6; `license` đủ 5 chuỗi, `attribution_text` và `license_text_file` không rỗng |
| D8 | Phiên bản engine | `min_engine_version` và `engine_version` là chuỗi số cách nhau dấu chấm (`0.1.0`), so theo bộ số nguyên. Không phân tích được → `ERR_PACK_INVALID`. `min_engine_version` > `engine_version` hiện hành → `ERR_PACK_INVALID` (hợp đồng: "engine quá cũ") |
| D9 | `bundled` | Hợp đồng chưa có nguồn cho trường này (manifest không có). **Luôn `false` ở phiên này**; test khóa giá trị. Orchestrator sẽ định nghĩa ở chặng đóng gói. Ghi vào NOTES "Cần từ Orchestrator". Không thêm trường vào manifest |
| D10 | `integrity` | `not_verified` cho gói chưa kiểm hash **trong lần chạy tiến trình này**. Nhập thành công ngay trong tiến trình này = `ok` (đã kiểm khi ghi). `verify_installed` tính lại mọi hash từng gói, cập nhật trạng thái trong bộ nhớ (`ok`/`failed`) và ghi `pack_verified`. Trạng thái lưu **trong bộ nhớ** (không ghi đĩa) |
| D11 | `size_bytes` của `installed_pack` | Tổng kích thước các tệp trong `files` (theo manifest) + `manifest.json` thật trên đĩa. Không quét đệ quy thư mục |
| D12 | Liệt kê | Đọc `manifest.json` từng thư mục con của `packs_dir` (bỏ qua tên bắt đầu bằng `.`). Manifest hỏng/không đọc được: **không** ném và **không** bịa giá trị cho `installed_pack` (hợp đồng không cho giá trị giả). Gói có manifest hỏng **không có trong danh sách**; `verify_installed` báo nó trong `pack_check_report` (`pack_id` = tên thư mục, `ok=false`, `reason` nêu lỗi), vì kiểu này có `reason`. Liệt kê thứ tự theo `pack_id` |
| D13 | Gỡ | `remove_pack`: `pack_id` sai mẫu → 400; không có thư mục → 404; xóa bằng đổi tên sang `.staging\<uuid>.old` rồi xóa (không để gói nửa vời). Hợp đồng liệt kê 409 (gói đang dùng) nhưng `manage_packs` chưa có cách biết gói đang được phiên dùng (`resolve_pack_route` không có điểm "trả lại"): **phiên này không bao giờ trả 409 ở `remove_pack`**; ghi NOTES "Cần từ Orchestrator: cơ chế gói đang dùng (E-006)". Không thêm điểm giao tiếp |
| D14 | Chọn đường (`resolve_pack_route`) | Xem 2.3 |
| D15 | Đường dẫn trong `pack_runtime_info` | `files_dir` = đường dẫn tuyệt đối thư mục gói; `glossary_file` = đường dẫn **tuyệt đối** (ghép `files_dir` với đường dẫn tương đối của manifest) hoặc `null` |
| D16 | Giấy phép | `list_licenses`: mỗi gói đang cài một `license_entry` (`component_name` = `pack_id`; `license_text` = nội dung UTF-8 của `license_text_file`, không quá `max_license_text_kb` = 256, vượt thì cắt và thêm dòng cuối `[truncated]`; đọc lỗi → `license_text` rỗng chứ không ném). Thứ tự theo `pack_id` |

#### 2.2 Điểm giao tiếp phải hiện thực (hợp đồng, workflow `manage_packs`)

Mỗi điểm là một phương thức của lớp Routers `ManagePacksRouter`, nhận **dict** đầu vào (hoặc không), trả `(label: int, body)`: `label` là nhãn của hợp đồng (200, 400, 404, 409, 422...), `body` là đối tượng/danh sách đúng `type` (nhãn 200) hoặc `error_body` `{code, message, details}` (nhãn lỗi), `None` khi `ref: none`. Cùng khuôn cho cả điểm HTTP lẫn `in_process` để E-007 (máy chủ) chỉ việc bọc. Tên phương thức = **khóa** endpoint trong hợp đồng: `list_installed_http`, `list_installed_local`, `verify_installed`, `import_pack_http`, `import_pack_upload`, `import_pack_cli`, `remove_pack`, `resolve_route`, `list_licenses`.

| Điểm | Đầu vào | Nhãn → thân |
|---|---|---|
| `list_installed_http`, `list_installed_local` | không | 200 → `list[installed_pack]` |
| `verify_installed` | không | 200 → `list[pack_check_report]` |
| `import_pack_http`, `import_pack_cli` | `import_order {archive_path}` | 200 → `pack_import_result`; 400 `ERR_VALIDATION` (thiếu/thừa trường, `archive_path` rỗng/không phải chuỗi); 404 `ERR_NOT_FOUND` (không có tệp); 422 `ERR_PACK_INVALID` |
| `import_pack_upload` | `pack_upload {file_name, content: bytes}` | 200 → `pack_import_result`; 400 (`file_name` rỗng, chứa dấu đường dẫn, không đuôi `.zip` — so không phân biệt hoa/thường; `content` không phải `bytes`, hoặc rỗng); 422 |
| `remove_pack` | `removal_order {pack_id}` | 200 → `None`; 400; 404 (409: xem D13) |
| `resolve_route` | `route_query` = `direction` | 200 → `pack_route`; 404 `ERR_PACK_MISSING`; 422 `ERR_PACK_INVALID` |
| `list_licenses` | không | 200 → `list[license_entry]` |

Lỗi không lường trước bên trong (không phải do dữ liệu): bắt ở Routers, trả `(500, error_body ERR_INTERNAL)` — hợp đồng có mã này toàn cục; không để ngoại lệ lọt ra Main. `import_pack_upload` ghi nội dung vào tệp tạm trong `.staging` rồi dùng cùng đường nhập.
Điểm HTTP (`GET /packs`...) **chưa có máy chủ**: không tạo FastAPI, không mở cổng. Kiểm token/Host/Origin (quy ước 13) thuộc E-007, ghi rõ trong khối checkpoint.

#### 2.3 Chọn đường dịch (`resolve_route`)

Đầu vào `direction {source_lang, target_lang}`. Hợp đồng chỉ cho nhãn 200/404/422 ở điểm này (không có 400), nên đầu vào sai hình dạng hoặc sai mẫu mã ngôn ngữ (D7) là lỗi lập trình của bên gọi nội bộ: **ném `ValueError`**, không trả nhãn nào (`translate_live` luôn gửi đúng kiểu). Không bịa nhãn 400. Thuật toán, theo thứ tự:

1. Tập ứng viên = gói đang cài đọc được, bỏ gói `integrity == 'failed'` và gói có `min_engine_version` > `engine_version` (đếm riêng "bị loại vì không dùng được").
2. `vad_pack`: ứng viên `kind=vad`. `asr_pack`: ứng viên `kind=asr` có `source_lang` trong `languages`.
3. `mt_hops`: nếu `source_lang == target_lang` → `[]`, `pivot_used=false`. Ngược lại nếu có gói `mt` có direction đúng `source→target` → một phần tử, `pivot_used=false`. Ngược lại, nếu có `source→pivot` và `pivot→target` (với `pivot` = hằng `pivot_language`), và `source != pivot` và `target != pivot` → hai phần tử theo thứ tự, `pivot_used=true`. Ngược lại thiếu đường.
4. Nhiều ứng viên cho cùng một vai (vd. hai gói nhận dạng cho một ngôn ngữ): **chọn tạm thời** gói có `min_tier` thấp hơn trước (`minimum` < `recommended`; `below_minimum` thấp nhất), cùng mức thì `pack_id` theo thứ tự chữ cái, cùng nữa thì `version` cao hơn. Đây là quy tắc *tạm* vì `route_query` không mang mức máy; ghi vào NOTES "Cần từ Orchestrator: chọn gói theo mức máy (E-006/assess_machine)" và khóa bằng test để thay đổi sau thấy ngay.
5. Kết quả: thiếu ứng viên cho **bất kỳ** vai nào (vad, asr, một chặng dịch) **và** không có ứng viên bị loại cho vai đó → `(404, ERR_PACK_MISSING)` với `details` nêu vai và chiều. Thiếu ứng viên dùng được **nhưng có** ứng viên bị loại (hash hỏng, engine cũ) cho vai đó → `(422, ERR_PACK_INVALID)` với `details` nêu `pack_id` bị loại và lý do.
6. `pack_runtime_info` lấy từ manifest (D15); trường `recommended_threads`, `needs_punctuation`, `commit_mode` chép đúng, không suy diễn. Chế độ chỉ phụ đề: `mt_hops=[]` và **không cần** gói dịch nào (chỉ vad + asr).

Không đọc lại hash lúc `resolve_route` (gói hàng trăm MB); chỉ dựa trạng thái `integrity` trong bộ nhớ. Tốc độ: `resolve_route` phải đọc manifest từ bộ nhớ đệm đã nạp lúc khởi tạo hoặc sau nhập/gỡ, không quét đĩa mỗi lần gọi. Đệm được làm mới sau mỗi `import`/`remove`.

#### 2.4 Nhật ký (`event_log`, khâu `pack`)

`pack_imported` (sau nhập xong; `detail` = `pack_id@version`, `value_ms` = thời gian nhập theo đồng hồ đơn điệu), `pack_rejected` (nhập thất bại; `detail` = mã lỗi + `pack_id` nếu đọc được), `pack_removed`, `pack_verified` (mỗi gói trong `verify_installed`; `detail` = `pack_id` + `ok|failed`). **Không** phát `pack_loaded` (thuộc workflow nạp mô hình). Không đưa đường dẫn người dùng vào `detail`.

#### 2.5 Test của workflow

Dựng trong test một **hàm tạo gói giả** (thư mục tạm, zip hợp lệ với `manifest.json` đúng hình dạng và vài tệp nhỏ có hash thật). Tối thiểu:

- Hợp đồng (`tests/contract/test_manage_packs_contract.py`, dùng khung `contract_types.py`): mọi khóa endpoint của hợp đồng có phương thức tương ứng; khóa các trường của `installed_pack`, `pack_import_result`, `pack_check_report`, `license_entry`, `pack_route`, `pack_runtime_info` khớp **đúng** `object_keys` của hợp đồng; nhãn trả về của mỗi phương thức nằm trong tập nhãn khai báo của điểm đó (kiểm bằng cách chạy các kịch bản đại diện).
- Nhập: hợp lệ (cả `archive_path` và `upload`; hàm dựng gói giả tạo đúng thư mục gốc `<pack_id>-<version>/`); sai cấu trúc: không thư mục gốc, hai thư mục gốc, tên thư mục gốc lệch `pack_id`/`version`, `manifest.json` ở sai chỗ, mục nằm ngoài thư mục gốc; thay bản cũ (`replaced_version`); nhập hỏng không để lại gì trong `packs_dir` ngoài `.staging` rỗng (kiểm cây thư mục trước/sau); hash sai một byte; thiếu tệp; tệp thừa; `size_bytes` sai; manifest thiếu khóa/thừa khóa/sai kiểu/sai enum/`kind`-`engine_type` lệch; `min_engine_version` cao hơn; `pack_id` xấu; zip-slip (`../x`, `/x`, `C:/x`, `a\b`), trùng tên khác hoa thường, liên kết tượng trưng, zip bomb (tỷ lệ nén vượt), quá nhiều mục; zip hỏng (không phải zip); tệp không tồn tại → 404; input thừa trường → 400.
- Ngắt giữa chừng: dùng bộ chứa tệp giả ném lỗi ở bước đổi tên → bản cũ còn nguyên, không còn `.staging` rác; khởi tạo lại workflow dọn `.staging` sót (D5).
- `verify_installed`: gói tốt, gói bị sửa một byte (`failed`, `integrity` trong `list_installed` chuyển `failed`), gói mất tệp, gói manifest hỏng (D12).
- `resolve_route`: trực tiếp; qua tiếng Anh trung gian; chỉ phụ đề (cùng ngôn ngữ); thiếu một chặng (404); gói bị loại vì engine cũ/hash hỏng (422); hai ứng viên và quy tắc chọn tạm (D14/mục 4); đối chiếu từng trường `pack_route`.
- Giấy phép, `bundled == False`, gỡ (200/400/404, không 409).
- **Phép cắn tự kiểm (ghi kết quả vào báo cáo):** làm hỏng có chủ đích ít nhất 5 chỗ — (1) bỏ kiểm `..` trong D6; (2) bỏ so SHA-256 (chỉ kiểm có mặt); (3) đổi thứ tự bước đổi tên D5 sao cho gói vào thư mục thật trước khi kiểm; (4) bỏ ràng buộc `languages` của gói dịch (D7); (5) bỏ loại ứng viên engine cũ ở `resolve_route`. Mỗi lần: test tương ứng **phải đỏ**; khôi phục; xanh lại. Mức nào không bị bắt thì viết thêm test.

### Việc 3 — Lệnh con `engine import-pack` (Main)

Trong `engine/main.py`: thêm mục `import-pack` vào `CLI_COMMANDS`; ráp `ManagePacksRouter` (tạo cấu hình từ `workflows/manage_packs/configs.toml` + `EngineConfig.packs_dir`, `engine_version`; truyền `event_log`). Theo mô tả form `cli` của hợp đồng: đầu vào là `--input <đường_dẫn_json>` (tệp JSON có đúng trường `archive_path`) **hoặc** cờ `--archive_path <đường_dẫn>` (hai cách loại trừ nhau, dùng cả hai hay không dùng cái nào → `ERR_VALIDATION`, mã thoát 2; tệp JSON không đọc được/không phải JSON/không phải đối tượng → `ERR_VALIDATION`). Kết quả: đúng một dòng JSON ra stdout, mã thoát theo `cli_exit_codes` (200→0, 400→2, 404→3, 422→5, 500→1). Tên hàm nhận dạng cờ tuân thủ phần còn lại của Main E-001 (đọc cách `--data-root` được xử lý).
Main **chỉ ráp và ánh xạ đối số**, không chứa logic nghiệp vụ; không `import` mã của workflow ngoài chỗ ráp. Chỉ ráp `manage_packs` (E-003 không ráp gì ở Main — không ráp `capture_audio`/`inspect_audio_input`, kể cả khi thư mục đã xuất hiện trên đĩa).
Test (`engine/tests/main/`): chạy `main.main([...])` hoặc tiến trình con (theo khuôn E-001) với `--data-root` tạm: (a) nhập gói hợp lệ → 1 dòng JSON đúng `pack_import_result`, thoát 0; (b) tệp không có → 3; (c) gói hỏng → 5; (d) thiếu cờ → 2; (e) cả hai cách đưa đối số → 2; (f) `packs_dir` tạo ở `<data_root>\packs`; (g) bảng lệnh con có đúng tập `{import-pack}` (E-001 không còn "bảng rỗng": cập nhật test cũ **chỉ ở chỗ khẳng định bảng rỗng**, ghi rõ trong báo cáo vì đây là sửa test cho khớp hành vi mới đã được plan cho phép, không phải nới ngưỡng).
**Chạy thật một lần** (dán kết quả vào báo cáo), bằng tiến trình con thật và gói giả do test dựng ra thư mục tạm:
`engine\.venv\Scripts\python engine\main.py --mode cli --data-root <thư_mục_tạm> import-pack --archive_path <zip>` rồi `echo %ERRORLEVEL%`.

### Việc 4 — `README_dev.md`

Thêm mục ngắn: chạy test theo làn; lệnh `import-pack`; cấu trúc zip gói (D1-D2: một thư mục gốc `<pack_id>-<version>/`) — tài liệu này là thứ B-001 sẽ đọc để dựng gói, nên mô tả **đủ và chính xác** (ví dụ `manifest.json` đầy đủ 15 khóa, bảng ràng buộc rút gọn từ D7). Không sao chép nguyên plan.

## Bàn giao giữa làn

Không việc nào ở trên cần tệp ngoài `allow`. Nếu cần (ví dụ thư viện ngoài, sửa `conftest.py`, sửa `engine.toml`): **không làm**, ghi NOTES mục "Cần từ làn khác" theo khuôn `tệp | thay đổi chính xác | lý do | chặn việc nào` và làm tiếp phần còn lại. Hai mục "Cần từ Orchestrator" (D9, D13/D14) cũng ghi ở NOTES, đó là khuôn khác: `điểm | hiện trạng hợp đồng | cách phiên này xử lý | đề xuất`.

## Điểm dễ sai

- **Zip-slip và Windows:** `Path.resolve()` không đủ; kiểm *từng thành phần* tên theo D6 trước khi ghép đường dẫn. Dấu `\` trong tên mục zip là hợp lệ trên Linux nhưng nguy hiểm trên Windows — bị từ chối bởi D6.
- **Không `extractall`, không tin `ZipInfo.file_size`** (kẻ tấn công khai sai). Đếm byte thực đọc.
- **Đổi tên thư mục trên Windows** thất bại khi đích tồn tại hoặc có handle đang mở (phần mềm diệt virus quét thư mục vừa ghi!). Dùng `os.replace` cho tệp, và cho thư mục: đổi tên bản cũ đi trước rồi đổi bản mới vào; thử lại tối đa `rename_retries` lần cách `rename_retry_ms` (đặt tên trong configs, ví dụ 5 lần/100 ms) trước khi báo lỗi. Test trên Linux/CI không bắt được lỗi này; ghi trong báo cáo rằng chưa kiểm đủ trên Windows nếu không chạy thật.
- **`encoding`:** `manifest.json` đọc `utf-8` (có thể có BOM → từ chối hay chấp nhận? Chấp nhận `utf-8-sig`). Tên tệp trong zip có dấu tiếng Việt: zip đánh cờ UTF-8 hay cp437 — `zipfile` tự xử lý cờ; đường dẫn gói chỉ cho phép `[A-Za-z0-9._/-]` (đặt `path_pattern` trong configs) nên mọi tên có dấu bị từ chối.
- **Hash tệp lớn:** đọc từng khối `chunk_bytes` (1 MiB), không `read()` cả tệp (Parakeet ~0,7 GB).
- **Thứ tự khóa JSON:** đối tượng trả về đúng thứ tự khóa của hợp đồng (test hình dạng không phụ thuộc thứ tự, nhưng dòng JSON của CLI nên ổn định).
- **`details` của `error_body`:** chuỗi hoặc `null`, không phải đối tượng; không đưa đường dẫn tuyệt đối của người dùng (chỉ tên tệp tương đối/`pack_id`).
- **`conftest.py` tự động khẳng định `%LOCALAPPDATA%` thật không bị đụng:** mọi test truyền `data_root` tạm.
- **F1:** `EventShapeError` là `ValueError`, không phải `OSError` — đừng bắt `Exception` chung.

## Dừng và báo khi

- Hợp đồng không ở `1.0.0`/`approved`, hoặc thấy mâu thuẫn trong hợp đồng/giữa hợp đồng và `.docs` (báo, không tự chọn).
- Cần thêm trường vào kiểu, thêm mã lỗi, thêm điểm giao tiếp (ví dụ "gói đang dùng" cho 409, mức máy cho `route_query`) → **không làm**; đã có quyết định tạm ở D9, D13, D14 — chỉ dừng nếu thấy cần thứ khác.
- Cần ghi ngoài `allow` mà không thể bàn giao; cần thư viện ngoài.
- Test cũ của E-001 đỏ vì lý do không phải do việc 1 hoặc 3 (đừng sửa cho qua; báo).
- Phép cắn không bắt được và không viết nổi test bắt được.
- Nghi ngờ gói thật sẽ vi phạm giả định của D1-D8 (ví dụ tên tệp mô hình có dấu hoặc ký tự lạ).

## Tiêu chí hoàn tất

Mỗi dòng là lệnh kiểm lại được (chạy từ `E:\LiveTranslate`; dán kết quả thật, ghi "chưa kiểm" nếu không chạy):

1. `engine\.venv\Scripts\python -m pytest engine\tests\manage_packs engine\tests\contract\test_manage_packs_contract.py engine\tests\prepare_runtime engine\tests\main -q` — xanh, **chạy 3 lần liên tiếp**, ghi số test mỗi lần. (Chỉ các thư mục của làn; không chạy `engine\tests` toàn bộ — L2.)
2. Phép cắn: danh sách các lần cắn (Việc 1 và Việc 2) và kết quả "bị bắt/không bị bắt".
3. Lệnh `import-pack` chạy thật, bản ghi stdout và mã thoát (Việc 3).
4. `rg -n "workflows\.prepare_runtime|workflows\.capture_audio|workflows\.inspect_audio_input" engine\workflows\manage_packs` — rỗng (quy ước 3); và `rg -n "\"vi\"|\"en\"|envit5|parakeet|zipformer" engine\workflows\manage_packs` — chỉ còn dòng của `pivot_language` trong `configs.toml` (quy ước 5).
5. `py -3.11 .reviews\tools\check_scope.py check` nếu người vận hành đã chụp (không bắt buộc; người vận hành chạy sau khi cả hai làn xong).
6. Khối checkpoint đã ghi; `README_dev.md` đã cập nhật.

## Ghi chú bàn giao

Khối checkpoint (giao thức 07) ở đầu `workflows/manage_packs/services.py` với `last_updated_by: coding-agent@<ngày từ đồng hồ>#002`, ghi: các quyết định D1-D16 (tóm tắt), điểm đã hiện thực/chưa (HTTP chưa có máy chủ), việc để lại cho phiên sau (kiểm token — E-007; "gói đang dùng" — E-006; chọn theo mức máy — E-006/assess_machine; `bundled` — đóng gói). Khối checkpoint của `prepare_runtime` cập nhật thêm F1-F2 (đã xử lý), `last_updated_by: coding-agent@<ngày từ đồng hồ>#002`. Thời điểm lấy từ đồng hồ hệ thống tại lúc ghi (`written_at: 2026-10-NN`). Không ghi checkpoint của workflow E-003.

## Báo cáo

Khuôn gửi lại cuối phiên:

1. **Kết quả theo việc** (1-4): xong/chưa, kèm lệnh và đầu ra thật.
2. **Danh sách tệp đã tạo / sửa / xóa** (đường dẫn đầy đủ từ gốc kho).
3. **Số test** của từng thư mục, 3 lần chạy.
4. **Phép cắn:** bảng `lần cắn | test bắt | kết quả`.
5. **Quyết định ngoài D1-D16** (nếu có) và vì sao.
6. **Cần từ làn khác** (khuôn `tệp | thay đổi | lý do | chặn việc nào`) và **Cần từ Orchestrator** (khuôn `điểm | hiện trạng | cách xử lý | đề xuất`).
7. **Chưa kiểm / hạn chế** (đặc biệt Windows rename, chưa chạy gói thật).
8. Kết quả lệnh kiểm tiêu chí 4.
