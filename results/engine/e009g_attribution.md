# E-009g — Quy trách nhiệm bộ nhớ của engine

Phiên E-009g, 31/10/2026. **Đo trên một máy:** i5-12450HX (12 luồng logic), RAM 32 GB (còn trống ~14-15 GB lúc đo), Windows 11, Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4. Đang mở trình duyệt và ứng dụng Claude; không có tiến trình dựng nặng nào chạy. Mọi lời về máy 8 GB là **dự đoán**, không phải số đo.

Cách đo: `engine/tests/memprobe/` (xem `engine/README_dev.md`, mục "Bộ nhớ"). Engine `--mode web` là tiến trình con; số là **tổng cây tiến trình** (bộ chuyển tiếp venv ~5 MB + engine). Hồ sơ máy ghim `recommended`, asr 1 luồng, dịch 2 luồng, chữ tạm bật (khớp tuning thử nghiệm đầu-cuối). Âm thanh: các tệp `test_wavs` thật của nhà phát hành, lặp lại cách nhau 1 s lặng đến ~62 s (không tổng hợp âm thanh mới). Số thô: `e009g_*.jsonl`.

## 1. Bảng giai đoạn (baseline, mã gốc, 3 lượt; trung vị [min-max], MB)

| Mốc | Private | Working set | Commit |
|---|---|---|---|
| m0 sau dòng `listening:` | 404 [403-404] | 70 [70-70] | 404 [403-404] |
| m1 nạp VAD + nhận dạng vi (+ dịch, xem 3) | 2739 [2736-2740] | 565 [562-565] | 2739 [2736-2740] |
| m2 sau nạp dịch | 2819 [2817-2820] | 597 [595-597] | 2819 [2817-2820] |
| m3 giữa phiên vi→en | 2823 [2822-2824] | 620 [619-620] | 2823 [2822-2824] |
| m4 nạp nhận dạng en (chiều ngược) | 3503 [3501-3503] | 1289 [1288-1291] | 3503 [3501-3503] |
| m5 giữa phiên en→vi | 3552 [3550-3552] | 1333 [1333-1336] | 3552 [3550-3552] |
| m6 nghỉ 30 s sau phiên | 3548 [3547-3549] | 1331 [1331-1334] | 3548 [3547-3549] |
| m7 sau `POST /machine/assess` | 3548 [3548-3549] | 1333 [1332-1334] | 3548 [3548-3549] |
| Đỉnh (PeakPagefile / PeakWorkingSet) | 4128 [4127-4129] (commit) | 1922 [1921-1923] | |

Mọi mốc lệch giữa các lượt < 1 % (ngưỡng báo 25 %: không mốc nào vượt). Ghi chú: m1 và m2 không tách được nạp nhận dạng khỏi nạp dịch vì `POST /session/start` nạp cả hai trước khi trả lời (cùng lúc với lần lấy mẫu đầu); phần tách ở mục 3 do thí nghiệm riêng.

Quét vùng nhớ (lượt 1, tiến trình engine), m5: private commit 3537 / trong working set 1294; image 190 / 36; mapped 12 / 1.

## 2. Ba câu của plan

1. **~2 GB chênh giữa private và working set là vùng chưa chạm hay đã bị cắt?** Đo trực tiếp: ~2,2 GB commit **không nằm trong working set** (m5: 3537 − 1294 MB ở loại private). Các khối lớn đó nằm yên suốt cả phiên và lúc nghỉ, kể cả khi máy còn ~14 GB trống, nên rất có khả năng là **chưa chạm** (suy luận). API (`QueryWorkingSetEx`) không phân biệt "chưa chạm" với "đã bị cắt"; chưa kiểm trên máy chật.
2. **Đỉnh nằm ở đâu, vì sao?** Đỉnh working set (≈ 1922 MB) và đỉnh commit (≈ 4128 MB) nằm ở **lúc đổi sang chiều en→vi** (đo trực tiếp từ chuỗi mẫu 1 s: private nhảy 2863 → 3450 → 4094 MB trong ~2 s, rồi lùi về ~3503 MB ở m4). Suy luận: trong khoảnh khắc nạp Parakeet (~640 MB trọng số, đã vào working set), phiên vi→en cũ chưa được dọn xong nên hai bộ cùng tồn tại. Giá trị ổn định sau đó thấp hơn đỉnh ~600 MB commit và ~600 MB working set.
3. **Nạp hai chiều tốn thêm bao nhiêu so với một chiều?** m4 − m3 = **+680 MB private/commit, +669 MB working set** (nhận dạng en Parakeet). Mô hình dịch envit5 là một gói dùng cho cả hai chiều, nên không nạp thêm. `model_cache_max = 1` (đo, không đổi mặc định): m5 3378 MB thay vì 3552 (−174 MB commit, −162 MB working set), đỉnh commit không đổi (4130 MB); đổi lại mỗi lần đổi chiều phải nạp lại nhận dạng. Không đáng áp dụng.

