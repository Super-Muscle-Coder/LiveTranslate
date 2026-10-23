# Plan phiên 005 — engine (E-005: `translate_text` + `manage_glossary`)

Mã trong roadmap: E-005 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức; **rà lại sau audit B-001 và E-004** (nếu một trong hai đổi giả định ở đây, Orchestrator sửa plan trước khi mở phiên) · Căn cứ: hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0 (`pack_file_layouts.ct2_seq2seq`, kiểu `ct2_options`, luật định dạng `glossary_file`); tài liệu 02 mục 4.6, 4.7, Bảng 4.4; audit S-001b (R1-R6: dịch ≤ min(3, CPU logic − 1) luồng khi chạy cùng nhận dạng, không tắt chờ bận); `scripts/survey/bench_mt.py` (cách gọi CTranslate2 đã chạy thật); gói `mt-envit5` do B-001 tạo.

## Bối cảnh và phạm vi

Đợt 2, chạy **song song** với B-002 (bench: `validate_dataset` + `run_replay`). Hai workflow nghiệp vụ của engine:

1. **`manage_glossary`**: lưu và trả bộ thuật ngữ người dùng nhập cho từng chiều dịch (bảng hai cột, thay toàn bộ khi lưu). Ba điểm giao tiếp: `get_glossary_http`, `save_glossary`, `get_glossary_local`. Chưa có máy chủ HTTP (E-007): Router có đủ phương thức, chỉ được gọi trong test.
2. **`translate_text`**: dịch từng câu đã chốt qua một hoặc hai chặng (`hops`) mà `translate_live` giao: che thuật ngữ bằng ký hiệu giữ chỗ, ghép tiền tố theo `ct2_options`, dịch greedy bằng CTranslate2, cắt tiền tố, trả thuật ngữ; ký hiệu hỏng thì dịch lại không che và ghi nhật ký.

**Ngoài phạm vi phiên này (có lý do):** "tự chuyển sang gói dự phòng khi quá chậm" trong mô tả hợp đồng của `translate_text` — `translation_begin` **không mang** gói dự phòng nào, nên workflow không có dữ liệu để chuyển; chưa có gói OPUS-MT. Ghi NOTES "Cần từ Orchestrator"; xử lý cùng E-008 (`assess_machine`) bằng thay đổi mở rộng hợp đồng nếu cần. Cờ `user_settings.glossary_enabled` cũng chưa đi tới `translate_text` theo hợp đồng hiện tại (chỉ `export_diagnostics` dùng `user_settings`): phiên này **luôn áp dụng** bộ thuật ngữ; ghi NOTES "Cần từ Orchestrator".

## Làn và phạm vi ghi

