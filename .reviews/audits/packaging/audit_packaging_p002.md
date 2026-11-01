# Audit phiên packaging P-002 (bộ cài `.exe`, Inno Setup 7.1.1)

Ngày: 31/10/2026 · Người audit: Orchestrator · Hợp đồng 1.2.0 (không đổi)

**Kết luận: Đạt có điều kiện.** Bộ cài dựng được và cài/gỡ thử tự động đạt; hai điều kiện (C1, C2) phải sửa trước khi dựng bản giao. Sửa ở P-002b.

## Tự chạy lại (sandbox Linux)

| Phép | Kết quả |
|---|---|
| `unittest discover packaging/tests` | 72/79 qua; 7 hỏng **giống hệt** 7 test chỉ chạy trên Windows của P-001b (junction cần `cmd`, đường dẫn `C:\`). Agent: 79/79 ×3 trên Windows (lời khai; P-001b cùng nhóm test đã được chủ dự án xác nhận trên Windows) |
| Phép cắn của tôi (9) trên `installer_logic.py` | 9/9 bị bắt: bỏ bắt buộc gói vad; đủ một chiều dịch; trùng `pack_id`; bỏ qua SHA-256 lệch; `--release` cho cây bẩn; `--release` cho `--from-head`; tên bộ cài ghi đè; giấy phép không tra được tự điền MIT; dấu nháy kép lọt vào `.iss` |
| `BUILD_INFO` bộ cài | 1 069 542 865 byte, SHA-256 `7c8431d0…`; gói `nocompression` từ `{tmp}`, `deleteafterinstall`; bootstrapper WebView2 1,9 MB từ link chính thức, chữ ký Microsoft hợp lệ; clip hiệu chuẩn có SHA-256, nguồn `engine\calibration` (thay được bằng `--calibration-dir`); `--release` chặn cây bẩn và `--from-head`/`--reuse-ui-dist` |
| Đọc `.iss` | `PrivilegesRequired=lowest`, `{localappdata}\Programs\LiveTranslate`, `AppId` cố định, `/DataRoot`, `/KEEPDATA`, nạp gói qua `engine.exe --mode cli import-pack` ẩn, bỏ qua gói đã có, báo lỗi nạp bằng hộp thoại, kiểm dung lượng theo ổ |

## Điều kiện

| # | Nội dung | Vì sao chặn |
|---|---|---|
| C1 | **DLL VC++ vẫn lẫn phiên bản** (`MSVCP140` 14.52 từ System32, `VCRUNTIME140(_1)` 14.38 từ Python). Plan P-002 Việc 1 yêu cầu một bộ nhất quán và dừng khi lệch: chưa làm | Bộ cài đi tới máy lạ, cấu hình VC++ khác máy dựng; tổ hợp lệch là rủi ro chạy không lên mà ta không tái hiện được |
| C2 | **Gỡ cài đặt có thể xóa nhầm thư mục.** `DataRootIsAcceptable` nhận thư mục không rỗng nếu có thư mục con `packs` hoặc `settings.json`; bộ cài ghi tệp đánh dấu vào đó; gỡ im lặng thì **mặc định xóa** mọi thứ có tệp đánh dấu. Ví dụ: `/DataRoot=E:\LiveTranslate_models` (có `packs\`) → gỡ im lặng xóa toàn bộ mô hình. Tương tự, cài mặc định trên máy đã có `%LOCALAPPDATA%\LiveTranslate` (máy phát triển) thì gỡ sẽ xóa dữ liệu có từ trước | Mất dữ liệu không phục hồi; đúng loại lỗi "ẩu" chủ dự án không chấp nhận |

## Phát hiện thấp

- F1: `clr_loader` ghi "không tra được" giấy phép (đúng nguyên tắc không đoán). Đọc tệp giấy phép đi kèm trong `dist-info` nếu có; không có thì giữ nguyên.
- F2: `iscc_file_version` ghi `0.0.0.0`; lấy phiên bản từ dòng đầu `ISCC.exe /?`.
- F3: Bản thử dùng engine từ HEAD (`4f5c3eb`: có E-010, **chưa có** Việc A của E-009g) và `ui/dist` cũ (**chưa có** U-005): đúng cho bản thử, không phải bản giao.
- F4: Plan ghi ba gói, thực tế cần bốn (`vad-silero`): agent kiểm theo manifest (vad + asr mọi ngôn ngữ + mt hai chiều). Lỗi của plan, cách agent làm là đúng.
- F5: Clip hiệu chuẩn dài **13 s** mỗi clip (agent đo). Tôi từng nói với chủ dự án "khoảng 36 giây" do tính sai tần số lấy mẫu: số đúng là 13 s.
- F6: Chưa đo thời gian cài trên máy yếu (giải nén ~1 GB + nạp gói).

## Chưa kiểm

Máy sạch, Windows 10, SmartScreen/Defender, thiếu WebView2 thật, ổ gần đầy, đóng ứng dụng đang chạy khi cài đè/gỡ, trang cài và hộp hỏi khi gỡ có giao diện, dựng `--release` từ cây sạch.
