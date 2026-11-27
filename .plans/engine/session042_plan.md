# Plan phiên 042: engine, TRÊN MÁY (E-032: dọn dẹp engine)

Mã: E-032 (v5, đợt dọn dẹp) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn E-032 (`.plans/lanes/wave94.toml`; năm làn chạy song song: E-032, U-024, B-023, S-030, P-011).

**Không cần máy yên.** Đọc và làm đúng `.plans/v5/cleanup_policy_v5.md`; mọi quy tắc ở đó áp cho phiên này.

## Đọc trước
- `CLAUDE.md`;
- `.plans/v5/cleanup_policy_v5.md`;
- `.plans/v5/release_5_0_plan.md`;
- skill `wca-implementation` (`00`–`08`);
- `engine/README_dev.md`;
- checkpoint của từng workflow.

## Việc riêng của làn
1. Dọn toàn `engine/` theo quy tắc chung (trừ `engine/engine.py`, `engine/engine.pyproj`):
   - mã chết trong `workflows/`, `cross_cutting/`, `main.py`;
   - `print` gỡ lỗi;
   - chú thích cũ về cờ `sentence_assembly` hay các phiên bản hợp đồng trước 2.8.0;
   - chú thích phiên bản cũ trong test mà I-001 đã liệt kê (`results/integration/i001_report.md`).
2. **Phụ thuộc:** đối chiếu `requirements.txt` và `requirements-nodeps.txt` với các import thật. Chỉ **báo** thư viện thừa, không sửa.
3. **Khối checkpoint** trong `services.py` của mỗi workflow: rút gọn các dòng đã lỗi thời nếu cần. Không xóa thông tin còn đúng.

## Kiểm cuối
- **Mốc trước khi sửa:** toàn bộ `engine/tests` một lần với `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all` (thư mục gói gộp v1 + v5) và `LT_MODELS_DIR=E:\LiveTranslate_models`. Mốc: 2767 + 8 với `packs`; với thư mục gộp có thể khác, ghi lại.
- **Kiểm cuối:** cùng lệnh ×3, sau lần sửa cuối.

## Giao
`results/engine/e032_report.md`, theo mục 5 của quy tắc chung.

## Vùng ghi
Chỉ ghi: `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và `results/engine/e032_*`. Không ghi vào vùng của làn khác. Không `pip install` hay `npm install`.
