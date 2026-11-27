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
