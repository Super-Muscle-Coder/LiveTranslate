# Plan phiên 005 — scripts (S-003: công cụ thu dữ liệu thử)

Mã trong roadmap: S-003 · Soạn: Orchestrator, 22/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: `.plans/owner/d001_data_collection.md` bản 1.0; hợp đồng `data_schema` 1.0.0 (kiểu `dataset_manifest`, `dataset_clip`, `term_reference`, `dataset_kind`, `formats.id`); tài liệu 03 Phần 4.

## Bối cảnh và phạm vi

Chủ dự án sắp thu bộ dữ liệu thử D-1a: khoảng 200 câu do 5 người đọc, cộng 5 đoạn im lặng/nhiễu. Làm tay bằng phần mềm ghi âm (cắt, đặt tên, ghi chữ tham chiếu) thì chậm và dễ sai. Phiên này viết **một công cụ dòng lệnh** giúp thu từng câu, nghe lại, ghi câu thực nói, và dựng `dataset_manifest.json` đúng hợp đồng.

Công cụ không thuộc layer nào của WCA, không vào bộ cài, không phải code sản phẩm. Nó **chạy song song** với phiên engine E-001 (khác thư mục, không đo hiệu năng): không đụng `engine/`, `bench/`, `ui/`.

**Được ghi:** chỉ `scripts/dataset_tools/` (mã, test, README, `requirements.txt`, venv `scripts/dataset_tools/.venv/`). **Không ghi:** mọi chỗ khác trong kho, kể cả `scripts/survey/` và `results/`. Âm thanh thật chỉ ghi vào thư mục dữ liệu ngoài kho do người dùng chỉ định.

## Thông tin đã chốt (không hỏi lại)

| Mục | Giá trị |
|---|---|
| Python | 3.11, venv riêng `scripts/dataset_tools/.venv` (tạo bằng `py -3.11 -m venv`) |
| Thư viện | `sounddevice`, `numpy` (chạy); `pytest`, `pyyaml` (test). Ghim chính xác phiên bản trong `requirements.txt` sau khi cài. Không thư viện nào khác; ghi WAV bằng module `wave` của Python |
| Tệp chạy | `scripts/dataset_tools/dt.py` (lệnh con, mục Việc) |
| Thư mục dữ liệu | Tham số `--data-root`, ví dụ `E:\LiveTranslateData`. **Từ chối** nếu đường dẫn (sau `resolve()`) nằm trong gốc kho (thư mục cha của `scripts/`) |
| Bố cục dữ liệu | `<data-root>/datasets/<dataset_id>/audio/<speaker_id>/<clip_id>.wav`, kèm `<clip_id>.json` (tệp kèm, mục Việc 4); `<data-root>/datasets/<dataset_id>/dataset_manifest.json` |
| Sổ phiếu đồng ý | `<data-root>/consent/consent_register.csv`, cột `speaker_id,consent_ref,signed_date,calibration_ok,withdrawn` (kế hoạch D-1 mục 4.2) |
| Mã | `clip_id` = `<sentence_id>-<speaker_id>` (ví dụ `vi-001-spk01`); mọi mã theo `formats.id` của hợp đồng: `a-z0-9._-`, 1-64 ký tự |
| Định dạng âm thanh | WAV PCM 16 bit, mono, **tần số gốc của thiết bị** (thường 48000 hoặc 44100); không lọc, không chuẩn hóa, không chuyển tần số |
| `consent_ref` trong manifest | `register:consent_register.csv` |
| `translation_target_lang` | `en` cho câu `vi`, `vi` cho câu `en`; `null` nếu không có bản dịch |

### Định dạng tệp kịch bản (đầu vào, do Orchestrator soạn ở O-5)

JSON Lines, mỗi dòng một câu:

```json
{"sentence_id": "vi-001", "language": "vi", "genre": "conversation", "text": "...", "reference_translation": "...", "translation_target_lang": "en", "terms": [{"term": "...", "acceptable_translations": ["...", "..."]}]}
```

`genre` ∈ `conversation`, `lecture`, `presentation`, `work`. `terms` có thể rỗng. `sentence_id` duy nhất, đúng `formats.id`.

## Ràng buộc

