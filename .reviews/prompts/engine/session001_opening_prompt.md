# Prompt mở đầu — phiên 001, engine (E-001: khung engine)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal). Chạy song song được với phiên scripts 005 (S-003): hai phiên ghi hai thư mục khác nhau.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Dự án theo kiến trúc WCA; hợp đồng `data_schema` 1.0.0 và `api_contract` 1.0.0 đã duyệt và khóa. Đây là **phiên code sản phẩm đầu tiên** (mã E-001): dựng bộ khung mà mọi phiên engine sau dựa vào — Main (chế độ `cli`), workflow nền tảng `prepare_runtime` với tài nguyên `event_log`, cấu hình cấp layer, môi trường ảo sạch, khung kiểm thử có bộ đối chiếu hình dạng với hợp đồng. Plan đã chốt mọi giá trị và giao diện cần thiết.

## 2. Mục tiêu phiên

Làm Việc 0-5 của `.plans/engine/session001_plan.md`. Không có workflow nghiệp vụ, không máy chủ web, không mô hình, không thu âm. **Chỉ ghi trong `engine/`**, trừ `engine/engine.py` và `engine/engine.pyproj`.

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi viết dòng code nào:

1. `CLAUDE.md` (mục 2 có bố cục engine đã chốt)
2. `.plans/engine/session001_plan.md`
3. `.claude/skills/wca-implementation/SKILL.md`, `wca_theory_compressed.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md`
4. `.contracts/data_schema.yaml` — `clause_a_common` (mandatory_rules, formats, kiểu `log_event`, `shared_values`) và `clause_b_engine.prepare_runtime`
5. `.contracts/api_contract.yaml` — Clause A (`endpoint_forms`, `error_codes`, `error_body`)
6. `.docs/LiveTranslate_02_KyThuat.md` mục 3.3, 4.9, 5.1, 5.2; `.docs/LiveTranslate_04_PhanRaWorkflow.md` Phần 1-2

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Bố cục, cấu hình, mã thoát, giao diện `event_log`, quy tắc kiểm sự kiện, giới hạn dung lượng, danh sách module cấm đều đã chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất và nhất quán với skill WCA, ghi lý do vào NOTES của checkpoint, làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi" của plan.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Chính yếu:

1. **Không tự thêm** điểm giao tiếp, lệnh con, mã lỗi, trường hay tên sự kiện ngoài hợp đồng. Bảng lệnh con `cli` để **rỗng** ở phiên này.
2. Ở chế độ `cli`, stdout có **đúng một dòng JSON**; mọi thứ khác ra stderr.
3. `event_log` là đối tượng Main trao cho workflow; không workflow nào import mã của `prepare_runtime`.
4. `text` của `log_event` luôn null trừ khi phiên đang mở với `log_text=True`.
5. Test không bao giờ ghi vào `%LOCALAPPDATA%` thật; luôn dùng thư mục tạm.
6. Main không chứa logic nghiệp vụ; mọi điều đáng lưu ghi vào khối checkpoint, không rải comment.

## 6. Điều không làm

- Không ghi ngoài `engine/`; không sửa `engine/engine.py`, `engine/engine.pyproj`, `LiveTranslate.slnx`. Không đọc hay sửa `scripts/dataset_tools/` (phiên khác đang làm).
- Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`.
- Không thư viện chạy ngoài thư viện chuẩn ở phiên này; `pip` chỉ trong `engine\.venv`. Không dùng GPU, `torch`, Whisper.
- Không `git add`, `git commit`, `git push`.

## 7. Ghi chú bàn giao

Hai khối checkpoint theo giao thức 07, giá trị trường ở mục "Ghi chú bàn giao" của plan; `last_updated_by: coding-agent@<ngày từ đồng hồ>#001`; thời điểm lấy từ đồng hồ máy bằng lệnh. Thời gian dự kiến 2-3 giờ; không cần máy yên.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, quyết định nội bộ đã chọn, bảng đối chiếu tiêu chí kèm kết quả lệnh dán nguyên văn (test chạy 3 lần), câu hỏi, đường dẫn tệp, điều đã thử không thành. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại toàn bộ test và các phép cắn trước khi chấp nhận.
