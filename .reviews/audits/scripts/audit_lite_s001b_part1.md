# Audit nhẹ — S-001b-1 (phiên 002, scripts)

Ngày: 21/10/2026 · Người kiểm: Orchestrator · Phạm vi: toàn vẹn dữ liệu và đối chiếu chéo, **không** chạy lại phép đo (rerun nằm ở audit cuối sau phần 3).

**Kết luận: Đạt (cho phép mở phiên 003).** Hai điểm cần xử lý ghi ở mục 4; không chặn.

## 1. Đã kiểm (tự chạy, không tin báo cáo)

| Hạng mục | Cách kiểm | Kết quả |
|---|---|---|
| Số dòng, trạng thái | đọc `s001b_asr_threads.jsonl` | 37 dòng (Zipformer-vi 27, Parakeet 10), 37 `ok`; 0 `torch_imported`; 0 `noisy_baseline`; mọi dòng cùng bộ khóa |
| Cấu hình đúng plan | so `PLAN` trong `s001b_asr_threads.py` và nhật ký | khớp bảng Việc 3 |
| Thống kê | tính lại trung vị từ `decode_seconds` (10 lượt); `cpu_over_wall = cpu/wall`; tổng `decode_seconds` so `wall_seconds_total` | khớp (chênh chỉ do làm tròn 4 chữ số); `p95` = `max` với n = 10 như đã chốt |
| Văn bản ra | `text_chars_last` | hằng số theo mô hình (128 và 161) trên mọi cấu hình, tức số luồng không đổi kết quả nhận dạng |
| Tải nền | `baseline_cpu_pct` | 2,9-9,3%; 4 dòng 9,0-9,3% sát ngưỡng 10% (đạt, nhưng nền không hoàn toàn yên) |
| Phạm vi ghi | liệt kê thư mục | 5 tệp mã/README + 2 tệp kết quả `s001b_*`; không tệp S-001 nào đổi (mtime cũ); nhật ký `*.log` bị `.gitignore` |
| Bộ nhân | `s001b_common.derive_extra_sets` | đo từ topology, khớp bảng plan |

## 2. Đối chiếu chéo với S-001 (đoạn 10 s, cùng máy, hôm trước)

- Parakeet: tái lập tốt (E4 1 luồng 0,410 vs 0,432; 2 luồng 0,225 vs 0,226; 3 luồng 0,223 vs 0,223; 4 luồng 0,236 vs 0,230; P4 4 luồng 0,154 vs 0,154; P4 2 luồng 0,089 vs 0,078 là chênh lớn nhất, 13%). Nhận định "Parakeet trên E4 chậm hơn P4 khoảng 2,9 lần" **đã được hai lần đo độc lập xác nhận**, báo cáo phiên 002 ghi "chưa lặp lại" là quá dè dặt.
- Zipformer-vi: 1 và 2 luồng tái lập (P4 2 luồng 0,0145 vs 0,0149; E4 2 luồng 0,0361 vs 0,0357). **Vùng 3-4 luồng không tái lập**: P4 3 luồng 0,0391 (S-001) vs 0,0238 (S-001b), P4 4 luồng 0,0459 vs 0,0608, E4 3 luồng 0,0770 vs 0,0875. Chênh 15-65%, cùng chiều với phát hiện ở audit S-001 (vùng quá tải/áp sát số nhân bất ổn).
- Hệ quả: kết luận "**2 luồng là tốt nhất** trên bộ ≥ 4 CPU logic" đứng vững (mọi lần đo đều thấy); mọi con số ở 3 luồng trở lên chỉ trích dạng khoảng và đánh dấu bất ổn, không trích trung vị đơn.

## 3. Mục chặn của báo cáo agent đã đóng

- **Nguồn tài liệu (ô "chỉ đạt một phần"):** Orchestrator đã tra. ONNX Runtime, `onnxruntime_session_options_config_keys.h`: khóa `session.intra_op.allow_spinning` và `session.inter_op.allow_spinning`, giá trị "0" hoặc "1"; mặc định "1" (chờ bận bật) trừ bản dựng `ORT_CLIENT_PACKAGE_BUILD` thì "0". Intel OpenMP: `KMP_BLOCKTIME` mặc định 200 ms, giá trị `infinite` cho chờ vô hạn; `OMP_WAIT_POLICY` là biến chuẩn OpenMP (trang Intel đã tra không nhắc, cần tra thêm từ đặc tả OpenMP nếu muốn trích). Lưu ý: bản sherpa dùng có thể là bản dựng không-client; **chưa biết mặc định thực tế** của DLL đi kèm, nên "ORT chờ bận mặc định" vẫn là giả thuyết có cơ sở, chưa chứng minh.
- **Phiên bản ONNX Runtime:** vẫn chưa xác định (hai chuỗi 1.13.0 và 1.28.2). Không chặn; ghi nhận.

## 4. Điểm phải xử lý (không chặn phiên 003)

1. **Giả thuyết "mỗi session ORT có nhóm luồng riêng":** `cpu_over_wall` ≈ 1 + 3(t-1) (chặn trên bởi số CPU của bộ) khớp mọi dòng Zipformer (t = 1 → 1,0; t = 2 trên bộ 4 CPU → 3,9; P2 t = 2 → 1,9). Zipformer transducer có 3 session (encoder, decoder, joiner); nếu mỗi session mở nhóm `t - 1` luồng chờ bận thì "số luồng" của sherpa thực ra gấp khoảng 3 lần, và quy tắc "tổng luồng ≤ nhân - 1" phải tính theo số luồng HĐH thật. Kiểm rẻ và không đụng quy tắc cấm: ghi `psutil.Process().num_threads()` sau khi dựng bộ nhận dạng. Đã thêm vào plan phiên 003 (Việc 4a).
2. Nhật ký không ghi thời gian chờ nền; các khoảng nghỉ 90-150 s giữa vài cấu hình cho thấy có chờ. Phiên 003 ghi thêm `baseline_wait_seconds`.
3. Tệp `s001b_*` của phiên 002 không được sửa; trường mới thêm ở tệp phiên 003.

## 5. Bước kế

Mở phiên 003 (`session003_opening_prompt.md`). Audit nhẹ phần 2 trước khi mở 004.
