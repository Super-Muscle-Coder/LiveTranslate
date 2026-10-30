# Audit tích hợp đợt 8 (E-009b ∥ U-004 ∥ B-004)

Orchestrator · 30/10/2026 · Ba biên bản làn: `engine/audit_engine_session011.md`, `ui/audit_ui_session004.md`, `bench/audit_bench_session004.md`

**Kết luận: Đạt có điều kiện.**
- **C1 (làm ngay, trong lần commit này):** `.gitignore` bản 1.2, và đưa vào git 5 tệp mã chưa từng được commit (R1).
- **C2 (trước Cổng chặng 2):** làm phép đo máy ổn định lại (R2). Hiện cùng một máy mạnh có thể bị xếp từ "khuyến nghị" xuống "dưới tối thiểu" giữa hai lần đo, và mức "dưới tối thiểu" tắt chữ tạm.

## 1. Chuỗi đã chạy thật

| Chuỗi | Kết quả |
|---|---|
| Engine web + `ui/dist` + Chromium | Kiểm tra máy với đoạn mẫu thật 44,1 kHz, đo lại, chẩn đoán tải về, `replaced`, tắt máy chủ exit 0; token không có ở stderr, nhật ký, gói chẩn đoán |
| `engine replay-web` + giao diện đầy đủ | Giữ chỗ phiên (409), phụ đề hiện, gói đang dùng 409 qua HTTP và qua trang Gói, 1001 khi tắt |
| Phiên tệp ở chế độ web + nút "Dừng" | `session_stopped` sau bản dịch cuối; hai trang giao diện đổi trạng thái đúng |
| `bench run-ui` → `engine replay-web` → giao diện chỉ phụ đề → `bench summarize` | Exit 0, Bảng U tự tính trùng số của bench (xem audit B-004 mục 4) |

## 2. R1 — Mã nguồn bị `.gitignore` bỏ qua (nặng, quy trình)

`.gitignore` 1.1 có mẫu chung `packs/` và `models/` (để chặn gói và trọng số mô hình). Hai mẫu này cũng khớp **thư mục mã nguồn**:

| Tệp | Từ phiên | Trên GitHub |
|---|---|---|
| `ui/src/screens/pages/packs/PacksPage.tsx`, `use_packs.ts`, `walkthrough.yaml`, `tests/page.test.tsx` | U-003 (commit `29b4720`) | **không có** |
| `bench/tests/models/test_installed_packs.py` | B-001 | **không có** |

Hệ quả: bản `master` trên GitHub không biên dịch được giao diện (`tsc`: TS2307). Trên máy chủ dự án mọi thứ chạy vì tệp vẫn nằm trên đĩa, còn `git status` không báo gì vì tệp bị bỏ qua. Các audit trước của tôi chạy trên cây lấy thẳng từ máy (cả tệp bị bỏ qua) chứ không trên bản clone sạch, nên không bắt được. **Đây là lỗ hổng quy trình của Orchestrator.**

Sửa:
1. `.gitignore` 1.2 thêm hai dòng ngoại lệ `!ui/src/screens/pages/packs/` và `!bench/tests/models/`. Đã kiểm bằng `git check-ignore`: 5 tệp mã không còn bị bỏ qua; `*.wav` (đoạn mẫu), `packs/x.zip`, `…/models/a.onnx`, `bench/models/m.bin` vẫn bị bỏ qua.
2. Commit `CAC:` lần này đưa 5 tệp vào git.
3. **Quy trình mới cho mọi audit từ nay:** dựng cây từ commit (`git archive <HEAD>`), phủ đúng các tệp làn đã đổi, rồi so số test với số agent khai. Nếu lệch, tìm tệp bị bỏ qua trước khi kết luận. Sau mỗi lần push, chủ dự án chạy `git status --short --ignored` trên các thư mục mã (lệnh có trong lệnh commit).

## 3. R2 — Phép đo máy không ổn định (cần làm trước Cổng chặng 2)

Nguồn: nhật ký `E:\LiveTranslateData\webtest\logs` của chủ dự án, ngày 28/10. Máy i5-12450HX, 31,7 GB RAM, cắm sạc. Bảy lần đo trên cùng máy, cùng hai đoạn mẫu:

| Lần | Giờ | Mức | Chốt câu đoạn vi (ms) | Chốt câu đoạn en (ms) | `decode_ms` câu chốt en (ms) |
|---|---|---|---|---|---|
| 1 | 18:18 | minimum | 78-531 | 391-1422 | 344-672 |
| 2 | 18:23 | below_minimum | 156-641 | 2813-3500 | 922-1469 |
| 3 | 18:24 | below_minimum | 78-672 | 4016-4625 | 969-1672 |
| 4 | 18:26 | minimum | 94-562 | 359-1375 | 328-609 |
| 5 | 18:32 | below_minimum | 110-531 | 422-1625 | 375-828 |
| 6 | 18:37 | below_minimum | 62-594 | 531-1485 | 438-609 |
| 7 | 18:41 | recommended | 62-563 | 266-782 | 203-344 |

