# Plan phiên 001 — bench (B-001: khung bench + `build_pack`)

Mã trong roadmap: B-001 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng `data_schema` **1.1.0** và `api_contract` **1.1.0** (approved; 1.1.0 là thay đổi mở rộng 23/10: `shared_values.pack_file_layouts`, kiểu `ct2_options`, luật bố cục tệp gói và định dạng `glossary_file`); audit E-001 (F3: bench gọi engine bằng `--mode cli`); audit E-002b (`manage_packs` đọc zip một thư mục gốc, chấp nhận mục thư mục, từ chối dấu `\` trong tên mục); tài liệu 02 mục 4.3, 4.6, 4.10, 5.3; `scripts/survey/` (cách tải, chuyển đổi mô hình đã chạy thật ở S-001).

## Bối cảnh và phạm vi

Engine đã có `manage_packs` (E-002/E-002b): nhập zip gói, kiểm SHA-256, chọn đường dịch. Chưa có ai **tạo** gói. Phiên này dựng layer bench lần đầu và workflow `build_pack`, rồi dùng nó tạo **bốn gói tạm** từ bộ mô hình S-001 để E-004, E-005, E-006 và các lần đo dùng chung:

| Gói | `pack_id` | `kind` / `engine_type` | Nguồn trên máy chủ dự án |
|---|---|---|---|
| Lọc tiếng nói | `vad-silero` | `vad` / `silero_vad` | `E:\LiveTranslate_models\silero_vad\` |
| Nhận dạng tiếng Việt | `asr-vi-zipformer` | `asr` / `sherpa_offline_transducer` | `E:\LiveTranslate_models\zipformer_vi_int8_2025_04_20\sherpa-onnx-zipformer-vi-int8-2025-04-20\` |
| Nhận dạng tiếng Anh | `asr-en-parakeet` | `asr` / `sherpa_offline_transducer` | `E:\LiveTranslate_models\parakeet_tdt_0.6b_v2_int8\sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8\` |
| Dịch Anh↔Việt | `mt-envit5` | `mt` / `ct2_seq2seq` | `E:\LiveTranslate_models\envit5_translation_hf\` (bản gốc VietAI, ghim commit `840bc881…`), chuyển đổi **trong phiên này** |

Phiên chạy **song song** với E-004 (`recognize_speech`, layer engine). Hai làn khác layer, không tệp chung.

## Làn và phạm vi ghi

- **Làn:** B-001 · **Làn song song:** E-004 (ghi `engine/workflows/recognize_speech/**`, test của nó, `engine/requirements*.txt`, `engine/configs/shared_values.toml`; agent **không đọc, không sửa**).
- **Được ghi** (`allow`, chép từ `.plans/lanes/wave1.toml`): `bench/**`.
- **Ngoài kho, được ghi:** `E:\LiveTranslate_models\packs\` (zip gói đầu ra), và tệp `ct2_options.json` đặt **cạnh** bản gốc envit5 (`E:\LiveTranslate_models\envit5_translation_hf\ct2_options.json`, xem Việc 4). Không sửa, không xóa tệp mô hình gốc nào.
- **Chỉ đọc:** toàn bộ `engine/` (được **chạy** `engine\.venv\Scripts\python engine\main.py --mode cli ... import-pack` để kiểm gói, không sửa), `scripts/`, `results/`.
- Luật L1-L9 của `.plans/lanes.md` mục 2. Bạn là chủ `bench/requirements*.txt` và `bench\.venv`.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 áp dụng đủ. Nhắc: không tự bịa trường/mã lỗi (cấm 3); không tải mô hình hay dữ liệu từ nguồn plan không nêu (cấm 8) — phiên này **không cần tải mô hình nào**, mọi nguồn đã có trên đĩa; thư viện cài từ PyPI và chỉ mục CPU của PyTorch (`https://download.pytorch.org/whl/cpu`) như S-001; không `git add/commit/push` (cấm 9).
- **Bench không vào bộ cài.** `torch` chỉ được nhập trong tiến trình chuyển đổi (Việc 4), nhập lười bên trong adapter; `bench/main.py` và các workflow khác không nhập nó ở cấp mô-đun.
- Quy ước 4: `pack_build_order` có đúng 17 khóa; thừa/thiếu/sai kiểu → nhãn 400 `ERR_VALIDATION`. `pack_archive` có đúng 5 khóa.
- Quy ước 5: không ghi cứng mã ngôn ngữ hay tên mô hình trong mã của `build_pack`. Bốn lệnh tạo gói ở Việc 5 là **tệp lệnh** (`bench/orders/*.json`), không phải mã.
- Zip gói theo hợp đồng: đúng một thư mục gốc `<pack_id>-<version>/`, `manifest.json` ngay trong đó; tên mục dùng `/`. **Tạo zip bằng `zipfile` của Python** (không PowerShell `Compress-Archive`: bản 5.1 ghi `\` và bị engine từ chối — audit E-002b mục 6). Có hay không mục thư mục đều được (engine chấp nhận cả hai); để xác định, **không** ghi mục thư mục.
- Bố cục tệp theo `shared_values.pack_file_layouts` (hợp đồng 1.1.0): tệp bắt buộc nằm ngay ở gốc thư mục gói với đúng tên quy định. Gói chỉ chứa: tệp bắt buộc + tệp giấy phép + tệp thuật ngữ (nếu có) + `manifest.json`. Không chép `test_wavs/`, `README.md`, `bpe.model` hay tệp thừa khác của nhà phát hành.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill `.claude/skills/wca-implementation/` — `SKILL.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md`.
3. Hợp đồng: `api_contract.yaml` (`clause_c_bench.build_pack`, `endpoint_forms.cli`, `error_codes`); `data_schema.yaml` (`mandatory_rules` — đặc biệt hai luật về gói ở cuối; `formats.id`; `pack_build_order`, `pack_archive`, `pack_manifest`, `pack_file`, `pack_license`, `ct2_options`, `glossary_table`, `shared_values.pack_file_layouts`).
4. `.docs/LiveTranslate_02_KyThuat.md` mục 4.6 (tiền tố `en: `/`vi: ` của envit5, greedy), 4.10, 5.3.
5. Mẫu **chỉ đọc**: `engine/main.py` (khuôn Main chế độ `cli`: đọc TOML, một dòng JSON ra stdout, bảng mã thoát), `engine/configs/engine.toml`, `engine/workflows/manage_packs/services.py` (`ManifestValidator`: đúng những gì engine sẽ kiểm — gói bench tạo phải qua được), `engine/tests/manage_packs/mp_support.py` (cách test dựng zip).
6. `scripts/survey/convert_envit5.py` (chuyển envit5 sang CTranslate2 int8 bằng shim tokenizer — transformers 5.x không dựng được tokenizer của repo này), `scripts/survey/requirements-survey.txt` (phiên bản đã chạy thật), `scripts/survey/bench_mt.py` (`Engine.translate`: tiền tố, `</s>`, cắt tiền tố đầu ra), `results/survey/s001_models.jsonl` (hash các tệp nguồn và bản chuyển đổi của S-001), `results/survey/licenses/` (văn bản giấy phép đã chụp).

## Việc cần làm, theo thứ tự

### Việc 1 — Khung bench

Bố cục (giống engine, CLAUDE.md mục 2):

```
bench/
  main.py                    # Main: tham số dòng lệnh, đọc cấu hình, ráp, chọn lệnh con
  configs/
    bench.toml               # environment_config của bench, mã thoát cli (giống bảng của engine)
    shared_values.toml       # bản sao NGUYÊN VĂN clause_a_common.shared_values của data_schema 1.1.0
  workflows/build_pack/      # configs.toml entities.py adapters.py services.py routers.py (checkpoint ở đầu services.py)
  orders/                    # tệp lệnh JSON (pack_build_order) cho các gói của dự án
  tests/                     # pytest; tests/contract/ đối chiếu với hợp đồng
  requirements.txt  requirements-dev.txt  README_dev.md
  .venv/                     # không vào git
```

- `bench/main.py` theo khuôn `engine/main.py`: đọc `bench.toml` trước; một lệnh con = một mục trong bảng `CLI_COMMANDS`; hàm lệnh con nhận `(args, context)` trả `(nhãn, thân)`; Main in **đúng một dòng JSON** (ASCII) ra stdout và thoát theo `cli_exit_codes`; thông điệp người đọc ra stderr. Bench không có `--mode` (chỉ một chế độ) và không có `--data-root`. Lệnh con phiên này: `build-pack`.
- Đầu vào theo `endpoint_forms.cli`: `--input <tệp.json>` (đúng các trường của `pack_build_order`) **hoặc** cờ `--<tên_trường>` cho trường đơn giản; trường kiểu object/list chỉ qua `--input`. Phiên này chỉ bắt buộc làm `--input` (đủ dùng); cờ đơn giản là tùy chọn, nếu làm thì phải loại trừ với `--input`.
- `bench.toml`: mục `[cli_exit_codes]` giống engine (200→0, 500→1, 400→2, 404→3, 409→4, 422→5, 424→6, 502→7, 503→8, 401→9); mục `[environment_config]` hiện chưa có giá trị nào bắt buộc (`engine_executable` thuộc B-002) — để trống có chú thích.
- `shared_values.toml`: chép đúng giá trị `value` của mọi mục `shared_values` trong `data_schema.yaml` 1.1.0 (có `pack_file_layouts`). Test đối chiếu nguyên văn như `engine/tests/contract/test_contract_config.py`.
- Venv: `py -3.11 -m venv bench\.venv`; cài theo quy ước 16: `py -3.11 -m pip --python bench\.venv\Scripts\python.exe install -r bench\requirements.txt`. `requirements.txt` ghim chính xác, **dùng đúng phiên bản S-001 đã chạy được** cho các thư viện chuyển đổi: `ctranslate2==4.8.3`, `sentencepiece==0.2.2`, `transformers==5.20.2`, `torch==2.14.1+cpu` (kèm dòng `--extra-index-url https://download.pytorch.org/whl/cpu`), `safetensors==0.8.0`, `numpy` theo bản pip chọn được cho các thư viện trên (ghi lý do). `requirements-dev.txt`: `pytest`, `pyyaml` (ghim). Máy có AVG chặn TLS: làm theo `scripts/survey/README_survey.md` (kho chứng chỉ Windows, `SSL_CERT_FILE`, `PIP_CERT`), không `--trusted-host`.
- Xong khi: `bench\.venv\Scripts\python bench\main.py` (không lệnh con) in một dòng `error_body` `ERR_VALIDATION`, mã thoát 2; lệnh lạ → 2; test khung xanh.

### Việc 2 — Quyết định của plan (chốt trước khi viết code)

Ghi từng điểm vào khối checkpoint (Quyết định nội bộ). Điểm nào đụng hợp đồng thì dừng và báo.

**Khuôn Routers:** như engine — phương thức `build_cli(order: dict) -> (label, body)`; tên phương thức = khóa endpoint (`build_cli`). Nhãn theo hợp đồng: 200 `pack_archive`; 400 `ERR_VALIDATION`; 404 `ERR_NOT_FOUND`; lỗi không lường trước `(500, ERR_INTERNAL)`.

| # | Điểm | Quyết định |
|---|---|---|
| P1 | Kiểm `pack_build_order` | Đúng 17 khóa, đúng kiểu và enum hợp đồng. Thêm kiểm như engine sẽ kiểm (để không tạo gói engine từ chối): `pack_id` theo `formats.id`, không bắt đầu/kết thúc bằng `.`, không là tên dành riêng Windows; `version` khớp `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`; ràng buộc theo `kind` y như D7 của plan E-002 (`vad`: `languages=[]`, `directions=[]`, `commit_mode=null`; `asr`: `directions=[]`, `languages` không rỗng, `commit_mode` khác null; `mt`: `directions` không rỗng, `languages` = đúng tập ngôn ngữ trong `directions`, `commit_mode=null`); `kind`↔`engine_type`; `convert_from='ctranslate2_from_hf'` chỉ hợp lệ với `engine_type='ct2_seq2seq'`. Sai → 400 |
| P2 | Đường dẫn | `source_dir`, `glossary_source_file`, `license.license_text_file` (trong **order**: đường dẫn tệp trên đĩa, tuyệt đối hoặc tương đối so với `source_dir`). Không tồn tại → 404 `ERR_NOT_FOUND` (`details` = tên tệp, không cả đường dẫn). `output_dir` được tạo nếu chưa có |
| P3 | Chọn tệp nguồn cho bố cục | Theo `engine_type` và `pack_file_layouts`. `silero_vad`: đúng một `*.onnx` trong `source_dir` → `silero_vad.onnx`. `sherpa_*`: mỗi vai `encoder`, `decoder`, `joiner` tìm `<vai>*.onnx`; một ứng viên → dùng; hai ứng viên (một có `.int8.` một không) → `quantization='int8'` chọn bản `.int8.`, `'none'` chọn bản không; khác → 400 (`details` liệt kê). `tokens.txt` bắt buộc đúng tên. `ct2_seq2seq`: xem P4. Bảng vai→mẫu tên đặt trong `workflows/build_pack/configs.toml`, không trong mã |
| P4 | Dịch `ct2_seq2seq` | `convert_from='ctranslate2_from_hf'`: chuyển `source_dir` (bản HF) sang CTranslate2 với `quantization` (`int8`) **trong tiến trình con riêng** (torch chỉ nạp ở đó), theo đúng cách `scripts/survey/convert_envit5.py` (shim tokenizer từ `spiece.model`); đầu ra vào thư mục tạm. `convert_from='none'`: `source_dir` đã là thư mục CTranslate2 (`model.bin`, `config.json`). SentencePiece: có `source.spm` + `target.spm` thì dùng; không thì đúng một `spiece.model` → chép thành cả `source.spm` và `target.spm`; khác → 400. Từ vựng của CTranslate2 (`shared_vocabulary.*` hoặc `source_vocabulary.*`/`target_vocabulary.*`) đi kèm như tệp thêm. `ct2_options.json`: bắt buộc có trong `source_dir`, đúng hình dạng `ct2_options` (2 khóa, đúng kiểu; mẫu chỉ chứa `{source_lang}`, `{target_lang}` làm chỗ thay) → chép nguyên văn; thiếu → 404, sai hình dạng → 400 |
| P5 | Giấy phép, thuật ngữ | `license.license_text_file` chép vào gốc gói, giữ tên gốc (phải hợp lệ theo luật đường dẫn của engine); trong manifest là tên đó. `glossary_source_file` (nếu khác null): đọc, kiểm đúng `list[glossary_table]` và mỗi `direction` thuộc `directions` của gói → chép vào gói tên `glossary.json`; manifest `glossary_file = "glossary.json"`; khác → 400 |
| P6 | Manifest | 15 khóa `pack_manifest`; `manifest_version` = hằng có tên trong configs (1, khớp `supported_manifest_version` của engine); `files` = mọi tệp của gói trừ `manifest.json`, sắp theo tên, mỗi tệp `sha256` (hex thường) và `size_bytes` tính **từ tệp đã đặt vào thư mục tạm của gói** (không tin hash nguồn); `license_text_file` và `glossary_file` có trong `files`. Ghi JSON UTF-8, `ensure_ascii=False`, thụt lề 2, khóa theo thứ tự hợp đồng |
| P7 | Zip | Dựng trong thư mục tạm, đóng zip vào `output_dir\<pack_id>-<version>.zip` qua tệp tạm rồi đổi tên (không để zip nửa vời). `ZIP_DEFLATED` cho tệp văn bản, `ZIP_STORED` cho tệp mô hình lớn (`.onnx`, `.bin`) để nén không tốn thời gian và không vướng giới hạn tỷ lệ nén của engine; thứ tự mục sắp theo tên; thời điểm mục cố định (`(1980,1,1,0,0,0)`) để hai lần chạy cùng nguồn cho **cùng một sha256 zip**. `pack_archive.sha256` = sha256 của tệp zip. Zip đã có cùng tên → ghi đè (bench là công cụ dựng lại được) |
| P8 | Kiểm sau khi đóng | Trước khi trả 200: mở lại zip vừa ghi, kiểm một thư mục gốc, có `manifest.json`, mọi tệp trong `files` có mặt và đúng hash. Lỗi → 500 và xóa zip |
| P9 | Không gọi engine | Workflow `build_pack` không chạy engine (hợp đồng không có đường đó). Việc thử nhập vào engine là **bước kiểm của phiên** (Việc 5), làm bằng lệnh tay/test có đánh dấu, không nằm trong mã workflow |

### Việc 3 — `build_pack` (năm lớp)

- Configs: bảng vai→mẫu tên tệp nguồn theo `engine_type`, `manifest_version`, kích thước khối đọc khi băm, mã nén theo đuôi tệp, thời điểm mục zip cố định, thời hạn tiến trình chuyển đổi.
- Entities: `PackBuildOrder`, `PackArchive`, `PackManifest` (dataclass, chỉ hình dạng); lỗi có tên (`OrderInvalid`, `SourceMissing`).
- Adapters: hệ tệp (tạo thư mục tạm, chép, băm theo khối, đổi tên nguyên tử), zip (`zipfile`), tiến trình chuyển đổi CTranslate2 (gọi `bench\.venv\Scripts\python -m workflows.build_pack.convert_ct2 <src> <dst> <quant>` hoặc tương đương; mã chuyển đổi nằm trong workflow, torch nhập trong đó).
- Services: kiểm order → chọn tệp → (chuyển đổi) → đặt vào thư mục tạm theo bố cục → manifest → zip → kiểm lại.
- Routers: `BuildPackRouter.build_cli(order)`.
- Test (không cần mô hình thật, dùng tệp giả nhỏ): mọi ràng buộc P1 (từng trường thừa/thiếu/sai kiểu → 400; từng luật theo `kind`), P2 (404, `details` không chứa đường dẫn đầy đủ), P3 (một/hai ứng viên, chọn theo `quantization`, thiếu `tokens.txt`), P4 (`spiece.model` → hai tệp `.spm`; `ct2_options.json` thiếu/sai), P5, P6 (manifest đúng 15 khóa, hash khớp, `files` sắp tên), P7 (một thư mục gốc; tên mục không có `\`; chạy hai lần cùng nguồn → cùng sha256 zip), P8. **Test chéo với engine** (đánh dấu `@pytest.mark.engine`, chạy được vì engine là thư mục chỉ đọc trong cùng kho): dựng gói giả bằng `build_pack` rồi kiểm bằng **chính** `engine/workflows/manage_packs` qua tiến trình con `engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm> import-pack --archive_path <zip>` → mã thoát 0. Đây là bảo đảm hai layer hiểu cùng một gói.
- Test hợp đồng ở `bench/tests/contract/`: khóa của `pack_build_order`/`pack_archive` đọc từ `data_schema.yaml`; `shared_values.toml` nguyên văn; nhãn của `build_cli` khớp `api_contract.yaml`.

### Việc 4 — Chuẩn bị `ct2_options.json` cho envit5

Tạo `E:\LiveTranslate_models\envit5_translation_hf\ct2_options.json` (ngoài kho, cạnh bản gốc; đây là dữ liệu mô tả cách chạy mô hình, lấy từ tài liệu 02 mục 4.6 và `bench_mt.py` của S-001):

```json
{"source_prefix_template": "{source_lang}: ", "strip_output_prefix_templates": ["{source_lang}: ", "{target_lang}: "]}
```

Ghi vào NOTES đây là tệp vận hành do phiên tạo (không phải tệp của VietAI). Không sửa tệp nào khác trong thư mục đó.

### Việc 5 — Tạo bốn gói và kiểm

Bốn tệp lệnh `bench/orders/<pack_id>.json`, đủ 17 khóa, `output_dir` = `E:\LiveTranslate_models\packs`, `version` = `"1.0.0"` (bộ mô hình tạm), `min_engine_version` = `"0.1.0"`, `glossary_source_file` = `null` (chưa có bộ thuật ngữ mặc định; **không** dùng 50 thuật ngữ của bộ dữ liệu thử D-1 làm thuật ngữ mặc định — làm vậy là rò dữ liệu kiểm tra vào hệ thống). Giá trị từng gói:

| `pack_id` | `languages` / `directions` | `commit_mode` | `needs_punctuation` | `min_tier` | `recommended_threads` | `convert_from` / `quantization` |
|---|---|---|---|---|---|---|
| `vad-silero` | `[]` / `[]` | null | false | `below_minimum` | 1 | `none` / `none` |
| `asr-vi-zipformer` | `["vi"]` / `[]` | `segment_redecode` | **true** (mô hình trả chữ hoa, không dấu câu) | `below_minimum` | 1 | `none` / `int8` |
| `asr-en-parakeet` | `["en"]` / `[]` | `segment_redecode` | false (mô hình có dấu câu, chữ hoa) | `minimum` | 1 | `none` / `int8` |
| `mt-envit5` | `["en","vi"]` / `en→vi`, `vi→en` | null | false | `below_minimum` | 2 | `ctranslate2_from_hf` / `int8` |

`recommended_threads` theo quy tắc chia luồng R1-R6 (audit S-001b): nhận dạng 1 luồng khi chạy cùng dịch, dịch 2.

Giấy phép (`license`, năm chuỗi; `license_text_file` trỏ tới bản chụp S-001 trong `results/survey/licenses/<thành_phần>/2026-10-20/`):

| Gói | `name` | `license_text_file` (nguồn) | `upstream_url` | `upstream_revision` | `attribution_text` |
|---|---|---|---|---|---|
| `vad-silero` | `MIT` | `silero-vad/…/LICENSE` | URL trong `meta.json` cùng thư mục | lấy từ `meta.json`/`s001_models.jsonl` | dòng ghi nguồn của Silero VAD (từ README/LICENSE) |
| `asr-vi-zipformer` | `Apache-2.0` | `zipformer-vi/…/apache-2.0.txt` | `https://huggingface.co/zzasdf/viet_iter3_pseudo_label` | `e827965a37aab92a4455566fac49c0e80a23afef` | ghi nguồn + "converted to ONNX int8 by sherpa-onnx" |
| `asr-en-parakeet` | `CC-BY-4.0` | `parakeet-tdt-0.6b-v2/…/cc-by-4.0-legalcode.txt` | `https://huggingface.co/nvidia/parakeet-tdt-0.6b-v2` | commit trong `meta.json` | tên NVIDIA + "converted to ONNX int8 by sherpa-onnx (csukuangfj)" |
| `mt-envit5` | `OpenRAIL` | **văn bản thẻ model card** `envit5-translation/…/README.md` (S-001 không lấy được văn bản OpenRAIL riêng; quyết định 22/10: chấp nhận theo thẻ) | `https://huggingface.co/VietAI/envit5-translation` | `840bc88104d5a4277af740eaedb024df8c3093e7` | VietAI + "converted to CTranslate2 int8" |

Lấy URL/commit từ tệp đã chụp, **không đoán**; trường nào tệp chụp không có thì ghi chuỗi rỗng là **không được** (hợp đồng yêu cầu chuỗi, engine đòi không rỗng ở `attribution_text` và `license_text_file`) — khi thiếu, dừng và báo.

Chạy bốn lệnh `bench\.venv\Scripts\python bench\main.py build-pack --input bench\orders\<pack_id>.json`, dán bốn dòng JSON. Rồi kiểm:

1. **Nhập vào engine:** một thư mục dữ liệu tạm, `engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm> import-pack --archive_path <zip>` cho cả bốn → bốn lần mã thoát 0, `files_verified` khớp số tệp.
2. **Bản chuyển đổi envit5 có tái lập được không:** so sha256 `model.bin` trong gói với `model.bin` của `E:\LiveTranslate_models\envit5_ct2_int8\` (bản S-001). Khác hash thì dịch 20 câu đầu của `scripts/survey/sentences.py` (cả hai chiều) bằng cả hai bản qua CTranslate2 (greedy, cùng tiền tố) và so chuỗi; dán kết quả (khớp bao nhiêu/20). Không khớp thì **không** dừng, ghi vào báo cáo.
3. **Chạy thử nhanh từng gói đã nhập** (một script kiểm nằm trong `bench/tests/`, đánh dấu `@pytest.mark.models`, bỏ qua mặc định, bật bằng biến môi trường `LT_PACKS_DIR=<thư mục packs của data-root tạm>`): nạp `silero_vad.onnx` bằng `sherpa_onnx` (nếu bench venv không có sherpa-onnx thì **không** cài; bỏ phần VAD/ASR, chỉ kiểm dịch), dịch 3 câu vi→en và en→vi bằng gói `mt-envit5` đọc `ct2_options.json`. Mục đích: phát hiện sớm gói thiếu tệp; kiểm sâu thuộc E-004/E-005.
4. Chạy lại `build-pack` cho `vad-silero` lần hai: sha256 zip trùng lần một (P7).

### Việc 6 — Ghi chú bàn giao và README

- `bench/README_dev.md`: dựng venv, chạy test, lệnh `build-pack`, bố cục gói, cách thêm một gói mới (tệp lệnh + `ct2_options.json` nếu là dịch), bốn gói hiện có và vị trí zip.
- Khối checkpoint ở đầu `bench/workflows/build_pack/services.py` (giao thức 07) và khối của Main ở đầu `bench/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#001` (bench, phiên 001). NOTES ghi: P1-P9; phiên bản thư viện thật đã cài; kết quả Việc 5 (hash zip bốn gói, so sánh envit5); hạn chế.

## Bàn giao giữa làn

Không việc nào cần tệp ngoài `bench/**`. Nếu thấy engine từ chối một gói đúng hợp đồng (lỗi của `manage_packs`): **không sửa engine**, ghi NOTES "Cần từ Orchestrator" (`điểm | hiện trạng | cách xử lý | đề xuất`) kèm zip và đầu ra lỗi.

## Điểm dễ sai

- **Hash tính trên tệp nguồn thay vì tệp đã đặt vào gói** → gói lệch hash khi chép lỗi. Tính trên tệp trong thư mục tạm.
- `ZIP_DEFLATED` cho tệp mô hình 0,5 GB: chậm và có thể vượt `max_compression_ratio` của engine với tệp ít entropy. Dùng `ZIP_STORED` cho mô hình.
- Zip có mục thời gian theo đồng hồ → hai lần dựng khác hash; cố định thời điểm mục.
- Chuyển đổi envit5 bằng transformers 5.x **hỏng tokenizer** nếu không dùng shim (S-001 đã gặp). Không đổi sang bản chuyển đổi của cá nhân trên mạng (cấm 8).
- Tệp `decoder-epoch-12-avg-8.onnx` của Zipformer **không có** bản int8; encoder và joiner có. Quy tắc P3 xử lý được; đừng đòi cả ba int8.
- `tokens.txt` phải đi đúng với mô hình (không lấy của gói khác).
- Engine kiểm `size_bytes`/SHA-256 theo **byte thật đọc**, giới hạn `max_file_mb` 2048 và `max_total_uncompressed_mb` 4096 — Parakeet khoảng 0,65 GB vẫn trong giới hạn.
- Đường dẫn tiếng Việt hay có dấu cách: dùng `pathlib`, không ghép chuỗi.

## Dừng và báo khi

- Một trường `license` của bốn gói không có trong bản chụp S-001.
- `manage_packs` của engine từ chối một gói mà bạn cho là đúng hợp đồng (ghi NOTES, vẫn làm nốt phần khác).
- Cần thêm trường vào `pack_build_order` hay bất kỳ kiểu nào (ví dụ bảng đổi tên tệp do người dùng khai) — không làm.
- Cài `torch`/`transformers` không được theo quy ước 16 sau hai lần thử.

## Tiêu chí hoàn tất

1. `bench\.venv\Scripts\python -m pytest bench\tests -q` (không bật `models`): xanh **3 lần liên tiếp**, dán số thật. Test `engine` chạy trong bộ này (cần `engine\.venv` có sẵn).
2. Bốn dòng JSON của Việc 5 và bốn lần `import-pack` mã thoát 0, dán nguyên văn.
3. Sha256 zip `vad-silero` hai lần dựng trùng nhau; kết quả so sánh envit5 (hash hoặc 20 câu).
4. Phép cắn (ghi bảng): (1) tính hash trên tệp nguồn sai lệch có chủ đích (sửa một byte tệp tạm sau khi băm) → test P8 đỏ; (2) ghi tên mục bằng `\` → test P7 đỏ; (3) bỏ ràng buộc `languages` của gói `mt` → test P1 đỏ; (4) chọn `.int8.` khi `quantization='none'` → test P3 đỏ; (5) thêm khóa thừa vào manifest → test chéo engine đỏ. Mỗi lần: đỏ, khôi phục, xanh.
5. `rg "\"vi\"|\"en\"|envit5|zipformer|parakeet" bench\workflows`: rỗng (tên chỉ được có trong `bench/orders/` và test).
6. `bench\.venv\Scripts\python -c "import sys; import main"` từ `bench\` không làm `torch` có trong `sys.modules` (torch chỉ nạp trong tiến trình chuyển đổi).
7. `git status --short` chỉ hiện `bench/` (và không có zip hay mô hình nào trong kho).

## Báo cáo

Kết luận một dòng; kết quả từng việc kèm lệnh và đầu ra dán nguyên văn; danh sách tệp tạo/sửa/xóa (trong kho và ngoài kho); bảng phép cắn; quyết định ngoài P1-P9; "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai: Orchestrator sẽ tự dựng lại gói, so hash zip và nhập vào engine trước khi chấp nhận.
