# Prompt mở đầu — phiên 005, scripts (S-003: công cụ thu dữ liệu thử)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal). Chạy song song được với phiên engine 001 (E-001): hai phiên ghi hai thư mục khác nhau.

## 1. Vai trò và bối cảnh

Bạn là coding agent của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Đây là **phiên 005 của khối `scripts`** (mã S-003): viết công cụ dòng lệnh giúp chủ dự án thu bộ dữ liệu thử thật (khoảng 200 câu do 5 người đọc, cộng các đoạn im lặng/nhiễu) và dựng `dataset_manifest.json` đúng hợp đồng. Công cụ không phải code sản phẩm và không thuộc layer WCA nào. Plan đã có đủ thông tin để bắt tay làm ngay.

## 2. Mục tiêu phiên

Làm Việc 1-7 của `.plans/scripts/session005_plan.md`: kiểm kịch bản, chia câu cho người nói, liệt kê và thử micro, thu từng câu (nghe lại, thu lại, sửa chữ thực nói, chạy tiếp sau khi dừng), thu im lặng/nhiễu, dựng manifest, README tiếng Việt cho chủ dự án. **Chỉ ghi trong `scripts/dataset_tools/`.**

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi chạy lệnh nào:

1. `CLAUDE.md`
2. `.plans/scripts/session005_plan.md`
3. `.plans/owner/d001_data_collection.md`
4. `.contracts/data_schema.yaml` — `formats`, các kiểu `dataset_kind`, `term_reference`, `dataset_clip`, `dataset_manifest`
5. `.docs/LiveTranslate_03_QuyTrinh.md` Phần 4
6. `.claude/skills/wca-implementation/07-checkpoint-protocol.md` (chỉ để lấy khuôn checkpoint)

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Thư viện, định dạng kịch bản, bố cục dữ liệu, mã, sổ phiếu đồng ý đều đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do vào NOTES của checkpoint, làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi" của plan.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Chính yếu:

1. **Không ghi âm thanh vào trong kho mã.** Mọi lệnh ghi kiểm `--data-root` nằm ngoài `E:\LiveTranslate`.
2. **Không mở micro cho người chưa có phiếu đồng ý hoặc đã rút lui.**
3. Manifest có **đúng** tập trường của hợp đồng; trường nội bộ (thể loại, mức âm) chỉ ở tệp kèm.
4. Mở thiết bị theo tần số mặc định của nó; callback chỉ chép dữ liệu vào hàng đợi.
5. Mảng số giả chỉ dùng trong test đọc/ghi WAV ở thư mục tạm của pytest; không tạo hay tải âm thanh giọng nói.

## 6. Điều không làm

- Không ghi ngoài `scripts/dataset_tools/` (trừ thư mục dữ liệu ngoài kho do người dùng chỉ định, và thư mục tạm ngoài kho khi chạy thử rồi xóa).
- Không đọc hay sửa `engine/` (phiên khác đang làm), `bench/`, `ui/`, `scripts/survey/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`.
- Không cài gì vào Python toàn cục; `pip` chỉ trong `scripts/dataset_tools/.venv`. Không dùng GPU. Không gửi âm thanh hay chữ lên mạng.
- Không `git add`, `git commit`, `git push`.

## 7. Ghi chú bàn giao

Khối checkpoint (khuôn giao thức 07) ở đầu `scripts/dataset_tools/dt.py` với `workflow: dataset_tools`, `clause: none`, `component: main`, `last_updated_by: coding-agent@<ngày từ đồng hồ>#005`. Thời điểm lấy từ đồng hồ máy bằng lệnh. Thời gian dự kiến 1,5-2,5 giờ; không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, điều chủ dự án cần biết trước khi thu, bảng đối chiếu tiêu chí kèm kết quả lệnh dán nguyên văn, câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại test và thử công cụ trước khi chấp nhận.
