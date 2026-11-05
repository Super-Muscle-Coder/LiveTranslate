# Audit E-014a-code (phiên 021c, cloud) — kết luận: **Đạt có điều kiện**

Orchestrator · 05/11/2026 · Nhánh `cloud/e014a-code` @ `8660609` (31 tệp, +1673/−240). Lời khai của agent là lời khai; số dưới đây do Orchestrator tự chạy lại.

## 1. Chạy lại

| Kiểm | Agent khai | Orchestrator chạy lại |
|---|---|---|
| Môi trường | Linux, Python 3.13.18 | Linux, **Python 3.11.17** (đúng phiên bản dự án), thư viện ghim đúng `requirements.txt` trừ `pywebview` |
| pytest toàn bộ | 17 failed, 2224 passed, 48 skipped | **17 failed, 2224 passed, 48 skipped** (74,6 s); đúng 17 test hợp đồng của E-014b (translate_live 6, publish_subtitles 3, manage_packs 3, manage_settings 2, export_diagnostics 1, contract_config 1, web/contract_coverage 1) |
| Phạm vi ghi | 31 tệp trong `engine/**`, `results/engine/e014a_*` | Khớp: không tệp nào ngoài `allow`; không đụng `engine/tests/spikes/**`, `engine.py`, `engine.pyproj`, `requirements*` |
| Cấm PyTorch | không có | không có trong venv sạch |

Lưu ý khi tự chạy: chạy pytest ở **nền** (`nohup … &`) sẽ treo ở `test_ctrl_c_during_a_file_session…` vì tiến trình nền bỏ qua SIGINT; chạy foreground thì qua. Không phải lỗi mã.

## 2. Phép cắn tự chạy lại (trên cây nhánh, khôi phục sau mỗi phép)

| Phép | Cắn | Kết quả |
|---|---|---|
| (a) gốc `stream_ms` | `_origin = 0` | **8 đỏ** |
| (c) làn tạm dừng bỏ câu dở | bỏ chốt nốt, `_open = None` | **6 đỏ** |
| (d) làn tạm dừng vẫn nhận âm thanh | bỏ kiểm cổng đầu `_process` | **5 đỏ** |
| (h) trung gian dịch hai lần | bỏ bộ nhớ dùng chung | **1 đỏ** |
| (k) khóa mặc định | `translate_model_lock = "none"` | **2 đỏ** |

Hai lần cắn đầu của Orchestrator ở (c) và (d) (đặt ngân sách im lặng bằng 0; bỏ cờ `settling`) cho **xanh**; đã phân tích: hai phép đó là cắn tương đương (đường `_flush` dự phòng vẫn chốt câu; im lặng nội bộ vốn không mở đoạn mới), không phải test yếu. Phép cắn đúng nghĩa (bỏ câu dở, bỏ kiểm cổng) đều đỏ.

## 3. Đọc mã

- `recognize_speech`: gốc `_origin` đặt ở khối đầu của lần chạy và đặt lại sau `_settle`; mọi đầu ra đổi về `stream_ms` phiên qua `_stream_ms`; `accept` đưa khối cho mọi run dưới `order_lock`, làn đóng cổng bỏ khối theo thứ tự so với mục cổng nên không rơi chunk; `set_gate` 404/409 đúng hợp đồng; mô hình dùng chung có `_GuardedModel` (giải mã tuần tự giữa hai làn: an toàn, chấp nhận vì làn tạm dừng chỉ chốt câu dở).
- `translate_text`: `_lock` chỉ giữ ngắn; khóa theo mô hình mặc định; trung gian dùng chung qua `shared` theo `(mô hình, chiều, chuỗi vào)`; `_evict` không bỏ mô hình đang giữ.
- `translate_live`: một làn `lane_id = 1`, `set_lane_gate` sau `begin_recognition`; không đụng phần của E-014b.
- Test cũ bị sửa: chỉ hình dạng payload theo 2.0.0 (đã đối chiếu danh sách); không nới ngưỡng, không xóa test.

## 4. Điều kiện và việc chuyển tiếp

| # | Việc | Ai | Mức |
|---|---|---|---|
| C1 | **Cổng G0 chưa chạy**: an toàn luồng CT2 và câu "giảm". Mặc định `per_model` là phương án an toàn đã khóa bằng test | E-014a-G0 (máy bạn, gói thật) | **Chặn** E-014b chỉ khi muốn bật `"none"`; không chặn nếu giữ `per_model` |
| C2 | **`allocate_segment_id` không có trong hợp đồng** (nối trực tiếp qua Main giữa hai workflow, trái quy ước 3). Quyết định: bỏ cầu nối; `recognize_speech` giữ bộ đếm **một cho cả phiên, mọi làn** (đã có sẵn dạng dự phòng `_own_segment_id`, đã có test dùng chung giữa làn); hợp đồng 2.0.1 sửa câu "translate_live gán segment_id" thành "segment_id duy nhất toàn phiên (bộ đếm của recognize_speech, chung mọi làn)" | Orchestrator sửa hợp đồng; E-014b gỡ cầu nối | Trung |
| C3 | **Bench vỡ**: `bench/workflows/score_run/configs.toml` khớp chặt `^decode_ms=(\d+\.\d)$`, nhật ký 2.0.0 là `decode_ms=<x.y>;lane=<n>`. Cần phiên bench nhỏ cho phép đuôi `;lane=\d+` (hoặc quyết định khác), kèm test | Phiên bench (làn riêng, nhỏ) | Trung |
| C4 | R1-03 (R-001): `end()` trả về khi luồng nền còn sống (hết `end_join_timeout_ms`) rồi xóa run; mã mới của E-014a giữ nguyên hành vi đó. Xử lý ở E-014b | E-014b | Thấp |
| C5 | Chưa kiểm: VAD Silero thật, số luồng OS thật, đo 50 lần đổi cổng, e2e gói thật, Windows | E-014a-G0 | — |

Merge được phép sau C1-C5 được ghi nhận (C2-C4 là việc của phiên sau, không chặn merge).
