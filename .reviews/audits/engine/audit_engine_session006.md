# Audit E-006 — `translate_live` (phiên tệp, `engine replay`) + `publish_subtitles`

Ngày: 23/10/2026. Người audit: Orchestrator. Plan: `.plans/engine/session006_plan.md`. Đợt 3 (∥ B-003).

## 1. Kết luận: **Đạt**

Chuỗi xử lý chạy đầu-cuối bằng `engine replay` trên mô hình thật (tôi tự chạy, mục 3.2). Thứ tự dừng L1-L11 đúng và bị test khóa (25/28 đột biến bị bắt). Hai đột biến sống (C5, C6) là hành vi đúng nhưng chưa có test khóa: chuyển thành điều kiện cho E-007, không chặn phiên này.

## 2. Phạm vi
- Chỉ ghi trong `engine/` theo `allow` của `.plans/lanes/wave3.toml`: `workflows/translate_live`, `workflows/publish_subtitles`, test của hai workflow, hai test hợp đồng, `tests/main`, `tests/e2e`, `engine/main.py`, `engine/README_dev.md`. Không sửa workflow đã có của E-001..E-005 (so nội dung). Không thêm thư viện.
- Hợp đồng 1.1.0 không đổi; `check_contract.py`: 18 workflow, 53 điểm giao tiếp, 97 kiểu, 0 lỗi.

## 3. Bằng chứng tự chạy (sandbox Linux 2 nhân, Python 3.11)

### 3.1 Test
| Bộ | Agent khai | Tôi chạy |
|---|---|---|
| Làn E-006 (`translate_live`, `publish_subtitles`, `main`, 2 test hợp đồng) | 192 passed ×3 | **192 passed ×3** |
| Cả `engine/tests` | 875 passed, 17 skipped | **875 passed, 17 skipped ×3** (715 + 160; 13 + 4) |

### 3.2 Đầu-cuối thật (`engine replay`, tiến trình con, mô hình thật)
Ba ca, tôi tự viết test riêng (`e2e3`) ngoài bộ của agent, gói dựng bằng `bench build-pack` từ `E:\LiveTranslate_models`:
- vi→en (Zipformer-vi + envit5): có `session_ready`, câu chốt, bản dịch, `session_ended` lý do `source_ended`; mã thoát 0.
- vi→vi (chỉ phụ đề): không có lời gọi dịch, không `translate_done`.
- `log_text = false`: nhật ký không có chữ nhận dạng hay bản dịch (quy ước 6).
Cả ba xanh. Bộ e2e của agent (`-m e2e`, 4 ca) tôi chạy được 3; ca en→vi (Parakeet, gói zip 661 MB) **chưa kiểm** ở sandbox.

### 3.3 Đột biến (28 phép, cây sao chép, `bite7`)
Bị bắt 25/28: C1-C4, C7-C20 (thứ tự dừng, lọc phiên, đếm câu rỗng, chế độ chỉ phụ đề, độ dài âm thanh, `stream_ms`, rollback, phiên thứ hai, prefix ổn định, `engine_version` trong `detail`, lỗi dịch dừng phiên, `session_ready`), D1-D7 (`seq` dưới khóa, không bỏ câu chốt khi đầy hàng, nối lại, giới hạn lịch sử, `message_sent`).
Sống:
- **C5** `_fail` chạy hai lần: mã có cờ chặn, nhưng không test nào bắn hai lỗi đồng thời.
- **C6** đang `failing` mà lý do kết thúc không ép thành `error`: mã đúng, không test khóa.
- **M1** `import-pack` cũng ráp chuỗi phiên: tương đương về hành vi (lazy import vẫn đúng), chỉ chậm hơn; chấp nhận.

## 4. Rà mã
- Dừng phiên ở luồng daemon riêng, không bao giờ trên luồng thu âm hay nhận dạng (tránh tự join). Hàng dịch không giới hạn để không mất câu chốt; giới hạn ở `publish_subtitles` chỉ bỏ chữ tạm.
- `publish_subtitles`: `seq` toàn cục, `history_max`, `subscribe(client_id, last_seq)` sẵn cho E-007.
- Main: `build_session_router` nạp chậm, `_LateBound` cắt vòng phụ thuộc; `import-pack` không nạp sounddevice/sherpa-onnx/ctranslate2.
- `session_start.detail` = chuỗi `key=value` nối bằng `;`, bắt đầu bằng `engine_version=`. Đúng plan, nhưng plan B-002 đã giả định giá trị là phiên bản trần (mục 6, lỗi plan của tôi).

## 5. Phát hiện và việc chuyển

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | Trung bình | C5: thiếu test hai lỗi đồng thời gọi `_fail` | Điều kiện E-007: thêm test khóa |
| F2 | Trung bình | C6: thiếu test "đang lỗi thì lý do là `error`" | Điều kiện E-007 |
| F3 | Thông tin | `start_session` chặn trong lúc nạp mô hình (vài giây) | E-007 gọi trong luồng riêng, không trên vòng sự kiện FastAPI |
| F4 | Thông tin | `publish_subtitles` ghi nhật ký khi đang giữ khóa toàn cục | E-007 đo; dời ra ngoài khóa nếu nghẽn khi nhiều giao diện |
| F5 | Thông tin | Tệp rất ngắn: `session_ready` có thể đến sau `source_ended` | Giao diện (U-001) không giả định thứ tự này |
| F6 | Thông tin | Định dạng `session_start.detail` chưa có trong hợp đồng | Ghi backlog 1.2.0 (mục 7) |

## 6. Chưa kiểm (ngoài khả năng sandbox)
en→vi Parakeet; Ctrl+C trên Windows; micro thật; trình khởi chạy và `cpu_affinity` trên Windows. Đề nghị chủ dự án chạy `engine\.venv\Scripts\python -m pytest engine\tests\e2e -m e2e -s -q` trên máy mình một lần.

## 7. Ghi chú đo
Độ trễ sandbox (2 nhân) cao hơn số agent (12 luồng): chốt câu trung vị 557 ms, dịch một câu p95 676 ms (vượt mức tối thiểu 500 ms của Bảng 7.2). Số này **không** dùng để kết luận; Cổng chặng 1 đo trên máy mức tối thiểu.
