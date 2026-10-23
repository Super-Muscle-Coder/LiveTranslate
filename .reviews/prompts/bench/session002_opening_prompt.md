# Prompt mở đầu — phiên 002, bench (B-002: `validate_dataset` + `run_replay`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây**). Đợt 2: chạy **song song** với phiên engine 005 (E-005). Chỉ mở sau khi B-001 và E-004 đã được audit và commit.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **bench** của Live Translate (kiến trúc WCA; hợp đồng 1.1.0 đã duyệt). B-001 đã dựng khung bench và `build_pack` (bốn gói ở `E:\LiveTranslate_models\packs`). Phiên **B-002** thêm `validate_dataset` (kiểm thư mục bộ dữ liệu thử) và `run_replay` (chạy engine không cửa sổ trên bộ dữ liệu, lấy mẫu CPU/RAM, ghi `run_manifest`). `engine replay` chưa có (E-006, đợt sau): kiểm `run_replay` bằng engine giả trong test, theo đúng giao diện hợp đồng.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-7 của `.plans/bench/session002_plan.md`. **Chỉ ghi trong** `bench/**`. Được **chạy** (không sửa) `engine import-pack` thật trong test có đánh dấu. `E:\LiveTranslateData\` (nếu đã có) chỉ đọc.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → `.plans/bench/session002_plan.md` (toàn bộ, bảng V1-V6, R1-R11) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) → hợp đồng 1.1.0 (kiểu và điểm plan liệt kê) → `scripts/dataset_tools/README.md` mục 6, 8 và `dt.py` (định dạng manifest, WAV) → mã B-001 trong `bench/`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và skill WCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. Người nói có mặt ở cả hai phần là **cảnh báo** `W_SPEAKER_IN_BOTH_SPLITS` (hợp đồng 1.1.0; D-1a một người nói chia theo câu), không phải lỗi.
2. Mọi lời gọi engine có `--mode cli`; mỗi lần lặp một `data_root` mới.
3. WAV ghép chỉ nằm trong thư mục tạm và bị xóa sau mỗi lần chạy, kể cả khi lỗi; không âm thanh nào trong `out_dir` hay trong kho.
4. `cpu_percent` chia cho số CPU logic; giới hạn nhân là giả lập, ghi rõ.
5. Âm thanh tổng hợp (im lặng, sóng sin) chỉ để kiểm mã, đặt tên `synthetic_*`; engine giả chỉ sống trong `bench/tests/`. Không tạo số đo hay giọng nói giả thay dữ liệu thật (điều cấm 4).

## 6. Điều không làm

Không sửa `engine/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không đọc thư mục workflow của làn E-005. Không sửa hay xóa gì trong `E:\LiveTranslateData\` hay `E:\LiveTranslate_models\`. Không `git add/commit/push/stash/checkout/reset/clean`; không đẩy lên nhánh khác hay mở phiên đám mây. Chỉ `pip` thư viện plan nêu vào `bench\.venv` theo quy ước 16.

## 7. Ghi chú bàn giao

Khối checkpoint ở đầu `services.py` của hai workflow, cập nhật khối của `bench/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#002`. Thời gian dự kiến 4-5 giờ; không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan, kèm lệnh và đầu ra thật (test ×3, `validate-dataset` trên bộ test và trên `ds-clean` nếu đã có), bảng phép cắn, danh sách tệp, "Cần từ làn khác", "Cần từ Orchestrator", điều chưa kiểm. Báo cáo là lời khai; Orchestrator tự chạy lại.