- Không tạo, không tải, không tổng hợp âm thanh giọng nói để làm dữ liệu. Mảng số giả (im lặng, sóng sin) **chỉ** được dùng trong test đơn vị cho phần đọc/ghi WAV, ghi vào thư mục tạm của pytest, không bao giờ vào thư mục dữ liệu.
- Không gửi âm thanh hay chữ ra mạng. Không dùng dịch vụ nhận dạng nào để tự điền chữ tham chiếu.
- Không ghi âm thanh vào trong kho mã; không sửa `.gitignore`.
- Không cài vào Python toàn cục. Không dùng GPU.
- Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `bench/`, `ui/`, `scripts/survey/`, `results/`.
- Không `git add`, `git commit`, `git push`.
- Phiên khác (E-001) đang chạy song song trong `engine/`: không đọc hay sửa tệp của nó; không chạy lệnh dọn dẹp trên cả kho (ví dụ xóa `__pycache__` toàn kho).

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md`.
2. Tệp này.
3. `.plans/owner/d001_data_collection.md` (toàn bộ; công cụ phục vụ đúng quy trình này).
4. `.contracts/data_schema.yaml`: `formats`, kiểu `dataset_kind`, `term_reference`, `dataset_clip`, `dataset_manifest` (Clause A, khoảng dòng 228-252).
5. `.docs/LiveTranslate_03_QuyTrinh.md` Phần 4.

## Việc cần làm, theo thứ tự

### Việc 1 — Khung, venv, kiểm kịch bản

Tạo venv, cài thư viện, ghim `requirements.txt`. Lệnh `dt.py check-script --script <tệp>`: kiểm từng dòng đúng định dạng kịch bản (trường đủ, không thừa, kiểu đúng, `sentence_id` duy nhất và đúng `formats.id`, `language` ∈ {`vi`,`en`}, `genre` hợp lệ, `translation_target_lang` khớp quy tắc). In một dòng JSON tóm tắt `{ok, sentences, by_language, by_genre, terms, issues:[...]}`; mã thoát 0 nếu `ok`.

Kèm `scripts/dataset_tools/examples/script_example.jsonl`: 6 câu hư cấu (3 vi, 3 en, có 2 thuật ngữ) để test và để chủ dự án thử công cụ.

**Xong khi:** `check-script` chạy trên ví dụ ra `ok: true`; trên tệp lỗi cố ý (test) ra từng `issue` đúng dòng.

### Việc 2 — Chia câu cho người nói

`dt.py assign --script <tệp> --speakers spk01,spk02,... --seed <số> --out <assignment.csv>`: mỗi câu đúng một người nói; mỗi người nhận số câu mỗi ngôn ngữ chênh nhau tối đa 1; thể loại và câu có thuật ngữ trải đều giữa người nói (chia vòng theo từng nhóm ngôn ngữ × thể loại sau khi xáo bằng `seed`). Cùng `seed` cho cùng kết quả. CSV: `speaker_id,sentence_id`.

**Xong khi:** test kiểm: phủ đủ, không trùng, chênh lệch ≤ 1, tái lập theo seed.

### Việc 3 — Thiết bị và thu thử

- `dt.py devices`: liệt kê thiết bị thu (chỉ số, tên, API, tần số mặc định, số kênh vào).
- `dt.py level-check [--device N] --seconds 5`: thu vào bộ nhớ (không ghi đĩa), in đỉnh (dBFS), RMS (dBFS), tỷ lệ mẫu vỡ; cảnh báo "quá nhỏ" nếu đỉnh < `-30 dBFS`, "vỡ tiếng" nếu > 0,1% mẫu chạm ±32767. Ngưỡng nằm trong `scripts/dataset_tools/config.toml` có tên.

### Việc 4 — Thu theo kịch bản (lệnh chính)

`dt.py record --data-root <dir> --dataset-id <id> --speaker <spk> --script <tệp> --assignment <csv> [--device N]`

1. Kiểm `--data-root` ngoài kho; kiểm người nói có trong sổ phiếu đồng ý với `withdrawn=no`, nếu không: dừng, in lý do, mã thoát khác 0, **không mở micro**.
2. Chạy level-check 5 giây; hỏi tiếp tục.
3. Lần lượt các câu được giao cho người nói, **bỏ qua câu đã có tệp kèm `status: ok`** (chạy tiếp được sau khi dừng).
4. Mỗi câu: hiện số thứ tự, thể loại, câu (chữ to, rõ), thuật ngữ in đậm nếu có. `Enter` bắt đầu thu → `Enter` dừng (giữ thêm 0,3 giây sau phím, tham số có tên). Sau đó: `n` nghe lại, `r` thu lại, `k` chấp nhận, `e` sửa chữ (gõ câu thực đã nói), `s` bỏ qua câu, `q` thoát.
5. Chấp nhận: ghi WAV và tệp kèm `<clip_id>.json`:
   `{clip_id, sentence_id, speaker_id, language, genre, script_text, spoken_text, text_edited, reference_translation, translation_target_lang, terms, device_name, sample_rate_hz, duration_ms, peak_dbfs, retakes, recorded_at, status}`. `spoken_text` = câu kịch bản nếu không sửa. Nếu chữ đã sửa và câu có bản dịch tham chiếu: ghi `translation_needs_review: true` để chủ dự án sửa bản dịch sau.
6. Ghi tệp tạm rồi đổi tên (không để WAV dở khi bị ngắt). Cảnh báo ngay nếu câu vừa thu quá nhỏ hoặc vỡ.

Giao diện là console chữ thường, chạy được trong Windows Terminal; không dùng thư viện giao diện.

### Việc 5 — Thu im lặng và nhiễu

`dt.py record-noise --data-root <dir> --dataset-id <id> --label <nhãn> --seconds 60 [--device N]`: đếm ngược 3 giây, thu đủ số giây (hiện giây còn lại), ghi WAV và tệp kèm (`expect_silence: true`, `speaker_id: "none"`, `language` theo `--language`, mặc định `vi`). Nhãn đúng `formats.id`.

### Việc 6 — Dựng manifest

`dt.py build-manifest --data-root <dir> --dataset-id <id> --kind <dataset_kind> [--test-speakers spk02,spk05] [--clip-ids ...]`:

- Đọc các tệp kèm `status: ok`, tính lại `duration_ms` từ WAV, dựng `dataset_manifest` **đúng từng trường** của hợp đồng (không trường thừa, không thiếu): `dataset_clip` lấy `reference_text` = `spoken_text`, `split` = `test` cho người nói trong `--test-speakers`, `selection` cho người còn lại, `none` cho `silence_noise` và `calibration`; `mic_label` = `null`; `audio_file` là đường dẫn tương đối dùng `/`.
- `--kind terminology`: chỉ các đoạn có `terms` khác rỗng. `--kind calibration --clip-ids a,b`: tạo bộ mới, chép hai WAV, chỉ nhận người có `calibration_ok=yes`.
- Báo lỗi (không ghi manifest) nếu: thiếu WAV, WAV không đọc được, người nói đã rút lui, mã sai định dạng, có `translation_needs_review: true` chưa xử lý (cờ `--allow-pending-review` để vẫn dựng nhưng in cảnh báo).
- In một dòng JSON tóm tắt `{dataset_id, kind, clips, speakers, by_split, total_minutes, warnings}`.

### Việc 7 — README cho chủ dự án

`scripts/dataset_tools/README.md` bằng tiếng Việt, theo đúng trình tự kế hoạch D-1 mục 5-6: cài venv, kiểm micro, thu một người, thu nhiễu, dựng manifest, sao lưu. Mỗi bước một lệnh dán được (Windows cmd), kèm cách xử lý lỗi thường gặp (micro không có quyền, quên phiếu đồng ý, thu nhầm người). Nhắc chạy trong **Windows Terminal**, không bôi đen chữ trong cửa sổ khi đang thu (chế độ QuickEdit của console cũ làm treo chương trình).

## Điểm dễ sai

| Bẫy | Cách tránh |
|---|---|
| Thiết bị không hỗ trợ tần số đặt cứng (WASAPI chế độ chia sẻ) | Luôn mở theo tần số mặc định của thiết bị; ghi tần số vào tệp kèm |
| Callback của `sounddevice` làm việc nặng → mất mẫu | Callback chỉ chép khối vào hàng đợi; báo nếu `status.input_overflow` |
| Đường dẫn có dấu tiếng Việt hoặc khoảng trắng | Dùng `pathlib`, mở tệp UTF-8; test với thư mục tạm có tên tiếng Việt |
| Bị ngắt giữa chừng để lại WAV dở | Ghi `.part` rồi `os.replace` |
| Manifest thừa trường nội bộ (`genre`, `peak_dbfs`...) | Dựng từ danh sách khóa của hợp đồng; test so khóa với `data_schema.yaml` |
| Ghi âm thanh vào trong kho | Kiểm `--data-root` ngoài kho ở mọi lệnh ghi |

## Dừng và báo khi

- Kiểu `dataset_clip`/`dataset_manifest` trong hợp đồng có vẻ thiếu trường cần thiết (ví dụ cần lưu tần số mẫu): **không thêm trường**, ghi vào báo cáo.
- Không cài được `sounddevice` hoặc không mở được micro nào trên máy.
- Cần ghi ra ngoài `scripts/dataset_tools/` (trừ thư mục dữ liệu do người dùng chỉ định).

## Tiêu chí hoàn tất

- [ ] `scripts\dataset_tools\.venv\Scripts\python -m pytest scripts\dataset_tools\tests -q` qua hết, chạy 3 lần liên tiếp đều qua; dán kết quả cả 3 lần.
- [ ] Test có: kiểm kịch bản (đúng và sai), chia câu (phủ, chênh, tái lập), mã đúng `formats.id`, chặn thư mục trong kho, chặn người không có phiếu và người đã rút lui (micro không được mở — dùng giả lập thiết bị), ghi/đọc WAV qua `.part`, tiếp tục sau khi dừng (bỏ qua câu đã có), manifest có **đúng** tập khóa của `dataset_clip` và `dataset_manifest` đọc từ `.contracts/data_schema.yaml` (pyyaml), `terminology` lọc đúng, `calibration` từ chối người không đồng ý.
- [ ] Chạy thật `dt.py devices` và `dt.py level-check --seconds 3` trên máy (không ghi đĩa); dán kết quả.
- [ ] Chạy thật trọn quy trình với `examples/script_example.jsonl` vào **thư mục tạm ngoài kho** (ví dụ `%TEMP%\dt_smoke`): tạo sổ phiếu thử, thu 2 câu bằng micro (tiếng phòng là đủ; không cần đọc), dựng manifest, rồi **xóa thư mục tạm**. Dán dòng JSON tóm tắt của `build-manifest`.
- [ ] `git status --short` chỉ thấy tệp mới trong `scripts/dataset_tools/` (không thấy `.venv/`, không thấy `.wav`).
- [ ] README đủ các bước của kế hoạch D-1 mục 5-6.
- [ ] Khối checkpoint (giao thức 07) ở đầu `scripts/dataset_tools/dt.py`, `workflow: dataset_tools`, `clause: none`, `component: main`, thời điểm lấy từ đồng hồ máy bằng lệnh.

## Ghi chú bàn giao

Khối checkpoint ở đầu `dt.py`: EXPERIENCES chỉ gồm điều đúc kết từ vấn đề đã giải; UNSOLVED_PROBLEMS ghi lượt thử; EVIDENCE mỗi khẳng định kèm lệnh kiểm; NOTES ghi lệnh chạy cho chủ dự án và giới hạn đã biết. `last_updated_by: coding-agent@<ngày từ đồng hồ>#005`.

Thời gian dự kiến: 1,5-2,5 giờ; không cần máy yên.

## Báo cáo

Ngắn, không kể lại các bước:

1. **Kết luận một dòng.**
2. **Điều chủ dự án cần biết trước khi thu** (tối đa 5 dòng: thiết bị nào nên chọn, tần số ghi thực tế, hạn chế).
3. **Bảng đối chiếu tiêu chí hoàn tất**, mỗi ô kèm lệnh đã chạy và kết quả thật dán nguyên văn.
4. **Câu hỏi và điều chưa chắc.**
5. **Đường dẫn các tệp đã tạo.**
6. **Điều đã thử nhưng không thành công.**
