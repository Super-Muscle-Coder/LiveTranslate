# Plan phiên 001 — scripts (khảo sát mô hình, phần 1: tốc độ, bộ nhớ, giấy phép)

Mã trong roadmap: S-001 · Soạn: Orchestrator, 20/10/2026 · Bản 1.1 (13h50, đã điền thông tin máy và xác minh ID mô hình) · Trạng thái: chính thức (căn cứ: hợp đồng 1.0.0, roadmap 1.0)

## Bối cảnh và phạm vi

**Vì sao có phiên này.** Chặng 0 (tuần 1-2) cần khảo sát nhanh các mô hình mặc định và phương án thay thế bằng script đo riêng, không thuộc layer nào và không vào bộ cài (Bảng 2.1 tài liệu 03). Phiên này làm phần không cần dữ liệu thử thật: **tốc độ, bộ nhớ, thời gian nạp, khả năng chạy được trên Windows, và bản chụp văn bản giấy phép gốc.** Chất lượng (WER, chrF++, COMET) cần bộ dữ liệu thật của chủ dự án nên để phiên S-002.

**Không phụ thuộc hợp đồng.** Phiên này không viết code sản phẩm nên không dựa vào điều khoản nào của hợp đồng; nó chỉ cung cấp số đo để chốt mô hình mặc định (cổng chặng 0). Mọi thứ phiên này tạo ra nằm ngoài layer và ngoài bộ cài.

