# Plan phiên 021b: scripts, TRÊN MÁY (S-021b: bổ sung B0-de, đo zipformer tiếng Đức nhỏ và lưu đủ giấy phép)

Mã: S-021b (v5, làn B) · Soạn: Orchestrator, 20/11/2026 · Hợp đồng 2.3.0 · Làn S-021b (`.plans/lanes/wave61.toml`).
Chạy trên máy, **cần mạng**. Bước đo thời gian cần máy yên.

**Đọc trước:**
- `.plans/v5/lock_b0_de.md` (ngưỡng **không đổi**);
- `.plans/v5/b0_de_results.md`;
- `results/survey/s021_report.md`;
- `scripts/de_survey/` (mã S-021).

## Lý do

S-021 mới đo hai ứng viên lớn, và cả hai trượt G3 (p95 2,6–3,2 s). Tiếng Nga cũng từng như vậy: chỉ mô hình zipformer nhỏ đạt G3. Khóa áp lên ứng viên tốt nhất, nên phải đo nốt các ứng viên nhỏ trước khi kết luận. Ngoài ra G8 chưa đủ giấy phép.

## Nguồn được phép

- **Mô hình ASR:** mọi asset ASR **tiếng Đức** (có `de` trong tên) trong GitHub release `k2-fsa/sherpa-onnx` (`asr-models`) mà S-021 chưa đo, loại zipformer hoặc transducer, kể cả bản streaming (ví dụ Kroko).
  - Ghi đủ danh sách asset tìm thấy, kể cả cái bị bỏ, kèm lý do bỏ.
  - Không đo Whisper (điều cấm 6). Không đo Canary nếu sherpa-onnx không nạp được ở dạng transducer.
- **Giấy phép:**
  - Văn bản giấy phép trong chính asset, nếu có.
  - Model card gốc trên Hugging Face của nhà phát hành: `nvidia/stt_de_fastconformer_hybrid_large_pc`, `nvidia/parakeet-tdt-0.6b-v3`, và repo gốc của mỗi zipformer được đo.
  - Lưu vào `results/survey/licenses/de_<tên>/2026-11-20/`.

## Việc

1. **Đo G1 và G3 cho từng asset mới,** dùng đúng cách đo của S-021: FLEURS de, 300 câu, hạt `20261120`, `num_threads 1`, 3 lần lặp bỏ lần đầu. Bản streaming thì giải mã theo kiểu streaming, rồi ghi thời gian từ lúc hết âm thanh đến khi có kết quả cuối.
2. **Đo lại thời gian D2 (fastconformer-de) khi máy yên.** Lần đo trước, máy nền đang ở 21 %. Phải ghi tải nền trước mỗi lần đo.
3. **G6:** với ứng viên mới, đếm số câu tự sinh dấu câu.
4. **G9:** ước tính kích thước zip của ứng viên nhỏ tốt nhất cộng với gói dịch en↔de.
5. **G7:** đo lại hai tổ hợp vi+en+de và de+ru+en với ứng viên nhỏ tốt nhất.
6. **G8:** lưu đủ giấy phép cho D1, D2 và mọi ứng viên mới đã đo.
7. **Test** ×3, có ít nhất một phép cắn cho phần mã mới.

## Giao

Báo cáo `results/survey/s021b_report.md`:
- bảng ASR, gộp số của S-021 và S-021b;
- G6, G7, G9;
- G8 cho từng thành phần;
- mục **chưa kiểm**.

Không ghi kết luận. Kèm khối checkpoint.

## Không làm

- Chỉ ghi vào `scripts/de_survey/**`, `results/survey/s021b_*` và `results/survey/licenses/de_*/**`. Ngoài kho chỉ ghi vào `E:\LiveTranslate_models\de_*`.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Không còn asset tiếng Đức nào chưa đo.
- Giấy phép của một thành phần cấm dùng phi thương mại hoặc không rõ.
