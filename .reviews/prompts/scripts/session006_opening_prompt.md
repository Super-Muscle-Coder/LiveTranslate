# Prompt mở đầu — phiên 006, scripts (S-004: chia phần theo câu, bộ thử khó cho một người nói)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal). Không chạy song song với phiên khác ghi `scripts/dataset_tools/`.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Đây là **phiên 006 của khối `scripts`** (mã S-004): mở rộng công cụ thu dữ liệu `scripts/dataset_tools/` (phiên 005 đã làm và đã được audit) để một người nói duy nhất thu được bộ dữ liệu thử với nhiều sắc thái đọc, vẫn có phần chọn lựa và phần kiểm tra tách bạch. Công cụ không phải code sản phẩm.

## 2. Mục tiêu phiên

Làm Việc 1-6 của `.plans/scripts/session006_plan.md`: lệnh `split-sentences`, `build-manifest --split-file`, lệnh `pick-stress`, `record --condition`, kiểm thu nhiều bộ cùng một người, cập nhật README. **Chỉ ghi trong `scripts/dataset_tools/`.**

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi sửa mã:

1. `CLAUDE.md`
2. `.plans/scripts/session006_plan.md`
3. `.plans/scripts/session005_plan.md`, rồi `scripts/dataset_tools/README.md`, `dt.py`, `tests/`
4. `.plans/owner/d001_data_collection.md` (mục 11 là quyết định mới)
5. `.contracts/data_schema.yaml`: `dataset_kind`, `dataset_clip`, `dataset_manifest`
6. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ để cập nhật khối checkpoint)

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Giá trị, tên lệnh, tên bộ, tỷ lệ chia đã chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi" của plan.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Chính yếu:

1. **Không thêm trường** vào `dataset_clip`/`dataset_manifest`; điều kiện đọc nằm ở tệp kèm và ở tên bộ.
2. Một tệp `split.csv` dùng cho mọi bộ; `--test-speakers` cũ **giữ nguyên hành vi**, 27 test cũ vẫn qua.
3. Không thu âm thanh thật cho dữ liệu dự án trong phiên này; thử bằng kịch bản ví dụ và thư mục tạm ngoài kho, rồi xóa.
4. Mảng số giả chỉ trong test đọc/ghi WAV ở thư mục tạm của pytest.

## 6. Điều không làm

- Không ghi ngoài `scripts/dataset_tools/`. Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`, `engine/`, `bench/`, `ui/`, `scripts/survey/`, `results/`.
- Không cài gì vào Python toàn cục. `pip` chỉ vào `scripts/dataset_tools/.venv`, theo CLAUDE.md quy ước 16 (`py -3.11 -m pip --python <venv>\Scripts\python.exe install -r ...`).
- Không gửi âm thanh hay chữ ra mạng. Không `git add`, `git commit`, `git push`.

## 7. Ghi chú bàn giao

Cập nhật khối checkpoint ở đầu `dt.py` (giữ #005, thêm #006), `last_updated_by: coding-agent@<ngày từ đồng hồ>#006`; thời điểm lấy từ đồng hồ máy bằng lệnh. Thời gian dự kiến 1-1,5 giờ; không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, lệnh chủ dự án sẽ dán, bảng đối chiếu tiêu chí kèm kết quả lệnh dán nguyên văn (test chạy 3 lần), câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại test và thử công cụ trước khi chấp nhận.