- **Làn:** E-005 · **Làn song song:** B-002 (ghi `bench/**`; không đọc, không sửa).
- **Được ghi** (`allow`, chép từ `.plans/lanes/wave2.toml`): `engine/workflows/translate_text/**`, `engine/workflows/manage_glossary/**`, `engine/tests/translate_text/**`, `engine/tests/manage_glossary/**`, `engine/tests/contract/test_translate_text*.py`, `engine/tests/contract/test_manage_glossary*.py`, `engine/requirements.txt`, `engine/requirements-dev.txt`, và **riêng tệp** `engine/tests/capture_audio/test_capture_audio_mic.py` (Việc 6b).
- **Tệp dùng chung mà làn này là chủ:** `engine/requirements*.txt`, `pip` vào `engine\.venv`.
- **Chỉ đọc:** mọi phần khác của `engine/` (Main **không** ráp ở phiên này), `bench/`.
- **Ngoài kho, chỉ đọc:** `E:\LiveTranslate_models\packs\mt-envit5-1.0.0.zip` (gói B-001) và `E:\LiveTranslate_models\envit5_ct2_int8\` (bản chuyển đổi S-001, chỉ để đối chiếu).
- Luật L1-L9 của `.plans/lanes.md` mục 2.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 áp dụng đủ.
- Quy ước 5: không ghi cứng mã ngôn ngữ, tiền tố `en: `/`vi: `, tên mô hình. Tiền tố đến từ `ct2_options.json` của gói; tên tệp từ `pack_file_layouts`.
- Quy ước 6: `text` trong nhật ký là `null` khi `log_text=false`; tệp thuật ngữ của người dùng là **dữ liệu người dùng nhập**, được lưu (đó là chức năng), nhưng không bao giờ ghi vào nhật ký.
- Quy ước 3: hai workflow **không import nhau**. `translate_text` nhận một callable `glossary_lookup(direction: dict) -> (label, glossary_table)` do bên ráp nối trao (sẽ là `ManageGlossaryRouter.get_glossary_local`). Test tích hợp được phép ráp hai Router như Main sẽ làm.
- Greedy (`beam_size=1`), tài liệu 02 mục 4.6.

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill WCA: `SKILL.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md`.
3. Hợp đồng 1.1.0: `api_contract.yaml` (`manage_glossary`, `translate_text`, `translate_live.translate_sentence` phía gọi); `data_schema.yaml` (`glossary_entry`, `glossary_table`, `direction`, `translation_begin`, `translation_request`, `translation_end`, `translated_segment`, `route_hop`, `pack_runtime_info`, `session_tuning`, `ct2_options`, `shared_values.pack_file_layouts`, `log_event_names.mt`, luật gói trong `mandatory_rules`; mô tả workflow `manage_glossary`, `translate_text`).
4. `.docs/LiveTranslate_02_KyThuat.md` mục 4.6, 4.7.
5. Mã mẫu chỉ đọc: `engine/workflows/recognize_speech/` (khuôn đầu nhận và nạp mô hình có bộ đệm, sau E-004), `engine/workflows/manage_packs/` (ghi tệp nguyên tử), `scripts/survey/bench_mt.py`.
6. Khối checkpoint của E-004 và B-001 (phần NOTES) để biết phiên bản thư viện và hành vi đã đo.

## Việc cần làm, theo thứ tự

### Việc 1 — Thư viện

Cài `ctranslate2==4.8.3`, `sentencepiece==0.2.2` vào `engine\.venv` theo quy ước 16, ghim vào `requirements.txt` (giữ các ghim cũ). Kiểm `import ctranslate2, sentencepiece, sherpa_onnx, sounddevice, soxr, numpy` cùng lúc; nếu xung đột numpy thì dừng và báo. `pip freeze` không có `torch`.

### Việc 2 — Quyết định của plan

**Khuôn Routers** như các phiên trước (`(label, body)`, tên phương thức = khóa endpoint). `manage_glossary` có nhãn 400 ở `get_glossary_http` và `save_glossary` → trả `(400, ERR_VALIDATION)`; `get_glossary_local` không có 400 → `ValueError`. `translate_text` không có 400 → `ValueError` cho đầu vào sai hình dạng.

| # | Điểm | Quyết định |
|---|---|---|
| G1 | Lưu trữ | Một tệp JSON UTF-8 tại `glossary_file` (`environment_config`, `<data_root>\glossary.json`), nội dung `list[glossary_table]`, mỗi chiều tối đa một bảng. Ghi nguyên tử (tệp tạm cùng thư mục rồi `os.replace`). Tệp không có → mọi chiều rỗng. Tệp hỏng (JSON sai, hình dạng sai) → coi như rỗng, cảnh báo stderr một lần, **không ghi đè** cho tới lần `save_glossary` kế tiếp (như mô tả `manage_settings`) |
| G2 | `get_*` | Trả `glossary_table` của chiều được hỏi; chưa có → `entries: []`. `direction` sai hình dạng (thừa/thiếu khóa, mã không khớp `^[a-z]{2}$`) → 400 (HTTP) / `ValueError` (local) |
| G3 | `save_glossary` | Thay toàn bộ bảng của đúng chiều đó, giữ nguyên chiều khác; trả bảng đã lưu. Kiểm: đúng hình dạng; `source_term`, `target_term` sau khi bỏ khoảng trắng hai đầu không rỗng, dài ≤ `max_term_chars` (configs, 100); không trùng `source_term` (so sau `casefold`); số mục ≤ `max_entries` (configs, 500). Sai → 400. Lưu dạng đã bỏ khoảng trắng hai đầu. `entries: []` = xóa bảng của chiều đó. Chiều `source_lang == target_lang` được lưu bình thường (không dùng tới vì chế độ chỉ phụ đề không dịch) |
| T1 | `begin_translation` | Một phiên dịch một lúc → đang có thì 409. `hops` rỗng → `ValueError` (luật chế độ chỉ phụ đề: khi đó `translate_text` không được gọi). Mỗi chặng: `pack.kind == 'mt'`, `engine_type == 'ct2_seq2seq'` (khác → 422), `hop_direction` thuộc `pack.directions` (khác → 422), đủ tệp bắt buộc theo `pack_file_layouts` (thiếu → 422), `ct2_options.json` đúng hình dạng `ct2_options` (2 khóa, đúng kiểu, mẫu chỉ có `{source_lang}`/`{target_lang}`; sai → 422), hai chặng nối nhau (`hop[0].target == hop[1].source`, khác → `ValueError`). Nạp mô hình **đồng bộ**; ngoại lệ khi nạp → 422. Bộ thuật ngữ được chụp một lần ở đây (T5) — lưu thay đổi trong phiên không ảnh hưởng phiên đang chạy |
| T2 | Nạp mô hình | `ctranslate2.Translator(files_dir, device="cpu", compute_type="int8", intra_threads=tuning.mt_threads, inter_threads=1)`; `SentencePieceProcessor` cho `source.spm`, `target.spm`. Bộ đệm theo `(pack_id, version, files_dir, mt_threads)`, tối đa `model_cache_max` (configs, 2); hai chặng dùng chung một gói thì nạp một lần. Ghi `pack_loaded` (khâu `pack`) khi thật sự nạp |
| T3 | Dịch một chặng | `src = template(source_prefix) + text` (thay `{source_lang}`, `{target_lang}` bằng ngôn ngữ của **chặng**); `tokens = sp_src.encode(src, out_type=str) + ["</s>"]`; `translate_batch([tokens], beam_size=1, max_decoding_length=max_decoding_length)` (configs, 256); `out = sp_tgt.decode(hyp)`; cắt **một** tiền tố đầu khớp mẫu trong `strip_output_prefix_templates` (lặp tối đa `max_prefix_strips`, configs, 2); bỏ khoảng trắng hai đầu. Câu nguồn dài hơn `max_input_tokens` (configs, 400) sau tách từ → chia theo dấu câu kết thúc, rồi theo khoảng trắng, mỗi phần ≤ giới hạn, dịch từng phần, nối bằng một khoảng trắng |
| T4 | `translate_sentence` | Không có phiên dịch hoặc `session_id` khác → 409. `text` rỗng (sau bỏ khoảng trắng) → trả `text: ""` không gọi mô hình. Còn lại: che thuật ngữ (T5) → chặng 1 → (chặng 2) → kiểm ký hiệu (T6) → trả thuật ngữ → `translated_segment` (`target_lang` = đích của chặng cuối). Ngoại lệ của mô hình → `(500, ERR_INTERNAL)` (nhãn ngầm; `translate_live` sẽ phát `translation_failed`). Gọi đồng bộ trên luồng của bên gọi, có khóa (một câu một lúc) |
| T5 | Thuật ngữ áp dụng | **Đi thẳng** (một chặng): bộ mặc định của gói cho đúng chiều (nếu `glossary_file` khác null: đọc `list[glossary_table]` khi nạp; hình dạng sai → 422 ở `begin`) gộp với bộ của người dùng cho đúng chiều (gọi `glossary_lookup` một lần); trùng `source_term` (casefold) thì của người dùng thắng. **Qua trung gian** (hai chặng): chỉ bộ của người dùng cho **chiều tổng** (nguồn của chặng 1 → đích của chặng 2), che trước chặng 1 và trả sau chặng 2; bộ mặc định của hai gói (khác chiều tổng) không dùng. `glossary_lookup` trả nhãn khác 200 hoặc ném lỗi → coi như rỗng, cảnh báo stderr một lần |
| T6 | Che và trả | Tìm thuật ngữ trong câu không phân biệt hoa/thường (`casefold`, so trên chuỗi NFC), chỉ khớp trọn từ (ký tự trước và sau không phải chữ/số Unicode), thuật ngữ dài trước, không chồng lấn. Mỗi lần xuất hiện thay bằng ký hiệu thứ tự (mẫu ký hiệu là hằng trong configs, chọn ở Việc 4). Sau khi dịch: mỗi ký hiệu phải xuất hiện **đúng một lần**; thiếu, thừa, hoặc bị biến dạng → ghi `placeholder_broken` (khâu `mt`, `count` = số ký hiệu hỏng), **dịch lại câu gốc không che** và trả kết quả đó (không chèn thuật ngữ). Đủ thì thay từng ký hiệu bằng `target_term` |
| T7 | Nhật ký | `translate_done` (khâu `mt`, `session_id`, `segment_id`, `value_ms` = thời gian xử lý cả câu kể cả che/trả và dịch lại nếu có — đây là "thời gian dịch một câu" của tài liệu 03 mục 5.2, `count` = số chặng, `text` = bản dịch khi `log_text`, ngược lại `null`). Không ghi câu nguồn |
| T8 | `end_translation` | `session_id` không khớp → 404; khớp → 200, quên phiên (giữ mô hình trong bộ đệm). Gọi `translate_sentence` sau `end` → 409 |

### Việc 3 — Hai workflow (năm lớp mỗi workflow)

- `manage_glossary`: Configs (giới hạn G3), Entities, Adapters (đọc/ghi tệp nguyên tử), Services (G1-G3), Routers (ba endpoint).
- `translate_text`: Configs (T2-T6, mẫu ký hiệu), Entities (hình dạng; hàm thuần che/trả/kiểm ký hiệu, tách câu dài, thay mẫu tiền tố), Adapters (`Ct2Translator` bọc CTranslate2 + SentencePiece, nhập lười; đồng hồ), Services (T1-T8), Routers.

### Việc 4 — Chọn mẫu ký hiệu giữ chỗ (thực nghiệm, có số)

Mô hình có thể dịch, tách hay nuốt ký hiệu. Thử **bốn** mẫu trên gói `mt-envit5` thật, cả hai chiều: `<T{n}>`, `[{n}]`, `#{n}#`, `TERM{n}`.

