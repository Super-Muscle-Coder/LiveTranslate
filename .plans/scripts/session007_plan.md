# Plan phiên 007 — scripts/survey (S-002: khảo sát phần 2 — chất lượng mô hình trên dữ liệu thật)

Mã trong roadmap: S-002 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức; **chỉ mở khi D-1a đã thu xong, `build-manifest` xong và Orchestrator đã kiểm hình dạng dữ liệu** · Căn cứ: tài liệu 02 mục 4.3-4.6, Bảng 4.2, 4.4; tài liệu 03 Phần 4, 5.3-5.4, 5.7, 7.1; kế hoạch D-1 mục 11 (một người nói, chia theo câu, các bộ thử khó); audit S-001 và S-001b (cách đo đã dùng, mô hình đã tải, kết quả tốc độ); plan B-003 S3 (cùng quy tắc chuẩn hóa chữ).

## Bối cảnh và phạm vi

S-001/S-001b đo **tốc độ** của các mô hình bằng âm thanh mẫu của nhà phát hành (không kết luận chất lượng). S-002 đo **chất lượng** trên dữ liệu thật D-1a, **chỉ phần `selection`**, để Orchestrator và chủ dự án chốt mô hình mặc định (O-3, Cổng 0b) theo quy tắc 7.1. Script độc lập với engine và bench (mô hình chạy trực tiếp qua thư viện như S-001), vì có ứng viên không phải loại mô hình của engine (PhoWhisper chạy bằng CTranslate2 Whisper).

| Khâu | Ứng viên (đã có trên đĩa từ S-001) | Chỉ số chính |
|---|---|---|
| Nhận dạng tiếng Việt | Zipformer-vi int8 (mặc định); PhoWhisper-small CT2 int8 (thay thế, Bảng 4.2) | WER (theo tiếng), kèm CER |
| Nhận dạng tiếng Anh | Parakeet TDT 0.6B v2 int8 (mặc định); Moonshine tiny, base EN int8 (gói nhẹ, Bảng 4.2) | WER |
| Dịch vi→en, en→vi | envit5 CT2 int8 (mặc định, bản do B-001 chuyển đổi trong gói `mt-envit5`); OPUS-MT vi-en, en-vi CT2 int8 (thay thế) | COMET (wmt22-comet-da), kèm chrF++ |
| Dấu câu (tài liệu 02 mục 4.5) | envit5 vi→en trên ba dạng câu nguồn: chữ đúng có dấu câu; chữ đúng qua quy tắc dấu câu của engine; chữ đúng bỏ hết dấu câu | chrF++ (ngưỡng thêm mô hình dấu câu: kém ≥ 3 điểm) |

Ngoài phạm vi: tốc độ (đã có ở S-001b; không cần máy yên ở phiên này), người chấm (O-4), thuật ngữ qua bộ thuật ngữ (cần chuỗi xử lý: bench), phần `test` (chỉ dùng một lần ở O-4).

## Phạm vi ghi

