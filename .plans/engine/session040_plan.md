# Plan phiên 040: engine, TRÊN MÁY (E-030: bật ghép câu mặc định; đo G10 ba làn; D-7 lõi E)

Mã: E-030 (v5, A2 chốt + nợ D-7) · Soạn: Orchestrator, 24/11/2026 · Hợp đồng **2.7.0** · Làn E-030 (`.plans/lanes/wave82.toml`).

**Căn cứ:**
- A2 đạt bộ test: `.reviews/audits/scripts/audit_scripts_s027.md`.
- Chủ dự án chọn bật mặc định ngày 24/11. G8 vi được ghi là ngoại lệ có căn cứ: chữ không bị xóa, dấu câu và chữ hoa chỉ được thêm khi chốt câu.

Phần 2 và 3 cần **máy yên**, khoảng 1–1,5 giờ.

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- hợp đồng 2.7.0: `environment_config` (`sentence_assembly`), `pack_route.punct_pack`, `max_lanes`;
- `results/engine/e027_report.md`, `e029_report.md` và checkpoint `recognize_speech`, `translate_live`;
- `.plans/v5/lock_a2_v5.md`, mục G10;
- nợ D-7: thời gian chạy mô hình chậm khoảng 2,6× trên lõi E (`results/survey/s024_report.md`, phần đo thời gian).

## Việc

### 1. Bật mặc định

- Đổi giá trị mặc định của `sentence_assembly` thành bật ở **đúng nơi** E-027 đặt giá trị mặc định (`engine.toml` hoặc Configs). Ghi rõ là nơi nào.
- `LT_SENTENCE_ASSEMBLY=0` vẫn tắt được.
- Khi bật mà gói `punct` không có hoặc không nạp được: engine **vẫn chạy**, theo đúng đường lỗi E-026 đã làm (`pack_load_failed`, chạy không có dấu câu). Kiểm lại bằng test.
- Test golden cờ tắt phải đặt cờ tắt **tường minh**, không dựa vào giá trị mặc định. Test của các workflow khác đang ngầm giả định cờ tắt thì sửa thành tường minh, không đổi kỳ vọng. Liệt kê từng chỗ đã sửa.
- Chú thích "2.6.0" về cờ trong `engine.toml`, `main.py`, `README_dev.md`: cập nhật cho đúng trạng thái mới.

### 2. G10: RAM khi chạy ba làn, cờ tắt và cờ bật

- Tìm cách chạy một phiên **3 làn** (`max_lanes` = 3) bằng đường có sẵn: `engine replay-web`, chế độ web với giao diện giả trong test e2e, hoặc đường khác đã có. **Không đổi hợp đồng.** Nếu không có đường nào, dừng và báo.
- **Ba làn:** vi, en, ru, mỗi làn có đích dịch như cấu hình bình thường. Mỗi làn đọc 10 phút âm thanh của bộ dev tương ứng.
- **Hai lượt:** cờ tắt, rồi cờ bật. Lấy mẫu RAM mỗi giây: working set và commit của tiến trình engine, cùng mọi tiến trình con nếu có.
- **Ghi lại:** đỉnh và trung bình của mỗi lượt, cùng phần chênh khi bật. Ngưỡng G10: tăng không quá **500 MB**.
- Ghi số phiên mô hình dấu câu được nạp: một phiên dùng chung cho các làn hay mỗi làn một phiên. Mỗi làn một phiên thì ước tính phần RAM tiết kiệm được nếu dùng chung, **nhưng không sửa ở phiên này**.

### 3. D-7: tiến trình bị Windows đẩy sang lõi E

- **Đo trước khi sửa.** Chạy 5 phút clip dev vi, cờ bật. Đo `punct_applied` p50/p95 ở hai trạng thái:
  - (a) cửa sổ trình duyệt hoặc giao diện đang ở phía trước;
  - (b) mọi cửa sổ thu nhỏ, máy chạy nền.

  Ghi `PriorityClass` và trạng thái giảm tốc của tiến trình nếu đọc được.
- **Sửa, nếu (b) chậm rõ rệt** (p95 cao hơn (a) quá 1,5×). Trong Main, hoặc trong hạ tầng cắt ngang của chế độ web/desktop: tắt `PROCESS_POWER_THROTTLING_EXECUTION_SPEED` cho tiến trình engine qua `SetProcessInformation`.
  - Không cần quyền admin, không đổi độ ưu tiên, không ghim lõi.
  - Chỉ áp trên Windows. Nền tảng khác thì bỏ qua, không lỗi.
  - Có khóa trong `engine.toml` để tắt.
- **Đo lại (b) sau khi sửa.** Nếu (b) không chậm hơn (a) thì không sửa; ghi D-7 là không tái hiện được trên máy chuẩn.

### 4. Test

- **Test đơn vị:**
  - giá trị mặc định là bật;
  - `LT_SENTENCE_ASSEMBLY=0` thì tắt;
  - thiếu gói `punct` thì engine vẫn chạy;
  - hàm tắt giảm tốc: trên Windows gọi đúng API, trên nền khác không gọi; lỗi API thì ghi nhật ký và chạy tiếp.
- **Ít nhất 3 phép cắn:**
  - mặc định quay về tắt;
  - golden dựa vào giá trị mặc định;
  - lỗi API làm engine dừng.
- **Chạy:** `recognize_speech`, `translate_live`, `contract`, `main` ×3. Sau đó chạy toàn bộ engine một lần, với `LT_PACKS_DIR=E:\LiveTranslate_models\packs` và `LT_MODELS_DIR=E:\LiveTranslate_models`.

## Giao

`results/engine/e030_report.md`, gồm:
- nơi đặt giá trị mặc định;
- các test đã sửa cho tường minh;
- bảng G10;
- bảng D-7 trước và sau;
- số test và phép cắn;
- mục **chưa kiểm**.

Số thô ở `results/engine/e030_*`. Cập nhật checkpoint.

## Không làm

- Chỉ ghi `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và `results/engine/e030_*`.
- Không đổi hợp đồng. Không sửa `ui/`, `bench/`, `scripts/`.
- Không chỉnh tham số ghép câu: đã chốt sau bộ test.
- Không dùng bộ test.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log, kể cả log của chính phiên.

## Dừng và báo khi

- Không có đường chạy 3 làn mà không đổi hợp đồng.
- G10 vượt 500 MB.
- Bật mặc định làm đỏ test ở workflow khác theo cách không sửa được bằng đặt cờ tường minh.
