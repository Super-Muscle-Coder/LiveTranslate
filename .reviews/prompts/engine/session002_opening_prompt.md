# Prompt mở đầu — phiên 002, engine (E-002: manage_packs, F1-F2 của prepare_runtime, `engine import-pack`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải phiên đám mây**). Phiên này chạy **song song** với phiên 003 (E-003: `capture_audio` + `inspect_audio_input` + thư viện chạy): hai phiên ghi hai nhóm đường dẫn khác nhau.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của dự án Live Translate (công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy bằng CPU, Windows). Dự án theo kiến trúc WCA; hợp đồng `data_schema` 1.0.0 và `api_contract` 1.0.0 đã duyệt và khóa. Phiên E-001 (khung engine, Main chế độ `cli`, `prepare_runtime`, 69 test) đã xong và được audit Đạt. Phiên này (mã **E-002**) làm: workflow nghiệp vụ `manage_packs` (kho gói ngôn ngữ), hai việc sửa nhỏ F1-F2 ở `prepare_runtime`, và lệnh con `engine import-pack` ở Main.

## 2. Mục tiêu phiên

Làm Việc 0-4 của `.plans/engine/session002_plan.md`. **Chỉ ghi trong:**

- `engine/workflows/manage_packs/**`, `engine/tests/manage_packs/**`, `engine/tests/contract/test_manage_packs*.py`
- `engine/workflows/prepare_runtime/**`, `engine/tests/prepare_runtime/**`
- `engine/main.py`, `engine/tests/main/**`, `engine/README_dev.md`

Mọi nơi khác là chỉ đọc.

## 3. Việc đọc đầu tiên

Theo thứ tự, đọc hết trước khi viết dòng code nào:

1. `CLAUDE.md` (mục 2, 4b, 5, 6)
2. `.plans/engine/session002_plan.md` (toàn bộ, kể cả bảng quyết định D1-D16)
3. `.plans/lanes.md` mục 2 (luật L1-L9) và `.plans/ownership.md` mục 2-3
4. `.claude/skills/wca-implementation/SKILL.md`, `wca_theory_compressed.md`, `04-implement.md`, `06-self-check.md`, `07-checkpoint-protocol.md`
5. `.contracts/api_contract.yaml` (workflow `manage_packs`, `mandatory_rules`, `error_codes`, mô tả form `cli`) và `.contracts/data_schema.yaml` (các kiểu gói, `log_event_names.pack`)
6. `.docs/LiveTranslate_02_KyThuat.md` mục 4.10
7. Mã E-001 (chỉ để học khuôn): `engine/main.py`, `engine/workflows/prepare_runtime/`, `engine/tests/`

## 4. Không hỏi người vận hành — mọi thứ đã có trong plan

Cấu trúc zip, thư mục cài, quy tắc nhập nguyên tử, ràng buộc manifest, thuật toán chọn đường dịch, khuôn Routers, nhãn trả về đều đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với skill WCA và hợp đồng, ghi lý do vào NOTES của checkpoint, làm tiếp. Dừng và báo **chỉ** ở các trường hợp trong mục "Dừng và báo khi" của plan.

## 5. Các điểm dễ sai

Xem bảng "Điểm dễ sai" của plan. Chính yếu:

1. **Không `extractall`**; kiểm từng mục zip (đường dẫn, kiểu, kích thước thực đọc); hash khi ghi. Zip-slip và zip bomb có test.
2. Nhập gói **nguyên tử**: giải nén vào `.staging`, kiểm hết, mới đổi tên vào `<packs_dir>\<pack_id>`; lỗi ở đâu cũng không để gói nửa vời; đổi tên trên Windows có thể cần thử lại.
3. **Không bịa**: không thêm trường/nhãn/mã lỗi. `resolve_route` không có nhãn 400 (đầu vào sai hình dạng ném `ValueError`); `remove_pack` không trả 409 ở phiên này; `bundled` luôn `false`. Đây là quyết định đã chốt, không phải thiếu sót.
4. Quy ước 5: không có chuỗi mã ngôn ngữ hay tên mô hình cụ thể trong code (trừ hằng `pivot_language` ở `configs.toml`).
5. Quy ước 3: không import `prepare_runtime` từ `manage_packs`; `event_log` nhận từ Main.
6. F1 chỉ nuốt `OSError`; `EventShapeError` vẫn ném. F2: phải chạy phép cắn (bỏ khóa) và thấy test đỏ.
7. Main chỉ ráp và ánh xạ đối số; không chứa logic. Bảng lệnh con có đúng `import-pack` (không ráp gì của E-003).
8. Stdout của `cli` có **đúng một dòng JSON**; mọi thứ khác ra stderr.
9. Test không bao giờ ghi vào `%LOCALAPPDATA%` thật; luôn thư mục tạm.

## 6. Điều không làm

- Không ghi ngoài danh sách ở mục 2. Không sửa `engine/configs/*.toml`, `engine/tests/conftest.py`, `engine/tests/contract/contract_types.py` hay `test_contract_*.py` có sẵn, `engine/pytest.ini`, `engine/engine.py`, `engine/engine.pyproj`, `LiveTranslate.slnx`.
- **Không đọc, không sửa** `engine/workflows/capture_audio/`, `engine/workflows/inspect_audio_input/`, `engine/tests/capture_audio/`, `engine/tests/inspect_audio_input/`, `engine/requirements*.txt` (phiên song song đang ghi). Không `pip install` (chỉ dùng thư viện chuẩn).
- **pytest chỉ trên thư mục test của làn mình** (Việc/tiêu chí 1 của plan). **Không** chạy cả `engine\tests`.
- Không dọn dẹp hay định dạng cả kho: không xóa `__pycache__` toàn cục, không `black .`, không `git stash/checkout/reset/clean`.
- Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `.gitignore`.
- Không `git add`, `git commit`, `git push`. **Không tự đẩy mã lên nhánh khác hay mở phiên đám mây**: mọi thay đổi phải nằm trong cây làm việc cục bộ để người vận hành chạy `check_scope.py`.
- Không tải gì từ mạng; không dùng GPU, `torch`, Whisper.

## 7. Ghi chú bàn giao

Khối checkpoint (giao thức 07) ở đầu `workflows/manage_packs/services.py` và cập nhật khối ở `workflows/prepare_runtime/services.py`, giá trị ở mục "Ghi chú bàn giao" của plan; `last_updated_by: coding-agent@<ngày từ đồng hồ>#002`; thời điểm lấy từ đồng hồ máy bằng lệnh. Thời gian dự kiến 3-4 giờ; không cần máy yên (chạy cùng lúc với phiên 003).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: kết luận một dòng, kết quả theo việc kèm lệnh và đầu ra dán nguyên văn (test chạy 3 lần), **danh sách tệp đã tạo/sửa/xóa**, bảng phép cắn, quyết định ngoài D1-D16, mục "Cần từ làn khác" và "Cần từ Orchestrator", điều chưa kiểm. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại toàn bộ test, phép cắn và `import-pack` thật trước khi chấp nhận.
