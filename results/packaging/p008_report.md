# Báo cáo P-008 — onnxruntime (pip) cùng sherpa-onnx trong bản dựng PyInstaller onedir

Phiên P-008, wave 68, 21/11/2026, chạy trên máy (i5-12450HX, Windows 11, Python 3.11, PyInstaller 6.22.3). Không đụng `packaging/engine.spec`, `build_installer.py`, `engine/requirements.txt`; không cài app.

**Kết luận: đạt, không có điều kiện dừng nào xảy ra.** Cả hai thứ tự import chạy được trong Python và trong bản dựng (3 lần dựng x 2 thứ tự = 6 lần chạy); kết quả VAD và nhãn dấu câu **trùng từng nhãn** với chạy bằng Python. Không cần hidden import hay hook riêng. Bản dựng nặng thêm ≈ 55,7 MB đĩa (nén ước ≈ 13,3 MB). Bộ cài 5.0.0 ước tính ≈ 2,16 GB, dưới 2,5 GB.

## Đã làm
- Venv dựng tạm `E:\LiveTranslate_work\p008_build_venv`: `engine/requirements.txt` + `packaging/requirements-build.txt`, rồi `--no-deps` đúng như E-025: `onnxruntime==1.32.0`, `flatbuffers==25.12.19`, `packaging==26.3`, `protobuf==7.36.2`, `tokenizers==0.23.3`. `pip list`: không có torch, không có `huggingface_hub`.
- `packaging/spikes/p008/probe.py` + `probe.spec` (onedir, không UPX, không collect-all, `hiddenimports=[]`). Probe: Silero VAD qua sherpa-onnx trên `engine/calibration/cal_en.wav` (resample soxr 16 kHz) → onnxruntime + tokenizers nạp `punct_horizon_small` (`model_quantized.onnx`) đặt nhãn thô `<dấu>|<hoa>` cho 3 câu vi/en/ru (đã bỏ dấu) → VAD lần hai sau khi ort đã nạp. In các module có tên `onnxruntime` đang được map.
- Hai thứ tự: `sherpa_first` (VAD, ort, VAD) và `ort_first` (ort, VAD, VAD).
- Mô hình và wav **không** nằm trong bản dựng (truyền qua biến môi trường `LT_P8_*`).
- Bản nền để so kích thước dựng **trước** khi cài ort/tokenizers vào venv, cùng spec và cùng probe (chạy `--no-ort`).

## Kết quả chạy (so với Python)
| Chạy | sherpa_first | ort_first |
|---|---|---|
| Python (venv) | OK, rc 0 | OK, rc 0 |
| Dựng 1 (`full1`) | OK, trùng Python | OK, trùng Python |
| Dựng 2 (`full2`) | OK, trùng Python | OK, trùng Python |
| Dựng 3 (`full3`) | OK, trùng Python | OK, trùng Python |

