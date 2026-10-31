# Plan phiên 009 — scripts (S-006: đối chiếu WER tiếng Anh trên bộ thử công khai giọng bản ngữ)

Mã trong roadmap: S-006 · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** quyết định O-3 (`.plans/o3/decision.md` Phần 3 Q1, chủ dự án chọn (a) ngày 31/10): giữ ngưỡng WER tiếng Anh 12% (tài liệu 02 Bảng 7.2), ghi "chưa đạt" trên dữ liệu D-1a (Parakeet 14,2% [10,2; 18,4], một người Việt đọc tiếng Anh), thêm phép **đối chiếu phụ** trên bộ thử công khai giọng bản ngữ để tách lỗi do mô hình/chuỗi xử lý với lỗi do giọng. S-002 (`results/survey/s002_report.md`, audit `audit_scripts_session007.md`: Đạt). `CLAUDE.md` điều cấm 4, 8, 11.

## Bối cảnh và phạm vi

Phiên này **chỉ chẩn đoán**: không chọn mô hình, không đổi ngưỡng, không đổi cách chấm của bench. Hai câu hỏi:
1. Trên bộ thử công khai giọng bản ngữ, Parakeet chạy bằng **đúng cách của S-002** ra WER bao nhiêu? Gần số nhà phát hành công bố thì cách giải mã và chuẩn hóa của ta ổn, và 14,2% chủ yếu do giọng và điều kiện thu. Xa hơn nhiều thì nghi cách giải mã/chuẩn hóa.
2. Trên chính dữ liệu D-1a, phần lỗi do dạng rút gọn ("I'll" ↔ "I will") là bao nhiêu? (chẩn đoán cho lựa chọn (c) của O-3, **không** đổi cách chấm chính thức).

Song song: **E-009f** (`engine/**`) và **S-005** (`scripts/log_tools/**`). Không đọc hay sửa tệp của hai làn đó.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave13.toml`, làn `S-006`. **Được ghi:** `scripts/survey/s006_*.py`, `scripts/survey/tests/test_s006_*.py`, `scripts/survey/README_s006.md`, tệp **mới** `results/survey/s006_*` (kể cả thư mục `s006_license/`). `requirements-survey.txt` **chỉ đọc**.
- **Ngoài kho:** dữ liệu tải về ở `E:\LiveTranslateData\public\librispeech\` (không vào git; quy ước "dữ liệu thử không vào git").
- Luật L1-L9 của `.plans/lanes.md` mục 2. Không `pip` (thư viện cần đã có). Chạy bằng `scripts\survey\.venv\Scripts\python`.

## Ràng buộc

- **Điều kiện chặn (chủ dự án yêu cầu 31/10):** không mở rộng ngoài hai câu hỏi trên; không đo tốc độ hay bộ nhớ.
- **Nguồn dữ liệu duy nhất được phép (điều cấm 8):** LibriSpeech, OpenSLR SLR12, trang `https://www.openslr.org/12`, tệp `test-clean.tar.gz` (và `test-other.tar.gz` chỉ nếu Việc 3 còn thời gian), cùng `md5sum.txt` của chính trang đó. Giấy phép CC BY 4.0: lưu bản chụp trang giấy phép và trang SLR12 vào `results/survey/s006_license/` (như S-001). Không tải từ nguồn khác, không dùng bản chép của cá nhân.
- **Số công bố của nhà phát hành** (WER LibriSpeech test-clean của Parakeet TDT 0.6B v2) lấy từ **thẻ mô hình** chính thức, lưu bản chụp, ghi URL. Không trích từ trí nhớ.
- Không sửa ngưỡng, không sửa bench, không đổi chuẩn hóa chính thức S3. Chẩn đoán dạng rút gọn là **một số phụ**, ghi rõ là chẩn đoán.
- **Phối hợp CPU:** bước giải mã đầy đủ (Việc 3) chỉ chạy khi chủ dự án cho phép, vì E-009f chạy e2e mô hình thật cùng lúc sẽ tranh CPU. Trước bước đó in đúng một dòng `S-006: SẴN SÀNG CHẠY NẶNG` và chờ chủ dự án gõ `chạy`.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2l.
2. `.plans/o3/decision.md`; `results/survey/s002_report.md`; `scripts/survey/README_s002.md`.
3. `scripts/survey/s002_common.py` (`normalize_text`, WER gộp, bootstrap), `s002_asr.py` (cách nạp và giải mã Parakeet), `s002_check_norm.py`.

## Việc 1 — Tải và kiểm dữ liệu

