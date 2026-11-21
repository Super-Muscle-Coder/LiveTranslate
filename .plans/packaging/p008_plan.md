# Plan P-008: packaging, TRÊN MÁY (thử nghiệm: onnxruntime cùng sherpa-onnx trong bản dựng PyInstaller)

Mã: P-008 (v5, thử nghiệm trước A2) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.5.0 · Làn P-008 (`.plans/lanes/wave68.toml`).
Chạy trên máy. **Cần mạng** để cài gói vào venv tạm.

## Đọc trước

- `results/engine/e025_design.md` mục 5: kích thước, phiên bản, hai `onnxruntime.dll`;
- `packaging/engine.spec`, `packaging/build_portable.py`, `packaging/requirements-build.txt`;
- `results/packaging/p007_report.md`.

## Mục tiêu

Kiểm **sớm và rẻ** rủi ro có thể làm hỏng cả phương án A: trong một bản dựng PyInstaller onedir, onnxruntime (bản pip) và sherpa-onnx (mang `onnxruntime.dll` riêng) có cùng chạy được không, và bản dựng nặng thêm bao nhiêu. **Không đụng vào bản dựng sản phẩm.**

## Việc

1. **Venv dựng tạm, ngoài kho:** `E:\LiveTranslate_work\p008_build_venv`.
   - Cài `engine/requirements.txt` và `packaging/requirements-build.txt`.
   - Cài thêm `onnxruntime==1.32.0` và `tokenizers==0.23.3`, **không** kéo theo `huggingface_hub` (cài `--no-deps` hoặc ghim đúng như E-025).
   - Không sửa `engine/requirements.txt`.
2. **Chương trình thử** `packaging/spikes/p008/probe.py`, chỉ dùng cho thử nghiệm này. Lần lượt:
   - import `sherpa_onnx`, chạy Silero VAD trên một wav ngắn;
   - import `onnxruntime` và `tokenizers`, nạp `E:\LiveTranslate_models\punct_horizon_small\` (bản `model_quantized.onnx`), đặt dấu cho 3 câu vi/en/ru;
   - chạy lại Silero VAD sau khi onnxruntime đã nạp;
   - in ra đường dẫn `onnxruntime.dll` mà mỗi thư viện đang dùng, nếu đọc được.

   Thử cả hai thứ tự import.
3. **Dựng bằng spec riêng** `packaging/spikes/p008/probe.spec`, kiểu onedir, không UPX, đầu ra `E:\LiveTranslate_build\p008\`.
   - Chạy bản dựng **3 lần** ngay trên máy này. Kết quả dấu câu và VAD phải trùng với khi chạy bằng Python.
   - Ghi cách PyInstaller gom hai DLL: tên, đường dẫn, có ghi đè nhau không.
4. **Kích thước thêm:** so thư mục dựng của probe khi có và khi không có `onnxruntime` + `tokenizers`. Ước tính bộ cài 5.0.0 gồm: 4.0.1, cộng tiếng Đức, cộng gói `horizon_small` (231,6 MB), cộng thư viện mới. So với ngưỡng 2,5 GB.
5. **Không** sửa `packaging/engine.spec` hay `build_installer.py` thật. Nếu cần hidden import hoặc hook riêng thì ghi vào báo cáo để áp vào spec thật ở phiên sau.

## Giao

Báo cáo `results/packaging/p008_report.md`:
- kết quả chạy theo từng thứ tự import, trong Python và trong bản dựng;
- cách gom hai DLL;
- hidden import hoặc hook cần dùng;
- kích thước thêm và ước tính bộ cài;
- mục **chưa kiểm**: máy sạch, máy yếu.

Kèm khối checkpoint.

## Không làm

- Chỉ ghi `packaging/spikes/p008/**` và `results/packaging/p008_*`. Ngoài kho chỉ ghi `E:\LiveTranslate_work\p008_*` và `E:\LiveTranslate_build\p008\`.
- Không đụng `%LOCALAPPDATA%\LiveTranslate`, không cài app.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Bản dựng crash hoặc cho kết quả khác chạy bằng Python ở bất kỳ thứ tự import nào.
- Cài onnxruntime kéo theo PyTorch.