## 3. Quy trách nhiệm (đo trực tiếp = Đ, suy luận = S)

| Thành phần | Private (MB) | Trong working set (MB) | Căn cứ |
|---|---|---|---|
| (d) Python + thư viện + numpy/OpenBLAS: đệm 32 MB mỗi luồng (11-12 khối) | ~352 | ~0 | Đ: m0 có 11 khối 32 MB, resident 0; `OPENBLAS_NUM_THREADS=1` đưa m0 từ 403 xuống 50 MB |
| (d) phần còn lại của m0 (Python, thư viện, DLL) | ~50 | ~70 | Đ: m0 với OpenBLAS 1 luồng |
| (e) hạ tầng web (FastAPI/uvicorn) | nằm trong 50 MB trên, không tách | | S |
| (a) VAD Silero + nhận dạng vi Zipformer | ~+150 | ~+140 | Đ: nạp riêng bằng cùng bộ điều hợp: 375 → 544 MB private, 35 → 210 MB working set |
| (b)+(c) mô hình dịch envit5 (CTranslate2 `Translator`) | **~+2130** | ~+285 | Đ: nạp riêng 380 → 2508 MB private, 42 → 326 MB working set; 132 khối ~12 MB. Trọng số model.bin chỉ 277 MB |
| (a) nhận dạng en Parakeet | ~+680 | ~+669 | Đ: m4 − m3 |

Nguyên nhân của ~2,1 GB ở CTranslate2: **không phải** số luồng (1, 2, 4: cùng 2508 MB), compute type (`int8`, `int8_float32`, mặc định: cùng 2508), `MKL_DISABLE_FAST_MM`, `MKL_FAST_MEMORY_LIMIT`, `DNNL_PRIMITIVE_CACHE_CAPACITY`, `KMP_STACKSIZE`. Mất đi khi `CT2_USE_MKL=0` (2508 → 658 MB) — tức là nằm ở đường GEMM của MKL trong CTranslate2 (suy luận về cơ chế bên trong; chưa kiểm mã nguồn thư viện).

## 4. Thí nghiệm có đối chứng (3 lượt mỗi cấu hình, trừ ghi chú)

| Cấu hình | m0 | m5 private | Đỉnh commit | Kết luận |
|---|---|---|---|---|
| baseline | 404 | 3552 | 4128 | |
| `OPENBLAS_NUM_THREADS=1` (đặt từ ngoài) | 50 | 3199 | 3776 | **−353 MB**, working set không đổi (1333) |
| `model_cache_max = 1` (bản sao mã, repo không đổi) | 405 | 3378 | 4130 | −174 MB, chỉ khi đổi chiều; không đáng |
| tuning asr 1 / dịch 1 / chữ tạm tắt (hồ sơ `below_minimum`) | 403 | 3546 | 4121 | không đổi (≤ 6 MB) |
| tuning asr 2 / dịch 3 / chữ tạm bật | 403 | 3561 | 4138 | không đổi (≤ 15 MB) |
| `CT2_USE_MKL=0` (nạp riêng, 1 lần) | | −1850 (cho riêng bước nạp dịch) | | giảm lớn **nhưng làm dịch chậm**, xem 5 |

Giả thuyết "giảm số luồng làm đổi vùng đệm": **bị bác** cho số luồng nhận dạng/dịch (khác biệt ≤ 15 MB); **đúng** chỉ với số luồng của OpenBLAS.

## 5. Giảm (nấc 2): phép kiểm không làm xấu

