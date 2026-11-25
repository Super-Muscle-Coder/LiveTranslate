# Plan P-009: packaging, TRÊN MÁY (chuẩn bị dựng 5.0.0: build ui luôn mới, lỗi lần cài đầu, tiếng Đức, gói punct, onnxruntime/tokenizers, notices)

Mã: P-009 (v5, dọn nợ N3, N4, N6, chuẩn bị B2) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn P-009 (`.plans/lanes/wave87.toml`, song song với B-021, U-022, S-028).

**Phiên này chưa dựng bộ cài phát hành.** Chỉ dựng **bản thử** để kiểm script và điều tra N4. Bộ cài 5.0.0 dựng ở P-010, sau G11.

## Đọc trước

- `CLAUDE.md`, đặc biệt quy ước 9 và 16 (`requirements-nodeps.txt` cài bằng `--no-deps`) và điều cấm 6 (không `--onefile`, không UPX);
- `.plans/v5/release_5_0_plan.md`;
- `.plans/packaging/p007_plan.md`, `p008_plan.md` cùng báo cáo của chúng (`results/packaging/`);
- `packaging/build_installer.py`, `build_portable.py`, `installer_logic.py`, `smoke_installer.py`, `engine.spec`;
- `engine/requirements.txt`, `engine/requirements-nodeps.txt`.

## Việc

1. **N3, `ui/dist` luôn mới.**
   - Với `--release`: luôn `npm ci` rồi `npm run build`. Không còn đường dùng lại `ui/dist` theo mtime.
   - Ghi băm cây `ui/dist` và commit nguồn vào `BUILD_INFO`.
   - `--reuse-ui-dist` vẫn chỉ cho bản thử, vẫn cấm đi cùng `--release`.
   - Test cho cả hai điều.
2. **Bộ gói phát hành v5.**
   - Dựng thư mục `E:\LiveTranslate_models\packs_release_v5` bằng cách **sao chép**, không di chuyển, không xóa:
     - 7 gói của `packs_release_v4`;
     - 3 gói tiếng Đức;
     - `punct-horizon-small-1.0.0`, lấy từ `packs_v5`.
   - Ghi danh sách kèm SHA-256.
   - `DEFAULT_PACKS` trỏ tới thư mục mới.
   - Phép kiểm bộ gói đủ:
     - ngôn ngữ bắt buộc lấy **từ cấu hình hoặc dữ liệu** của packaging, không viết cứng trong code (quy ước 5). Thêm `de`;
     - một gói `punct` phủ các ngôn ngữ nó khai là hợp lệ, nhưng không bắt buộc.
3. **Thư viện engine mới trong bản dựng.**
   - venv dựng cài `requirements.txt`, rồi `requirements-nodeps.txt` bằng `--no-deps` (quy ước 16).
   - Kiểm sạch:
     - không có `torch`;
     - có `onnxruntime` và `tokenizers` trong `dist`;
     - DLL của `onnxruntime` và của sherpa-onnx cùng có mặt (bài học P-008).
4. **N6, notices.**
   - `THIRD_PARTY_NOTICES` có đủ `onnxruntime`, `tokenizers` và các phụ thuộc của chúng có trong bản dựng.
   - Các gói mô hình mới:
     - fastconformer-de;
     - OPUS-MT en↔de;
     - horizon punct.

     Giấy phép lấy từ manifest gói hoặc từ thẻ mô hình đã ghi ở S-021, S-022, B-016, B-018. Không đoán.
   - `unresolved` phải **rỗng**.
   - So với notices của 4.0.1: liệt kê mục thêm và mục bớt.
5. **N4, lần cài đầu hỏng.**
   - Dựng **một bản thử** (không `--release`; được dùng `--reuse-ui-dist` nếu U-022 đang sửa `ui`), đầu ra ở `E:\LiveTranslate_build\p009\`.
   - Chạy `smoke_installer.py` **5 lần liên tiếp** từ trạng thái sạch. Ghi lần nào hỏng và nhật ký Inno của lần đó.
   - Khoanh vùng nguyên nhân:
     - Inno ghi tệp khi đích đang bị quét;
     - smoke gọi bộ cài trước khi tệp exe ghi xong;
     - tệp mới tải về bị khóa;
     - quyền ghi thư mục người dùng;
     - nguyên nhân khác.

     Dùng nhật ký `/LOG` của Inno, mốc thời gian, và lặp lại khi tắt tạm thời một yếu tố, nếu làm được **mà không** tắt diệt virus của máy.
   - **Tìm ra nguyên nhân:** sửa ở script dựng, ở `.iss` hoặc ở smoke, rồi chạy lại 5 lần, phải 5/5.
   - **Không tìm ra:** ghi chính xác điều đã thử, và đề xuất câu chữ cho ghi chú phát hành ("nếu lần cài đầu báo lỗi, chạy lại bộ cài").
6. **Kích thước:** ghi kích thước bộ cài thử. Phải ≤ 2,5 GB; ước tính ở P-008 là khoảng 2,2 GB.

### Test

- `packaging/tests`: thêm test cho N3 và cho ngôn ngữ bắt buộc lấy từ cấu hình.
- **Phép cắn:**
  - bỏ `npm run build` khỏi `--release`, test phải đỏ;
  - bỏ `de` khỏi cấu hình, phép kiểm bộ gói phải báo thiếu.
- **Chạy:** `packaging/tests` ×3 sau lần sửa cuối. Mốc v4 là 131. Log mới.

## Giao

`results/packaging/p009_report.md`, gồm:
- danh sách và SHA-256 của bộ gói;
- kiểm sạch bản dựng;
- bảng notices, thêm và bớt so với 4.0.1;
- kết quả 5 lần cài và nguyên nhân N4;
- kích thước;
- số test và phép cắn;
- mtime;
- mục **chưa kiểm**.

## Không làm

- Chỉ ghi:
  - `packaging/**`;
  - `results/packaging/p009_*`;
  - `E:\LiveTranslate_build\p009\` (đầu ra dựng);
  - `E:\LiveTranslate_models\packs_release_v5\` (chỉ sao chép gói vào).
- Không sửa `engine/`, `ui/`, `bench/`, hợp đồng.
- Không xóa gói hay bản dựng cũ.
- Không tắt diệt virus. Không ký số.
- Không dùng `--onefile` hay UPX.
- Không `pip install` ngoài venv dựng.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không đặt đầu ra dựng trong kho.

## Dừng và báo khi

- Bản dựng có `torch`, hoặc thiếu DLL `onnxruntime`.
- Kích thước vượt 2,5 GB.
- `unresolved` không rỗng mà không tìm được giấy phép từ nguồn đã ghi.
