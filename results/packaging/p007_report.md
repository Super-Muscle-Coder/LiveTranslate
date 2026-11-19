# Báo cáo P-007 — bộ cài 4.0.1 (giao diện U-017)

**Kết luận:** bộ cài 4.0.1 dựng đạt từ cây sạch `9f9f53e`, 1629,0 MB (≤ 1,8 GB), 7 gói; smoke app PASSED; smoke installer: lần đầu FAILED (ba tệp gỡ, lỗi đã biết), sau đó 3/3 PASSED liên tiếp; cài đè từ 4.0.0 và dịch vi→en đạt. **Bước 6 (nhìn thấy giao diện) CHƯA làm bằng mắt** — xem mục riêng.

## Bộ cài
`E:\LiveTranslate_build\p002\LiveTranslate-Setup-9f9f53e-20261119-2.exe`, 1 629 005 342 B, SHA-256 `b9bf99e623c886dbc4478501612d4198a2c82bc2605942fd7083fcf4e365b361` (tự tính lại: khớp).
`BUILD_INFO`: `app_version=4.0.1`, `dirty_tree=false`, `git_head=9f9f53e4…`, 7 gói đúng SHA-256 như `p006_report.md`, `forbidden_found=0`, VC++ DLL thống nhất System32 v14.52.37025.0.
- Lần dựng 1 (`p007_build.txt`): `…-20261119.exe` (SHA-256 `dd00a060…`) — build **dùng lại** `ui/dist` cũ ("newer than sources"), không chạy `npm run build`. Không dùng exe này.
- Lần dựng 2 (`p007_build_2.txt`): xóa `ui/dist` (thư mục đầu ra bị git bỏ qua) rồi dựng lại; build chạy `npm run build`. Hash cây dist của hai lần trùng (`4031b8cb…`): nội dung UI không đổi. Exe lần 2 là bản dùng cho mọi bước sau.

## unittest
`unittest discover packaging\tests` ×3: 135 OK ×3 (`p007_unittest_{1,2,3}.txt`).

## Smoke
- **app:** PASSED, 0 FAIL (`p007_smoke_app.txt`).
- **installer lần 1:** FAILED, ba tệp gỡ (`unins000/001` 0 B, `unins002` thật) — lặp lại lỗi P-003/P-004/P-006, nguyên nhân vẫn chưa rõ. Nhật ký `p007_smoke_installer_1_failed.txt`; bằng chứng `p007_smoke1_evidence/` (`setup1-3.log`, `unins_listing.txt`, `smoke_installer_results_run1.json`).
- Hai lần kế (`p007_smoke_installer_{2,3}_refused_leftovers.txt`) không chạy được: smoke từ chối vì thư mục thừa của lần 1; không phải kết quả kiểm.
- **Chạy lại với `--clean-work`, cùng exe:** 3/3 PASSED, 0 FAIL, mỗi lần "exactly one" tệp gỡ (`p007_smoke_installer_r2_{1,2,3}.txt`, `p007_smoke_r2_{1,2,3}_setup1.log`). Đạt điều kiện "3 lần sạch liên tiếp".
- Nhật ký không bị ghi đè; các tệp đổi tên (không xóa).

## Cài đè từ 4.0.0 (`p007_overinstall.txt`, script `p007_step5_script.py`)
Cài 4.0.0 (`c40092c`) rồi cài đè 4.0.1 silent: một khóa gỡ, `DisplayVersion=4.0.1`, đúng một `unins*.exe`, `BUILD_INFO app_version=4.0.1`, đủ 7 gói đúng phiên bản, tệp người dùng còn; dịch vi→en qua `mt-envit5` ("…payment gateway", "…code freeze on Thursday"); app chạy (cửa sổ hiện, GET / 200, /settings 401, WM_CLOSE thoát 0, không tiến trình mồ côi); gỡ xong không còn mục nào.
Kết quả script: **TOTAL FAIL: 1**. Dòng FAIL là phép so hash cây `ui/dist` do chính script này viết (cách băm khác cách của build nên không thể khớp `ui_dist_tree_sha256`), không phải lỗi bộ cài. Kiểm lại riêng bằng SHA-256 từng tệp: `index.html`, `index-B1Tr5c7G.css`, `index-Di5-OKOB.js` trong `dist\engine\ui\dist` **trùng từng tệp** với `ui/dist` của repo. Nhật ký giữ nguyên, không sửa.

## Bước 6 — giao diện
- Làm được: CSS đã cài chứa các token U-017 (`#020202`, `#0f1b2d`, `#fffdf6`); tệp UI đã cài trùng `ui/dist` của repo.
- **Chưa làm: nhìn cửa sổ ứng dụng đã cài.** Phiên này chỉ chạy kiểm khói không hiển thị; không chụp hay xem màn hình, nên chưa xác nhận bằng mắt.
- Lệch mô tả: plan viết "page light and ivory lines", còn `ui/src/kit/tokens/tokens.css` ghi nền trang **smoke black `#020202`**, chữ/đường ivory; nền sáng (paper) chỉ khi `prefers-color-scheme: light`. Cần chủ dự án xem hộp thoại thật và cho biết đó có phải theme mong muốn.

## Chưa kiểm
- Nguyên nhân lỗi ba tệp gỡ ở lần cài đầu của exe mới (lặp lại lần thứ năm).
- Máy yếu (ITM), máy thiếu WebView2, đọc cửa sổ cài/gỡ bằng mắt, bộ cài chưa ký số.
- Giao diện đã cài chưa được xem bằng mắt (trên).
- Tệp `results/packaging/p007_*` chưa commit.
