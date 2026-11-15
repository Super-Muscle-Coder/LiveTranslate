# P-005 — bộ cài Live Translate 3.0.0, 15/11/2026

**Kết luận:** dựng được bộ cài 3.0.0 (`--release`, cây sạch, 4 gói với mt-envit5 1.1.0); smoke app PASSED, smoke installer 3/3 PASSED, cài đè từ 2.0.0 đạt (một mục gỡ, mt-envit5 1.0.0 → 1.1.0, dịch được), thuật ngữ v3 xuất hiện ở bản cài đè lẫn bản cài mới. Có hai điểm lệch cần Orchestrator biết (ui/dist dùng lại; script cài đè của tôi có 3 dòng FAIL do giả định sai, không phải lỗi sản phẩm).

## Phiên bản và test
- `engine/configs/engine.toml`: `app_version` 2.0.0 → **3.0.0** (`engine_version` giữ 0.1.0). Commit `5ab7fc9`.
- Test ghim số phát hành: **không có** cần sửa. `test_installer_logic.py:208` truyền `"2.0.0"` như dữ liệu giả; mọi `2.0.0` khác trong `packaging/tests` và `engine/tests` là phiên bản gói/npm/hợp đồng, không đọc `engine.toml`.
- unittest `packaging\tests` x3: **131 tests OK** mỗi lần (`p005_unittest_{1,2,3}.txt`).

## Bộ cài
- `E:\LiveTranslate_build\p002\LiveTranslate-Setup-5ab7fc9-20261115.exe`
- **1 069 658 255 B (1069,7 MB)**, dưới ngưỡng 1,3 GB. **SHA-256 `af54cd517ca3d913f7d84e1018106bd4278ecef4ffa2eef0bd258f40783890c2`.**
- Lệnh: `py -3.11 packaging\build_installer.py --release --packs-dir E:\LiveTranslate_models\packs_v3 --out E:\LiveTranslate_build\p002` (230,4 s). Nhật ký: `p005_build_stdout.txt`, `p005_build_stderr.txt`.
- BUILD_INFO: `git_head=5ab7fc9685023fc1e80abab9163145068adb9454`, `dirty_tree=false`, `release=true`, `app_version=3.0.0`, `source_files=103`, PyInstaller 6.22.3, Python 3.11.9, Inno Setup 7, `forbidden_found=0`, `onnxruntime_dll_count=1`, DLL VC++ thống nhất từ System32 v14.52.37025.0; notices 32 pip / 3 npm / 0 chưa giải quyết.
- Gói: asr-en-parakeet 1.0.0, asr-vi-zipformer 1.0.0, **mt-envit5 1.1.0** (zip sha256 `12016a83…7ce2`, 277 710 856 B), vad-silero 1.0.0.
- **`ui_dist`: "reused existing ui/dist (newer than sources)"** — lệch kỳ vọng của plan ("dựng mới"). Script tự quyết vì ui/dist (10/11 10:35, 3 tệp, tree sha256 `3b21e2868ac037d992d2a9d08dc6823ec2257d3b6eae12a92598c33710f442d5`) mới hơn mã nguồn theo mtime; commit ui gần nhất là 10/11 10:40. Không truyền `--reuse-ui-dist`. Chưa chứng minh dist khớp nguồn hiện tại; muốn chắc phải xóa `ui/dist` (ngoài làn packaging) rồi dựng lại.

## Smoke
- `smoke_installer.py app`: **PASSED** (`p005_smoke_app.txt`, 10 dòng OK).
- `smoke_installer.py installer --clean-work` x3: **3/3 PASSED**, mỗi lần 81 dòng OK, 0 FAIL (`p005_smoke_installer_{1,2,3}.txt`). Bao gồm cài lần đầu, mở từ lối tắt, replay vi→en, cài đè giữ dữ liệu, gỡ /KEEPDATA, cài lại, gỡ xóa dữ liệu, ba ca C2.

## Cài đè từ 2.0.0 và kiểm thuật ngữ (`p005_overinstall.txt`)
Script tạm (thư mục scratchpad, không vào kho) dùng hàm của `smoke_installer.py`, dưới `run_smoke\ov_*`.
- Cài 2.0.0 (`1373a82`) với `/DIR` và `/DataRoot` thử: một mục gỡ, `DisplayVersion=2.0.0`, `packs\mt-envit5` phiên bản **1.0.0**.
- Cài đè bản 3.0.0 (silent): đúng một mục gỡ (`DisplayVersion=3.0.0`), đúng một `unins*.exe`, `packs\mt-envit5` phiên bản **1.1.0** (nhật ký cài: "Pack mt-envit5 imported", ba gói còn lại "already in data root: skipped"), không còn 1.0.0 (thư mục gói không mang phiên bản trong tên; phiên bản đọc từ `manifest.json`), tệp người dùng còn nguyên, `LiveTranslate.exe` mở được (cửa sổ, cổng, `/`=200, `/settings` không token=401, WM_CLOSE mã 0, không tiến trình mồ côi).
- **Ba dòng FAIL trong nhật ký là lỗi giả định của script, không phải lỗi sản phẩm:** (1) hai kiểm tra tra khóa `mt-envit5-1.0.0`/`-1.1.0` trong tên thư mục, mà tên thật là `mt-envit5` (phiên bản đúng như trên); (2) bản 2.0.0 chưa có lệnh `translate-text` nên bước dịch "trước" trả rc=2, không có đối chứng 2.0.0. Tổng "OVERINSTALL FAILED" của script là do các dòng này.
- Gỡ xong: không còn mục gỡ nào; khóa AppId không còn trong registry.

**Thuật ngữ** (`engine.exe --mode cli translate-text`, vi→en, câu lấy từ bộ phát triển `b010-dev-vi`, không dùng bộ kiểm tra). Kết quả giống nhau ở bản cài đè và bản cài mới (`pack_ids=['mt-envit5']`):

| Mã câu | Thuật ngữ gói | Bản dịch |
|---|---|---|
| t1-01-4 | cổng thanh toán → payment gateway | The other five categories are all related to **payment gateway**. |
| t1-17-3 | đóng băng mã nguồn → code freeze | That's before **code freeze** on Thursday. |
| t1-03-1 | kiểm tra tải → load test | It does the same thing, but adds a **load test** step before implementation. |

Cả ba dạng đích xuất hiện (lưu ý: chỉ so khớp chuỗi đích; bản dịch tiếng Anh không phải thước đo chất lượng ở đây). Không có đối chứng "trước" từ 2.0.0 nên chưa chứng minh dạng đích do glossary chứ không do mô hình tự dịch.

## check_scope
`.reviews/tools/check_scope.py --lanes-file .plans\lanes\wave42.toml check`: `ok=true`, P-005 7 tệp (đều `results/packaging/p005_*` thêm mới ở thời điểm kiểm; thêm `p005_report.md` sau đó), B-010 0, ngoài làn 0, cấm 0.

## Chưa kiểm
- Đọc cửa sổ cài/gỡ bằng mắt (smoke chỉ chạy silent).
- AVG/diệt virus; máy tối thiểu; không ký số.
- ui/dist có khớp nguồn hiện tại không (xem trên).
- Dạng đích thuật ngữ do glossary mà không phải do mô hình (thiếu đối chứng 2.0.0 và đối chứng bản 1.0.0 của gói dưới 3.0.0).
- Cài đè từ 1.0.0.
- Script cài đè chưa vào `packaging/` (không có test); chỉ nhật ký thô nằm trong kho.
