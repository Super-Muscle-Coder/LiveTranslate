# Prompt mở đầu — phiên 010 bench (B-010, TRÊN MÁY)

> Dán vào phiên Claude Code mở trong `E:\LiveTranslate`, sau khi `git status --short` trống và đã chụp snapshot (`py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave42.toml snapshot`). Chạy một mình, máy yên. Ước 1-2 giờ.

Bạn là coding agent bench. Làm đúng **`.plans/bench/session010_plan.md`**. **Chỉ ghi** `results/bench/b010_*` và các thư mục ngoài kho plan nêu (`E:\LiveTranslate_models\packs_v3\`, `E:\LiveTranslate_work\engine_data_b010\`, thư mục ra text-eval dưới `E:\LiveTranslate_work\out_b010\`). Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), plan, `.plans/v3/s5_results.md`, phần `pack_manifest` của `.contracts/data_schema.yaml`, `bench/workflows/build_pack/`.

Quy tắc: không sửa mã; không `git add/commit/push`; không tải gì; không động vào `E:\LiveTranslate_models\packs\`. Đặt `LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_COMET_DIR=E:\LiveTranslate_models\comet`, `LT_PACKS_DIR` rỗng. Dừng ở bước kiểm đầu tiên không đạt. Tin cuối: kết luận một dòng; đường dẫn + SHA-256 + kích thước gói 1.1.0; kết quả kiểm byte; bốn số tương đương; ghi chú thứ tự ưu tiên; chưa kiểm.