`scripts/survey/s006_fetch.py`: tải `test-clean.tar.gz` và `md5sum.txt` từ OpenSLR SLR12; kiểm MD5 khớp dòng tương ứng trong `md5sum.txt`; giải nén vào `E:\LiveTranslateData\public\librispeech\`; đếm số câu và tổng thời lượng; ghi vào `results/survey/s006_data.json` (URL, MD5, số câu, số giờ, ngày tải). Lưu bản chụp giấy phép. Đọc FLAC bằng `soundfile==0.14.0` đã có trong `requirements-survey.txt` (Orchestrator kiểm 31/10): **không cần `pip`**. Nếu `soundfile` không đọc được FLAC trên máy này → dừng và báo.

## Việc 2 — Chẩn đoán dạng rút gọn trên D-1a (không giải mã lại)

Từ `results/survey/s002_asr.jsonl` sẵn có (dòng Parakeet, `ds-clean`, phần `selection`): tính lại WER gộp với **cùng** chuẩn hóa S3, rồi với một bước phụ mở rộng dạng rút gọn tiếng Anh áp **cả hai phía** (tham chiếu và giả thuyết; danh sách dạng rút gọn ghi đầy đủ trong mã). In: WER chính thức (phải khớp 14,2% của S-002), WER chẩn đoán, hiệu kèm khoảng tin cậy bootstrap ghép cặp (cùng cách S-002). Không dùng phần `test`.

## Việc 3 — Giải mã LibriSpeech test-clean (bước nặng)

`scripts/survey/s006_librispeech.py`: giải mã từng câu bằng Parakeet **đúng cấu hình S-002** (cùng gói/tệp mô hình, cùng số luồng, cả câu, không VAD); chấm WER gộp với chuẩn hóa S3 (và số chẩn đoán dạng rút gọn); bootstrap 95% theo câu. Ghi từng câu vào `results/survey/s006_asr.jsonl` (mã câu, số lỗi, số từ; **không** cần ghi chữ, nhưng được ghi vì đây là dữ liệu công khai, không phải giọng người trong dự án). Có thể tiếp tục khi bị ngắt (bỏ qua câu đã có).

**Quy tắc đọc kết quả, chốt trước khi chạy:**
- WER test-clean ≤ **3%** (và không quá 2 lần số công bố): cách giải mã/chuẩn hóa ổn; 14,2% trên D-1a chủ yếu do giọng và điều kiện thu.
- WER test-clean > 3%: nghi cách giải mã hoặc chuẩn hóa → **dừng và báo**, không thử sửa.

## Việc 4 — Báo cáo

`results/survey/s006_report.md`: cảnh báo đầu tệp (đây là chẩn đoán, không thay số D-1a; giọng bản ngữ đọc sách, khác tình huống dùng thật); bảng Việc 2; bảng Việc 3 (WER [95%], số câu, số giờ, số công bố kèm URL); kết luận theo đúng quy tắc chốt trước; giới hạn.

## Điểm dễ sai

1. Tham chiếu LibriSpeech viết hoa, không dấu câu; giả thuyết Parakeet có dấu câu và chữ hoa: chuẩn hóa S3 phải áp **cả hai phía** như S-002 (và `s002_check_norm.py` chứng minh S3 trùng bench).
2. Không trộn số chẩn đoán dạng rút gọn vào số chính thức.
3. Không dùng phần `test` của D-1a.
4. Bước nặng chờ lệnh `chạy` của chủ dự án.

## Dừng và báo khi

- MD5 không khớp, hoặc trang nguồn đòi đăng nhập / đổi giấy phép.
- Việc 2 không tái lập được 14,2% của S-002.
- WER test-clean > 3% (quy tắc chốt trước).
- Cần sửa bench, chuẩn hóa chính thức, ngưỡng, hoặc ghi ngoài vùng cho phép.

## Tiêu chí hoàn tất

1. Test `scripts/survey/tests/test_s006_*` xanh 3 lần (kiểm MD5, đọc FLAC, mở rộng dạng rút gọn đối xứng, tiếp tục khi bị ngắt); dán số.
2. `s006_data.json`, `s006_asr.jsonl`, `s006_report.md`, `s006_license/` có đủ.
3. `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml check`: phần của làn chỉ trong vùng cho phép.

## Ghi chú bàn giao

Khối checkpoint ở đầu `s006_*.py`, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#009`.

## Báo cáo

Kết luận một dòng; tệp tạo/sửa; lệnh và kết quả thật; bảng Việc 2, Việc 3; "Cần Orchestrator biết"; điều chưa kiểm.
