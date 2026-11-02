# Prompt mở đầu — E-012 (giữ toàn bộ nội dung phiên, đo máy lại một lần)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 22, làn E-012**, chạy **song song** với U-006e (ui): `.plans\lanes\wave22.toml`. Dự kiến 3-5 giờ. Không cần micro thật; e2e cần gói thật nếu có (`LT_PACKS_DIR`, `LT_MODELS_DIR`).
> - Trước khi dán: đã commit OAC hợp đồng 1.3.0 và plan đợt 22; `git status --short` trống; đã chụp snapshot đợt 22.

## 1. Vai trò

Bạn là coding agent engine của Live Translate, làm theo **WCA**. Hợp đồng **1.3.0** (chủ dự án duyệt 02/11). Hai việc: (1) engine giữ **mọi câu chốt và bản dịch của phiên gần nhất trong RAM** và mở `GET /subtitles/transcript`, để giao diện đọc lại cả phiên dài; (2) hồ sơ máy do hiệu chuẩn ra `below_minimum` được **đo lại một lần** ở lần kiểm tra máy kế tiếp, giữ mức cao hơn — vì giao diện không còn hiện kết quả đo, một lần đo sai lúc máy bận sẽ lặng lẽ tắt chữ tạm.

## 2. Phạm vi

Làm Việc 0-3 của `.plans/engine/session019_plan.md`. **Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`, `.venv`) và tệp **mới** `results/engine/e012_*`. Không sửa `ui/` (U-006e đang chạy song song).

## 3. Đọc trước khi viết

`CLAUDE.md` (2, 4, 5, 6); plan; hợp đồng 1.3.0 (changelog 1.3.0; `session_transcript`; mô tả `publish_subtitles`, `assess_machine`; `get_transcript`); skill WCA (`SKILL.md`, `04`, `06`, `07`). **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Q1-Q3 đã chốt. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Kho nội dung riêng với `_history`; chỉ câu chốt và bản dịch; chụp nhất quán với `_seq` trong cùng khóa; giới hạn an toàn có tên.
2. **Quy ước 6:** nội dung không ghi đĩa, không vào nhật ký, không vào tệp chẩn đoán.
3. Dấu "đã đo lại" là dữ liệu nội bộ; không đổi `machine_profile` hay hình dạng tệp hồ sơ.
4. Đo lại nằm trong lời gọi `assess` (ui đã chờ lời gọi này); không chạy nền, không làm `start_session` 409; đo lại lỗi thì giữ hồ sơ cũ.
5. Không đụng `subscribe`, `_resume_messages`, hàng đợi, mã đóng.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không thêm thư viện, không `pip install` ngoài venv engine (quy ước 16). Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hay ngưỡng cho qua.

**Từ sự cố các phiên trước:** (a) không tiến trình nền ngoài repo; máy chủ thử dừng **đúng PID**; (b) **cấm `taskkill /IM <tên>`** (phiên ui chạy song song trên cùng máy); (c) không tệp/thư mục tạm ngoài repo.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp sửa: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E012`.

## 8. Báo cáo cuối phiên

Vào `results/engine/e012_report.md` và dán cho Orchestrator: kết luận một dòng; pytest mốc đầu và ×3 cuối; bảng phép cắn (a)-(i); RAM đo thật cho 10000 bản tin; kết quả e2e (hoặc "chưa kiểm"); quét nhật ký không có chữ; và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave22.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