- Câu thử: **30 câu do agent viết** mỗi chiều (đa thể loại, mỗi câu 1-3 ký hiệu, có câu ký hiệu đứng đầu/cuối/cạnh dấu câu). **Không** dùng câu hay thuật ngữ của `d001_script.jsonl` (đó là dữ liệu kiểm tra). Lưu câu thử trong `engine/tests/translate_text/placeholder_sentences.json` (dữ liệu test do agent viết, ghi rõ nguồn).
- Đo tỷ lệ câu mà mọi ký hiệu còn nguyên đúng một lần. Chọn mẫu cao nhất (hòa thì chọn mẫu ngắn hơn theo số token SentencePiece). Ghi bảng 4 mẫu × 2 chiều vào NOTES và đặt mẫu đã chọn vào configs.
- Đây là số để chọn thiết kế, không phải số đo chất lượng dịch; không kết luận gì về envit5.

### Việc 5 — Test

**Không cần mô hình** (adapter giả): G1-G3 đủ nhánh (kể cả tệp hỏng không bị ghi đè, ghi nguyên tử — giả lập lỗi giữa chừng không làm hỏng tệp cũ, trùng casefold, giới hạn); T1 từng trường hợp 422 và `ValueError`; T3 thay mẫu tiền tố theo **chặng** (hai chặng khác ngôn ngữ), cắt tiền tố, chia câu dài; T4 409/rỗng/500; T5 gộp và ưu tiên, trung gian chỉ dùng bảng chiều tổng, chụp một lần ở `begin`; T6 khớp trọn từ có dấu tiếng Việt (`"học máy"` không khớp trong `"học máyxyz"`), dài trước, ký hiệu hỏng → `placeholder_broken` + dịch lại không che (đếm số lần gọi mô hình), ký hiệu nhân đôi cũng là hỏng; T7 `text` null khi `log_text=false`; T8. Test hợp đồng hai tệp ở `engine/tests/contract/`.