- **Được ghi:** `scripts/survey/s002_*.py`, `scripts/survey/README_s002.md`, `scripts/survey/requirements-survey.txt` (thêm thư viện, không gỡ), `results/survey/s002_*` (tệp **mới**; không sửa tệp đo cũ — điều cấm 10).
- **Ngoài kho:** tải `Unbabel/wmt22-comet-da` (và `xlm-roberta-large` nó kéo theo) về `E:\LiveTranslate_models\comet\` **nếu B-003 chưa tải** (ghi commit); đọc `E:\LiveTranslateData\datasets\` (chỉ đọc, không chép âm thanh ra chỗ khác).
- **Chỉ đọc:** mọi thứ khác, kể cả các tệp S-001 trong `scripts/survey/` (dùng lại bằng `import`, không sửa — như S-001b).

## Ràng buộc

- **Phần `test` không bao giờ được nạp.** Script lọc `split == 'selection'` ngay khi đọc manifest và từ chối chạy nếu tham số yêu cầu `test`; mỗi dòng kết quả ghi `split: "selection"`; báo cáo ghi số đoạn bị bỏ vì là `test`. (Tài liệu 03 mục 4.2; bài học cấp dự án.)
- Không gửi âm thanh hay chữ ra ngoài máy (điều cấm 12). Không ghi âm thanh ra đĩa ngoài thư mục tạm (đổi tần số trong bộ nhớ là đủ).
- Mọi báo cáo ghi: **một người nói**; bộ thử khó là "chịu lỗi", báo riêng, không gộp vào điểm chọn; ngọng/cà lăm là **mô phỏng**.
- `sherpa-onnx`: `model_type=""` cho mô hình transducer (bài học E-004: mặc định `'transducer'` làm Parakeet hủy tiến trình). Moonshine dùng `from_moonshine` như S-001.
- Chuẩn hóa chữ cho WER/CER **giống hệt** quy tắc S3 của plan B-003 (NFC, viết thường, vị trí dấu thanh kiểu mới cho `oa`/`oe`/`uy`, số nguyên 0-999 999 đọc thành chữ theo ngôn ngữ với `ngàn`→`nghìn`, `lẻ`→`linh`, `nhăm`→`lăm`, bỏ dấu câu Unicode `P*` trừ dấu nháy trong từ tiếng Anh, gộp khoảng trắng); test của script dùng **cùng bộ ví dụ** như B-003 (Việc 4 của plan đó). Nếu B-003 đã xong khi phiên chạy: đối chiếu kết quả chuẩn hóa trên 50 câu tham chiếu với bench (chạy hàm của bench trong tiến trình con của `bench\.venv`, không import chéo) và ghi số câu khác nhau (phải là 0).
- Greedy cho mọi mô hình dịch và nhận dạng (như mặc định của engine).
- Không dùng NLLB-200, Zipformer-vi 30M, moonshine-base-vi (điều cấm 5) — không có trên đĩa và không tải.

## Việc 0 — Đọc tài liệu

`CLAUDE.md` (mục 4, 5, 6, 9); `scripts/survey/README_survey.md`, `README_s001b.md`; `results/survey/s001_report.md`, `s001b_report.md`; `.docs/LiveTranslate_03_QuyTrinh.md` Phần 4, 5.3-5.4, 5.7, 7.1, 9; `.docs/LiveTranslate_02_KyThuat.md` mục 4.3-4.6; `.plans/owner/d001_data_collection.md` mục 11; `.plans/bench/session003_plan.md` S3 và Việc 4; `.plans/engine/session004_plan.md` R10 (quy tắc dấu câu của engine — chép quy tắc, không import engine); hợp đồng `data_schema.yaml` kiểu `dataset_manifest`, `dataset_clip`.

## Việc cần làm

### Việc 1 — Môi trường và dữ liệu

- Thêm `sacrebleu`, `unbabel-comet` vào `scripts\survey\.venv` (quy ước 16, ghim vào `requirements-survey.txt`). Xung đột với torch/transformers có sẵn → dừng và báo.
- Đọc manifest các bộ: `ds-clean` (chính), `ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron` (chịu lỗi); chỉ đoạn `selection`. In bảng số đoạn theo bộ × ngôn ngữ × phần (dán vào báo cáo). Bộ nào chưa có thì ghi "chưa có" và làm tiếp.

### Việc 2 — Nhận dạng

- Mỗi đoạn: đọc WAV, đổi về 16 kHz (`soxr`), giải mã **cả đoạn một lần** (chế độ chốt câu; không mô phỏng chữ tạm), greedy. Mỗi mô hình một tiến trình con (như S-001), `num_threads` = 2, không giới hạn nhân (chất lượng không phụ thuộc số nhân; ghi rõ).
- Ghi `results/survey/s002_asr.jsonl`: mỗi dòng một đoạn × mô hình (`dataset_id`, `clip_id`, `language`, `split`, `model`, `hypothesis`, `reference`, `ref_words`, `errors`, `ref_chars`, `char_errors`, `decode_seconds`, phiên bản thư viện, `recorded_at`). Chữ tham chiếu và giả thuyết **được** ghi ở đây: kịch bản là hư cấu và đã nằm trong kho (`.plans/owner/d001_script.jsonl`), chủ dự án đã duyệt; chỉ có câu phần `selection`.
- Tiếng Việt cho PhoWhisper: dùng `whisper_logmel.py` và cách gọi `bench_asr.py` của S-001; đoạn > 30 s thì cắt theo cửa sổ 30 s (ghi số đoạn bị cắt; D-1a câu ngắn nên kỳ vọng 0).

### Việc 3 — Dịch

- Nguồn: `reference_text` (chữ đúng) của đoạn có `reference_translation`; đích so với `reference_translation`. envit5 lấy từ gói `mt-envit5` của B-001 (giải nén vào thư mục tạm, đọc `ct2_options.json` như engine: tiền tố theo chiều, `"</s>"`, cắt tiền tố đầu ra); OPUS-MT từ `E:\LiveTranslate_models\opus_mt_*_ct2_int8` (tiền tố rỗng).
- chrF++ câu và corpus (`sacrebleu`, `word_order=2`); COMET đoạn (`src` = chữ nguồn, `mt`, `ref`), **chỉ CPU**.
- Ba dạng câu nguồn cho envit5 vi→en (mục 4.5 tài liệu 02): (a) chữ đúng nguyên dạng; (b) chữ đúng bỏ dấu câu, viết thường rồi qua quy tắc R10 của engine (viết hoa chữ đầu, thêm `.`); (c) chữ đúng bỏ hết dấu câu, viết thường. Thêm `en→vi` (a)/(c) để tham khảo.
- Ghi `results/survey/s002_mt.jsonl` (mỗi dòng đoạn × mô hình × chiều × dạng nguồn).

### Việc 4 — Tổng hợp và so sánh

- WER/CER gộp (tổng lỗi/tổng từ) theo bộ × ngôn ngữ × mô hình; chrF++ corpus, COMET trung bình theo bộ × chiều × mô hình.
- So sánh từng cặp (mặc định − thay thế) trên `ds-clean` bằng **bootstrap ghép cặp** 1000 vòng, `seed` cố định, lấy mẫu lại đoạn (một người nói nên không cần phân tầng — ghi rõ); khoảng tin cậy 95% của hiệu số WER (nhận dạng) và COMET, chrF++ (dịch); và của hiệu chrF++ giữa dạng (a) và (b), (a) và (c) (dấu câu).
- Bảng "chịu lỗi": cùng chỉ số trên từng bộ thử khó, không so sánh thống kê (40 câu/bộ ít), chỉ để mô tả.
- `results/survey/s002_report.md` (tiếng Việt): bảng theo cột Bảng 9.1 tài liệu 03 (chất lượng có khoảng tin cậy; tốc độ và bộ nhớ trích từ S-001b, ghi nguồn), bảng dấu câu, bảng chịu lỗi, và **áp quy tắc 7.1 bước 3-5** cho từng khâu dưới dạng đề xuất (bước 1-2 — giấy phép, ngưỡng — để Orchestrator/chủ dự án). Dòng cảnh báo đầu báo cáo: một người nói; chỉ phần `selection`; số đoạn; ngọng/cà lăm là mô phỏng.

### Việc 5 — Test và bàn giao

- `scripts/survey/tests/test_s002_*.py`: chuẩn hóa (bộ ví dụ của B-003), WER gộp, bootstrap ghép cặp (hai bên giống hệt → khoảng chứa 0, tâm 0; cùng `seed` cùng kết quả), lọc `test` (manifest giả có đoạn `test` → không bao giờ được nạp), cắt tiền tố envit5. Chạy bằng `scripts\survey\.venv\Scripts\python -m pytest scripts\survey\tests -q`, xanh 3 lần.
- `README_s002.md`: thứ tự lệnh, thời gian ước tính, đầu ra. Khối checkpoint ở đầu `s002_main.py`; `last_updated_by: coding-agent@<ngày từ đồng hồ>#007`.

