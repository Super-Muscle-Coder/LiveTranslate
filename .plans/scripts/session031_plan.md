# Plan phiên 031: scripts, TRÊN MÁY (S-030: dọn dẹp scripts)

Mã: S-030 (v5, đợt dọn dẹp) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn S-030 (`.plans/lanes/wave94.toml`; năm làn chạy song song: E-032, U-024, B-023, S-030, P-011).

**Không cần máy yên.** Đọc và làm đúng `.plans/v5/cleanup_policy_v5.md`; mọi quy tắc ở đó áp cho phiên này.

## Đọc trước
- `CLAUDE.md`;
- `.plans/v5/cleanup_policy_v5.md`;
- `.plans/v5/release_5_0_plan.md`;
- `CLAUDE.md` mục 4 (`scripts/` là công cụ khảo sát, mỗi thư mục một venv).

## Việc riêng của làn
1. Dọn `scripts/` **thận trọng**: đây là công cụ khảo sát, không vào bộ cài, và phần lớn có báo cáo dẫn tới.
   - **Chỉ dọn:** tệp tạm hoặc bản sao bỏ quên; `print` gỡ lỗi rõ ràng; mã bị chú thích bỏ; mã chết bên trong một script còn dùng.
   - **Không xóa** script nào mà một báo cáo trong `results/survey/**`, `results/bench/**` hay `.reviews/**` nhắc tên.
2. **D-4** (`v3_script_tool.py` dò thuật ngữ sai ngôn ngữ ở lượt tiếng Anh): tệp nằm ở `.reviews/tools/`, vùng của Orchestrator, nên phiên này **không** sửa. Chỉ xác nhận tệp đó không được script nào trong `scripts/` gọi tới.

## Kiểm cuối
- **Mốc và kiểm cuối:** `scripts/punct_survey/tests` (mốc 133), `scripts/a0_data/tests` (mốc 33), `scripts/log_tools` (mốc 20), cùng mọi thư mục test khác trong `scripts/` mà có venv. Mỗi bộ chạy bằng đúng venv của nó: `scripts\survey\.venv` hoặc venv mà `README` chỉ. Kiểm cuối ×3 sau lần sửa cuối.

## Giao
`results/survey/s030_report.md`, theo mục 5 của quy tắc chung.

## Vùng ghi
Chỉ ghi: `scripts/**` và `results/survey/s030_*`. Không ghi vào vùng của làn khác. Không `pip install` hay `npm install`.
