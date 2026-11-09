# Plan phiên 011 — scripts, TRÊN MÁY (S-011: ghi chú đầu `scripts/survey/convert_ct2.py`)

Mã: S-011 (chặng 0 của v3) · Soạn: Orchestrator, 09/11/2026 · Bản 1.0 · Hợp đồng 2.0.0, **không đổi** · Làn S-011 (`.plans/lanes/wave35.toml`) · Ước 15-30 phút · Trên máy. **Điều kiện mở:** `git status --short` trống; chụp snapshot đợt 35.

## Làn và phạm vi ghi
- **Làn:** S-011 · **Làn song song:** U-010 (ui; bạn không đọc, không sửa).
- **Được ghi:** **chỉ** `scripts/survey/convert_ct2.py` và `results/survey/s011_*`. Mọi nơi khác chỉ đọc. Luật L1-L10 của `.plans/lanes.md` áp dụng.

## Bối cảnh
Hai tệp cùng tên `convert_ct2.py` là **hai công cụ khác nhau**, không phải hai bản lệch của một chương trình: (1) `scripts/survey/convert_ct2.py` là tập lệnh một lần của khảo sát S-001: chạy `ct2-transformers-converter.exe` với danh sách mô hình ghi cứng (đường dẫn `E:\LiveTranslate_models`, ghi nối vào `results/survey/s001_models.jsonl`); (2) `bench/workflows/build_pack/convert_ct2.py` là bộ chuyển đổi của đường dựng gói thật, dùng shim SentencePiece (chạy được với transformers 5.x). Tên giống nhau gây nhầm. v3 sẽ dựng gói dịch mới bằng bản của bench. Quyết định: **bản của bench là bản gốc**; bản khảo sát giữ làm lịch sử S-001 (không xóa, không đổi hành vi).

## Việc
1. Đọc cả hai tệp (bản bench chỉ đọc). Đối chiếu mô tả ở "Bối cảnh" với mã; nếu khác thì ghi trong báo cáo và **dừng**.
2. Thêm vào **đầu docstring** của `scripts/survey/convert_ct2.py` (tiếng Anh) một đoạn: tệp này là tập lệnh một lần của khảo sát S-001, giữ làm lịch sử; **không dùng để dựng gói**; đường dựng gói là `bench/workflows/build_pack/convert_ct2.py` (shim SentencePiece, bench `build-pack`); không sửa hành vi ở đây. **Không đổi dòng mã nào khác.**
3. Kiểm: `py -3.11 -m py_compile scripts\survey\convert_ct2.py` (thành công); `git diff -- scripts/survey/convert_ct2.py` chỉ thêm dòng trong docstring; `git status --short` chỉ có tệp này và `results/survey/s011_*`. Không chạy tập lệnh.

## Giao
`results/survey/s011_report.md` (ngắn): kết luận một dòng; diff dán nguyên; kết quả `py_compile`; `check_scope.py --lanes-file .plans\lanes\wave35.toml check` (nếu snapshot có); chưa kiểm. Không `git add/commit/push`.

## Không làm
Không sửa gì ngoài `allow`; không đụng `bench/`; không xóa hay đổi tên tệp; không chạy chuyển đổi mô hình; không đổi `JOBS` hay đường dẫn.