"Chốt câu" ở đây là `value_ms` của `final_emitted`, gần nhưng không đúng hẳn `finalize_ms` engine dùng.

Đọc bảng:
- **Đoạn tiếng Việt ổn định** (dưới 0,7 s ở mọi lần). **Đoạn tiếng Anh** (Parakeet, bộ mã hóa ~650 MB, `asr_threads = 1`) dao động tới 6 lần.
- **Thời gian giải mã thuần** (`decode_ms`) của câu tiếng Anh cũng dao động 5-8 lần: máy **tính chậm hơn thật** ở một số lần, không phải chờ VAD. Ở lần 2-3, chốt câu lớn hơn nhiều so với giải mã: hàng đợi dồn lại vì giải mã chậm hơn thời gian thực.
- Máy rảnh **không** cho số tốt hơn: lần 1 chủ dự án đang mở Edge và Visual Studio vẫn ra `minimum`, các lần tắt hết lại ra `below_minimum`.
- Sandbox của Orchestrator (2 nhân) cũng dao động: hai lần liên tiếp ra 1234 rồi 1566 ms.
- Phép gộp "giá trị lớn nhất của ~10 mẫu" (plan E-009 C1 của Orchestrator) **khuếch đại** dao động nhưng không phải nguồn gốc.

Hệ quả: hồ sơ máy quyết định tuning. `below_minimum` → `partials_enabled: false`, nên một máy mạnh có thể chạy **không có chữ tạm** tùy lần đo.

Giả thuyết cần đo, chưa phải kết luận:
1. Windows hạ ưu tiên hoặc tiết kiệm năng lượng cho tiến trình nền (EcoQoS, chế độ hiệu quả), hoặc xếp luồng nhận dạng duy nhất lên nhân tiết kiệm điện (12450HX có 4 P + 4 E).
2. `asr_threads = 1` quá ít cho Parakeet.

Việc cho phiên engine kế tiếp (đề xuất E-009c):
- (a) Thí nghiệm trên máy chủ dự án: 10 lần đo mỗi điều kiện (mặc định; tắt điều tiết năng lượng của tiến trình; ưu tiên cao; `asr_threads` 2), ghi `decode_ms`.
- (b) Phép đo bền hơn: nhiều câu hơn hoặc lặp đoạn mẫu, gộp theo p95 trên ≥ 20 mẫu đúng nghĩa Bảng 7.2.
- (c) Cân nhắc đo lại một lần khi kết quả sát ngưỡng.

Ngưỡng Bảng 7.2 giữ nguyên.

## 4. `asr_rtf` hai cách (backlog mục 14)

| Cách đo | Giá trị |
|---|---|
| Engine, `machine_profile.measurements.asr_rtf`: CPU cả tiến trình / giây âm thanh, gồm chữ tạm, dịch, VAD (sandbox 2 nhân, hiệu chuẩn) | 0,72-0,78 |
| Bench, `asr_rtf_median`: `decode_ms` câu chốt / độ dài câu (lần chạy `ds-quiet`, cùng máy) | 0,043 |
| Tổng `decode_ms` câu chốt / tổng âm thanh (cùng lần chạy) | 0,022 |

Hai đại lượng khác nhau 16-30 lần, nhưng cùng tên. Giao diện hiện số của engine với nhãn "Hệ số nhận dạng… dưới 1 nghĩa là máy theo kịp lời nói": người dùng hiểu sai.

Đề xuất cho 1.3.0: đổi chú thích hợp đồng của số engine thành "tải CPU của engine trên mỗi giây âm thanh", và đổi chữ trên giao diện (U-006). Bench giữ RTF giải mã. Chủ dự án quyết.

## 5. Điểm hợp đồng cần sửa chữ (1.2.1, không đổi hình dạng)

1. `subtitle_stream_close_codes.try_later`: quá số kết nối là từ chối bắt tay **HTTP 403**, 1013 chỉ còn cho gửi chậm (audit E-009b F2).
2. `run_score.unassigned_segments`: "ngoài mọi cửa sổ gán `[start, end + gap_assign_ms]`" (audit B-004 F1).
3. Ghi chú rủi ro: trình duyệt tự in địa chỉ WebSocket có token vào console khi nối hỏng (audit U-004 N2).

## 6. Việc kế tiếp

- Commit (C1) theo lệnh Orchestrator đưa.
- **S-002 mở được ngay:** đủ manifest D-1a (`ds-clean`, 6 bộ khó, `ds-terms`, `ds-silence`, `ds-calibration`; `validate-dataset` ok cả 7 bộ mới, 28-30/10). Lưu ý cho S-002: `ds-disfluent` có từ đệm ("à, ừm, ừ, ờ") không ghi trong đáp án (40/40 đáp án trùng kịch bản); bỏ từ đệm khỏi bản nhận dạng trước khi chấm và báo cả hai số. `ds-quiet` có 10/40 đoạn đỉnh trên -18 dBFS (nói nhỏ không đều).
- Đợt kế: E-009c (R2 + F1, F2 của E-009b) và U-006 (chuốt UX, `.plans/ui_ux_polish_backlog.md`, chờ chủ dự án đánh dấu màn hình) cùng S-002.
