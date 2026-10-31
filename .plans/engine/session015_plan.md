# Plan phiên 015 — engine (E-009f: dịch chạy được khi thư mục dữ liệu có dấu)

Mã trong roadmap: E-009f · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** audit P-001a (`audit_packaging_p001a.md`, F1); `results/packaging/p001a_report.md` mục "Phát hiện"; tài liệu 03 Bảng 6.1 số 2 (tài khoản có dấu); hợp đồng 1.2.0 (**không đổi**); `CLAUDE.md` quy ước 2, 5, 11; điều cấm 3, 7, 11.

## Bối cảnh và phạm vi

`translate_text/adapters.py` (`Ct2Translator.load`) gọi `sentencepiece.SentencePieceProcessor(model_file=<đường dẫn>)`. Trên Windows, `sentencepiece 0.2.2` không mở được đường dẫn có ký tự không ASCII, nên khi `data_root` nằm dưới đường dẫn có dấu (mặc định `%LOCALAPPDATA%\LiveTranslate` của tài khoản tên có dấu) **mọi phiên dịch hỏng** với `ERR_PACK_INVALID`. Phiên này sửa đúng chỗ đó và **chứng minh cả chuỗi** (VAD, nhận dạng, dịch) chạy được dưới đường dẫn có dấu.

Song song: **S-005** (`scripts/log_tools/`) và **S-006** (`scripts/survey/s006_*`). Không làn nào đọc hay sửa tệp của làn khác.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave13.toml`, làn `E-009f`. **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009f_*`. Làn này là chủ mọi tệp dùng chung của engine.
- Luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng. Nhắc lại: pytest chỉ trên `engine/tests` (L2); không `pip` (không cần thư viện mới); không dọn cả kho (L4).

## Ràng buộc

- **Điều kiện chặn (chủ dự án yêu cầu 31/10):** **không** sửa gì liên quan tới bộ nhớ: `model_cache_max`, cách nạp/trả mô hình, số mô hình giữ trong bộ nhớ. Việc đó chờ số đo bộ nhớ thật của chủ dự án và sẽ là phiên riêng (E-009g). Thấy vấn đề bộ nhớ thì chỉ ghi vào báo cáo.
- Không đổi hợp đồng, bố cục gói (`pack_file_layouts`), ngưỡng, `data_root` mặc định. Không thêm thư viện. Không vá vòng kiểu đường dẫn ngắn 8.3 hay chép mô hình sang thư mục tạm ASCII.
- **Phối hợp CPU với S-006:** chạy e2e mô hình thật (Việc 3) **trước** khi chủ dự án cho S-006 chạy bước nặng; xong e2e thì báo chủ dự án một dòng "E-009f: E2E XONG".
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2l.
2. Skill WCA `SKILL.md`, `04`, `06`, `07`.
3. `engine/workflows/translate_text/` (khối checkpoint, `adapters.py`, `services.py`, test hiện có); `engine/workflows/recognize_speech/adapters.py` (cách sherpa-onnx nạp mô hình); `results/packaging/p001a_report.md` mục "Phát hiện".

## Việc 1 — Nạp SentencePiece bằng bytes

`Ct2Translator.load`: đọc mỗi tệp `.model` bằng Python (`open(path, "rb")`) rồi `SentencePieceProcessor(model_proto=<bytes>)`. Không truyền đường dẫn cho `sentencepiece` nữa. Đọc lỗi (`OSError`) hoặc thư viện từ chối nội dung → `PackInvalid` với thông điệp cùng kiểu hiện có (tên vai trò, tên lớp lỗi; không đường dẫn đầy đủ). `ctranslate2.Translator(pack.files_dir, ...)` giữ nguyên (P-001a: nạp được thư mục có dấu); Việc 3 kiểm lại.

