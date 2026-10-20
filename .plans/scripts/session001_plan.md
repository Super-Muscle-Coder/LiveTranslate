# Plan phiên 001 — scripts (khảo sát mô hình, phần 1: tốc độ, bộ nhớ, giấy phép)

Mã trong roadmap: S-001 · Soạn: Orchestrator, 20/10/2026 · Trạng thái: chính thức (căn cứ: hợp đồng 1.0.0, roadmap 1.0)

## Bối cảnh và phạm vi

**Vì sao có phiên này.** Chặng 0 (tuần 1-2) cần khảo sát nhanh các mô hình mặc định và phương án thay thế bằng script đo riêng, không thuộc layer nào và không vào bộ cài (Bảng 2.1 tài liệu 03). Phiên này làm phần không cần dữ liệu thử thật: **tốc độ, bộ nhớ, thời gian nạp, khả năng chạy được trên Windows, và bản chụp văn bản giấy phép gốc.** Chất lượng (WER, chrF++, COMET) cần bộ dữ liệu thật của chủ dự án nên để phiên S-002.

**Không phụ thuộc hợp đồng.** Phiên này không viết code sản phẩm nên không dựa vào điều khoản nào của hợp đồng; nó chỉ cung cấp số đo để chốt mô hình mặc định (cổng chặng 0). Mọi thứ phiên này tạo ra nằm ngoài layer và ngoài bộ cài.

**Được ghi:**
- `scripts/survey/` (code, `requirements-survey.txt`, `README_survey.md`), kể cả venv riêng `scripts/survey/.venv/`.
- `results/survey/` (số đo thô JSONL, báo cáo, bản chụp giấy phép).
- Thư mục tải mô hình: `E:\LiveTranslate_models\` (**ngoài** kho mã; tạo nếu chưa có — hỏi người vận hành xác nhận đường dẫn và dung lượng trống, xem Việc 1).

**Không được ghi:** mọi thư mục khác, kể cả `engine/`, `Backend/`, `bench/`, `ui/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, và các tệp cũ trong `scripts/` (`requirements-all.txt`, `verify_env.py`). Không đụng Python toàn cục.

## Ràng buộc

Điều cấm của CLAUDE.md mục 6 áp dụng nguyên văn. Riêng phiên này:

- Chỉ dùng CPU. Không cài CUDA, không `device="cuda"`.
- Mọi lệnh `pip` chạy bằng Python của `scripts/survey/.venv`. Nếu `which python`/`where python` trong lệnh `pip` không trỏ vào venv đó, dừng.
- **Không có số đo nào được suy ra, ước lượng hay chép từ README mô hình.** Số nào ghi vào báo cáo phải có dòng JSONL tương ứng trong `results/survey/`.
- **Không tạo âm thanh giả** để thay dữ liệu thật. Âm thanh dùng đo tốc độ chỉ lấy từ (a) các tệp `test_wavs/` đi kèm gói mô hình do nhà phát hành cung cấp; (b) ghép các tệp đó lại cho đủ độ dài. Mọi số đo từ nguồn này ghi `"audio_source": "vendor_test_wavs"`, và báo cáo ghi rõ **không dùng để kết luận chất lượng**.
- Câu dùng đo tốc độ dịch: một danh sách ngắn (30 câu, mỗi ngôn ngữ) do agent tự viết, nội dung công việc chung, **không chứa thông tin thật**. Ghi `"text_source": "agent_written_speed_only"`. Không dùng cho chất lượng.
- Không tải mô hình ngoài danh sách ở Việc 2. Phát hiện ứng viên khác đáng đo thì ghi vào báo cáo mục "Đề xuất", không tự đo.
- Không gửi âm thanh hay chữ lên dịch vụ nào.
- Số nhân CPU giả lập (bằng `psutil.Process().cpu_affinity()`) chỉ là **giả lập**; mọi dòng kết quả mang trường `"core_limit_simulated": true` và số nhân.

## Việc 0 — Đọc tài liệu

Theo thứ tự:

1. `CLAUDE.md` (đủ 9 mục).
2. `.docs/LiveTranslate_02_KyThuat.md` (bản 1.1): mục 4.1-4.7 (lựa chọn từng khâu), 4.10 (gói), 5.1-5.2 (thư viện, venv), Phần 6 (giấy phép), Bảng 7.2 (ngưỡng).
3. `.docs/LiveTranslate_03_QuyTrinh.md` (bản 1.1): Phần 3 (máy thử), mục 5.2 và 5.6 (cách đo độ trễ, tài nguyên), mục 7.1 (quy tắc chọn), Bảng 9.1.
4. Plan này.