**Được ghi:**
- `scripts/survey/` (code, `requirements-survey.txt`, `README_survey.md`), kể cả venv riêng `scripts/survey/.venv/`.
- `results/survey/` (số đo thô JSONL, báo cáo, bản chụp giấy phép).
- Thư mục tải mô hình: `E:\LiveTranslate_models\` (**ngoài** kho mã; chưa tồn tại, agent tự tạo; ổ E còn trống 714 GB).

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
- Giới hạn nhân bằng `psutil.Process().cpu_affinity()` chỉ là **giả lập**; mọi dòng kết quả mang `"core_limit_simulated": true`, `affinity_set` (tên bộ nhân, xem "Thông tin đã chốt" mục 3) và danh sách chỉ số nhân logic thực dùng. Dòng chạy "nguyên máy" mang `affinity_set: "full"` và `core_limit_simulated: false`.

## Thông tin đã chốt (agent không hỏi lại, không tự đoán)

Chủ dự án đã cung cấp và Orchestrator đã xác minh những điều dưới đây ngày 20/10/2026. Agent **không hỏi lại** các mục này; chỉ chạy lệnh để ghi lại giá trị thực vào `s001_env.jsonl`. Giá trị thực lệch với bảng thì **ghi vào báo cáo mục "Lệch so với thông tin đã chốt"** và vẫn làm tiếp, trừ các trường hợp ở mục "Dừng và báo khi".

### 1. Máy đo

| Mục | Giá trị đã đo bằng script thu thập (13h17) |
|---|---|
| Máy | LENOVO 83GS, laptop, Windows 11 Home Single Language, bản 10.0.26300 |
| CPU | Intel Core i5-12450HX: 8 nhân vật lý, 12 luồng logic. Kiến trúc lai: **4 nhân hiệu năng P (có siêu phân luồng) + 4 nhân tiết kiệm điện E**. Xung tối đa theo WMI 2400 MHz (số này chỉ là xung cơ bản, không phải xung tăng tốc) |
| RAM | 31,7 GB, hai thanh 16 GB DDR5 4800 MT/s (Micron), hai kênh, bo mạch chỉ có 2 khe (không còn khe trống) |
| Ổ đĩa | Ổ E: SSD KIOXIA EXCERIA PLUS G3 931 GB, trống 714 GB. Ổ hệ thống: SSD Micron 477 GB |
| Python | `py -3.11 --version` = 3.11.9 tại `C:\Users\A\AppData\Local\Programs\Python\Python311\python.exe`. **Mặc định của `py` là 3.13: luôn gọi `py -3.11` tường minh, không bao giờ gọi `python` trần để tạo venv** |
| Mạng | Không proxy. huggingface.co, github.com, pypi.org, files.pythonhosted.org đều thông (HTTPS 200; files.pythonhosted.org trả 404 ở gốc là bình thường) |
| Phần mềm diệt virus | **Avast/AVG đang chạy** (`aswEngSrv`, `AVGSvc`, `rsEngineSvc`), không chỉ Windows Defender |
| Tệp thông tin gốc | Chủ dự án giữ `thong_tin_may.txt`; agent không đọc tệp này, tự đo lại bằng `env_report.py` |

### 2. Điều kiện đo

- Máy **cắm sạc** suốt phiên. Chủ dự án đã đặt Windows 11 "Power mode" = **Best performance** và đã đóng Edge, Visual Studio, tạm dừng OneDrive trước khi mở phiên (Claude Code vẫn chạy). Agent kiểm lại:
  - Cắm sạc: `psutil.sensors_battery().power_plugged`. Nếu `False`: chờ, kiểm lại mỗi 60 giây tối đa 10 phút; vẫn `False` thì **dừng** (trường hợp dừng).
  - Chế độ nguồn: ghi `powercfg /getactivescheme` và giá trị registry `HKLM\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes` mục `ActiveOverlayAcPowerScheme` (GUID `ded574b5-45a0-4f42-8737-46345c09c238` là Best performance). Khác thì ghi lệch, **không đổi cài đặt máy**.
- **Tải nền trước mỗi cấu hình** (`baseline_cpu_pct`): lấy trung bình `psutil.cpu_percent(interval=1)` trong 10 giây, **trước khi** bắt đầu cấu hình. Nếu > 15%: chờ 10 giây rồi lấy lại, tối đa 120 giây. Vẫn > 15% thì chạy tiếp nhưng gắn `"noisy_baseline": true`. Báo cáo liệt kê số dòng `noisy_baseline`. Con số 15% là quy ước của phiên này, không phải ngưỡng sản phẩm.
- **Nghỉ giữa các cấu hình:** 30 giây (`cooldown_seconds: 30`); sau mỗi mô hình lớn (Parakeet, PhoWhisper) nghỉ 60 giây. Không chạy hai script đo cùng lúc.
- **Phần mềm diệt virus không được tắt, không được thêm ngoại lệ.** Người dùng cuối cũng có nó. Hệ quả cần ghi: số "nạp lạnh" có thể bị quét tệp làm chậm; ghi `av_present: true` và tên tiến trình vào mọi dòng nạp lạnh.
- Agent không cài đặt, gỡ, hay đổi cài đặt hệ thống (nguồn, diệt virus, tường lửa).

### 3. Ba bộ nhân dùng cho "giới hạn nhân giả lập"

CPU này lai nên một con số "4 nhân" không đủ. Dùng ba bộ, đặt tên cố định:

| `affinity_set` | Chỉ số nhân logic (giả định, agent phải xác minh) | Ý nghĩa |
|---|---|---|
| `E4` | 8, 9, 10, 11 | 4 nhân E. Chậm nhất trên máy này, gần nhất với máy tính phổ thông đời cũ nhưng **không bằng** (cache, băng thông bộ nhớ, xung khác nhau) |
| `P4` | 0, 2, 4, 6 | 4 nhân P, mỗi nhân vật lý một luồng, không dùng siêu phân luồng. Nhanh hơn máy mức tối thiểu thật; coi là **mức trên** của giả lập 4 nhân |
| `full` | 0..11 | Nguyên máy, không giới hạn |

Xác minh: viết `scripts/survey/cpu_topology.py` dùng `ctypes` gọi `GetSystemCpuSetInformation` lấy `EfficiencyClass` của từng nhân logic, ghi vào `s001_env.jsonl`. Nếu kết quả cho thấy chỉ số nhân P/E khác bảng trên, **dùng kết quả đo được** và ghi vào báo cáo; nếu không gọi được API, dùng bảng trên với `topology_verified: false`.

Mọi báo cáo phải nói rõ: số `E4` và `P4` là chặn trên và chặn dưới **mô phỏng**, không thay được phép đo trên máy 4-6 nhân thật (máy thử, chưa có).

### 4. Quy tắc quyết định thay cho câu hỏi

| Tình huống | Làm gì |
|---|---|
| Số thứ tự phiên trong ngày | `001`. `last_updated_by` = `coding-agent@<ngày từ đồng hồ>#001` |
| Thư mục mô hình | `E:\LiveTranslate_models\`; tạo nếu chưa có |
| Gói có tệp `test_wavs/` chỉ vài giây | Ghép lặp lại đến 10 giây và 30 giây (xem Việc 4); ghi `audio_loop_count`. Số đo không dùng cho chất lượng |
| ID/URL nào trong bảng Việc 2 trả 404 | Nằm trong trường hợp dừng |
| Mô hình tải về có SHA-256 khác giá trị Orchestrator đã ghi | Ghi cả hai giá trị, ghi lệch vào báo cáo, **vẫn đo** (tệp phát hành có thể đã được nhà phát hành thay) |
| Một ngữ cảnh chưa nêu trong plan | Chọn phương án an toàn nhất (ít thay đổi nhất, không ghi ngoài phạm vi), ghi lựa chọn và lý do vào NOTES của checkpoint, làm tiếp. Chỉ dừng khi vi phạm một mục ở "Dừng và báo khi" |

## Việc 0 — Đọc tài liệu

Theo thứ tự:

1. `CLAUDE.md` (đủ 9 mục).
2. `.docs/LiveTranslate_02_KyThuat.md` (bản 1.1): mục 4.1-4.7 (lựa chọn từng khâu), 4.10 (gói), 5.1-5.2 (thư viện, venv), Phần 6 (giấy phép), Bảng 7.2 (ngưỡng).
3. `.docs/LiveTranslate_03_QuyTrinh.md` (bản 1.1): Phần 3 (máy thử), mục 5.2 và 5.6 (cách đo độ trễ, tài nguyên), mục 7.1 (quy tắc chọn), Bảng 9.1.
4. Plan này.

Phiên này **không** đọc skill WCA/iWCA vì không viết code sản phẩm, nhưng vẫn ghi checkpoint theo khuôn giao thức 07 (xem "Ghi chú bàn giao"). Đọc `.claude/skills/wca-implementation/07-checkpoint-protocol.md` để lấy khuôn.

Ghi vào NOTES của checkpoint: hợp đồng hiện là `1.0.0` (`approved`); phiên này không phụ thuộc nó. Không cần hỏi.

## Việc cần làm, theo thứ tự

### Việc 1 — Môi trường và thông tin máy

- **Không hỏi người vận hành.** Mọi thông tin đã có ở mục "Thông tin đã chốt". Việc của agent ở đây là chạy lệnh và ghi giá trị thực.
- Tạo `scripts/survey/.venv` bằng Python 3.11 (`py -3.11 -m venv scripts\survey\.venv`). Nếu máy không có 3.11, **dừng và báo**, không dùng bản khác.
- Tạo `scripts/survey/requirements-survey.txt` với phiên bản **ghim chính xác** sau khi cài thành công (`pip freeze`), gồm tối thiểu: `sherpa-onnx>=1.13.7`, `ctranslate2>=4.8.3`, `sentencepiece`, `numpy`, `soundfile`, `soxr`, `psutil`, `huggingface_hub`, `transformers`, `torch` (**bản CPU**, chỉ để chuyển đổi mô hình), `jiwer` (không dùng ở phiên này, để dành S-002).
- Viết `scripts/survey/env_report.py`: ghi một dòng JSONL vào `results/survey/s001_env.jsonl` gồm phiên bản Python và thư viện, CPU (tên, nhân vật lý, luồng logic), RAM tổng, số thanh RAM và dung lượng từng thanh (WMI `Win32_PhysicalMemory`), phiên bản Windows, chế độ năng lượng (hai nguồn ghi ở mục 2), trạng thái cắm sạc, tên tiến trình diệt virus đang chạy, `EfficiencyClass` từng nhân logic (script `cpu_topology.py`), ngày giờ. Ghi thêm trường `deviations` liệt kê chỗ lệch với bảng "Thông tin đã chốt" (rỗng nếu không lệch).
- **Xong khi:** `scripts\survey\.venv\Scripts\python scripts\survey\env_report.py` chạy được và `s001_env.jsonl` có dòng mới; `pip check` không báo xung đột.

### Việc 2 — Tải mô hình và ghim phiên bản

Danh sách **cần tải** (Bảng đã được Orchestrator xác minh ngày 20/10/2026; agent vẫn **mở lại từng trang, đối chiếu commit/SHA-256 và ghi giá trị thực**; ID/URL trả 404 thì dừng và báo, không tự thay; hash lệch thì áp dụng quy tắc ở "Thông tin đã chốt" mục 4):

| Khâu | Mục tiêu | Nguồn gợi ý | Ghi chú |
|---|---|---|---|
| VAD | Silero VAD (bản kèm sherpa-onnx) | Trang model VAD của sherpa-onnx (`silero_vad.onnx`) | Bản kèm sherpa-onnx |
| ASR vi (mặc định) | Zipformer tiếng Việt int8, ngày 20/04/2025 | GitHub release `k2-fsa/sherpa-onnx`, tag `asr-models`, tệp `sherpa-onnx-zipformer-vi-int8-2025-04-20.tar.bz2` (60.181.038 byte; SHA-256 Orchestrator đã tải và tính: `48d0fdc9b3515eb9b00c4dfec2883207ee5ebe5c95b1959e7afce87fc3391938`). Nguồn huấn luyện: HF `zzasdf/viet_iter3_pseudo_label` (commit `e827965a37aab92a4455566fac49c0e80a23afef`, giấy phép `apache-2.0` theo model card) | **Đã xác minh 20/10.** Gói có `test_wavs/0.wav`, `1.wav`, `2.wav` (3,74 s, 2,40 s, 1,55 s; 16 kHz mono; nguồn nguyenvulebinh/wav2vec2-base-vietnamese-250h). **Không dùng** `sherpa-onnx-zipformer-vi-30M-int8-2026-02-09` (CC-BY-NC-ND, điều cấm 5) |
| ASR en (mặc định) | Parakeet TDT 0.6B v2 int8 | GitHub release `asr-models`, tệp `sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2` (482.468.385 byte). Nguồn đối chiếu: HF `csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8` commit `1ab9323565ddb038682214b292f588070a538ce2`, `cc-by-4.0`, có `test_wavs/0.wav` | **Đã xác minh 20/10.** Tải bằng tarball GitHub, ghi thêm commit HF để đối chiếu. Không dùng biến thể `parakeet-unified-en` |
| ASR en (nhẹ, phương án thay) | **Hai** ứng viên Moonshine v1 tiếng Anh: `sherpa-onnx-moonshine-tiny-en-int8.tar.bz2` (107.600.538 byte) và `sherpa-onnx-moonshine-base-en-int8.tar.bz2` (250.807.309 byte; SHA-256 Orchestrator đã tính: `21870cecaa2e44e4e2bf63e02d1072bed183ccd10284871353bd9d24dad14e5e`) | GitHub release `asr-models` | **Đã xác minh 20/10.** Trang sherpa-onnx **không liệt kê** "Moonshine streaming small" và "Parakeet 110M" như tài liệu 02 Bảng 4.2 đã nêu; đây là sai lệch tài liệu, ghi vào báo cáo mục "Đề xuất" (Orchestrator sẽ sửa tài liệu 02). Hai gói này là nhận dạng cả câu (không streaming), có `LICENSE` và `test_wavs/`; đọc `LICENSE` trong gói để đối chiếu (tài liệu 02 ghi MIT) |
| ASR vi (thay thế) | PhoWhisper-small | HF `vinai/PhoWhisper-small`, commit `a86b604c346caf7148c37512eafe783a16420adb`, `bsd-3-clause` | **Đã xác minh 20/10.** Chỉ có `pytorch_model.bin`. Tự chuyển sang CTranslate2 int8 bằng `ct2-transformers-converter` (ở tiến trình riêng có torch), đo bằng `ctranslate2.models.Whisper` ở tiến trình **không** import torch. Log-mel: dùng `transformers.WhisperFeatureExtractor(..., return_tensors="np")`; nếu import nó làm `torch` xuất hiện trong `sys.modules`, tự viết log-mel bằng numpy và kiểm khớp với bản của transformers (sai số tuyệt đối tối đa ≤ 1e-3) ở một tiến trình riêng. Chỉ đo tốc độ giải mã cuối câu; âm thanh dùng `test_wavs` của gói Zipformer-vi |
| MT (mặc định) | envit5-translation | HF `VietAI/envit5-translation`, commit `840bc88104d5a4277af740eaedb024df8c3093e7`, giấy phép trên HF: `openrail` | **Đã xác minh 20/10.** **Tự chuyển** sang CTranslate2 int8 bằng `ct2-transformers-converter`; không dùng bản chuyển sẵn của người khác |
| MT (thay thế) | OPUS-MT en-vi và vi-en | HF `Helsinki-NLP/opus-mt-en-vi` commit `989c9fb9ec63987901022baf0182dcec3e149be6`; HF `Helsinki-NLP/opus-mt-vi-en` commit `c8d2853e77f5fae31124d993e0b35176b1c8914e`; cả hai `apache-2.0` | **Đã xác minh 20/10** (cả hai tồn tại). Tự chuyển sang CT2 int8 |

Cách làm:
- Tải về `E:\LiveTranslate_models\<tên>\`. Mô hình lấy từ Hugging Face thì ghim bằng mã commit đầy đủ (`snapshot_download(..., revision=<hash>)`), không dùng tên nhánh. Mô hình từ GitHub release: lưu tarball, tính SHA-256 tarball và từng tệp sau khi giải nén. Silero VAD: `https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx` (643.854 byte).
- Với mỗi mô hình, ghi `results/survey/s001_models.jsonl`: tên, nguồn, revision/commit, kích thước, SHA-256 của từng tệp mô hình, ngày tải.
- Với mô hình chuyển đổi, ghi thêm: lệnh chuyển đổi chính xác, phiên bản `ctranslate2` và `transformers` dùng, kích thước sau chuyển.
- **Xong khi:** `s001_models.jsonl` có một dòng cho mỗi mô hình đã tải; mỗi đường dẫn trong đó tồn tại; chạy lại script kiểm SHA-256 (`scripts/survey/verify_models.py`) báo 0 tệp lệch.

### Việc 3 — Đối chiếu giấy phép gốc

- Với **mỗi** thành phần ở Bảng 6.1 tài liệu 02 có vai trò "Mặc định" hoặc "Thay thế" mà phiên này đã tải (và sherpa-onnx, CTranslate2, Silero), tải **văn bản giấy phép gốc** từ kho/trang model của chính nhà phát hành (tệp `LICENSE` hoặc phần giấy phép của model card). Thêm các điểm đã biết cần đối chiếu: Zipformer-vi (nguồn `zzasdf/viet_iter3_pseudo_label`, model card ghi `apache-2.0`; trang sherpa-onnx không ghi giấy phép, nên văn bản gốc phải lấy từ kho HF); envit5 (HF ghi `openrail`, tài liệu 02 ghi OpenRAIL: đọc **văn bản OpenRAIL thật** và chép nguyên mục hạn chế sử dụng); Moonshine v1 (tệp `LICENSE` trong tarball); Parakeet (`cc-by-4.0`); PhoWhisper (`bsd-3-clause`); OPUS-MT (`apache-2.0`).
- Lưu vào `results/survey/licenses/<thành_phần>/<yyyy-mm-dd>/` : bản văn bản, URL, revision, ngày đối chiếu.
- Viết `results/survey/s001_license_check.md`: một bảng gồm thành phần, giấy phép ghi trong tài liệu 02, giấy phép đọc được từ văn bản gốc, **khớp / không khớp / không đọc được**, đường dẫn bản chụp.
- **Agent không kết luận pháp lý.** Chỉ ghi khớp hay không. Mọi mục "không khớp" hoặc "không đọc được" đưa lên đầu báo cáo.
- **Xong khi:** mỗi thành phần đã tải có một thư mục giấy phép không rỗng và một dòng trong bảng.

### Việc 4 — Phép đo tốc độ nhận dạng

Viết `scripts/survey/bench_asr.py` (tên là script khảo sát, không phải bench layer).

- Âm thanh: các tệp `test_wavs/` của gói; ghép thành đoạn 10 giây và 30 giây (ghép bằng script, ghi cách ghép). Mỗi mô hình ASR chạy trên đoạn cùng ngôn ngữ của nó. Tiếng Việt chỉ có tổng 7,7 giây thật (ba tệp 3,74 + 2,40 + 1,55), nên ghép nối lặp lại nhiều lần để đủ 10 và 30 giây, chèn 0,3 giây im lặng thật giữa các lần ghép (mẫu 0, không phải nhiễu); ghi `audio_loop_count`. Tiếng Anh dùng `test_wavs` của gói Parakeet; Moonshine dùng đúng `test_wavs` của gói Moonshine tương ứng (tách khỏi Parakeet nếu khác nội dung). Tệp `8k.wav` (nếu có) bỏ qua.
- Cấu hình: số luồng 1, 2, 3, 4 × ba bộ nhân `E4`, `P4`, `full`. Số luồng lớn hơn số nhân của bộ vẫn chạy (chạy `E4`/`P4` với 4 luồng là hợp lệ, 4 luồng trên 4 nhân).
- Với mỗi cấu hình: bỏ 1 lượt đầu (làm nóng), chạy 10 lượt đo. Ghi từng lượt: `decode_seconds`, `audio_seconds`, `rtf = decode/audio`, bộ nhớ RSS đỉnh của tiến trình.
- Ghi thêm **thời gian nạp mô hình** lần đầu sau khi khởi động tiến trình (lạnh) và lần sau (ấm), mỗi loại ghi riêng. Nạp lạnh phải chạy trong tiến trình mới.
- Mỗi cấu hình chạy ở **tiến trình riêng** để RSS không lẫn nhau. Tiến trình đo **không được import `torch`** (kiểm bằng `"torch" in sys.modules` và ghi vào dòng kết quả).
- Mô phỏng chữ tạm: với Zipformer-vi và Parakeet (Moonshine và PhoWhisper không dùng cho chữ tạm vì nhận dạng cả câu), đo thêm thời gian giải mã lại trên cửa sổ tăng dần 1, 2, 4, 6, 8 giây (chính là việc `recognize_speech` sẽ làm) để biết nhịp cập nhật chữ tạm tối thiểu có thể đạt.
- Kết quả: `results/survey/s001_asr_speed.jsonl`.
- **Xong khi:** mỗi mô hình ASR đã tải có đủ dòng cho từng cấu hình; dòng nào lỗi nạp mô hình được ghi `status: "load_failed"` kèm thông điệp, không bị bỏ qua.

### Việc 5 — Phép đo tốc độ dịch

Viết `scripts/survey/bench_mt.py`.

- Dịch 30 câu mỗi chiều (vi-en và en-vi) bằng envit5-CT2-int8 và OPUS-MT-CT2-int8. envit5 cần tiền tố `en: ` / `vi: ` ở đầu vào và có thể lặp lại tiền tố ở đầu ra (cắt bỏ). Dùng `beam_size=1` (greedy).
- Số luồng 1, 2; ba bộ nhân `E4`, `P4`, `full`. Bỏ 1 lượt, đo 10 lượt toàn bộ danh sách; ghi thời gian từng câu, token đầu ra, RSS đỉnh, thời gian nạp lạnh/ấm.
- Kết quả: `results/survey/s001_mt_speed.jsonl`.
- **Xong khi:** hai mô hình, hai chiều, mọi cấu hình đều có dữ liệu; câu nào dịch lỗi hoặc đầu ra rỗng được đếm và ghi.

### Việc 6 — Phép đo chạy đồng thời (rủi ro nghiêm trọng số 2)

Viết `scripts/survey/bench_concurrent.py`.

- Cùng một tiến trình, hai luồng: luồng ASR (Zipformer-vi, giải mã lại cửa sổ tăng dần liên tục trên đoạn 30 giây lặp lại) và luồng MT (envit5, dịch lần lượt từng câu trong danh sách, lặp lại), mỗi luồng số luồng CPU cố định: (2 ASR + 1 MT), (3 + 1), (3 + 2), (4 + 2). Chạy 60 giây mỗi cấu hình, với ba bộ nhân `E4`, `P4`, `full`. Tổng luồng lớn hơn 4 trên bộ 4 nhân là cố ý (mô phỏng quá tải).
- Ghi: RTF ASR trung vị và p95, thời gian dịch một câu trung vị và p95, tổng CPU % của tiến trình (lấy mẫu mỗi giây, p95), RSS đỉnh. Đối chiếu từng cấu hình với phép đo riêng lẻ của Việc 4-5 để thấy mức suy giảm khi chạy chung.
- Kết quả: `results/survey/s001_concurrent.jsonl`.
- **Xong khi:** đủ 4 cấu hình × 3 bộ nhân (`E4`, `P4`, `full`), mỗi dòng có `torch_imported: false`.

### Việc 7 — Báo cáo

Viết `results/survey/s001_report.md` (tiếng Việt, thuật ngữ kỹ thuật tiếng Anh):

1. **Đầu báo cáo:** các mục giấy phép không khớp hoặc không đọc được; mô hình không nạp được; ID nào phải thay; mục **"Lệch so với thông tin đã chốt"** (nội dung trường `deviations`, các dòng `noisy_baseline`, hash tải về khác giá trị Orchestrator ghi).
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
| Lần nạp đầu mô hình lớn chậm vì phần mềm diệt virus quét (máy này chạy Avast/AVG); phải tách "nạp lạnh" và "nạp ấm", ghi `av_present` | Tài liệu 02, mục 4.10 |
| CPU lai P/E: một con số "4 nhân" mơ hồ. Luôn ghi `affinity_set` và chỉ số nhân; không nói "4 nhân" trần trong báo cáo | Thông tin đã chốt, mục 3 |
| `py` mặc định là Python 3.13; tạo venv bằng `python` trần sẽ sai phiên bản | Thông tin đã chốt, mục 1 |
| `import torch` trong tiến trình đo làm sai RSS và đánh mất ý nghĩa phép đo; chuyển đổi mô hình chạy ở tiến trình **khác** tiến trình đo | Tài liệu 02, mục 5.2 |
| envit5: cần tiền tố `en: `/`vi: `; đầu ra có thể lặp tiền tố; dùng greedy vì beam làm lệch nghĩa | Tài liệu 02, mục 4.6 |
| Chạy 1 lượt rồi lấy số: lượt đầu chậm hơn các lượt sau; luôn bỏ lượt làm nóng và báo trung vị + p95 | Tài liệu 03, Bảng 3.2 |
| Máy đang cắm sạc hay chạy pin thay đổi tốc độ nhiều; ghi lại chế độ cho mỗi lần chạy | Tài liệu 03, Bảng 3.2 |
| Nhiệt độ: để máy nghỉ vài phút trước khi chạy một loạt; không chạy song song hai script đo | Tài liệu 03, Bảng 3.2 |
| Giới hạn nhân bằng `cpu_affinity` chỉ giới hạn lập lịch, không mô phỏng cache hay băng thông bộ nhớ của CPU yếu hơn; đây là giả lập | Tài liệu 03, mục 3 (đoạn sau Bảng 3.1) |
| Bản chuyển đổi CT2 của người khác (ví dụ trên HF) không được tin dùng; phải tự chuyển | Tài liệu 02, mục 4.6 |

## Dừng và báo khi

- Không tạo được venv bằng `py -3.11` (Python 3.11.9 đã có trên máy).
- Máy không cắm sạc sau 10 phút chờ (mục 2 của "Thông tin đã chốt").
- Một ID mô hình không tồn tại, hoặc nhiều ứng viên cùng khớp tên và không chắc cái nào đúng.
- Văn bản giấy phép gốc khác với Bảng 6.1 tài liệu 02 (dừng làm tiếp mô hình đó, báo).
- Dung lượng ổ E trống dưới 10 GB (hiện 714 GB).
- Mô hình không nạp được sau hai lần thử với cách nạp theo tài liệu sherpa-onnx.
- Kết quả đo mâu thuẫn rõ rệt (ví dụ RTF lượt sau chậm hơn lượt đầu 3 lần) và không giải thích được trong 30 phút.
- Cần ghi ngoài phạm vi "Được ghi".
- Phát hiện cần sửa hợp đồng, CLAUDE.md hay tài liệu.

## Tiêu chí hoàn tất

Orchestrator sẽ tự chạy lại các lệnh bên dưới trên chính máy của chủ dự án. Mỗi phép đo chạy lại **ít nhất 3 lần** và so với số trong báo cáo (chênh lệch trung vị quá 15% thì phải giải thích).

- [ ] `pip check` trong venv: không xung đột. `requirements-survey.txt` ghim chính xác.
- [ ] `verify_models.py`: 0 tệp lệch SHA-256, mọi đường dẫn trong `s001_models.jsonl` tồn tại.
- [ ] `s001_license_check.md`: mỗi thành phần đã tải có bản chụp giấy phép không rỗng; mọi mục không khớp/không đọc được nằm ở đầu báo cáo.
- [ ] `s001_asr_speed.jsonl`, `s001_mt_speed.jsonl`, `s001_concurrent.jsonl` có đủ cấu hình đã nêu; mọi dòng có `torch_imported: false`, `core_limit_simulated`, `affinity_set`, `baseline_cpu_pct`, `noisy_baseline`, `audio_source` hoặc `text_source`.
- [ ] `s001_report.md`: mọi con số truy được tới dòng JSONL; không có số nào không có nguồn.
- [ ] Không có tệp nào ngoài phạm vi "Được ghi" bị thay đổi (`git status` chỉ thấy `scripts/survey/` và `results/survey/`; `.venv` bị bỏ qua nhờ `.gitignore` bản 1.0 ngày 20/10; thư mục mô hình nằm ngoài kho. Nếu `.venv` vẫn hiện trong `git status` thì báo, **không tự sửa `.gitignore`**). `results/survey/*.jsonl`, `*.md` **không** bị ignore (cố ý, để audit); các tệp lớn trong `results/` không được tạo.
- [ ] Khối checkpoint đã ghi theo "Ghi chú bàn giao".
- [ ] Không có bước nào dùng GPU hay bộ nhớ mạng trả phí.

## Ghi chú bàn giao

- Khối checkpoint theo khuôn giao thức 07, đặt ở đầu `scripts/survey/survey_main.py` (tệp điều phối: gọi tuần tự các script Việc 1-7). Vì khảo sát nằm ngoài WCA nên dùng: `workflow: survey`, `clause: none`, `component: main`. **Đây là sai lệch có chủ đích so với bảng giá trị mở rộng của giao thức 07**; Orchestrator chấp nhận riêng cho phiên khảo sát và sẽ ghi vào audit.
- `last_updated_by`: `coding-agent@<ngày lấy từ đồng hồ máy>#001`. `last_updated_at`: lấy từ đồng hồ máy bằng lệnh (ví dụ `python -c "import datetime;print(datetime.datetime.now().astimezone().isoformat())"`), không tự ghi tay.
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
