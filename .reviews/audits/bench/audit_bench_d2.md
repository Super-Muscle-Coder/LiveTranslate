# Audit D-2 — `build_pack` chuyển Marian

Ngày: 18/11/2026. Người audit: Orchestrator. Làn `wave52`. Kết luận: **Pass**.

## Đã tự kiểm
- Phạm vi: `bench/workflows/build_pack/{convert_ct2,services}.py`, `bench/README_dev.md`, `bench/tests/build_pack/test_convert_branch.py`, `results/bench/d2_*`.
- **So byte bằng `cmp`:** `d2_envit5/mt-envit5-1.0.0.zip` trùng `packs/mt-envit5-1.0.0.zip`; `d2_opus/mt-opus-en-ru-1.0.0.zip` và `mt-opus-ru-en-1.0.0.zip` trùng bản ở `packs_v4`. Đường shim cũ không hồi quy; đường Marian mới cho đúng đầu ra S-018/B-014.

## Lời khai
- `build_pack` + `contract` 228 passed ×3; phép cắn ép đường shim → 2 đỏ.
- Nguồn Marian cần thêm `ct2_options.json` bằng tay (repo HF không có): ghi nhận, chấp nhận.
