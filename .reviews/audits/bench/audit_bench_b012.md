# Audit B-012 — gói `asr-en-parakeet` 2.0.0 (Parakeet Unified EN 0.6B)

Ngày: 16/11/2026. Người audit: Orchestrator. Làn `wave46`. Kết luận: **Pass**.

## Đã tự kiểm
- Phạm vi: `git status` chỉ có `bench/orders/asr-en-parakeet-2.0.0.json`, `results/bench/b012_*`, `results/survey/licenses/parakeet-unified-en-0.6b/`.
- Zip `E:\LiveTranslate_models\packs_v4\asr-en-parakeet-2.0.0.zip`: 663 044 500 B, SHA-256 `3ca83895311d99d71b651dfc52043b480b48ebde68bc3431ea05feff869ffbe3` (tự tính, khớp).
- Bốn tệp mô hình trong zip băm ra trùng SHA-256 của nguồn S-017 mà agent khai (encoder `6716910b…`, decoder `a5e22339…`, joiner `869f43f7…`, tokens `dc0b4584…`).
- `manifest.json`: 15 khóa, `version` 2.0.0, `manifest_version` 1, giấy phép NVIDIA Open Model License Agreement, `upstream_revision` `fe53cd885760c96b6a5f51a0bfd362cb4584a98b`, kèm văn bản giấy phép.
- Giấy phép: `source.txt` ghi URL trang NVIDIA, ngày, bản 24/10/2025, SHA-256 văn bản và HTML; thẻ HF và tệp sherpa cùng một giấy phép, không mâu thuẫn.
- `mt-envit5-1.1.0.zip` ở `packs_v4` trùng byte `packs_v3`.
- Thử khói: WER `v3dev-t1` 27,8 % so với 24,6 % của S-017 E1 (+3,2 điểm, trong ±5). Khác phương pháp (qua engine, partial bật) nên không phải lệch bất thường.

## Ghi nhận
- Văn bản giấy phép là bản trích từ HTML, chưa so từng chữ; `raw.html` (304 KB) được giữ làm gốc, chấp nhận.
- Chưa thử gói qua bộ cài (việc của P-006).
- Chưa kiểm `check_scope ... check` (chủ dự án chạy trên Windows).