Phiên này **không** đọc skill WCA/iWCA vì không viết code sản phẩm, nhưng vẫn ghi checkpoint theo khuôn giao thức 07 (xem "Ghi chú bàn giao"). Đọc `.claude/skills/wca-implementation/07-checkpoint-protocol.md` để lấy khuôn.

Xác nhận với người vận hành: phiên bản hợp đồng hiện là `1.0.0` (`approved`); phiên này không phụ thuộc nó.

## Việc cần làm, theo thứ tự

### Việc 1 — Môi trường và thông tin máy

- Hỏi người vận hành (xem prompt mở đầu): mẫu CPU, RAM, số thanh RAM, chế độ năng lượng (cắm sạc hay pin), đường dẫn thư mục mô hình, dung lượng ổ trống, có proxy/chặn mạng không.
- Tạo `scripts/survey/.venv` bằng Python 3.11 (`py -3.11 -m venv scripts\survey\.venv`). Nếu máy không có 3.11, **dừng và báo**, không dùng bản khác.
- Tạo `scripts/survey/requirements-survey.txt` với phiên bản **ghim chính xác** sau khi cài thành công (`pip freeze`), gồm tối thiểu: `sherpa-onnx>=1.13.7`, `ctranslate2>=4.8.3`, `sentencepiece`, `numpy`, `soundfile`, `soxr`, `psutil`, `huggingface_hub`, `transformers`, `torch` (**bản CPU**, chỉ để chuyển đổi mô hình), `jiwer` (không dùng ở phiên này, để dành S-002).
- Viết `scripts/survey/env_report.py`: ghi một dòng JSONL vào `results/survey/s001_env.jsonl` gồm phiên bản Python và thư viện, CPU, RAM, số thanh RAM (WMI `Win32_PhysicalMemory`), phiên bản Windows, chế độ năng lượng, ngày giờ.
- **Xong khi:** `scripts\survey\.venv\Scripts\python scripts\survey\env_report.py` chạy được và `s001_env.jsonl` có dòng mới; `pip check` không báo xung đột.

### Việc 2 — Tải mô hình và ghim phiên bản

Danh sách **cần tải** (ID bên dưới là điểm khởi đầu; **agent phải xác minh từng ID bằng cách mở trang của nó, và ghi lại mã commit/revision thật**; ID nào không tồn tại thì dừng và báo, không tự thay):

| Khâu | Mục tiêu | Nguồn gợi ý | Ghi chú |
|---|---|---|---|
| VAD | Silero VAD (bản kèm sherpa-onnx) | Trang model VAD của sherpa-onnx (`silero_vad.onnx`) | Bản kèm sherpa-onnx |
| ASR vi (mặc định) | Zipformer tiếng Việt int8, ngày 20/04/2025 | Danh sách mô hình tiếng Việt của sherpa-onnx; tên dự kiến `sherpa-onnx-zipformer-vi-int8-2025-04-20` | **Chưa xác minh ID**. Phải tìm trong trang model chính thức của sherpa-onnx, không dùng bản chuyển đổi của cá nhân |
| ASR en (mặc định) | Parakeet TDT 0.6B v2 int8 | HF `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8` | ID này đã thấy tồn tại; vẫn ghi revision |
| ASR en (nhẹ, phương án thay) | Một mô hình tiếng Anh nhẹ do sherpa-onnx hỗ trợ: Parakeet 110M hoặc Moonshine streaming small (tài liệu 02, Bảng 4.2) | Danh sách mô hình tiếng Anh của sherpa-onnx | Chọn **một** ứng viên; ghi lý do chọn. **Chưa xác minh ID** |
| ASR vi (thay thế) | PhoWhisper-small (BSD-3-Clause) | HF `vinai/PhoWhisper-small` | Chạy qua `transformers` CPU hoặc CTranslate2 nếu chuyển được; chỉ đo tốc độ giải mã cuối câu. **Chưa xác minh ID** |
| MT (mặc định) | envit5-translation | HF `VietAI/envit5-translation` | Tồn tại. **Tự chuyển** sang CTranslate2 int8 bằng `ct2-transformers-converter`; không dùng bản chuyển sẵn của người khác |
| MT (thay thế) | OPUS-MT en-vi và vi-en | HF `Helsinki-NLP/opus-mt-en-vi`, `Helsinki-NLP/opus-mt-vi-en` | Tự chuyển sang CT2 int8. **Chưa xác minh ID** `vi-en` |