Test (mỗi test khóa một ý; `sentencepiece` giả ghi lại đối số):
1. Hàm tạo nhận `model_proto` đúng bằng nội dung tệp; **không** có `model_file`.
2. Tệp không đọc được → `PackInvalid`, không ném lỗi thô, thông điệp không chứa đường dẫn đầy đủ.
3. Thư viện ném khi nhận nội dung hỏng → `PackInvalid`.
4. (Chỉ Windows, mô hình thật, `-m models`, `LT_PACKS_DIR`/`LT_MODELS_DIR`) chép gói `mt-envit5` vào thư mục tạm **có dấu và dấu cách** (ví dụ `Thư mục thử nghiệm có dấu`), nạp, dịch một câu mỗi chiều → bản dịch khác rỗng.

Phép cắn (mỗi phép một test đỏ): (1) trở lại `model_file=`; (2) truyền đường dẫn (chuỗi) vào `model_proto`; (3) nuốt lỗi đọc tệp rồi trả bộ dịch rỗng.

## Việc 2 — Rà mọi chỗ thư viện native mở đường dẫn

Liệt kê (grep) mọi chỗ engine đưa đường dẫn cho thư viện native: sherpa-onnx (VAD, Zipformer, Parakeet), CTranslate2, soxr/sounddevice nếu có, và bất kỳ chỗ nào khác. Ghi bảng: chỗ gọi, thư viện, đã kiểm ở Việc 3 chưa. Chỉ sửa `sentencepiece`; chỗ khác nếu Việc 3 cho thấy hỏng → **dừng và báo** (không vá vòng).

## Việc 3 — Chứng minh cả chuỗi dưới đường dẫn có dấu

Test e2e mới (chỉ Windows, `-m e2e`, mô hình thật): `data_root` dưới thư mục tạm **có dấu và dấu cách**; `import-pack` bốn gói; `replay` vi→en và en→vi trên đoạn thử đã dùng ở e2e hiện có → mã 0, số câu chốt và số câu dịch khớp, `chunks_dropped = 0`. Đây là phép kiểm Bảng 6.1 số 2 ở mức engine (cài đặt thật thuộc P-001/P-002).

## Điểm dễ sai

1. Tên tham số là `model_proto` (bytes), không phải `model_file`. Kiểm bằng test giả **và** test mô hình thật trên Windows.
2. Thư mục tạm phải có **cả** dấu tiếng Việt **và** dấu cách; tạo trong `tmp_path` của pytest để không để lại rác.
3. Không đổi `data_root` mặc định hay bố cục gói. Không sửa bộ nhớ (điều kiện chặn).
4. Test Windows-only dùng `skipif(sys.platform != "win32")` để bộ test vẫn chạy được trên Linux (bài học E-009e F1).

## Dừng và báo khi

- Một thư viện native khác `sentencepiece` cũng hỏng dưới đường dẫn có dấu.
- Cần đổi hợp đồng, bố cục gói, hoặc thêm thư viện.
- Test cũ đỏ vì thay đổi này (không sửa test cho qua).
- Phát hiện vấn đề bộ nhớ: **ghi vào báo cáo, không sửa**.

## Tiêu chí hoàn tất

1. Cả bộ test engine xanh 3 lần liên tiếp trên Windows; dán số. E2E mô hình thật xanh (kể cả test mới của Việc 3); dán số.
2. Ba phép cắn đều làm test đỏ.
3. Bảng rà Việc 2 trong báo cáo.
4. `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml check`: phần của làn chỉ trong `engine/**`, `results/engine/e009f_*`.

## Ghi chú bàn giao

Khối checkpoint `translate_text/adapters.py` (và tệp test mới), `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#015`. `engine/README_dev.md`: một dòng về đường dẫn có dấu (đã sửa gì, kiểm thế nào).

## Báo cáo

Kết luận một dòng; tệp tạo/sửa/xóa; lệnh và kết quả thật; phép cắn; bảng Việc 2; "Cần Orchestrator biết"; điều chưa kiểm (cài đặt thật bằng tài khoản có dấu thuộc P-001/P-002).