## Dừng và báo khi

- Dữ liệu D-1a chưa có hoặc manifest không qua `bench validate-dataset` (nếu bench đã có) / sai hình dạng.
- `unbabel-comet` không cài được.
- Một mô hình nạp lỗi (ghi `load_failed`, làm tiếp mô hình khác; dừng nếu là mô hình mặc định).

## Tiêu chí hoàn tất

1. Test xanh 3 lần, dán số thật.
2. Bảng số đoạn (Việc 1) và xác nhận 0 đoạn `test` được nạp (đếm trong nhật ký chạy).
3. `s002_asr.jsonl`, `s002_mt.jsonl`, `s002_report.md` có đủ ô; bảng so sánh có khoảng tin cậy.
4. Phép cắn: (1) bỏ lọc `test` → test lọc đỏ; (2) WER trung bình câu → đỏ; (3) bootstrap không ghép cặp → đỏ; (4) bỏ thống nhất dấu thanh → đỏ.
5. `git status --short`: chỉ `scripts/survey/` và `results/survey/s002_*` (mới).

## Báo cáo

Kết luận một dòng; bảng chính (WER, COMET, chrF++ với khoảng tin cậy; dấu câu); đề xuất bước 3-5; lệnh và đầu ra; danh sách tệp; phép cắn; điều chưa kiểm. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại một phần (ít nhất WER của hai mô hình tiếng Việt và COMET của hai mô hình dịch trên `ds-clean`).

