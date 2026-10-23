# Audit B-002 (đợt 2, làn B-002) — `validate_dataset` + `run_replay`

Ngày: 23/10/2026. Người audit: Orchestrator. Khung: `audit_skeleton_v2.md`.

## 1. Kết luận: **Đạt**
Không điều kiện. Bốn việc nhỏ giao B-003 Việc 0b (mục 7); không việc nào chặn dùng. Phần chạy với engine thật và trên Windows là **chưa kiểm** (mục 6).

## 2. Phạm vi
Tạo: `bench/workflows/validate_dataset/` (6 tệp), `bench/workflows/run_replay/` (6 tệp), `bench/tests/validate_dataset/`, `bench/tests/run_replay/` (có `fakes/fake_engine.py`), `bench/tests/contract/test_b002_contract.py`, `bench/tests/main/test_main_b002.py`, `bench/tests/engine/test_engine_run_replay.py`, `bench/tests/e2e/test_e2e_replay.py`. Sửa: `bench/main.py`, `configs/bench.toml`, `requirements.txt` (+`psutil==7.2.2`, `soxr==1.1.0`), `pytest.ini`, `tests/conftest.py`, `tests/main/test_main_cli.py`, `README_dev.md`. Không có tệp ngoài `bench/`; không có `.wav` trong kho (âm thanh tổng hợp chỉ trong thư mục tạm của test).

## 3. Bằng chứng tự chạy (Linux, Python 3.11, 2 nhân)
- Cả bộ bench: **319 passed, 10 skipped × 3**. Agent khai 322 + 7 trên Windows (12 nhân): ba ô lệch là môi trường — hai test `engine` cần `engine\.venv\Scripts\python.exe` và thư mục zip, một test giới hạn nhân cần ≥ 3 CPU logic. Với `skipif` hạ xuống 2 trong khung phép cắn, test giới hạn nhân chạy và xanh.
- **Chạy thật qua Main** (`bench run --input`, engine giả đặt vào `engine_executable` của bản sao cấu hình): bộ dữ liệu do **chính `dt.py` sinh** (hai người nói, WAV 48 kHz); `cpu_core_limit=1`, `repeat_count=2`. Mã thoát 0, hai thư mục lần chạy, `run_manifest` đúng 13 khóa theo thứ tự, mỗi lần một `data_root` riêng, mọi lời gọi có `--mode cli`, stderr "giả lập 1 nhân (cpu_affinity [0])", không còn tệp `lt-bench-run-*` trong thư mục tạm.
- **Mốc `clip_offsets` đối chiếu độc lập với WAV ghép** (bản sao WAV do móc của engine giả giữ lại, đọc lại bằng `wave`): âm thanh có tiếng nằm đúng 1000–1500, 3500–4000, 6000–6500, 8500–9000, 11000–11500, 13500–14000 ms, trùng từng ms với `clip_offsets`; định dạng 16 kHz, 1 kênh, 16 bit, 16,0 s (lead 1 s, gap 2 s). Đoạn 48 kHz đổi về 16 kHz đúng độ dài.
- `validate-dataset` trên bộ `dt.py` (người nói chia theo `--test-speakers`): `{"dataset_id":"d1","ok":true,"clip_count":6,"speaker_count":2,"issues":[]}`, mã thoát 0. Khóa trong `configs.toml` trùng `dt.CLIP_KEYS`/`MANIFEST_KEYS`.