A/B độ trễ dịch (`translate_done.value_ms`), `engine replay` thật, cùng âm thanh thật, xen kẽ các cấu hình, chữ tạm bật, `log_text` bật chỉ để so bản dịch (nhật ký chữ đã xóa ngay; không ghi ra ngoài thư mục tạm). vi→en: 3 lượt × 18 câu = 54 mẫu; en→vi: 2 lượt × 16 câu = 32 mẫu. Máy nhàn rỗi vừa phải, không phải máy yên: số tuyệt đối để so cấu hình với nhau.

| Cấu hình | vi→en trung vị / p95 (ms) | en→vi trung vị / p95 (ms) | Bản dịch giống mặc định |
|---|---|---|---|
| mặc định | 86 / 140 | 118 / 188 | — |
| `OPENBLAS_NUM_THREADS=1` | 93 / 125 | 125 / 172 | 18/18 và 16/16 |
| `CT2_USE_MKL=0` | 110 / 172 | 164 / 219 | 18/18 và 16/16 |
| cả hai | 110 / 187 | 164 / 235 | 18/18 và 16/16 |

- **`CT2_USE_MKL=0` bị loại:** trung vị dịch chậm +28 % (vi→en) và +39 % (en→vi), p95 +23 % / +16 %, vượt xa mức 5 % của plan. Đây là phương án giảm lớn nhất (−1,85 GB) nhưng đổi bằng độ trễ; **không áp dụng**. Nếu sau này máy 8 GB thật cho thấy áp lực bộ nhớ, đây là phương án đáng cân nhắc lại cùng chủ dự án (đổi độ trễ lấy bộ nhớ).
- **`OPENBLAS_NUM_THREADS=1` được áp dụng:** p95 không tăng (125 so với 140; 172 so với 188), trung vị +8 % / +6 % (+7 ms: trong dao động giữa lượt, nhưng ghi thẳng ra đây); bản dịch giống hệt. Cài đặt: `engine/main.py`, hằng `OPENBLAS_THREADS_ENV/VALUE` và `os.environ.setdefault` trước mọi import kéo numpy; test `engine/tests/main/test_main_blas_env.py`.
- Chưa chạy lại bộ kiểm khói WER (nhận dạng không dùng OpenBLAS ở đường nóng; chưa kiểm).

### Trước/sau với mã đã sửa (engine thật, `--no-assess`, 3 lượt)

| Mốc | Private trước → sau | Working set trước → sau |
|---|---|---|
| m0_listening | 404 → 50 [50-50] | 70 → 69 |
| m1_asr_vi_loaded | 2739 → 2399 [2388-2405] | 565 → 566 |
| m2_mt_loaded | 2819 → 2466 [2462-2467] | 597 → 596 |
| m3_mid_vi_en | 2823 → 2471 [2468-2472] | 620 → 619 |
| m4_asr_en_loaded | 3503 → 3149 [3149-3150] | 1289 → 1289 |
| m5_mid_en_vi | 3552 → 3199 [3198-3199] | 1333 → 1333 |
| m6_idle_after_sessions | 3548 → 3196 [3195-3196] | 1331 → 1332 |

Đỉnh commit sau: [3776, 3775, 3776] MB (trước 4127-4129); đỉnh working set sau: [1922, 1922, 1922] MB (trước 1921-1923). Mốc lệch >25%: không.

Phép cắn: gỡ dòng `os.environ.setdefault` thì test `test_main_sets_one_openblas_thread_by_default` đỏ; gỡ ra khỏi engine thật thì m0 về ~404 MB (baseline ở trên là bằng chứng).

## 6. Chưa kiểm

- Máy 8 GB thật, áp lực bộ nhớ thật (working set bị cắt, tệp hoán đổi), hai thanh RAM, Windows 10.
- Mức tối thiểu 2 GB working set của Bảng 7.2: đỉnh đo 1,92 GB (dư ~6 %) **không đổi** sau thay đổi này (chỉ commit giảm).
- Cơ chế bên trong của 132 khối 12 MB ở CTranslate2/MKL (chỉ biết điều kiện sinh ra chúng, chưa đọc mã thư viện).
- Chạy từ `engine.exe` đóng gói (biến môi trường đặt trong `main.py` nên áp dụng cho cả bản đóng băng, nhưng chưa đo).
