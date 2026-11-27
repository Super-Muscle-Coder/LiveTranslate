# Plan phiên 026: bench, TRÊN MÁY (B-023: dọn dẹp bench)

Mã: B-023 (v5, đợt dọn dẹp) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn B-023 (`.plans/lanes/wave94.toml`; năm làn chạy song song: E-032, U-024, B-023, S-030, P-011).

**Không cần máy yên.** Đọc và làm đúng `.plans/v5/cleanup_policy_v5.md`; mọi quy tắc ở đó áp cho phiên này.

## Đọc trước
- `CLAUDE.md`;
- `.plans/v5/cleanup_policy_v5.md`;
- `.plans/v5/release_5_0_plan.md`;
- skill `wca-implementation` (`00`–`08`);
- `bench/README_dev.md`.

## Việc riêng của làn
1. Dọn `bench/` theo quy tắc chung:
   - mã chết trong `workflows/` và `main.py`;
   - `print` gỡ lỗi;
   - chú thích cũ.
   - **Giữ** các order và script đo mà báo cáo `results/bench/**` dẫn tới.
2. **Phụ thuộc:** đối chiếu `requirements*.txt`. Chỉ **báo**.

## Kiểm cuối
- **Mốc:** toàn bộ bench một lần, không đặt `LT_PACKS_DIR` (mốc 906 + 8).
- **Kiểm cuối:** ×3, sau lần sửa cuối.

## Giao
`results/bench/b023_report.md`, theo mục 5 của quy tắc chung.

## Vùng ghi
Chỉ ghi: `bench/**` và `results/bench/b023_*`. Không ghi vào vùng của làn khác. Không `pip install` hay `npm install`.
