# E-026: engine nhận gói `punct`, onnxruntime và tokenizers, sự kiện mới của 2.6.0

Phiên 036, wave 71, làn E-026, 22/11/2026. Hợp đồng 2.6.0. Máy: Windows 11, Python 3.11, venv `engine\.venv`.
Phạm vi: chỉ `engine/**` và `results/engine/e026_*`. Không `git add/commit/push`, không `git worktree`, không ghi đè log.
**Chưa có ghép câu** (E-027): mô hình dấu câu chỉ được nạp, chưa được dùng.

## 1. Danh sách sửa

| Nơi | Thay đổi |
|---|---|
| `requirements.txt` | Thêm `onnxruntime==1.32.0`, `flatbuffers==25.12.19`, `packaging==26.3`, `protobuf==7.36.2`, `tokenizers==0.23.3` |
| `configs/shared_values.toml` | Đồng bộ 2.6.0: `pack_file_layouts.onnx_token_classifier`, `log_event_names` (`pack_load_failed`, `sentence_committed`, `punct_applied`) |
| `configs/engine.toml`, `main.py` | `sentence_assembly = false`, `sentence_assembly_env_var = "LT_SENTENCE_ASSEMBLY"`; `resolve_sentence_assembly()` trao cờ cho `TranslateLiveConfig` ở cả ba chỗ dựng |
| `manage_packs` | `KIND_PUNCT`, `kind_engine_types.punct`; ràng buộc `languages` không rỗng, `directions` rỗng, `commit_mode` null, `needs_punctuation` false; `PackRoute.punct_pack`; `pack_route_dict` luôn có khóa `punct_pack` |
| `translate_text` | `pack_load_failed` thay `pack_rejected`; `PACK_KINDS`/`ENGINE_TYPES` thêm giá trị mới |
| `recognize_speech` | `punct_pack` trong `recognition_begin`; adapter `OnnxPunctuator`; `_load_punct` (bộ nhớ đệm, `intra_op_num_threads` = `recommended_threads`); `pack_loaded` / `pack_load_failed`; 500 khi lỗi nạp không do gói hỏng; `punct_model_cache_max = 2` |
| `translate_live` | `sentence_assembly` (mặc định false); cờ tắt thì `punct_pack = null` (kể cả đường hiệu chuẩn); cờ bật thì chuyển `punct_pack` của route từng làn; `parse_pack_route` đòi khóa `punct_pack`; gói punct vào `session.pack_ids` |
| Test | 5 tệp mới (xem mục 5); cập nhật `tl_support`, `rs_support`, `mp_support`, test hợp đồng, test `translate_text` theo tên sự kiện mới |

**Luật chọn `punct_pack`** (khi có nhiều gói): gói `punct` dùng được có `source_lang` nằm trong `languages`, sắp theo `_order` chung của `manage_packs` (`min_tier` thấp hơn trước, rồi `pack_id`, rồi version cao hơn), lấy gói đầu. Không có hoặc bị loại (hỏng băm, engine cũ): `null`, **không** báo lỗi, vì gói punct là tùy chọn (khác vad/asr/mt thiếu thì 404/422).

**Gói punct không thêm ngôn ngữ phiên:** `get_language_support` chỉ lấy ngôn ngữ từ gói nhận dạng; test `test_punct_pack_never_adds_session_languages` và `test_store_with_only_vad_and_punct_has_no_languages`.

## 2. Thư viện đã cài

| Gói | Phiên bản |
|---|---|
| onnxruntime | 1.32.0 |
| tokenizers | 0.23.3 |
| flatbuffers | 25.12.19 |
| packaging | 26.3 |
| protobuf | 7.36.2 |

Cài theo quy ước 16 nhưng thêm `--no-deps` (xem mục 6, rủi ro 1). Dung lượng thêm vào `site-packages` đo bằng `du`: onnxruntime 55,1 MB + tokenizers 8,0 MB + flatbuffers 0,3 MB + protobuf (`google`) 2,9 MB + packaging 1,1 MB = **65,8 MB** (khớp 67,4 MB của E-025).

## 3. Bằng chứng venv không có `torch` và `huggingface_hub`

Kết quả chạy 22/11/2026:

```
importlib.metadata: distributions tên torch / huggingface_hub / huggingface-hub / hf-xet  ->  []
sau "import tokenizers, onnxruntime": 'torch' in sys.modules = False; 'huggingface_hub' in sys.modules = False
test_real_punct_pack.py::test_real_pack_loads_with_onnxruntime_and_tokenizers khẳng định hai điều trên sau khi nạp gói thật
```

## 4. Số test

Thu thập (`--collect-only`), trước = `git archive HEAD`, sau = cây làm việc:

| Thư mục | Trước | Sau |
|---|---|---|
| manage_packs | 217 | 232 |
| translate_text | 220 | 220 |
| recognize_speech | 116 | 134 |
| translate_live | 317 | 325 |
| contract | không đo được (bản `git archive` thiếu `.contracts`, 2 lỗi thu thập) | 117 |
| main | 140 | 154 |

Chạy sáu thư mục ×3 (`LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5`, `LT_MODELS_DIR=E:\LiveTranslate_models`, kể cả test mô hình thật), log `results/engine/e026_pytest_20261122_090424.log`:

