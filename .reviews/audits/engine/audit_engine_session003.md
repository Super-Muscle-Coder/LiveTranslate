# Audit E-003 (làn E-003) — capture_audio, inspect_audio_input

Ngày: 23/10/2026. Người audit: Orchestrator. Khung: `audit_skeleton_v2.md`.

## 1. Kết luận: **Đạt**
Không điều kiện chặn. Có một việc nhỏ cho phiên sau (mục 8) và rủi ro phần cứng (mục 7).

## 2. Phạm vi
Tệp khớp báo cáo: hai workflow mới, test tương ứng, `requirements.txt` (ba ghim). Không đụng `main.py` (ghi "Cần từ làn khác": ráp Router ở E-004/E-006/E-007). Không import chéo workflow.

## 3. Bằng chứng tự chạy
Test của làn: 136 passed + 2 skipped × 3 (khớp). Cây gộp 408 + 2 skipped. Test phần cứng bỏ qua mặc định, chưa tự chạy lại (cần máy chủ dự án).

## 4. Phép cắn
Agent báo 18/19 bị bắt (I5 vô nghĩa; chấp nhận lý do). Orchestrator thêm các phép riêng: bị bắt gần hết. Sống sót: **không xả hàng đợi khi mất thiết bị** — khoảng trống test thật: khối cũ có thể lọt sau khi mở lại, làm sai `seq/stream_ms`.

## 5. Đối chiếu hợp đồng
`audio_pcm_format` 16000/1/int16_le/30 ms lấy từ cấu hình, không cứng; notice đúng bộ; 424 vs `open_failed` theo C15; không trường thừa. Tiêu chí 4: `rg` import chéo rỗng; `16000|480|960` chỉ ở `.toml`; không torch/whisper trong `requirements.txt`.

## 6. Điểm dễ sai của plan
PortAudio callback chỉ `put_nowait`; pacing theo `t0` tuyệt đối; EOF đệm 0; soxr xả đuôi — đều có test cắn bắt được.

## 7. Cần từ Orchestrator / rủi ro
C14/C15/C16 chấp nhận (`too_quiet_rms_dbfs=-70` tạm). `realtime_factor>0`: nhớ khi bench cần tốc độ tối đa. `stream_ms` sau mất tiếng: E-006. Rủi ro: WASAPI trả toàn số 0 và MME −96,7 dBFS trên Realtek → cần `level-check` khi nói, theo từng host API. numpy 1.26.4 chưa kiểm với sherpa-onnx/ctranslate2 (E-004/E-005).

## 8. Việc chuyển phiên sau
Test khóa việc xả hàng đợi khi mất thiết bị; thử rút micro thật.
