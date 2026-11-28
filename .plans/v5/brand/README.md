# Logo Live Translate (chủ dự án gửi 27/11/2026)

| Tệp | Nội dung |
|---|---|
| `logo_original_owner.jpg` | Bản gốc chủ dự án gửi. 822×813, nền trắng, JPEG. Không dùng trực tiếp |
| `livetranslate_logo_1024.png` | Bản chuẩn, Orchestrator xử lý từ bản gốc. Xem cách làm bên dưới |
| `livetranslate.ico` | Tệp biểu tượng Windows gồm 9 cỡ: 16, 20, 24, 32, 40, 48, 64, 128, 256 px. Dựng từ bản 1024 |

**Cách dựng `livetranslate_logo_1024.png` từ bản gốc:**
1. Tách nền trắng thành trong suốt; độ trong suốt tính theo kênh đỏ.
2. Bỏ các vệt JPEG nhỏ ngoài ba khối chính.
3. Cắt sát hình, đặt giữa khung vuông; hình chiếm 84 % cạnh.
4. Phóng lên 2048 px, làm sắc mép, rồi thu về 1024 px.
5. Tô một màu phẳng `#207CC7`, là trung vị màu xanh của bản gốc.

Kiểm bằng mắt trên nền ngà và nền tối: rõ hình ở cả hai, kể cả cỡ 16 px.

**Màu logo `#207CC7`** gần màu lapis của giao diện (`#3164a3` sáng, `#2f6db5` tối) nhưng sáng hơn. Màu này giữ đúng màu logo của chủ dự án; **không** đổi về màu lapis.

## Bổ sung 28/11/2026 (theo yêu cầu của chủ dự án)

| Tệp | Nội dung |
|---|---|
| `livetranslate_logo_white_1024.png` | Cùng hình dạng và cùng kênh alpha với bản xanh, tô trắng `#FFFFFF`. Dùng cho chế độ tối |
| `livetranslate_mark_blue_64.png`, `_128.png` | Bản xanh thu nhỏ để dùng trên thanh điều hướng |
| `livetranslate_mark_white_64.png`, `_128.png` | Bản trắng thu nhỏ để dùng trên thanh điều hướng |
| `wizard_small_*.bmp` | Ảnh nhỏ ở góc trình cài Inno (`WizardSmallImageFile`). 8 cỡ, từ 55×55 đến 138×140, nền trắng, logo chiếm 86 % cạnh ngắn |
| `wizard_large_*.bmp` | Ảnh lớn ở trang chào và trang kết thúc của Inno (`WizardImageFile`). 7 cỡ, từ 164×314 đến 410×797, nền trắng, logo chiếm 62 % cạnh ngắn |

- Các bản trắng và bản thu nhỏ đều dựng từ kênh alpha của `livetranslate_logo_1024.png`, thu nhỏ bằng LANCZOS.
- Danh sách cỡ ảnh wizard lấy theo tài liệu Inno Setup. P-014 phải đối chiếu lại với tài liệu của bản ISCC 7 đang cài trên máy.
- Logo chỉ có một màu phẳng. Vì vậy ui có thể dùng chính bản xanh làm `mask-image` rồi tô màu bằng token theo giao diện (sáng `#207CC7`, tối `#FFFFFF`). Cách này đổi màu theo Sáng / Tối / Theo Windows mà không cần đổi tệp ảnh. Tệp trắng vẫn được giữ cho nơi nào cần ảnh tĩnh.
