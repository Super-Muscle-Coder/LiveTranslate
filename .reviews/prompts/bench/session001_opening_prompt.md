# Prompt mở đầu — phiên 001, bench (B-001: khung bench + `build_pack`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Phiên chạy **song song** với phiên engine 004 (E-004: `recognize_speech`); hai phiên ghi hai layer khác nhau.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **bench** của dự án Live Translate (phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows; kiến trúc WCA). Hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0 đã duyệt (1.1.0 là thay đổi mở rộng ngày 23/10: bố cục tệp mô hình trong gói). Engine đã đọc và kiểm được gói (`manage_packs`, lệnh `engine import-pack`). Layer bench chưa có gì. Phiên **B-001** dựng khung bench và workflow `build_pack`, rồi tạo bốn gói tạm (VAD Silero, nhận dạng Zipformer-vi, nhận dạng Parakeet, dịch envit5) từ mô hình đã tải ở khảo sát S-001.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/bench/session001_plan.md`. **Chỉ ghi trong** `bench/**`, cộng hai chỗ ngoài kho plan nêu rõ: thư mục `E:\LiveTranslate_models\packs\` (zip đầu ra) và tệp `E:\LiveTranslate_models\envit5_translation_hf\ct2_options.json`. Mọi nơi khác chỉ đọc. Được **chạy** (không sửa) `engine\.venv\Scripts\python engine\main.py --mode cli --data-root <thư mục tạm> import-pack ...` để kiểm gói.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4, 4b, 5, 6) → `.plans/bench/session001_plan.md` (toàn bộ) → `.plans/lanes.md` mục 2 → skill WCA (`.claude/skills/wca-implementation/`: `SKILL.md`, `04`, `06`, `07`) → hợp đồng (`clause_c_bench.build_pack`, `pack_build_order`, `pack_archive`, `pack_manifest`, `ct2_options`, `shared_values.pack_file_layouts`, hai luật về gói trong `mandatory_rules`) → mẫu chỉ đọc: `engine/main.py`, `engine/workflows/manage_packs/services.py`, `scripts/survey/convert_envit5.py`, `scripts/survey/README_survey.md`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Bố cục gói, cách chọn tệp nguồn, chuyển đổi envit5, giá trị 17 khóa của bốn gói, giấy phép, cách đóng zip: đều ở plan (P1-P9, Việc 5). Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. Zip tạo bằng `zipfile` của Python, đúng một thư mục gốc `<pack_id>-<version>/`, tên mục dùng `/`; **không** PowerShell `Compress-Archive`.
2. Hash và kích thước tính trên tệp đã đặt vào gói; tệp mô hình lớn dùng `ZIP_STORED`; thời điểm mục cố định để hai lần dựng cho cùng sha256.
3. Chuyển đổi envit5 dùng shim tokenizer như S-001 (transformers 5.x hỏng tokenizer của repo này); `torch` chỉ nạp trong tiến trình chuyển đổi.
4. Không dùng 50 thuật ngữ của bộ dữ liệu thử làm thuật ngữ mặc định của gói (rò dữ liệu kiểm tra).
5. Không ghi cứng mã ngôn ngữ hay tên mô hình trong mã workflow; chúng nằm trong `bench/orders/*.json`.
6. Giấy phép lấy từ bản chụp S-001 (`results/survey/licenses/`); thiếu thông tin thì dừng và báo, không đoán.

## 6. Điều không làm

Không sửa `engine/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`. Không sửa hay xóa tệp mô hình gốc trong `E:\LiveTranslate_models\`. Không tải mô hình từ mạng (mọi nguồn đã có trên đĩa); chỉ `pip` thư viện của plan vào `bench\.venv` theo quy ước 16. Không `git add/commit/push/stash/checkout/reset/clean`. Không đẩy mã lên nhánh khác hay mở phiên đám mây. Không đưa zip hay mô hình vào kho.

## 7. Ghi chú bàn giao

Khối checkpoint (giao thức 07) ở đầu `bench/workflows/build_pack/services.py` và đầu `bench/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#001`. Thời gian dự kiến 3-4 giờ (cài torch và chuyển đổi envit5 chiếm phần lớn); không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng; kết quả theo việc kèm lệnh và đầu ra dán nguyên văn (test chạy 3 lần; bốn dòng `build-pack`; bốn lần `import-pack`); danh sách tệp tạo/sửa/xóa (trong và ngoài kho); bảng phép cắn; quyết định ngoài P1-P9; "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai: Orchestrator sẽ tự dựng lại gói và nhập vào engine trước khi chấp nhận.
