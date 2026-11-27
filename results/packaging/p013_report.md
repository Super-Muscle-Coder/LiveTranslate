# Báo cáo P-013 — dọn nợ packaging D10–D13 (wave 96, cục bộ)

Không dựng, không cài, không gỡ, không mở app đã cài, không chạy test engine. Không `git add/commit/push`, không ghi đè log. Chỉ ghi `packaging/**` và `results/packaging/p013_*`.

**Điều kiện đầu phiên:** lần đầu máy còn bản cài `%LOCALAPPDATA%\Programs\LiveTranslate`; tôi dừng và báo, chủ dự án gỡ. Sau đó kiểm lại: thư mục không còn, không có mục Live Translate trong Uninstall HKCU, không có tiến trình LiveTranslate/engine. (Registry HKLM chỉ kiểm ở lần đầu, lúc đó cũng không có.)

## Kết quả

- D10, D11, D12 xong; D13 chỉ báo cáo. `packaging/tests`: **169 OK ×3, 0 bỏ qua** (164 + 5 test mới).
- `py_compile -W error::SyntaxWarning` trên 22 tệp `.py` của `packaging/`: **0 lỗi** (`p013_pycompile.txt`).

## D10 — khối checkpoint cho 7 tệp

Khuôn theo `test_icon.py`; `EVIDENCE` chỉ trỏ tới tệp có thật trong `results/packaging/` (đã `ls` xác nhận).

| Tệp | Nguồn nội dung |
|---|---|
| `assemble_packs.py` | P-009, dùng ở P-010/P-012 |
| `notices_diff.py` | P-009 việc 4, P-010, P-012 |
| `p010_app_smoke.py` | P-010, P-012; ghi `--prefix` của P-013 |
| `p010_upgrade_check.py` | P-010, P-012; ghi `--prefix` |
| `tests/test_p009.py` | P-009, số test P-012 |
| `spikes/p008/probe.py` | P-008 |
| `spikes/p008/probe.spec` | P-008; chú thích `#`, đặt sau dòng `coding`, `ast.parse` vẫn qua (nội dung spec không đổi) |

Mỗi tệp chỉ thêm dòng (không xóa/sửa dòng cũ ngoài D11/D12), giữ CRLF của working tree.

## D11 — `\L`

`assemble_packs.py` docstring đổi thành chuỗi thô `r"""…"""` (cùng cách `p010_*.py` đang dùng). Lý do không thêm `\\`: docstring còn `packaging\assemble_packs.py`, trong đó `\a` là ký tự chuông, một lỗi im lặng; chuỗi thô sửa cả hai. Chỉ docstring đổi, không đổi hành vi.

## D12 — `--prefix`

- `p010_app_smoke.py`: `--prefix` (mặc định `p010`), tệp ra `<prefix>_app_<pha>_<stamp>.json`. Tiền tố chỉ gồm chữ, số, `_`, `-` (không cho `../`).
- `p010_upgrade_check.py`: script này **nhận `--out` bắt buộc** nên không có tên cố định `p010_` để đổi. Để `--prefix` có nghĩa, `--out` thành tùy chọn: bỏ `--out` thì ghi `<prefix>_upgrade_<pha>_<stamp>.json` trong `results/packaging/`. Có `--out` thì chạy y như cũ. Đây là suy diễn của tôi về ý D12; báo để Orchestrator xem lại.
- Docstring cả hai script ghi cách dùng. Ở `p010_app_smoke.py` bỏ `[--lanes ...]` khỏi dòng cú pháp vì script không có tham số đó.
- Test mới `tests/test_p013.py` (5 test): mặc định ra tên `p010_…`; `p014` ra tên `p014_…`; `save()` dùng đúng tiền tố (thư mục tạm); tiền tố sai bị từ chối; `default_out` của upgrade_check. Không chạy app, không cài, không ghi vào `results/`.
- Đã thử bằng tay: `--help` của upgrade_check hiện `--prefix`; `--prefix "a b"` bị từ chối.

## D13 — `requirements-build.txt` (chỉ báo cáo, không sửa)

Ba dòng: `pyinstaller==6.22.3`, `pyinstaller-hooks-contrib==2026.9`, `pefile==2024.8.26`.
- Không có `import PyInstaller`, `pefile` hay `hooks` trong `packaging/**/*.py` hay `engine.spec` (grep). PyInstaller được gọi như công cụ ngoài (`build_portable.py` bước 4).
- Tuy nhiên `pip show pyinstaller` (venv `E:\LiveTranslate_work\p008_build_venv`) cho `Requires: … pefile, pyinstaller-hooks-contrib …`: cả hai là phụ thuộc bắt buộc của PyInstaller 6.22.3, nên **không thừa** về chức năng; chúng được ghim tường minh để bản dựng lặp lại được. Kết luận: không có mục nào thừa thật. Không đề xuất xóa.

## Test và mtime

| Log | Kết quả | mtime |
|---|---|---|
| `p013_unittest_1.txt` | 169 OK | 16:05:58 |
| `p013_unittest_2.txt` | 169 OK | 16:06:25 |
| `p013_unittest_3.txt` | 169 OK | 16:07:22 |
| `p013_pycompile.txt` | 22 tệp, 0 lỗi | 16:07:28 |

Không tệp nào trong `packaging/` mới hơn `p013_unittest_1.txt` (`find -newer`, bỏ `__pycache__`). Không có test bỏ qua (`grep skipped` = 0), không có test bị xóa.

## K1–K12 (phần áp cho packaging)

Chính sách đặt K6, K10–K12 cho packaging; chỉ làm phần liên quan D10–D13: K6 không đụng (không thêm nhánh theo ngôn ngữ); K10 không test bỏ qua; K12 tệp mới/sửa giữ CRLF theo working tree, không BOM. Rà đầy đủ phần còn lại **chưa làm** (ngoài D10–D13).

## Chưa kiểm

- `p010_app_smoke.py` và `p010_upgrade_check.py` chưa chạy thật với `--prefix` (cần app đã cài; phiên này không được cài). Chỉ kiểm bằng test đường dẫn và `--help`.
- `probe.spec` chưa chạy qua PyInstaller (chỉ `ast.parse`); nội dung spec không đổi.
- Cách hiểu `--prefix` cho `p010_upgrade_check.py` (xem D12).
- Registry HKLM sau khi gỡ không kiểm lại.

## Khối checkpoint

```
# ===WCA-CHECKPOINT-START===
# workflow: packaging
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-27#P013
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: [results/packaging/p013_unittest_3.txt, results/packaging/p013_pycompile.txt]
# NOTES:
#   - D10 checkpoint cho 7 tệp, D11 docstring assemble_packs.py thành chuỗi thô, D12 --prefix cho hai script p010 (upgrade_check: --out tùy chọn), D13 chỉ báo: không có mục thừa.
#   - packaging/tests: 169 OK x3, 0 bỏ qua. Không dựng, không cài.
# ===WCA-CHECKPOINT-END===
```
