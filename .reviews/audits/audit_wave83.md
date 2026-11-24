# Audit wave 83 (E-031 và U-019 pha A), 24/11/2026

## E-031: gói `punct` nạp lỗi thì làn chạy như 4.0.x. **PASS**

### Đã kiểm
- **Thứ tự thời gian (mtime):**

  | Mốc | Thời điểm |
  |---|---|
  | Tệp mã sửa cuối, `recognize_speech/services.py` | 1795523721104 (19:35:21) |
  | Log chạy toàn bộ engine (`e031_full2`) | 1795525548 |
  | Log 4 thư mục (`e031_final4`) | 1795526540 (20:22) |

  Cả hai log đều sau lần sửa cuối.
- **Dòng cuối của log**, tôi tự đọc:
  - toàn bộ engine: `2767 passed, 8 skipped`;
  - 4 thư mục: `820 passed, 3 skipped`.
- **`translate_live/services.py` đổi mtime chỉ vì khối checkpoint.** Ghi chú E-031 ở dòng 243 nói rõ không đổi mã.
- **13 test mới:** 5 kiểu tiêm lỗi; golden trùng `golden_flag_off.json` ở cả 5 kịch bản; ASR vẫn 422/500; gói lành vẫn ghép câu; lỗi nạp không bị nhớ.
- **4 phép cắn đều bị bắt.**
- **Ghim hợp đồng 2.8.0** trong engine.

### Lệch plan, chấp nhận
- **4 thư mục không chạy ×3.** Bộ test này đã chạy 2 lượt độc lập trên cùng mã (lượt toàn bộ engine chứa cả 4 thư mục, cộng lượt cuối). Ở E-030, chúng ổn định ×3. Đủ.
- **Lỗi trong lúc đang chạy:** ngừng gọi mô hình, chỉ chốt theo lặng, `Y_max`, độ dài hoặc xả. Cách này khác đường 4.0.x thuần, nhưng an toàn: làn không sập, câu đã chốt không bị hoàn tác. Đã ghi trong checkpoint.
- **Gói `punct` thiếu tệp không còn trả 422.** Việc nhập gói (`import_pack`) vẫn kiểm bố cục tệp, nên gói thiếu tệp không vào được kho qua đường nhập.
- **`remove_pack` vẫn trả 409** với gói `punct` đã lỗi trong phiên đang chạy. Chấp nhận.

### Chưa kiểm
- Lỗi thật trên máy khác và trong bản dựng PyInstaller: kiểm ở bước đóng gói, gồm thử trên máy yếu của ITM.

## U-019 pha A: bộ chỉnh màu hai chế độ. **PASS, đang dừng chờ chủ dự án chỉnh**

- **Đã có:**
  - bộ chỉnh `results/ui/u019_tuner/index.html`, chạy không cần mạng;
  - tham chiếu từ 6 trang nền sáng;
  - bảng tương phản 81 dòng mỗi chế độ, **0 dòng trượt** ở giá trị khởi điểm;
  - câu mẫu dài có dấu câu, agent tự viết.
- **Không sửa `ui/src`, `engine/` hay hợp đồng.** `check_scope` kiểm khi commit.
- **Ảnh chụp** ở `results/ui/u019_shots/`, đều là `.png` nên `.gitignore` bỏ qua.
- **Điểm chủ dự án phải xem bằng mắt:**
  - navy trên khung tối chỉ đạt 1,50:1, phải nhờ viền lapis-light để đủ 3:1;
  - màu ngôn ngữ vi và ru gần nhau ở chế độ tối;
  - lapis khởi điểm `#3164a3`, sáng hơn màu thương hiệu `#26619C` một nấc;
  - vàng kim chỉ khoảng 2:1 trên nền sáng, nên chỉ dùng cho nét mảnh.
