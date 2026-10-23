# Audit tích hợp đợt 2 — E-005 ∥ B-002

Ngày: 23/10/2026. Người audit: Orchestrator.

## 1. Kết luận: **Đạt**
Hai làn không chạm tệp của nhau; cây gộp xanh; hợp đồng 0 lỗi.

## 2. Giao nhau và phạm vi
- E-005 chỉ ghi trong `engine/`, B-002 chỉ ghi trong `bench/`; tệp dùng chung mỗi bên có chủ (`engine/requirements.txt` → E-005; `bench/requirements.txt`, `bench/main.py` → B-002). Hai làn không cài thư viện vào venv của nhau.
- Tôi không biết người vận hành đã chụp `check_scope.py snapshot` trước đợt 2 hay chưa; phạm vi kiểm bằng danh sách tệp trên đĩa (mtime) và so mã không đổi của các workflow đã có. Không có tệp ngoài `allow`.
- Ghi chú: `engine/engine.pyproj` (Visual Studio) mtime cũ, không do đợt này; tệp `.venv` và `.pytest_cache` ở gốc kho và trong `engine/` được `.gitignore` che.

## 3. Bằng chứng (cây gộp `w2`: wave 1 + E-005 + B-002 + `.contracts` 1.1.0)
- Engine: **715 passed, 13 skipped × 3** (529 + 186 = 715; 7 + 6 = 13).
- Bench: **319 passed, 10 skipped × 3** trên 2 nhân Linux (322 + 7 của agent trên Windows; chênh do môi trường, xem audit B-002).
- `check_contract.py .contracts`: 18 workflow, 53 điểm giao tiếp, 97 kiểu, 0 lỗi.
- `ctranslate2 4.8.3` và `sentencepiece 0.2.2` ghim giống nhau ở engine và bench; engine giữ `numpy 1.26.4`, bench `numpy 2.x` — gói do bench dựng (ct2 + numpy 2) nạp được ở engine (numpy 1.26): 6 test mô hình thật xanh.

## 4. Việc mở cho đợt 3 (E-006 ∥ B-003)
- B-003 nhận Việc 0b (4 sửa nhỏ từ audit B-002).
- E-005 để lại ba điểm hợp đồng: hai vào `.plans/contract_1_2_backlog.md`, một xử lý bằng `build_pack` (B-003).
- Plan E-006 rà lại: chữ ký Router và nối dây của hai workflow mới đã khớp mục "Cần từ làn khác" của E-005; không phải sửa plan.
- Khi audit E-006, bật `bench/tests/e2e` (`LT_E2E=1`, `LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR` theo máy).
