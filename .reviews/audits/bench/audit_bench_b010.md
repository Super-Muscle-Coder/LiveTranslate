# Audit B-010 (15/11/2026, Orchestrator v3)

**Kết luận: Đạt.** Gói `mt-envit5-1.1.0` mang bộ thuật ngữ v3 làm mặc định, mô hình giữ nguyên, kết quả dịch trên thư mục dữ liệu trống trùng hoàn toàn v3 đã đo.

## Tự chạy lại trên máy
- SHA-256 `packs_v3\mt-envit5-1.1.0.zip` = `12016a83…fb7ce2` (khớp lời khai). Ba gói 1.0.0 trong `packs_v3` trùng SHA-256 với `packs\`.
- `manifest.json` của 1.1.0: `version` 1.1.0, `glossary_file` = `glossary.json`.
- So chuỗi `(source, translation)` từng câu, Orchestrator tự viết lệnh so (không dùng `b010_compare.py`):
  test vi→en 73/73 với `s5v3-vi`; test en→vi 80/80 với `s5v3-en`; dev vi→en 170/170 với `v3c-vi-1`; dev en→vi 174/174 với `v3c-en-1`.
- Kiểm byte các tệp mô hình: dựa vào `b010_bytecheck.txt` (chưa tự chạy lại; tương đương bản dịch 497/497 là bằng chứng gián tiếp đủ mạnh).
- `git status`: chỉ có tệp mới `results/bench/b010_*`, không tệp nào ngoài làn.

## Ghi nhận
- Bộ mặc định của gói **không áp ở đường dịch hai chặng** (qua tiếng Anh); chỉ bộ người dùng được áp. Không ảnh hưởng 3.0.0 (chỉ vi↔en, dịch trực tiếp). Ghi cho v4 khi thêm ngôn ngữ.
- Khi trùng `source_term`, bộ người dùng thắng (`translate_text/entities.py:288`).
- Chưa kiểm: nhập gói qua bộ cài thật (việc của P-005), build lần hai để so tính tái lập.