**Có mô hình thật** (`@pytest.mark.models`, bỏ qua mặc định; bật bằng `LT_PACKS_DIR=E:\LiveTranslate_models\packs`): fixture giải nén `mt-envit5-1.0.0.zip` vào thư mục tạm (đọc manifest, dựng `pack_runtime_info`, `files_dir` = thư mục gốc gói). Khẳng định: dịch vi→en và en→vi 5 câu agent viết, đầu ra không rỗng, không bắt đầu bằng tiền tố `vi: `/`en: `, hai lần chạy cho cùng kết quả (greedy, tất định); một thuật ngữ người dùng (ví dụ `{"source_term": "học máy", "target_term": "machine learning"}`) xuất hiện đúng trong bản dịch; hai chặng giả lập trung gian (vi→en rồi en→vi bằng cùng gói) chạy được và chỉ nạp mô hình một lần; `translate_done.value_ms` có giá trị. Ghi vào NOTES thời gian dịch trung vị một câu (số tham khảo, không giới hạn nhân).

### Việc 6b — Sửa test chập chờn của `capture_audio` (F1, audit tích hợp đợt 1)

`engine/tests/capture_audio/test_capture_audio_mic.py::test_48k_blocks_are_resampled_to_exact_chunks` đỏ khoảng 1/3 số lần: test đẩy 40 khối liền vào hàng đợi 8 khối của cấu hình test, khối bị rơi (mã đúng, test sai). Sửa **chỉ test**: đẩy theo lô không quá `queue_max_blocks` và chờ hàng đợi xả trước lô sau (dùng `wait_for` có sẵn), rồi khẳng định **đúng 40** khối và `chunks_dropped == 0`. Không sửa `engine/workflows/capture_audio/**` và không nới thời hạn. Kiểm: chạy riêng test đó 30 lần liên tiếp, 30/30 xanh (dán số).

