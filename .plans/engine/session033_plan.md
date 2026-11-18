# Plan phiên 033 — engine (D-3: ngưỡng chọn mức theo mức tiếng Anh giọng Việt; làm bền test e2e)

Mã: D-3 (v4, nhóm D) · Soạn: Orchestrator, 18/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (không đổi) · Làn D-3 (`.plans/lanes/wave55.toml`), song song U-016 (ui) · Ước 2-4 giờ · Trên máy (Windows); bước e2e cần máy yên.
**Điều kiện mở:** `git status --short` trống; snapshot wave55. `LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`. Đọc trước: `CLAUDE.md`, skill `wca-implementation` (`SKILL.md`, `04`, `07`, `08`), Bảng 7.2 (`.docs/LiveTranslate_02_KyThuat.md`, đặc biệt ba dòng "Tiếng Anh giọng Việt" và đoạn ghi chú sau bảng), `calibration_clip_result` trong `.contracts/data_schema.yaml`, `engine/workflows/assess_machine/` (mọi tệp), `results/engine/d1_report.md`, `.reviews/audits/engine/audit_engine_d1.md`, `engine/tests/e2e/{machine_support.py,test_e2e_web.py,test_e2e_calibration.py}`.

## Nguồn gốc
D-1: máy chuẩn ổn định ở `minimum` vì ngưỡng chốt câu `recommended` là 1000 ms của Bảng 7.2 chung, trong khi chốt câu đoạn hiệu chuẩn tiếng Anh là 820-1273 ms. Chủ dự án duyệt (18/11): đoạn hiệu chuẩn tiếng Anh dùng **mức riêng tiếng Anh giọng Việt**: `recommended` ≤ **1500 ms**, `minimum` ≤ **2500 ms** (Bảng 7.2 đã sửa); tiếng Việt giữ ngưỡng chung (1000 / 1500 ms). Thêm: hai test e2e dễ vỡ khi máy bận (D-1, mục "Cần từ làn khác").

## Phạm vi ghi
`engine/workflows/assess_machine/**`, `engine/tests/assess_machine/**`, `engine/tests/e2e/machine_support.py`, `engine/tests/e2e/test_e2e_web.py`, `engine/tests/e2e/test_e2e_calibration.py`, `results/engine/d3_*`. Không gì khác (không hợp đồng, không `translate_live`, không Main).

## Việc
1. **Ngưỡng theo ngôn ngữ của đoạn hiệu chuẩn.** `calibration_clip_result.language` đã có trong hợp đồng. Trong `configs.toml` của `assess_machine`: giữ bộ ngưỡng chung (`finalize_*`, `translate_*`, `rtf_*`) và thêm một bảng **ghi đè có tên** chỉ cho chốt câu theo mã ngôn ngữ của đoạn hiệu chuẩn, giá trị `en`: `finalize_recommended_max_ms = 1500`, `finalize_minimum_max_ms = 2500`, chú thích dẫn Bảng 7.2 dòng "Tiếng Anh giọng Việt" và quyết định 18/11. Lý do đây là dữ liệu cấu hình chứ không phải ghi cứng ngôn ngữ trong mã: đoạn hiệu chuẩn là tài nguyên của sản phẩm, ngưỡng đi theo đoạn; mã chỉ tra bảng theo `language` nhận được, không có nhánh `if language == "en"`.
2. **Cách chọn mức**: mỗi đoạn được xếp mức theo ngưỡng của nó (ghi đè nếu có, không thì chung); mức của máy = **mức thấp nhất** giữa các đoạn (giữ tinh thần "lấy giá trị xấu nhất" hiện nay, nhưng mỗi đoạn so với đúng ngưỡng của nó). `translate_ms` và `asr_rtf` giữ ngưỡng chung cho mọi đoạn. `use_light_mode` và lời khuyên tính theo ngưỡng của đoạn quyết định mức. Hồ sơ (`machine_profile`) không đổi hình dạng; số đo ghi như cũ.
3. **Test**: đoạn en 1200 ms + vi 600 ms → `recommended`; en 1800 ms → `minimum`; en 2600 ms → `below_minimum`; vi 1200 ms (ngưỡng chung) → `minimum` dù en tốt; ngôn ngữ không có trong bảng ghi đè dùng ngưỡng chung; bảng ghi đè thiếu hoặc sai kiểu → `ValueError` rõ lúc nạp cấu hình. Phép cắn: bỏ tra bảng ghi đè → test en 1200 đỏ; lấy mức cao nhất thay vì thấp nhất → test vi 1200 đỏ.
4. **Làm bền e2e** (đề xuất D-1): `machine_support.make_calibration_dir` dùng **đoạn hiệu chuẩn của sản phẩm** (`engine/calibration/cal_*.wav`) thay đoạn ghép từ `test_wavs` (nếu cần đoạn ghép cho mục đích khác thì giữ nhưng không dùng cho assess); `test_e2e_web` chịu được lần đo lại theo luật 1.3.0 (đợi đủ lâu cho hai lần đo, hoặc kiểm như `test_e2e_calibration` đã sửa) thay vì `timeout=15`. Không nới khẳng định nào khác.
5. **Kiểm**: `engine\tests\assess_machine` + `engine\tests\contract` ×3; `test_e2e_calibration.py` và `test_e2e_web.py` **mỗi tệp 3 lần** trên máy yên (U-016 nhẹ, không ảnh hưởng); dán số; ghi mức hồ sơ và số đo mỗi lần (kỳ vọng `recommended` trên máy chuẩn yên).

## Giao
`results/engine/d3_report.md`: kết luận một dòng; bảng ngưỡng trước/sau; thay đổi cấu hình và mã; test mới, phép cắn; e2e ×3 mỗi tệp (mức, số đo); **chưa kiểm** (máy yếu: ITM). Checkpoint ở `assess_machine/services.py`.

## Không làm
Không đổi hợp đồng, không đổi ngưỡng ngoài hai giá trị đã duyệt, không sửa ngoài phạm vi ghi, không `pip install`, không `git add/commit/push`, không `git worktree`, không giết tiến trình theo tên. Không đọc/sửa `ui/` (làn U-016).

## Dừng và báo khi
Hợp đồng không cho biết ngôn ngữ của đoạn (không phải trường hợp hiện tại); test cũ đỏ ngoài các test tính mức; e2e vẫn vỡ trên máy yên sau khi sửa.