Cách làm:
- Tải về `E:\LiveTranslate_models\<tên>\`. Mô hình lấy từ Hugging Face thì ghim bằng mã commit đầy đủ (`snapshot_download(..., revision=<hash>)`), không dùng tên nhánh.
- Với mỗi mô hình, ghi `results/survey/s001_models.jsonl`: tên, nguồn, revision/commit, kích thước, SHA-256 của từng tệp mô hình, ngày tải.
- Với mô hình chuyển đổi, ghi thêm: lệnh chuyển đổi chính xác, phiên bản `ctranslate2` và `transformers` dùng, kích thước sau chuyển.
- **Xong khi:** `s001_models.jsonl` có một dòng cho mỗi mô hình đã tải; mỗi đường dẫn trong đó tồn tại; chạy lại script kiểm SHA-256 (`scripts/survey/verify_models.py`) báo 0 tệp lệch.

### Việc 3 — Đối chiếu giấy phép gốc

- Với **mỗi** thành phần ở Bảng 6.1 tài liệu 02 có vai trò "Mặc định" hoặc "Thay thế" mà phiên này đã tải (và sherpa-onnx, CTranslate2, Silero), tải **văn bản giấy phép gốc** từ kho/trang model của chính nhà phát hành (tệp `LICENSE` hoặc phần giấy phép của model card).
- Lưu vào `results/survey/licenses/<thành_phần>/<yyyy-mm-dd>/` : bản văn bản, URL, revision, ngày đối chiếu.
- Viết `results/survey/s001_license_check.md`: một bảng gồm thành phần, giấy phép ghi trong tài liệu 02, giấy phép đọc được từ văn bản gốc, **khớp / không khớp / không đọc được**, đường dẫn bản chụp.
- **Agent không kết luận pháp lý.** Chỉ ghi khớp hay không. Mọi mục "không khớp" hoặc "không đọc được" đưa lên đầu báo cáo.
- **Xong khi:** mỗi thành phần đã tải có một thư mục giấy phép không rỗng và một dòng trong bảng.

### Việc 4 — Phép đo tốc độ nhận dạng

Viết `scripts/survey/bench_asr.py` (tên là script khảo sát, không phải bench layer).

- Âm thanh: các tệp `test_wavs/` của gói; ghép thành đoạn 10 giây và 30 giây (ghép bằng script, ghi cách ghép). Mỗi mô hình ASR chạy trên đoạn cùng ngôn ngữ của nó.
- Cấu hình: số luồng 1, 2, 3, 4; giới hạn số nhân giả lập 4 và nguyên máy.
- Với mỗi cấu hình: bỏ 1 lượt đầu (làm nóng), chạy 10 lượt đo. Ghi từng lượt: `decode_seconds`, `audio_seconds`, `rtf = decode/audio`, bộ nhớ RSS đỉnh của tiến trình.
- Ghi thêm **thời gian nạp mô hình** lần đầu sau khi khởi động tiến trình (lạnh) và lần sau (ấm), mỗi loại ghi riêng. Nạp lạnh phải chạy trong tiến trình mới.
- Mỗi cấu hình chạy ở **tiến trình riêng** để RSS không lẫn nhau. Tiến trình đo **không được import `torch`** (kiểm bằng `"torch" in sys.modules` và ghi vào dòng kết quả).
- Mô phỏng chữ tạm: với Zipformer-vi và Parakeet, đo thêm thời gian giải mã lại trên cửa sổ tăng dần 1, 2, 4, 6, 8 giây (chính là việc `recognize_speech` sẽ làm) để biết nhịp cập nhật chữ tạm tối thiểu có thể đạt.
- Kết quả: `results/survey/s001_asr_speed.jsonl`.
- **Xong khi:** mỗi mô hình ASR đã tải có đủ dòng cho từng cấu hình; dòng nào lỗi nạp mô hình được ghi `status: "load_failed"` kèm thông điệp, không bị bỏ qua.

### Việc 5 — Phép đo tốc độ dịch

Viết `scripts/survey/bench_mt.py`.

- Dịch 30 câu mỗi chiều (vi-en và en-vi) bằng envit5-CT2-int8 và OPUS-MT-CT2-int8. envit5 cần tiền tố `en: ` / `vi: ` ở đầu vào và có thể lặp lại tiền tố ở đầu ra (cắt bỏ). Dùng `beam_size=1` (greedy).
- Số luồng 1, 2; giới hạn nhân giả lập 4 và nguyên máy. Bỏ 1 lượt, đo 10 lượt toàn bộ danh sách; ghi thời gian từng câu, token đầu ra, RSS đỉnh, thời gian nạp lạnh/ấm.
- Kết quả: `results/survey/s001_mt_speed.jsonl`.
- **Xong khi:** hai mô hình, hai chiều, mọi cấu hình đều có dữ liệu; câu nào dịch lỗi hoặc đầu ra rỗng được đếm và ghi.

### Việc 6 — Phép đo chạy đồng thời (rủi ro nghiêm trọng số 2)

Viết `scripts/survey/bench_concurrent.py`.

- Cùng một tiến trình, hai luồng: luồng ASR (Zipformer-vi, giải mã lại cửa sổ tăng dần liên tục trên đoạn 30 giây lặp lại) và luồng MT (envit5, dịch lần lượt từng câu trong danh sách, lặp lại), mỗi luồng số luồng CPU cố định: (2 ASR + 1 MT), (3 + 1), (3 + 2), (4 + 2). Chạy 60 giây mỗi cấu hình, với giới hạn nhân giả lập 4 và nguyên máy.
- Ghi: RTF ASR trung vị và p95, thời gian dịch một câu trung vị và p95, tổng CPU % của tiến trình (lấy mẫu mỗi giây, p95), RSS đỉnh. Đối chiếu từng cấu hình với phép đo riêng lẻ của Việc 4-5 để thấy mức suy giảm khi chạy chung.
- Kết quả: `results/survey/s001_concurrent.jsonl`.
- **Xong khi:** đủ 4 cấu hình × 2 mức giới hạn nhân, mỗi dòng có `torch_imported: false`.

### Việc 7 — Báo cáo

Viết `results/survey/s001_report.md` (tiếng Việt, thuật ngữ kỹ thuật tiếng Anh):

1. **Đầu báo cáo:** các mục giấy phép không khớp hoặc không đọc được; mô hình không nạp được; ID nào phải thay.
2. Môi trường đo (máy, chế độ năng lượng, giả lập hay nguyên máy).
3. Bảng tốc độ ASR, tốc độ MT, chạy đồng thời — mỗi ô: trung vị và p95, số lượt, **tên tệp JSONL và số dòng** làm căn cứ.
4. So với ngưỡng Bảng 7.2 tài liệu 02 **chỉ ở mức tốc độ** (ví dụ: RTF ASR < 1 có theo kịp không; thời gian dịch p95 ≤ 0,5 s). Ghi rõ đây là giả lập nếu giả lập.
5. Mục "Chưa kết luận được": những gì cần dữ liệu thật (toàn bộ chất lượng) hoặc máy thật.
6. Mục "Đề xuất": ứng viên khác phát hiện được, việc nên đưa vào S-002.
- **Không viết kết luận chọn mô hình.** Việc chọn thuộc Orchestrator theo quy tắc 7.1 sau khi có cả S-002.
- **Xong khi:** mọi con số trong báo cáo truy được tới một dòng JSONL; Orchestrator sẽ tự chạy lại để kiểm.

## Điểm dễ sai

| Bẫy | Nguồn |
|---|---|
| sherpa-onnx dưới 1.13.7 không nạp được mô hình khi đường dẫn có ký tự không phải ASCII; thử một lần với thư mục có dấu để xác nhận bản đã cài đã sửa | Tài liệu 02, mục 4.3 |
| Lần nạp đầu mô hình lớn chậm vì Windows Defender quét; phải tách "nạp lạnh" và "nạp ấm" | Tài liệu 02, mục 4.10 |
| `import torch` trong tiến trình đo làm sai RSS và đánh mất ý nghĩa phép đo; chuyển đổi mô hình chạy ở tiến trình **khác** tiến trình đo | Tài liệu 02, mục 5.2 |
| envit5: cần tiền tố `en: `/`vi: `; đầu ra có thể lặp tiền tố; dùng greedy vì beam làm lệch nghĩa | Tài liệu 02, mục 4.6 |
| Chạy 1 lượt rồi lấy số: lượt đầu chậm hơn các lượt sau; luôn bỏ lượt làm nóng và báo trung vị + p95 | Tài liệu 03, Bảng 3.2 |
| Máy đang cắm sạc hay chạy pin thay đổi tốc độ nhiều; ghi lại chế độ cho mỗi lần chạy | Tài liệu 03, Bảng 3.2 |
| Nhiệt độ: để máy nghỉ vài phút trước khi chạy một loạt; không chạy song song hai script đo | Tài liệu 03, Bảng 3.2 |
| Giới hạn nhân bằng `cpu_affinity` chỉ giới hạn lập lịch, không mô phỏng cache hay băng thông bộ nhớ của CPU yếu hơn; đây là giả lập | Tài liệu 03, mục 3 (đoạn sau Bảng 3.1) |
| Bản chuyển đổi CT2 của người khác (ví dụ trên HF) không được tin dùng; phải tự chuyển | Tài liệu 02, mục 4.6 |

## Dừng và báo khi

- Không có Python 3.11 hoặc không tạo được venv.
- Một ID mô hình không tồn tại, hoặc nhiều ứng viên cùng khớp tên và không chắc cái nào đúng.
- Văn bản giấy phép gốc khác với Bảng 6.1 tài liệu 02 (dừng làm tiếp mô hình đó, báo).
- Dung lượng ổ trống dưới 10 GB.
- Mô hình không nạp được sau hai lần thử với cách nạp theo tài liệu sherpa-onnx.
- Kết quả đo mâu thuẫn rõ rệt (ví dụ RTF lượt sau chậm hơn lượt đầu 3 lần) và không giải thích được trong 30 phút.
- Cần ghi ngoài phạm vi "Được ghi".
- Phát hiện cần sửa hợp đồng, CLAUDE.md hay tài liệu.

## Tiêu chí hoàn tất

Orchestrator sẽ tự chạy lại các lệnh bên dưới trên chính máy của chủ dự án. Mỗi phép đo chạy lại **ít nhất 3 lần** và so với số trong báo cáo (chênh lệch trung vị quá 15% thì phải giải thích).

- [ ] `pip check` trong venv: không xung đột. `requirements-survey.txt` ghim chính xác.
- [ ] `verify_models.py`: 0 tệp lệch SHA-256, mọi đường dẫn trong `s001_models.jsonl` tồn tại.
- [ ] `s001_license_check.md`: mỗi thành phần đã tải có bản chụp giấy phép không rỗng; mọi mục không khớp/không đọc được nằm ở đầu báo cáo.
- [ ] `s001_asr_speed.jsonl`, `s001_mt_speed.jsonl`, `s001_concurrent.jsonl` có đủ cấu hình đã nêu; mọi dòng có `torch_imported: false`, `core_limit_simulated`, `audio_source` hoặc `text_source`.
- [ ] `s001_report.md`: mọi con số truy được tới dòng JSONL; không có số nào không có nguồn.
- [ ] Không có tệp nào ngoài phạm vi "Được ghi" bị thay đổi (`git status` chỉ thấy `scripts/survey/` và `results/survey/`; `.venv` và thư mục mô hình bị bỏ qua nhờ `.gitignore` — nếu chưa bị bỏ qua thì báo, **không tự sửa `.gitignore`**).
- [ ] Khối checkpoint đã ghi theo "Ghi chú bàn giao".
- [ ] Không có bước nào dùng GPU hay bộ nhớ mạng trả phí.

## Ghi chú bàn giao

- Khối checkpoint theo khuôn giao thức 07, đặt ở đầu `scripts/survey/survey_main.py` (tệp điều phối: gọi tuần tự các script Việc 1-7). Vì khảo sát nằm ngoài WCA nên dùng: `workflow: survey`, `clause: none`, `component: main`. **Đây là sai lệch có chủ đích so với bảng giá trị mở rộng của giao thức 07**; Orchestrator chấp nhận riêng cho phiên khảo sát và sẽ ghi vào audit.
- `last_updated_by`: dạng `coding-agent@2026-10-20#<số phiên trong ngày>` (hỏi người vận hành số phiên). `last_updated_at`: lấy từ đồng hồ máy bằng lệnh (ví dụ `python -c "import datetime;print(datetime.datetime.now().astimezone().isoformat())"`), không tự ghi tay.
- EXPERIENCES chỉ gồm điều đã đúc kết từ vấn đề đã giải; UNSOLVED_PROBLEMS chỉ thêm lượt thử, không sửa lượt trước; EVIDENCE mỗi khẳng định một mục kèm lệnh kiểm; NOTES có `written_at`.
- Tạo `scripts/survey/README_survey.md` ngắn: cách dựng venv, thứ tự chạy, mỗi tệp đầu ra là gì.

## Báo cáo

Agent gửi lại đúng khuôn này (ngắn, không kể lại các bước):

1. **Kết luận một dòng:** làm được những việc nào trong 7 việc; việc nào chưa.
2. **Phát hiện đáng chú ý nhất** (tối đa 5 dòng): giấy phép lệch, mô hình không chạy, số đo bất ngờ.
3. **Bảng đối chiếu tiêu chí hoàn tất:** từng ô, kèm lệnh đã chạy và kết quả thật dán nguyên văn (không tóm tắt).
4. **Câu hỏi và điều chưa chắc.**
5. **Đường dẫn các tệp đã tạo.**
6. **Điều agent đã thử nhưng không thành công** (để Orchestrator đối chiếu với UNSOLVED_PROBLEMS).