## 4. Phép cắn
Agent: 6/6 bị bắt. Orchestrator thêm 21 (khung `bite6/run.py`, đã sửa lỗi khung ở lượt đầu: lượt đầu thiếu `.contracts` nên báo "bắt được" giả, bỏ kết quả đó và chạy lại với nền xanh 181 passed): **17 bị bắt, 4 sống sót**.
- Bị bắt: thứ tự `clip_ids`; `log_text=false`; `realtime_factor` khác 1,0; `..` trong `audio_file` (cả hai workflow); tệp tạm không xóa sau thành công; lần lặp lỗi giữ `run_dir`; thiếu `import-pack`; mốc dạng `T` hoa; giới hạn nhân sai (test này cần ≥ 3 CPU nên chạy trên máy 12 luồng của chủ dự án, ở sandbox đã hạ ngưỡng để thử); `speaker_count` đếm `none`; dung sai độ dài; đáp án ở đoạn im lặng; `consent_ref` rỗng; validator ghi vào bộ dữ liệu; `W_SPLIT_NONE` cho loại khác; `ok` bỏ qua lỗi.
- Sống sót: (C1) không có khoảng lặng sau đoạn cuối dòng ghép; (C8, C9) giá trị mặc định của `timeout_margin_s`, `timeout_factor` (test chồng cấu hình nên mặc định không bị khóa); (C10) `started_wall_ms` lấy sau khi tiến trình đã khởi động. C1 giao B-003 Việc 0b-4. C8–C10: nhẹ, e2e thật sẽ lộ ngay (hết hạn 0 s giết mọi lần chạy); chấp nhận.

## 5. Đối chiếu hợp đồng
`run_cli` 200/400/404/422/502, `read_run` 200/404 (không 400 → `ValueError`); `validate_cli` 200/400/404; `replay_order` đúng 10 khóa, `run_manifest` 13, `clip_offset`, `resource_sample` đúng khóa; `W_SPEAKER_IN_BOTH_SPLITS` là cảnh báo (bộ D-1a chạy được); `--mode cli` ở mọi lời gọi (đóng F3 của audit E-001).

## 6. Chưa kiểm (trung thực)
Mọi thứ cần Windows hoặc engine thật: (a) `venv\Scripts\python.exe` là trình khởi chạy sinh tiến trình con — lấy mẫu, đặt affinity và giết theo cả cây là mã đúng về nguyên tắc nhưng chưa chạy trên Windows; (b) `bench run` với `engine replay` thật (chờ E-006; test `e2e` sẵn, bật bằng `LT_E2E=1` + `LT_PACK_ARCHIVES_DIR` + `LT_MODELS_DIR` khi audit E-006); (c) số CPU/RAM của engine thật; (d) bộ `ds-clean` thật chưa có.

## 7. Việc giao B-003 (Việc 0b của plan, bản 1.1)
1. **`cpu_percent` chia theo máy được giả lập.** Hiện chia cho số CPU logic của máy (plan R6 của tôi viết vậy). Với `cpu_core_limit=N` kết quả thấp hơn thật (N=2, máy 12 luồng, chạy kín hai nhân → ~17% thay vì 100%) và so ngưỡng Bảng 7.2 ("Tổng CPU ứng dụng dùng, p95", % của **máy mục tiêu**) sẽ lạc quan. Lỗi của plan, không phải của agent. Sửa: chia cho `cpu_core_limit` khi có.
2. **Biến `LT_*`** có hai nghĩa giữa bench và engine (`LT_PACKS_DIR`: thư mục gói đã cài ở bench, thư mục zip ở engine); docstring `test_engine_run_replay.py` còn ghi tên cũ. Thêm bảng vào README, không đổi tên.
3. **`build_pack` kiểm tệp từ vựng** của gói `ct2_seq2seq` (từ audit E-005).
4. **Test khoảng lặng cuối dòng ghép** (C1).

## 8. Quyết định ngoài plan (chấp nhận)
`--mode cli` do Services thêm (cấu hình `engine_mode`) thay vì Main chèn — một chỗ duy nhất, có test khóa; biến `LT_PACK_ARCHIVES_DIR`; `clip_ids` trùng → 400; manifest/`dataset_dir` thiếu → 404; lần lặp lỗi xóa `out_dir/<run_id>` của lần đó, giữ `data_root` để chẩn đoán; giới hạn độ dài `label` sao cho `run_id` ≤ 64; miền giá trị `tuning` do bench đặt thêm (số luồng ≥ 1, 0 ≤ min ≤ max).
