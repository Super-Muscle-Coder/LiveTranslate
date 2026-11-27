# Báo cáo P-011 (packaging, đợt dọn dẹp 94 + biểu tượng logo), 27/11/2026

Không dựng bộ cài (P-012 làm). Không đụng `results/` ngoài các tệp `p011_*`. Không git add/commit/push.

## 1. Việc riêng: biểu tượng (N19)
| Việc | Kết quả |
|---|---|
| Sao `.plans/v5/brand/livetranslate.ico` -> `packaging/installer/livetranslate.ico` | Xong; `cmp` giống hệt bản gốc |
| Inno: `SetupIconFile=livetranslate.ico` | Xong. Đường dẫn tính từ thư mục chứa `.iss`; `build_installer.py` chép ico vào `stage\` cạnh `.iss` |
| Inno: `UninstallDisplayIcon` | Đã sẵn `{app}\LiveTranslate.exe`; giữ (exe nay có biểu tượng) |
| PyInstaller `icon=` | Cả `engine.exe` và `LiveTranslate.exe` trong `engine.spec`; spec dừng (`SystemExit`) nếu thiếu tệp |
| Lối tắt Start Menu và Desktop | Không có `IconFilename`, nên dùng biểu tượng của `LiveTranslate.exe` |
| Cửa sổ pywebview | Không sửa mã. Ở Windows pywebview (winforms.py:242-251) lấy biểu tượng từ `sys.executable` bằng `ExtractIconW`, tức là từ `LiveTranslate.exe`. Tham số `icon=` của `webview.start` ghi "GTK/QT only" và nằm ở `engine/` (ngoài vùng ghi). **Chưa kiểm bằng mắt** trên bản dựng thật |
| `build_installer` dừng nếu thiếu | Xong (`ICON_FILE`, `bp.die`) |
| Không hiển thị số phiên bản trong app | Không thêm gì |
| Test | `tests/test_icon.py` mới, 5 test (ICO 9 cỡ, `.iss`, `.spec`, đường dẫn, dừng khi thiếu). `test_iss_data_root.py` chép ico vào thư mục stage của bộ cài nhỏ (mô phỏng đúng `build_installer`); không đổi kỳ vọng nào |

Mốc 159 -> 164 do thêm 5 test mới, không xóa test nào.

## 2. Bảng kiểm kê
| Đường dẫn | Loại | Bằng chứng | Đề xuất |
|---|---|---|---|
| `p010_app_smoke.py:16` `import shutil` | import thừa | AST: tên không dùng, chuỗi `shutil` chỉ ở dòng import | **Xóa (đã làm)** |
| `p010_upgrade_check.py:13` `import os` | import thừa | như trên | **Xóa (đã làm)** |
| `def`/`class`/hằng cấp module toàn `packaging/` | mã chết | script AST + đếm `\bname\b` trên toàn `packaging/`: chỉ lớp test (do unittest nạp) có 1 chỗ | Không có mã chết |
| `p010_app_smoke.py`, `p010_upgrade_check.py` | script chạy tay | `results/packaging/p010_report.md` dòng 29, 76, 80 dẫn tới | Giữ |
| `spikes/p008/probe.py`, `probe.spec` | spike | `results/packaging/p008_frozen*_*.json` là đầu ra của spike | Giữ |
| `*.bak`, `*.orig`, thư mục/tệp rỗng | tệp thừa | `find` không thấy | Không có |
| `print(` gỡ lỗi, khối mã bị chú thích | log/mã chú thích | grep: mọi `print` là đầu ra CLI có chủ đích hoặc `STOP:`; không có khối mã bị chú thích | Không có |
| Chú thích sai sự thật | chú thích | grep `2.x.0`, "mặc định false", "sẽ làm", TODO/FIXME/XXX: không có | Không có |
| Phụ thuộc thừa (`requirements-build.txt`) | báo | Chỉ báo, không sửa | Không kiểm sâu, xem mục "chưa kiểm" |
| `build_installer.py`, `smoke_portable.py`... docstring có `\L` không thoát | cảnh báo `SyntaxWarning` khi `ast.parse` (4 chỗ, dòng 3/48/283/331 của một tệp) | giữ, nghi ngờ: không đổi hành vi, chưa xác định tệp | Báo |

## 3. Rà khung K1-K12 (packaging chỉ rà vệ sinh chung: K6, K10, K11, K12; K3 ghi theo điều kiện)
| # | Áp cho | Cách rà | Kết quả |
|---|---|---|---|
| K1, K2, K4, K5, K7, K8, K9 | Không (không phải layer WCA/iWCA, không phục vụ route) | - | Không áp |
| K3 | Chỉ ghi nhận | Quét `WCA-CHECKPOINT-START` ở mọi `.py`, `.spec`, `.iss` | Thiếu khối ở: `assemble_packs.py`, `notices_diff.py`, `p010_app_smoke.py`, `p010_upgrade_check.py`, `tests/test_p009.py`, `spikes/p008/probe.py`, `probe.spec`. **Đề xuất, không sửa** (packaging ngoài layer; thêm khối nội dung là việc Orchestrator quyết). Khối có sẵn không nhắc hợp đồng cũ sai |
| K6 | Có | grep `"vi"|"en"|"ru"|"de"` trong `packaging/*.py` | Chỉ thấy trong script thử/smoke (`p010_*`, `smoke_installer.py`, `smoke_portable.py`): là dữ liệu thử, không phải nhánh xử lý sản phẩm. Không vi phạm |
| K10 | Có | Đọc bộ test; không có `skip` mới | Test duy nhất có điều kiện: `test_iss_data_root` (cần ISCC và không có bản cài thật); lý do còn đúng. Không test trùng hay mồ côi |
| K11 | Có | `portable_kit/README_TESTMACHINE.md` là README duy nhất; không có `README_dev.md` ở packaging; lệnh test ghi ở báo cáo P-010 | Không thấy README sai; không có README_dev (đề xuất, không bắt buộc) |
| K12 | Có | Byte đầu `pack_set.toml` (ASCII), `requirements-build.txt`; `.iss` có BOM UTF-8 vốn có | TOML không BOM. BOM của `.iss` là tệp Inno, không thuộc K12; giữ |

## 4. Đã làm
| Lô | Thay đổi | Test sau lô |
|---|---|---|
| 1 | Biểu tượng (mục 1) | 164 OK |
| 2 | Xóa 2 import thừa | 164 OK |
| 3 | `test_iss_data_root.py` chép ico vào stage (cần cho lô 1) | 164 OK |

## 5. Test bị xóa
Không có.

## 6. Mốc và số cuối
- Mốc trước khi sửa: 159 test OK (117 s).
- Kiểm cuối ×3 sau lần sửa cuối: **164 OK** ba lần (`p011_unittest_1..3.txt`: 61,9 / 55,6 / 98,6 s).
- Lệnh: `py -3.11 -m unittest discover -s packaging/tests`.

## 7. mtime (27/11/2026)
Lần sửa cuối: `tests/test_iss_data_root.py` 09:58:18; `p010_upgrade_check.py` 09:57:47; `p010_app_smoke.py` 09:57:46; `test_icon.py` 09:57:01; `build_installer.py`, `engine.spec`, `LiveTranslate.iss` 09:56:48; ico 09:56:47.
Log cuối: `p011_unittest_1` 09:59:21, `_2` 10:00:18, `_3` 10:01:58 (mới hơn mọi tệp đã sửa).

## 8. Chưa kiểm
- Chưa dựng PyInstaller hay bộ cài: biểu tượng trong exe, trình cài, lối tắt và cửa sổ pywebview chưa nhìn bằng mắt (P-012).
- `engine.spec` chạy với `icon=` chưa thử thật (test chỉ kiểm văn bản).
- Phụ thuộc thừa trong `requirements-build.txt` chưa đối chiếu.
- Tệp nào có `\L` không thoát trong docstring chưa xác định.

## 9. Khối checkpoint
```
workflow: packaging · session P-011 · 27/11/2026
Việc: biểu tượng logo (ico trong packaging/installer, SetupIconFile, icon= cho hai exe, build_installer dừng khi thiếu);
dọn 2 import thừa; không còn mã chết nào khác. 164 test OK ×3.
Chưa kiểm: dựng thật. Đề xuất: thêm checkpoint cho 7 tệp ngoài layer (Orchestrator quyết).
```