"Trùng" = so JSON sau khi bỏ trường `frozen` và đường dẫn DLL: 5 đoạn VAD `[[8288,40832],[61536,24960],[99424,34176],[143968,32640],[185440,22432]]` (vad1 và vad2 như nhau) và nhãn 3 câu giống hệt. Bản nền (không ort) chạy `--no-ort` cho cùng 5 đoạn VAD. Ba bản dựng cho tổng byte thư mục bằng nhau (147 478 018) và `onnxruntime.dll`/`onnxruntime_providers_shared.dll` giống hệt nhau theo SHA-256 giữa 3 lần.
Bằng chứng thô: `results/packaging/p008_py_*.json`, `p008_frozen{1,2,3}_*.json`; nhật ký dựng và pip ở `E:\LiveTranslate_work\p008_logs\`.

## Cách PyInstaller gom hai DLL
Giữ nguyên cấu trúc gói: **hai tệp ở hai thư mục khác nhau, không ghi đè nhau**.
| Tệp trong `_internal\` | Kích thước (B) | SHA-256 (đầu) |
|---|---|---|
| `sherpa_onnx\lib\onnxruntime.dll` (sherpa-onnx-core 1.13.8) | 17 799 168 | `7f66f939a881baf4` |
| `onnxruntime\capi\onnxruntime.dll` (pip 1.32.0) | 22 668 640 | `e9feebaed867b76f` |
| `onnxruntime\capi\onnxruntime_pybind11_state.pyd` | 23 481 696 | |
| `onnxruntime\capi\onnxruntime_providers_shared.dll` | 21 816 | `f5d764608b85d871` |

Hai SHA đầu khớp từng tệp trong venv nguồn. Module `onnxruntime*` thật sự được map khi chạy (Python và bản dựng cùng một mẫu, cả hai thứ tự): `onnxruntime_pybind11_state.pyd`, `onnxruntime_providers_shared.dll` (gói pip) và **`sherpa_onnx\lib\onnxruntime.dll`**. `onnxruntime\capi\onnxruntime.dll` của pip **không xuất hiện** trong danh sách module (có vẻ `.pyd` mang runtime riêng; suy ra từ danh sách module, không đọc mã). Hệ quả: hai bản runtime cùng sống trong một tiến trình mà không va chạm. 22,7 MB của `onnxruntime\capi\onnxruntime.dll` có vẻ không dùng, nhưng **chưa thử loại ra**, nên chưa khẳng định được.

## Hidden import / hook
Không cần: import `onnxruntime`, `tokenizers`, `sherpa_onnx`, `soxr` đặt trong hàm vẫn được Analysis thấy (`hiddenimports=[]`). Lưu ý cho spec thật:
- Bản dựng chỉ gom thứ được import: `flatbuffers` và `packaging` **không** vào `_internal` (probe không chạm), `google` (protobuf) có, 0,75 MB. Phiên sau phải kiểm lại với code engine thật.
- Có thêm ở gốc `_internal`: `msvcp140.dll`, `MSVCP140_1.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`, `python3.dll` (mới so với bản nền, nhiều khả năng do pyd của ort). `BUILD_INFO` của P-007 ghi "VC++ DLL thống nhất System32 v14.52.37025.0": phiên đóng gói thật phải kiểm các DLL này không làm lệch phép kiểm đó (`build_guard`/`build_installer`) — **chưa kiểm**.

## Kích thước thêm
- Bản nền (không có ort+tokenizers): 92 256 089 B. Bản đầy đủ: 147 478 018 B. Chênh thư mục: 55 221 929 B. Chênh theo tệp mới (10 tệp, không tệp nào đổi kích thước): **55 703 462 B ≈ 55,7 MB** (`onnxruntime/` 46,17 MB, `tokenizers/` 7,86 MB, `google/` 0,75 MB, cộng DLL VC++).
- Thấp hơn 67,4 MB của E-025 vì `flatbuffers`, `packaging` không được gom.
- Nén (tar + LZMA preset 6 của Python, xấp xỉ Inno, không phải Inno thật): **13,3 MB** cho 10 tệp mới.

## Ước tính bộ cài 5.0.0 (MB = 10^6 B)
| Thành phần | MB |
|---|---|
| 4.0.1 (`LiveTranslate-Setup-9f9f53e-20261119-2.exe`, P-007) | 1 629,0 |
| Tiếng Đức: `asr-de-fastconformer` 136,49 + `mt-opus-de-en` 77,06 + `mt-opus-en-de` 77,06 (zip ở `packs_v5`) | 290,6 |
| Gói `horizon_small` (theo plan) | 231,6 |
| Thư viện mới (nén, ước) | 13,3 |
| **Tổng ước** | **≈ 2 164,5** |
| Xấu nhất (thư viện không nén, 55,7) | ≈ 2 206,9 |

Cả hai dưới ngưỡng 2,5 GB (còn dư ≈ 293-336 MB). Cơ sở ước: bộ cài 4.0.1 xấp xỉ tổng zip gói (1 576,0) cộng ≈ 53 MB ứng dụng, nên gói zip tính nguyên. Chưa tính gói vi↔de nếu có thêm; số thật chỉ có khi dựng bộ cài thật.

## Chưa kiểm
- Máy sạch (không có Python/VC++/WebView2 sẵn) và máy yếu (4 nhân): chưa chạy; mọi lần chạy trên chính máy dựng.
- Bản dựng chỉ là probe, không phải engine thật: không có FastAPI, ctranslate2, pywebview; xung đột DLL với các thư viện đó chưa thử. Chưa chạy trong bộ cài Inno.
- Chưa thử loại `onnxruntime\capi\onnxruntime.dll`; chưa thử ort nạp trong luồng nền của làn; chưa đo CPU/RAM trong bản dựng.
- Một wav (tiếng Anh, 13 s): VAD và nhãn chỉ so trùng với Python, không chấm chất lượng.
- Nén là xấp xỉ bằng `lzma` Python, không phải Inno Setup.

## Giữ lại ngoài kho (xóa được khi không cần)
`E:\LiveTranslate_work\p008_build_venv`, `p008_work\`, `p008_logs\`; `E:\LiveTranslate_build\p008\{base,full1,full2,full3}`.

<!--
===WCA-CHECKPOINT-START===
workflow: packaging (spike P-008; không sửa spec thật)
clause: clause_b_engine
component: spike
last_updated_by: coding-agent@2026-11-21#P008
last_updated_at: 2026-11-21T23:40:00+07:00

EXPERIENCES:
  - id: packaging-EXP-P008
    content: >
      onnxruntime pip 1.32.0 và sherpa-onnx 1.13.8 (mang onnxruntime.dll riêng) cùng chạy được trong PyInstaller onedir, cả hai thứ tự import, kết quả trùng Python.
      PyInstaller giữ hai onnxruntime.dll ở hai thư mục (sherpa_onnx/lib và onnxruntime/capi), không ghi đè; khi chạy chỉ dll của sherpa và pyd của pip được map.
      Không cần hidden import; flatbuffers/packaging không được gom nếu code không import.

UNSOLVED_PROBLEMS:
  - id: P008-U1
    content: Chưa kiểm trong engine thật (ctranslate2, fastapi, pywebview), bộ cài Inno, máy sạch/yếu; chưa thử loại onnxruntime/capi/onnxruntime.dll; DLL VC++ mới có thể lệch phép kiểm BUILD_INFO.

EVIDENCE:
  - claim: 3 bản dựng x 2 thứ tự import cho VAD và nhãn dấu câu trùng Python.
    how: packaging/spikes/p008/probe.py + probe.spec; results/packaging/p008_frozen*_*.json, p008_py_*.json
    result: so JSON bằng nhau 6/6; tổng byte 3 bản dựng bằng nhau 147 478 018.
    recorded_at: 2026-11-21
  - claim: thêm 55,7 MB đĩa (nén ~13,3 MB xấp xỉ); bộ cài 5.0.0 ước ~2,16 GB.
    how: so thư mục base và full1; lzma tar của 10 tệp mới.
    result: 55 703 462 B raw; 13 322 684 B xz.
    recorded_at: 2026-11-21

NOTES:
  - Chỉ ghi packaging/spikes/p008/** và results/packaging/p008_*; ngoài kho chỉ E:\LiveTranslate_work\p008_* và E:\LiveTranslate_build\p008\. Không git add/commit/push, không worktree, không ghi đè log.
===WCA-CHECKPOINT-END===
-->
