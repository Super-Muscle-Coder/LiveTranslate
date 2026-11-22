# Plan phiên 038: engine, TRÊN MÁY (E-028: lưu `ui_theme` trong `manage_settings`, cập nhật ghim hợp đồng 2.7.0)

Mã: E-028 (v5, giao diện hai chế độ, phần engine) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.7.0** · Làn E-028 (`.plans/lanes/wave73.toml`).

Phiên nhỏ. Mục tiêu: engine hiểu được hợp đồng 2.7.0 để U-019 pha B dùng được `ui_theme`.

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`00`–`08`);
- hợp đồng 2.7.0:
  - lịch sử phiên bản v2.7.0 ở đầu `data_schema.yaml`;
  - kiểu `user_settings` cùng chú thích của nó;
  - luật "Tương thích cài đặt" (v2.0.0 và v2.7.0) ở Clause A;
  - `manage_settings`, `export_diagnostics` trong `api_contract.yaml`;
- `.plans/v5/ui_theme_v5.md` mục 4;
- checkpoint của `manage_settings` và `export_diagnostics`.

## Việc

### 1. `manage_settings`

- **Khóa mới:** thêm `ui_theme` vào danh sách khóa, nâng từ 12 lên 13 khóa. Kiểm giá trị bằng đúng tập `light | dark | system` đang dùng cho `subtitle_theme`, không tạo tập thứ hai.
- **Giá trị mặc định:** đặt trong `manage_settings/configs.toml`, tên `default_ui_theme = "system"`, đọc qua Configs như `default_subtitle_theme`. Không thêm khóa vào `environment_config` hay `engine.toml`.
- **Tệp cũ** (`from_file=True`):
  - thiếu `ui_theme` thì nhận giá trị mặc định, không báo lỗi;
  - không suy giá trị từ `subtitle_theme` đã lưu;
  - không ghi đè tệp cho tới khi người dùng lưu.

  Cơ chế này dùng chung với ba khóa của 2.0.0 nhưng tách hằng số riêng, ví dụ `SETTINGS_KEYS_ADDED_IN_V2_7`. Tệp do 1.x ghi, thiếu cả bốn khóa, cũng phải đọc được.
- **Dữ liệu gửi lên** (PUT): vẫn phải đủ 13 khóa. Thiếu `ui_theme` thì trả 422 như hiện nay. Khóa lạ vẫn bị từ chối.
- **`subtitle_theme`:** giữ nguyên kiểm tra, lưu và trả như cũ. Engine không đổi giá trị này, không dùng nó cho việc gì khác.

### 2. `export_diagnostics`

Thêm `ui_theme` vào `USER_SETTINGS_KEYS`. Kiểm lại hai điều:
- bản cài đặt trong gói chẩn đoán vẫn đúng 13 khóa;
- gói chẩn đoán vẫn không chứa chữ.

### 3. Ghim phiên bản hợp đồng trong engine

- Đổi `CONTRACT_VERSION` trong `engine/tests/contract/test_contract_config.py` thành `"2.7.0"` và đổi tên test cho khớp.
- Cập nhật dòng đầu của `engine/configs/shared_values.toml` thành `(2.7.0)`. Nội dung `shared_values` không đổi; test đối chiếu phải xanh.
- Tìm khắp `engine/` các chỗ khác ghim `2.6.0`, hoặc ghim số khóa 12 của `user_settings`, rồi sửa theo hợp đồng. Liệt kê từng chỗ trong báo cáo.

### 4. Test

- **Test đơn vị**, phủ các trường hợp:
  - tệp có `ui_theme` hợp lệ;
  - tệp thiếu `ui_theme`;
  - tệp 1.x thiếu cả bốn khóa;
  - PUT thiếu `ui_theme` ra 422;
  - giá trị lạ ra 422;
  - `ui_theme` và `subtitle_theme` độc lập nhau (đổi cái này không làm cái kia đổi);
  - GET sau PUT trả đúng giá trị;
  - đọc tệp cũ không ghi đè tệp.
- **Test hợp đồng:** hình dạng `user_settings` engine trả ra khớp `object_keys` của 2.7.0.
- **Ít nhất 3 phép cắn:**
  - bỏ bổ sung giá trị mặc định khi đọc tệp cũ;
  - suy `ui_theme` từ `subtitle_theme`;
  - quên `ui_theme` trong `export_diagnostics`.
- **Chạy:** `engine/tests/manage_settings`, `export_diagnostics`, `contract`, `main` ×3. Sau đó chạy toàn bộ `engine/tests` một lần với `LT_PACKS_DIR=E:\LiveTranslate_models\packs` và `LT_MODELS_DIR=E:\LiveTranslate_models`. Ghi số passed/skipped. Nếu có lỗi do thiếu gói, ghi rõ, không coi là đạt.

## Giao

`results/engine/e028_report.md`, gồm:
- thay đổi theo từng tệp;
- danh sách chỗ ghim đã sửa;
- số test và phép cắn;
- mục **chưa kiểm**.

Cập nhật checkpoint của `manage_settings` và `export_diagnostics`.

## Không làm

- Chỉ ghi `engine/**` (trừ `engine/engine.py` và `engine/engine.pyproj`) và `results/engine/e028_*`.
- Không đổi hợp đồng. Không sửa `ui/` hay `bench/`; các ghim của hai layer này thuộc U-019 pha B và B-019.
- Không đụng `recognize_speech`, `translate_live` hay đường ghép câu của E-027.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Hợp đồng 2.7.0 thiếu thông tin để làm một việc ở trên, hoặc mâu thuẫn với code hiện có.
- Test ngoài ba workflow kể trên đỏ vì đổi phiên bản hợp đồng mà cách sửa không hiển nhiên.