### Việc 6 — Ghi chú bàn giao

Khối checkpoint ở đầu `workflows/manage_glossary/services.py` và `workflows/translate_text/services.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#005`. NOTES: G1-G3, T1-T8, bảng Việc 4, phiên bản thư viện, "Cần từ làn khác" (Main ráp ở E-006: trao `glossary_file`, `event_log`, `glossary_lookup`, `pack_file_layouts`), "Cần từ Orchestrator" (gói dự phòng, `glossary_enabled`).

## Bàn giao giữa làn

Không việc nào cần tệp ngoài `allow`. Main ráp hai workflow thuộc E-006.

## Điểm dễ sai

- Tiền tố ghép theo ngôn ngữ của **phiên** thay vì của **chặng** → chặng hai của đường trung gian sai tiền tố.
- Quên `"</s>"` cuối chuỗi token → mô hình T5 dịch lặp hoặc dài bất thường (S-001 đã thêm).
- Khớp thuật ngữ bằng `str.replace` → khớp giữa từ, phá chữ có dấu.
- Kiểm ký hiệu chỉ "có mặt" mà không kiểm "đúng một lần".
- Ghi tệp thuật ngữ trực tiếp (không nguyên tử) → mất dữ liệu khi lỗi giữa chừng.
- Dùng câu của bộ dữ liệu thử D-1 cho Việc 4 → rò dữ liệu kiểm tra.

## Dừng và báo khi

- `ctranslate2`/`sentencepiece` không cài được, hoặc xung đột numpy với thư viện đã có.
- Gói `mt-envit5` của B-001 không có hoặc thiếu `ct2_options.json` (báo, không tự tạo gói).
- Cả bốn mẫu ký hiệu đều giữ được dưới 80% số câu ở một chiều (thiết kế che thuật ngữ cần xem lại).
- Cần trường hay mã lỗi không có trong hợp đồng.

## Tiêu chí hoàn tất

1. `engine\.venv\Scripts\python -m pytest engine\tests\translate_text engine\tests\manage_glossary engine\tests\contract\test_translate_text_contract.py engine\tests\contract\test_manage_glossary_contract.py -q`: xanh **3 lần liên tiếp**, dán số thật.
2. Test có mô hình (`set LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `-m models`): xanh, dán đầu ra (kể cả bản dịch 5 câu mỗi chiều).
3. Bảng Việc 4 (4 mẫu × 2 chiều, số câu giữ/30).
4. Phép cắn (bảng): (1) tiền tố theo ngôn ngữ phiên thay vì chặng → đỏ; (2) bỏ `"</s>"` → test adapter giả kiểm token cuối đỏ; (3) khớp thuật ngữ không xét trọn từ → đỏ; (4) kiểm ký hiệu "có mặt" thay vì "đúng một lần" → đỏ; (5) ghi tệp thuật ngữ không nguyên tử → đỏ; (6) cho bộ mặc định thắng bộ người dùng → đỏ; (7) ghi `text` khi `log_text=false` → đỏ.
5. `rg "workflows\.(translate_text|manage_glossary|manage_packs|recognize_speech|capture_audio|prepare_runtime)" engine\workflows\translate_text engine\workflows\manage_glossary` chỉ ra đúng không có import chéo; `rg "\"vi\"|\"en\"|envit5|en: |vi: " engine\workflows\translate_text engine\workflows\manage_glossary`: rỗng.
6. `pip freeze` có `ctranslate2==4.8.3`, `sentencepiece==0.2.2`, không `torch`; `git status --short` chỉ trong `allow`.

## Báo cáo

Kết luận một dòng; kết quả từng việc kèm lệnh và đầu ra dán nguyên văn; danh sách tệp tạo/sửa/xóa; bảng Việc 4; bảng phép cắn; quyết định ngoài G1-G3, T1-T8; "Cần từ làn khác", "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai.
