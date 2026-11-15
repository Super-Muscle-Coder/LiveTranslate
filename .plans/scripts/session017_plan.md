# Plan phiên 017 — scripts, TRÊN MÁY (S-017: đo ứng viên ASR tiếng Anh và ngưỡng chốt câu cho giọng Việt)

Mã: S-017 (v4, nhóm A) · Soạn: Orchestrator, 15/11/2026 · Bản 1.0 · Hợp đồng **2.2.0** (không đổi) · Làn S-017 (`.plans/lanes/wave43.toml`), **một mình** · Ước 4-6 giờ (phần lớn tải và chạy không cần người) · Windows, chỉ CPU.
**Điều kiện mở:** `git status --short` trống; snapshot wave43; máy yên cho các lần đo thời gian; có mạng để tải mô hình. Đọc trước: `CLAUDE.md` (4, 5, 6, 9), `.plans/v4_scope.md` (mục 2-3), `.plans/v4/research/asr_ru_survey_v4.md` (phần tiếng Anh), `scripts/survey/README_s002.md` và `scripts/survey/bench_asr.py` (mẫu đo ASR của S-001/S-002), `engine/workflows/recognize_speech/configs.toml` (VAD: `vad_threshold`, `vad_min_silence_ms = 450`), `.plans/v3/m1_audio_results.md`.

## Mục tiêu
Đo bằng **một phương pháp giống nhau** các ứng viên ASR tiếng Anh và các mức ngưỡng im lặng chốt câu trên giọng Việt, để Orchestrator khóa ngưỡng nhóm A. Đây là sàng lọc: không tích hợp engine, không dựng gói, không đổi hợp đồng, không diễn giải.

## Ứng viên (theo thứ tự; dừng khi hết khung giờ)
| # | Mô hình | Tệp phát hành sherpa-onnx (kiểm tên thật trước khi tải; sai tên thì dừng và báo, không đoán) | Kiểu đọc trong sherpa-onnx |
|---|---|---|---|
| E0 | Parakeet TDT 0.6B v2 int8 (nền, **đã có** `E:\LiveTranslate_models\parakeet_tdt_0.6b_v2_int8`) | — | offline transducer (nemo_transducer) |
| E1 | Parakeet Unified EN 0.6B int8 | `sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming` | offline transducer |
| E2 | Parakeet TDT 0.6B v3 int8 | `sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8` | offline transducer |
| E3 | Moonshine v2 base-en | `sherpa-onnx-moonshine-base-en-quantized-2026-02-27` | moonshine (đã đo v1 ở S-001/S-002) |

Nguồn tải: bản phát hành `asr-models` của k2-fsa/sherpa-onnx trên GitHub. Ghi URL, kích thước, SHA-256 từng tệp, và **giấy phép chép từ tệp/thẻ đi kèm** (dự án phi thương mại: ghi lại, không duyệt). Giấy phép NVIDIA ghi khác nhau giữa nguồn: ghi cả hai nếu thấy. Không mô hình nào khác.