## Bổ sung 25/10/2026 (Orchestrator, sau khi D-1a thu bộ chính)

**Dữ liệu đã có và đã kiểm hình dạng:**

| Bộ | Số đoạn | `selection` / `test` | Ghi chú |
|---|---|---|---|
| `ds-clean` | 200 | 120 / 80 | 17,49 phút. Mỗi ngôn ngữ 60 / 40. Thể loại cân bằng |
| `ds-terms` | 50 | 30 / 20 | Dẫn xuất từ `ds-clean` |
| `ds-calibration` | 2 | `none` | `vi-026`, `en-029`; bộ này của bench, không phải đoạn hiệu chuẩn của engine |

- Orchestrator đã chạy bộ kiểm `validate_dataset` của bench trên ba manifest: `ok`. Cảnh báo duy nhất là `W_SPEAKER_IN_BOTH_SPLITS`, đúng hợp đồng 1.1.0 vì một người nói và chia theo câu.
- Các bộ thử khó (`ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent`, `ds-mispron`) và `ds-silence` chủ dự án thu ngày 25-26/10. **Mở phiên khi các bộ đó đã có manifest.** Nếu đến lúc mở vẫn thiếu bộ nào thì ghi "chưa có" và làm tiếp như Việc 1.

**Điều kiện thu**, ghi nguyên vào dòng cảnh báo đầu báo cáo:
- micro trong laptop (`Microphone Array (Realtek)`, WASAPI/MME, 44,1 kHz mono 16 bit);
- người nói ngồi cách khoảng 30 cm; âm lượng thu của Windows 85%;
- phòng yên tĩnh;
- đỉnh khi nói bình thường khoảng -15 đến -9 dBFS.

Kết luận chỉ đúng cho **một giọng, một micro laptop**.

**Phạm vi ghi:** kiểm bằng `check_scope.py --lanes-file .plans\lanes\wave7.toml check` (làn S-002), thay cho tiêu chí 5. Tệp `results/` khác bị đổi là vi phạm. Đợt 7 chạy song song với U-003 (chỉ ghi `ui/**`).

## Bổ sung 30/10/2026 (Orchestrator, sau khi D-1a thu xong; thay mục "Phạm vi ghi" của bổ sung 25/10)

**Dữ liệu đã đủ.** Chủ dự án thu 25-28/10. Orchestrator đọc kết quả `bench validate-dataset` (`ok` cả 7 bộ mới; cảnh báo duy nhất là `W_SPEAKER_IN_BOTH_SPLITS`, đúng hợp đồng) và tự kiểm mức âm của `ds-quiet`, `ds-loud`.

