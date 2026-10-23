# Audit B-001 (đợt 1, làn B-001) — khung bench + `build_pack`, bốn gói tạm

Ngày: 23/10/2026. Người audit: Orchestrator. Khung: `audit_skeleton_v2.md`. Làn song song E-004 còn đang chạy; biên bản tích hợp đợt 1 viết sau khi E-004 xong.

## 1. Kết luận: **Đạt**
Không điều kiện. Một quyết định cho mục "Cần từ Orchestrator" (mục 7) và hai lưu ý vận hành (mục 8).

## 2. Phạm vi
29 tệp trong `bench/` (không kể venv/cache), khớp danh sách báo cáo. Ngoài kho: bốn zip ở `E:\LiveTranslate_models\packs\`, `ct2_options.json` cạnh bản gốc envit5 — đúng plan. `check_scope.py check` chưa chạy được vì chưa chụp snapshot trước đợt (người vận hành chạy khi cả hai làn xong).

## 3. Bằng chứng tự chạy (Linux, Python 3.11, bản sao mã từ máy)
- `pytest bench/tests`: **163 passed, 6 skipped × 3** (khớp báo cáo). Test chéo engine chạy với `manage_packs` của cây sau E-002b.
- **Dựng lại độc lập** ba gói từ tệp nhà phát hành tải riêng trong sandbox (zipformer tarball sha256 khớp `48d0fdc9…`), dùng đúng `bench/orders/*.json` (chỉ đổi đường dẫn): sha256 zip **trùng từng bit** với zip trên máy — `vad-silero` `7ce8f6f8…3307e82`, `asr-vi-zipformer` `67ec3717…41dd245`; `asr-en-parakeet` `4eb1210e…5c16c8e` trùng giá trị agent báo (zip 661 MB vượt giới hạn chép nên so với số báo cáo). Dựng xác định được trên hai hệ điều hành.
- `mt-envit5` (chép từ máy, 277 MB): sha256 zip `502c83e1…f63d3c5` khớp báo cáo; `model.bin` sha256 `e8a3d9be…ff8e` **trùng** bản chuyển đổi S-001 ghi trong `results/survey/s001_models.jsonl`.
- `engine import-pack` thật cả bốn gói: mã thoát 0, `files_verified` 2/5/5/7. Bố cục đúng `pack_file_layouts` (`encoder.onnx`, `decoder.onnx`, `joiner.onnx`, `tokens.txt`; `model.bin`, `config.json`, `source.spm`, `target.spm`, `ct2_options.json`), không tệp thừa (`test_wavs`, `bpe.model` không có).
- Chạy thật từ gói đã nhập: VAD nạp được; Zipformer `1.wav` → "NHỮNG NƠI ĐÃ KHỐNG CHẾ ĐƯỢC CĂN BỆNH"; Parakeet `0.wav` → "Well, I don't wish to see it any more, observed Phebe…" (`model_type=""`); envit5 vi→en "It was a nice day, so we went for a walk in the park.", en→vi "Cuộc họp sẽ bắt đầu lúc 9 giờ sáng mai." theo `ct2_options.json`.

## 4. Phép cắn
Agent: 5/5 bị bắt. Orchestrator thêm 5, **5/5 bị bắt**: thời điểm mục zip theo đồng hồ; nén deflate tệp mô hình; `files` không sắp tên; `manifest_version = 2`; `torch` có trong `sys.modules` khi nhập `main`.

## 5. Đối chiếu hợp đồng
`pack_build_order` 17 khóa, `pack_archive` 5 khóa; nhãn 200/400/404/500; zip một thư mục gốc, tên mục `/`, manifest 15 khóa; `shared_values.toml` của bench trùng nguyên văn hợp đồng 1.1.0 (có test). Không ghi cứng ngôn ngữ/mô hình trong `bench/workflows`.

## 6. Điểm dễ sai của plan
Đều tránh: hash tính trên tệp đã đặt vào gói, `ZIP_STORED` cho mô hình, thời điểm mục cố định, shim tokenizer, decoder Zipformer không có bản int8, không dùng thuật ngữ D-1. Phát hiện tốt của agent: `zipfile` trên Windows tự đổi `\` thành `/` nên phải đọc `orig_filename` để kiểm.

## 7. Cần từ Orchestrator — quyết định
`vad-silero.upstream_revision` = `asr-models (sha256 9e2449e1…1fd6)`: **chấp nhận**. Tệp ONNX lấy từ bản phát hành `asr-models` của k2-fsa (không có commit), ghim bằng sha256 nội dung là cách ghim chặt hơn tên nhánh. Ghi vào danh sách xác minh trước phát hành (cùng nhóm với giấy phép Zipformer-vi, envit5): bản chụp `LICENSE` của snakers4 lấy ở nhánh `master`.

## 8. Lưu ý vận hành
- Agent đã gõ `pkill -f "python -"` trong Git Bash khi làn E-004 đang chạy — có thể đã giết tiến trình Python của làn kia. Vi phạm tinh thần L4. Khi audit E-004 sẽ kiểm báo cáo của E-004 có lần chạy nào bị ngắt bất thường không. Thêm vào `lanes.md` luật cấm lệnh giết tiến trình theo mẫu (việc của Orchestrator).
- Thư mục tạm `lt_b001_data`, `lt_b001_decoy`, `lt_b001` trong `%TEMP%` có thể xóa.
- Shim chuyển đổi chỉ hợp mô hình dạng T5 có `spiece.model`; OPUS-MT (Marian) cần thử lại khi làm gói thay thế.

## 9. Commit
Chờ E-004 xong, audit tích hợp đợt 1, rồi: `CAC:` B-001 (`check_scope.py paths --lane B-001` hoặc `git add bench`), `CAC:` E-004, `OAC:`.