## Phạm vi ghi
- **Ghi:** `scripts/asr_survey/**` (thư mục mới) và `results/survey/s017_*`. Trọng số ở `E:\LiveTranslate_models\<tên>\` (ngoài kho, không bao giờ `git add`).
- **Môi trường:** venv `scripts\survey` (đã có `sherpa_onnx 1.13.8`, `jiwer`, `soundfile`, `soxr`, `psutil`, `numpy`). Thiếu thư viện → dừng và báo. Không `pip install`.

## Dữ liệu (chỉ đọc, chỉ phần phát triển)
- `E:\LiveTranslateData\datasets\v3dev-t1` … `v3dev-t4`: các đoạn `language = "en"` (mỗi đoạn là một lượt nhiều câu, có `reference_text`, `terms`).
- Phần `split = "selection"` của các bộ D-1a `ds-*` tiếng Anh (như S-002).
- **Cấm** `v3test-t5`, `v3test-t6` (bộ kiểm tra v3 đã dùng) và mọi phần `split = "test"`: script phải từ chối nạp chúng (có test).

## Việc
0. **Môi trường và đĩa:** CPU, số nhân, RAM, Python, phiên bản thư viện, đĩa trống vào `results/survey/s017_env.txt`.
1. **Tải** E1-E3, SHA-256 từng tệp, ghi `results/survey/s017_models.jsonl` (tên, URL, kích thước, SHA-256, giấy phép). Tải hỏng một mô hình → ghi lý do, làm tiếp mô hình sau.
2. **Runner** `scripts/asr_survey/asr_runner.py` (+ `asr_config.toml`, mọi con số có tên): đọc âm thanh 16 kHz mono; cắt bằng **Silero VAD của sherpa-onnx** (cùng tệp `E:\LiveTranslate_models\silero_vad`, `threshold = 0.5` như engine); giải mã từng đoạn bằng recognizer offline, `num_threads = 1` (như engine, `asr_threads = 1`), giải mã greedy; ghép chữ các đoạn của một lượt rồi so với `reference_text`.
   - Chuẩn hóa chữ cho WER: dùng **đúng** hàm chuẩn hóa của bench (đọc `bench/workflows/score_run/`, không sửa) hoặc của S-002 nếu S-002 đã đối chiếu với bench; ghi rõ dùng hàm nào.
   - Mỗi đoạn VAD ghi: `decode_ms` (đồng hồ đơn điệu), thời lượng đoạn, mốc kết thúc lời (theo VAD) để ước **độ trễ chốt câu ≈ ngưỡng im lặng + decode_ms**.
   - Bộ nhớ: **đỉnh working set (MB)** của tiến trình sau khi nạp mô hình và sau lần chạy; thời gian nạp.
   - Mỗi mô hình chạy trong tiến trình con riêng (như `bench_asr.py`), không import `torch` (ghi cờ).
3. **Ma trận đo:**
   - **Mô hình:** E0-E3 với `vad_min_silence_ms = 450` (bằng engine).
   - **Ngưỡng im lặng:** với E0 và mô hình có WER tốt nhất trong E1-E3, thêm các mức `250, 350, 450, 600, 800` ms.
   - Mỗi cấu hình 3 lần lặp, bỏ lần đầu khi tính thời gian. Máy yên.
   - Khung giờ: một cấu hình ước hơn 30 phút (từ 5 đoạn đầu) → dừng cấu hình đó, ghi "quá chậm".
4. **Chỉ số mỗi cấu hình** (`results/survey/s017_summary.csv`): mô hình, ngưỡng im lặng, WER, CER (tổng lỗi chia tổng từ/ký tự toàn bộ), WER theo từng bộ (t1-t4, từng `ds-*`), thuật ngữ đúng / tổng (dạng thuật ngữ tiếng Anh có trong chữ nhận dạng; nếu `terms` của đoạn chỉ có dạng tiếng Việt thì ghi "không áp dụng", không tự suy), số đoạn VAD mỗi lượt và **tỉ lệ đoạn ngắn hơn 1,0 s** (chỉ báo cắt đôi câu), decode_ms trung vị / p95, độ trễ chốt câu ước trung vị / p95, RTF, đỉnh RAM, thời gian nạp. **Không xếp hạng, không kết luận.**
5. **Thử nhỏ hotwords** (chỉ trên E0 và mô hình WER tốt nhất, `vad_min_silence_ms = 450`): `decoding_method = modified_beam_search`, danh sách hotwords là dạng tiếng Anh của các thuật ngữ trong `terms` của bộ phát triển. Ghi WER, thuật ngữ đúng, decode_ms, và **số đoạn ra chữ rỗng hoặc chữ lạ một từ** (lỗi đã báo trên Windows). Mô hình không nạp được hotwords → ghi lỗi nguyên văn, không sửa.
6. **Nhận nhầm ngôn ngữ (E2, Parakeet v3):** đếm số đoạn có chữ không phải Latin hoặc rõ ràng không phải tiếng Anh (kiểm bằng bảng chữ cái và một bộ nhận ngôn ngữ nhẹ nếu có sẵn trong venv; không có thì chỉ kiểm bảng chữ cái); liệt kê mã đoạn, không dán chữ dài.
7. **Test** `scripts/asr_survey/tests/` (không cần mô hình thật): từ chối `v3test-*` và `split = "test"`; chọn đúng đoạn tiếng Anh; ghép chữ các đoạn đúng thứ tự; công thức độ trễ ước; bỏ lần lặp đầu khi tính thời gian; trường RAM là số nguyên; nhãn cấu hình hợp lệ. Chạy x3. **Phép cắn (ba):** cho phép nạp `v3test-t5`; đảo thứ tự ghép đoạn; tính cả lần lặp đầu → mỗi lần một test đỏ; khôi phục từ bản sao (không `git checkout`).
8. **Kiểm:** `check_scope.py --lanes-file .plans\lanes\wave43.toml check`; `git status --short` chỉ có tệp được phép; không trọng số trong git.
9. **Báo cáo** `results/survey/s017_report.md`: phiên bản, nguồn tải, SHA-256, giấy phép ghi lại (một dòng mỗi mô hình), bảng tóm tắt, ma trận ngưỡng im lặng, kết quả hotwords, nhận nhầm ngôn ngữ, phép cắn, **chưa kiểm**. Khối checkpoint theo giao thức 07.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ bench/ packaging/`, `scripts/survey/`, `scripts/baseline/`, tệp `results/` cũ. Không mô hình khác, không dịch vụ trực tuyến, không trọng số trong git, không `pip install`, không `git add/commit/push`, không nới test hay ngưỡng. Không đọc hay dán nội dung bộ kiểm tra v3.

## Dừng và báo khi
Thiếu thư viện; đĩa không đủ; tên tệp phát hành không tồn tại; RAM một lần chạy vượt 16 GB (dừng lần đó, ghi, làm tiếp); mô hình không nạp được bằng sherpa-onnx 1.13.8 (ghi lỗi nguyên văn, làm tiếp); cần ghi ngoài vùng cho phép.

## Xong khi
Bảng tóm tắt có ít nhất E0, E1, E2 ở 450 ms (hoặc lý do ghi rõ vì sao không chạy được); ma trận ngưỡng im lặng cho E0; test x3 xanh; phép cắn đỏ rồi xanh; `check_scope` sạch; báo cáo xong. Orchestrator chạy lại một cấu hình trên máy trước khi khóa ngưỡng A.