| Bộ | Đoạn | `selection` / `test` | Ghi chú |
|---|---|---|---|
| `ds-clean` | 200 | 120 / 80 | Bộ chính, dùng để chọn |
| `ds-quiet` | 40 | 24 / 16 | Nói nhỏ **không đều**: 5/40 đoạn đỉnh ≤ -24 dBFS, 25 đoạn -24..-18, 10 đoạn trên -18 (tức gần mức bình thường). Ghi câu này vào báo cáo |
| `ds-slow` | 40 | 24 / 16 | 4,73 phút |
| `ds-fast` | 40 | 24 / 16 | 2,59 phút |
| `ds-loud` | 40 | 24 / 16 | Đỉnh trung vị -4,8 dBFS; 3 đoạn chạm trần 1-6 mẫu (không đáng kể) |
| `ds-disfluent` | 40 | 24 / 16 | Xem quy tắc từ đệm dưới |
| `ds-mispron` | 40 | 24 / 16 | Đáp án = câu kịch bản (40/40); người nói cố ý ngọng, sai âm, sai ngữ điệu |
| `ds-terms` | 50 | 30 / 20 | Dẫn xuất từ `ds-clean` |
| `ds-silence` | 3 | `none` | Im lặng và nhiễu, mỗi đoạn 60 s: `phong-yen-tinh`, `may-quat`, `ban-phim`; `expect_silence: true` |

Điều kiện thu như bổ sung 25/10 (một giọng, micro laptop Realtek, 30 cm, âm lượng thu 85%).

**Quy tắc từ đệm cho `ds-disfluent`** (mới, bắt buộc):
- Người nói chèn từ đệm vào tiếng nhưng **không** ghi vào đáp án (40/40 đáp án trùng kịch bản).
- Báo **hai** WER/CER cho bộ này: (1) như mọi bộ; (2) sau khi bỏ khỏi **bản nhận dạng** (không đụng đáp án) các từ đệm đứng riêng thành một từ sau chuẩn hóa:
  - tiếng Việt: `à`, `ừm`, `ừ`, `ờ`, `ơ`, `ừa`, `ạ`;
  - tiếng Anh: `uh`, `um`, `uhm`, `er`, `ah`, `hmm`.
- Danh sách nằm ở Configs của script, có test.
- Chỉ áp cho `ds-disfluent`, không áp cho bộ khác.

**`ds-silence` (mới, chỉ mô tả):** chạy mọi mô hình nhận dạng trên 3 đoạn (cả hai ngôn ngữ của mô hình). Báo số từ mô hình sinh ra trên mỗi đoạn (lý tưởng là 0) và vài chữ đầu đã chuẩn hóa. Không có WER.

**COMET:** bench (B-004) đã chạy COMET thật trên máy này, nên mô hình có sẵn ở `E:\LiveTranslate_models\comet\` (xem `bench/README_dev.md` mục COMET: `comet_model_dir` trong `bench/configs/bench.toml`). **Dùng lại, không tải lại.** Thiếu mới tải theo mục "Phạm vi ghi" gốc và ghi commit.

**Đối chiếu chuẩn hóa với bench** (B-003 đã xong): **bắt buộc**, không còn là "nếu". Chạy hàm chuẩn hóa của bench trong tiến trình con `bench\.venv\Scripts\python` (không import chéo) trên mọi câu tham chiếu `selection` của `ds-clean`. Số câu khác nhau phải bằng 0. Khác thì dừng và báo.

**Làn và phạm vi ghi:**
- Đợt 9, `.plans/lanes/wave9.toml`, làn S-002 (cùng `allow` như cũ).
- Kiểm bằng `check_scope.py --lanes-file .plans\lanes\wave9.toml check`.
- Chạy song song với E-009c (engine) và P-000 (đóng gói thử). **Chỉ mở sau khi phiên E-009c in `CỔNG YÊN LẶNG: XONG`.**
- Máy sẽ bận vì P-000 chạy cùng lúc: `decode_seconds` chỉ để tham khảo, ghi rõ "máy bận, không phải số đo tốc độ".
