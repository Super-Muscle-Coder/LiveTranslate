# Plan phiên 025: ui, TRÊN MÁY (U-019 pha A: bảng chỉnh hai chế độ sáng và tối theo 4 màu thương hiệu)

Mã: U-019, pha A (v5, giao diện) · Soạn: Orchestrator, 22/11/2026, **cập nhật 24/11/2026** · Hợp đồng **2.8.0** · Làn U-019 (`.plans/lanes/wave83.toml`, chạy song song với E-031).

**Cập nhật 24/11:**
- Hợp đồng đã lên 2.8.0 (2.7.0 thêm `ui_theme`; 2.8.0 bật ghép câu mặc định). Pha A không sửa `ui/src` nên không bị ảnh hưởng.
- Ghép câu bật mặc định: câu chốt trong khung phụ đề có dấu câu và chữ hoa, dài hơn trước (vi có câu trên 30 từ).
- Ảnh mẫu khung phụ đề dùng **câu dài có dấu câu**, để kiểm độ dễ đọc ở cả hai chế độ.
- Không dùng chữ của bộ dữ liệu thử; tự viết câu mẫu.

## Đọc trước

- **`.plans/v5/ui_theme_v5.md`**: quyết định, vai trò màu, nguyên tắc;
- bản phác: https://claude.ai/artifact/NEvqvsDi9CWtKUpE1z8tug (chỉ để hiểu hướng);
- `.plans/ui/session023_plan.md` và `results/ui/u017_report.md`: cách U-017 làm bảng chỉnh, cách kiểm tương phản, các bài học;
- `results/ui/u017_tuner/`: bảng chỉnh cũ, dùng lại làm khung;
- `results/ui/u017_final_tokens.txt`: giá trị chế độ tối hiện tại;
- `ui/src/kit/tokens/tokens.css`.

## Việc (pha A: chưa sửa `ui/src`)

1. **Tham chiếu.** Đo 4–6 giao diện thật có **nền sáng** dùng sắc lam hoặc navy làm chủ (trang tài liệu, ứng dụng đọc), bằng cách của U-017: mỗi giao diện đo các bậc bề mặt, bóng đổ, viền, độ bão hòa. Chỉ đo, không sao chép nhận diện thương hiệu. Ghi vào `results/ui/u019_refs.md`.
2. **Bảng chỉnh hai chế độ** đặt tại `results/ui/u019_tuner/index.html`: tĩnh, chạy được khi không có mạng, dùng 4 tab màn hình như U-017 (Phiên, Mở phiên, Cài đặt, Gói ngôn ngữ).
   - **Nút chuyển chế độ Sáng / Tối.**
   - **Chế độ tối:** mẫu khởi điểm là giá trị đã chốt ở U-017, nhưng màu nhấn đổi từ xanh nhạt sang **navy** theo mục 2 của `ui_theme_v5.md`.
   - **Chế độ sáng:** mẫu khởi điểm là nền trắng ngà, mảng nhấn lapis, họa tiết navy, chữ mực navy, bóng đổ pha sắc navy.
   - Có thanh trượt cho mỗi chế độ:
     - sắc và độ sáng của từng màu thương hiệu;
     - số bậc bề mặt và độ chênh giữa các bậc;
     - độ mờ của viền;
     - bóng đổ;
     - nguồn sáng (chế độ tối) hoặc độ sáng của góc nền (chế độ sáng).
   - Một mẫu thử **"vàng kim"**: các chi tiết rất mảnh (mục đang chọn, góc khung lớn) bằng vàng kim. Bật/tắt được.
   - **Bảng tương phản sống cho cả hai chế độ.** Đo ở chỗ sáng nhất và chỗ tối nhất của nền, gồm cả màu ngôn ngữ trên nền khung phụ đề của từng chế độ.
   - Nút **Xuất** ra giá trị token cho cả hai chế độ, dạng chữ. Không dùng localStorage.
3. **Màu ngôn ngữ:** đề xuất bộ ba màu (vi, en, ru; de dùng màu thứ tư nếu cần) cho từng chế độ.
   - Phải phân biệt được với lapis và navy bằng độ sáng.
   - Phải đạt AA trên nền khung phụ đề.
4. **Ảnh mẫu:** dựng ảnh mẫu của cả hai chế độ, 4 tab × 2 cỡ cửa sổ. Ảnh **để trên máy, không vào kho**.
5. Rồi **DỪNG** để chủ dự án chỉnh bằng mắt.

## Giao

Báo cáo `results/ui/u019a_report.md`, gồm:
- tham chiếu;
- mẫu khởi điểm;
- bảng tương phản ở giá trị khởi điểm;
- đề xuất màu ngôn ngữ;
- mục **chưa kiểm**.

## Không làm

- Không sửa `ui/src`, `engine/` hay hợp đồng.
- Chỉ ghi vào `results/ui/u019_*` và các thư mục con của nó.
- Không dùng CDN; không tải font khi chạy.
- Không `git add/commit/push`, không `git worktree`.
- Không hẹn giờ báo tiến độ.