| Lượt | Kết quả | Thời gian |
|---|---|---|
| 1 | 1174 passed, 8 skipped, 0 failed | 47:25 |
| 2 | 1174 passed, 8 skipped, 0 failed | 16:57 |
| 3 | 1174 passed, 8 skipped, 0 failed | 17:45 |

Sau khi cập nhật khối checkpoint (chỉ đổi chú thích) chạy lại nhanh các thư mục không cần mô hình: 915 passed, 8 skipped.

**Phép cắn** (bẻ mã, test phải đỏ, rồi hoàn lại mã):

| Phép cắn | Test đỏ |
|---|---|
| Bỏ luật loại trừ ngôn ngữ (đưa gói punct vào `speech_languages`) | `test_manage_packs_punct.py` (1 failed) |
| Gửi `punct_pack` khi cờ tắt | `test_translate_live_sentence_assembly.py` (1 failed) |
| Đổi lại tên sự kiện `pack_rejected` | `test_translate_text_load_errors.py` (1 failed) |
| `resolve_route` bỏ lọc `source_lang` của gói punct | `test_manage_packs_punct.py` (1 failed) |
| Bọc lỗi nạp punct thành `PackInvalid` (422) | `test_punct_pack.py` (1 failed) |

**Test gói thật** (`punct-horizon-small-1.0.0.zip` từ `LT_PACKS_DIR`, 3 test, 10,5 s): nhập qua `manage_packs`, route trả `punct_pack` (vi/en/ru/de), `OnnxPunctuator.load` nạp bằng onnxruntime + tokenizers, `begin_recognition` ghi `pack_loaded` cho `punct-horizon-small@1.0.0`.

## 5. Tệp test mới

`tests/manage_packs/test_manage_packs_punct.py` (15), `tests/recognize_speech/test_punct_pack.py` (15), `tests/recognize_speech/test_real_punct_pack.py` (3, đánh dấu `models`, bỏ qua khi `LT_PACKS_DIR` không có zip), `tests/translate_live/test_translate_live_sentence_assembly.py` (8), `tests/main/test_main_sentence_assembly.py` (14). Thêm 2 test vào `tests/contract/test_contract_config.py` (ghim 2.6.0 và bản sao `shared_values`).

## 6. Quyết định cần Orchestrator và rủi ro

1. **Khóa `punct=` ở `session_start` KHÔNG được ghi.** Plan mục 6 đòi `punct=<pack_id|none>` ở cuối detail, nhưng hợp đồng 2.6.0 (`data_schema.yaml`, chú thích `session.session_start`) không khai khóa này, và test hợp đồng khóa thứ tự khóa theo chú thích đó. Hợp đồng đứng trên plan (CLAUDE.md mục 3, điều cấm 3) nên tôi không thêm. Cần mở lại Điều khoản nếu muốn có. Ghi vào khối checkpoint của `translate_live`.
2. **Định dạng detail của `pack_load_failed`** hợp đồng không nêu. Dùng `<pack_id>@<version>;<tên lỗi>` theo bản nháp E-025. Thay đổi so với `pack_rejected` cũ: không còn `attempt=n/m` và nội dung lỗi.
3. **Rủi ro cho đóng gói / quy ước 16:** `tokenizers` 0.23.3 khai phụ thuộc `huggingface-hub`; `pip check` báo `tokenizers 0.23.3 requires huggingface-hub, which is not installed`. Tôi cài `--no-deps` nên engine chạy và `import tokenizers` không cần nó (đã kiểm). Nhưng lệnh quy ước 16 (`pip install -r requirements.txt`, không `--no-deps`) **sẽ kéo `huggingface_hub`** và chuỗi phụ thuộc của nó vào venv sạch. Phiên đóng gói / build venv phải dùng `--no-deps` cho tệp này hoặc Orchestrator chốt cách khác. Tôi chưa sửa `requirements.txt` ngoài dòng chú thích.

## 7. Chưa kiểm

- Không chạy toàn bộ bộ test engine, chỉ sáu thư mục bị ảnh hưởng; các thư mục khác (assess_machine, publish_subtitles, web, e2e...) chưa chạy lại sau thay đổi.
- 8 test bị bỏ qua mỗi lượt: chưa liệt kê lý do từng test.
- Chưa chạy: RAM và thời gian nạp mô hình dấu câu trong phiên thật nhiều làn; engine khi `sentence_assembly=1` với phiên thật (cờ bật chỉ kiểm bằng cổng giả và gói thật ở mức nạp, không có ghép câu).
- Hai `onnxruntime.dll` (của `sherpa-onnx-core` và wheel `onnxruntime`) trong gói PyInstaller: việc của đóng gói; trong venv E-025 đã kiểm cả hai thứ tự import.
- Gói `punct` do `build_pack` (B-018) dựng ngoài `punct-horizon-small-1.0.0.zip`: chưa thử.
- Ngưỡng Bảng 7.2 không đo ở phiên này.
- Xuống dòng: `git ls-files --eol` cho các tệp đã sửa là `i/lf w/lf` (chỉ mục và cây làm việc đều LF), nên không có thay đổi xuống dòng hàng loạt; git chỉ cảnh báo "LF will be replaced by CRLF" do `text=auto`. `git diff --stat`: 29 tệp đã có, +323/−52, cộng 5 tệp test mới chưa theo dõi.
