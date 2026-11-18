# Plan phiên P-006 — packaging, TRÊN MÁY (bộ cài 4.0.0: thêm tiếng Nga)

Soạn: Orchestrator, 18/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** · Làn P-006 (`.plans/lanes/wave56.toml`) · Ước 3-5 giờ. **Điều kiện mở:** D-3 và U-016 đã audit đạt và commit; `git status --short` **trống** (bắt buộc cho `--release`); chụp snapshot wave56; máy **không có bản Live Translate cài thật** (gỡ nếu có); ổ E trống ≥ 10 GB. Đọc trước: `CLAUDE.md` (1, 4, 5, 6, 7), `.plans/packaging/p005_plan.md` và `results/packaging/p005_report.md` (mẫu), `packaging/` (`build_installer.py`, `installer_logic.py`, `installer/LiveTranslate.iss`, `smoke_*.py`), `.docs/LiveTranslate_02_KyThuat.md` mục 4.8, 4.12, 5 (WebView2, thư viện native, bản zip), `results/consistency/r005_findings.csv` (R5-002, R5-016, R5-018), `.plans/v4/b0_results.md`, `.plans/v4/s5a_results.md`.

## Nguồn gốc
v4: nhóm A giữ gói tiếng Anh 1.0.0 (S5-A); nhóm B thêm tiếng Nga (gói `asr-ru-vosk`, `mt-opus-en-ru`, `mt-opus-ru-en`; vi↔ru qua tiếng Anh); engine 3 làn, thuật ngữ theo chặng (E-023), ngưỡng chọn mức tiếng Anh giọng Việt (D-3); ui ba làn và khối cấu hình thu gọn (U-013..U-016). Chủ dự án quyết (18/11): **kèm ba gói tiếng Nga** trong bộ cài (chấp nhận ~1,6 GB), **không ký số**.

## Việc
1. **Bộ gói phát hành** (ngoài kho): tạo `E:\LiveTranslate_models\packs_release_v4\` và chép đúng 7 zip: `vad-silero-1.0.0`, `asr-vi-zipformer-1.0.0`, `asr-en-parakeet-1.0.0` (**từ `packs_v3`**, không phải 2.0.0), `mt-envit5-1.1.0`, `asr-ru-vosk-1.0.0`, `mt-opus-en-ru-1.0.0`, `mt-opus-ru-en-1.0.0`. Ghi SHA-256 từng zip, đối chiếu số đã audit (B-010, B-014; `asr-en-parakeet-1.0.0` `4EB1210E…`).
2. **`installer_logic.py`**: kiểm bộ gói đủ cho **vi, en, ru**: một vad; asr phủ cả ba; mỗi cặp nguồn/đích khác nhau **tới được trực tiếp hoặc qua tiếng Anh tối đa một lần** (đúng luật `resolve_route` của hợp đồng); không trùng `pack_id`. Danh sách ngôn ngữ bắt buộc của bộ cài là hằng có tên (ranh giới nội dung bộ cài, R5-019), ghi chú lý do. Test cho bộ đủ, thiếu asr ru, thiếu `mt-opus-ru-en`, trùng `pack_id` (hai bản `asr-en-parakeet`).
3. **`build_installer.py`**: mặc định `--packs-dir` = `packs_release_v4` (R5-016); bỏ mục loại trừ mồ côi `engine/engine.py` (R5-018); ngưỡng kích thước bộ cài (nếu có) nâng có tên, ≤ 1,8 GB.
4. **Chuỗi chào `.iss`** (R5-002): sửa câu "English and Vietnamese language packs are included; no internet connection is needed" thành nêu đủ **Vietnamese, English, Russian** và ngoại lệ WebView2 (cần mạng chỉ khi máy chưa có Microsoft Edge WebView2 Runtime; không có thì mở bằng trình duyệt). Giữ giọng văn và độ dài hiện có; tiếng Anh như các chuỗi khác.
5. **Phiên bản**: `app_version = "4.0.0"` trong `engine/configs/engine.toml` (dòng duy nhất của engine được sửa); test ghim `3.0.0` làm phiên bản ứng dụng trong `packaging/` và `engine/tests`: liệt kê, chỉ sửa số phát hành.
6. **Kiểm tĩnh**: `py -3.11 -m unittest discover packaging\tests` ×3.
7. **Điểm dừng commit**: báo "đã xong việc 1-6, chờ commit" kèm danh sách tệp; chủ dự án commit `CAC:`, push, `git status --short` trống, chụp lại snapshot, báo tiếp.
8. **Dựng `--release`** từ cây sạch: `py -3.11 packaging\build_installer.py --release --packs-dir E:\LiveTranslate_models\packs_release_v4 --out E:\LiveTranslate_build\p002` (không `--from-head`/`--reuse-ui-dist`). Kỳ vọng: `app_version=4.0.0`, `dirty_tree=false`, `ui_dist` dựng mới, 7 gói, kích thước ≤ 1,8 GB.
9. **Smoke**: `smoke_installer.py app` PASSED; `smoke_installer.py installer --clean-work` **3 lần liên tiếp**, nhật ký thô `results/packaging/p006_smoke_installer_{1,2,3}.txt`; FAIL lần nào thì **dừng, không dọn**, giữ log.
10. **Trên bản cài**: danh sách gói có đủ 7; **dịch thử** qua bản đã cài (lệnh `translate-text` hoặc cách smoke đang dùng): vi→en, en→vi, en→ru, ru→en, vi→ru (qua tiếng Anh) mỗi hướng một câu từ bộ phát triển hoặc FLORES (không bộ kiểm tra); đầu ra ru có chữ Kirin; thuật ngữ v3 áp ở vi→en (như P-005) **và** ở vi→ru qua chặng tiếng Anh (E-023). Dán mã câu và bản dịch.
11. **Cài đè từ 3.0.0** (`E:\LiveTranslate_build\p002\LiveTranslate-Setup-5ab7fc9-20261115.exe`): cài 3.0.0 vào thư mục thử với `/DataRoot` thử, cài đè bằng bản mới (silent); kiểm: một mục gỡ; app chạy; có đủ 7 gói, gói Nga có mặt; dịch thử en→ru. Nhật ký `p006_overinstall.txt`; FAIL do giả định của script thì sửa script và chạy lại, **không** ghi "PASSED" khi nhật ký có FAIL (bài học P-005).

## Giao
`results/packaging/p006_report.md`: kết luận một dòng; bộ gói phát hành (SHA-256); thay đổi `installer_logic`, `build_installer`, `.iss`, phiên bản và test đã sửa; đường dẫn + SHA-256 + kích thước bộ cài; `BUILD_INFO` chính; smoke app; smoke installer ×3; dịch thử 5 hướng; cài đè từ 3.0.0; unittest ×3; `check_scope`; **chưa kiểm** (máy yếu: ITM; máy sạch thiếu WebView2).

## Không làm
Không sửa ngoài `packaging/**`, `results/packaging/p006_*` và dòng `app_version` của `engine/configs/engine.toml`. Không sửa hợp đồng, ui, bench, phần engine khác, gói, `results/` cũ. Không xóa ngoài `build_guard.safe_remove`; **cấm `taskkill /IM`**; không ký số; không `git worktree`; không đưa `asr-en-parakeet-2.0.0` vào bộ cài.

## Dừng và báo khi
Cây git bẩn lúc mở; SHA-256 gói khác số đã audit; thiếu ISCC; smoke hỏng; bộ cài > 1,8 GB; cài đè còn hai mục gỡ hoặc thiếu gói Nga; dịch ru ra không phải chữ Kirin.
