# Plan phiên P-003 — packaging, TRÊN MÁY (bộ cài 2.0.0)

Soạn: Orchestrator, 07/11/2026 · Hợp đồng 2.0.0 · Làn P-003 (`.plans/lanes/wave31.toml`) · Ước 2-4 giờ. **Điều kiện mở:** E-017 đã commit và push; `git status --short` trống (bắt buộc cho `--release`); snapshot; **máy không có bản Live Translate cài thật** (smoke cài từ chối chạy nếu có: gỡ bản 1.0.0 nếu đang cài); đủ ổ đĩa (~5 GB trống); Inno Setup đã cài; gói thật ở `E:\LiveTranslate_models\packs` (đủ vad, asr vi+en, mt vi→en và en→vi). Nguồn: `.plans/packaging/p002b_plan.md`, `.reviews/audits/packaging/audit_release_candidate_20261101.md`, `.plans/history/claude_md_status_log_v1.md` (các bản dựng 01-02/11).

## Việc
1. **Smoke chịu thư mục thử bẩn** (`packaging/smoke_installer.py`): hiện cứng `app_dir / "unins000.exe"` và, khi lần chạy trước bỏ dở, thư mục thử còn lại làm lần sau hỏng khó hiểu. Sửa: (a) trước khi chạy, nếu thư mục thử đã tồn tại và không rỗng thì **báo rõ** đường dẫn và danh sách và dừng với hướng dẫn (không tự xóa; xóa chỉ qua `build_guard.safe_remove` và tệp đánh dấu của smoke, như các script khác); (b) tìm trình gỡ bằng mẫu `unins*.exe` trong thư mục cài thay vì tên cứng, báo rõ nếu không có hoặc có nhiều. Thêm test (`packaging/tests`) cho hai nhánh.
2. **Dựng `--release` 2.0.0 từ cây sạch:** `py -3.11 packaging\build_installer.py --release --packs-dir E:\LiveTranslate_models\packs` với `--out` **đúng thư mục đã dùng cho bản 1.0.0** (xem `index.jsonl` và báo cáo P-002; `index.jsonl` chỉ thêm). Không dùng `--from-head`/`--reuse-ui-dist`. Kỳ vọng: tên `LiveTranslate-Setup-<sha7>-<ngày>.exe` (không có `-dirty`), kích thước ~1,07 GB, `BUILD_INFO.json`: `app_version = 2.0.0`, `dirty_tree=false`, ui dist mới (có `texts_en`, bảng làn), đủ gói; `THIRD_PARTY_NOTICES.txt` sinh ra, liệt kê đủ thành phần (so với bản 1.0.0; nêu thành phần mới/mất); ghi SHA-256 vào báo cáo.
3. **Smoke:** `smoke_installer.py app --app-dir ...` (kỳ vọng PASSED, số kiểm tra như bản trước) rồi `smoke_installer.py installer --installer ...exe` (kỳ vọng PASSED, 56 OK / 0 FAIL hoặc nhiều hơn nếu việc 1 thêm ca; nêu số). `unittest` packaging x3 xanh.
4. **AVG/diệt virus:** bộ cài chưa ký có thể bị chặn nhầm (đã xảy ra 02/11). Nếu bị chặn: khôi phục và **đối chiếu SHA-256** với bản ghi trước khi dùng, ghi vào báo cáo.
5. **Không giao ITM, không phát hành** ở phiên này: sau P-003 chủ dự án kiểm tay D-2 (kịch bản mục 7 roadmap v2). Phiên chỉ dựng, kiểm, báo cáo.

## Giao
`results/packaging/p003_report.md`: kết luận một dòng; Việc 1 (cũ → mới, test); đường dẫn và SHA-256 bộ cài; `BUILD_INFO` (các trường chính); khác biệt `THIRD_PARTY_NOTICES` so với 1.0.0; smoke app và installer (dòng tổng + nhật ký thô lưu trong `results/packaging/p003_smoke_*.json`); unittest x3; `check_scope ... check`; chưa kiểm. Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ bench/ scripts/`, tệp `results/` cũ. Không xóa ngoài `build_guard.safe_remove`; không `taskkill /IM`; không ký số; không tải thứ gì ngoài những gì `build_installer.py` đã tải theo thiết kế (WebView2 bootstrapper). Cây bẩn lúc bắt đầu thì **dừng**.

## Dừng và báo khi
Cây git bẩn; thiếu gói; ISCC không có; smoke hỏng ở chỗ không liên quan Việc 1; kích thước bộ cài tăng bất thường (> 1,3 GB) hoặc thiếu thành phần so với 1.0.0.
