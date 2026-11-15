# Phạm vi v4 (bản nháp)

Soạn: Orchestrator, 15/11/2026 · Bản 0.1 (nháp, chờ chủ dự án duyệt) · Nền: bản 3.0.0 (`5ab7fc9`), hợp đồng 2.2.0. Đầu vào: CLAUDE.md §7 (tồn đọng), `.plans/v3/s5_results.md`, `.plans/v3/m1_audio_results.md`.

## 1. Quyết định của chủ dự án (15/11)
- **A trước:** nhận dạng tiếng Anh với giọng người Việt.
- Sau A: **thêm hai ngôn ngữ, tiếng Nga (ru) và tiếng Trung (zh)** (gọi là B).
- **B chạy song song với D** (dọn nợ nhỏ).
- **C sau cùng**, khi chốt v4 (độ bền, phát hành).

## 2. Thứ tự và cổng
| Giai đoạn | Nội dung | Mở khi | Ra khỏi khi |
|---|---|---|---|
| A | ASR tiếng Anh, giọng Việt | ngay | Khóa A4 (mới) đạt hoặc chủ dự án chốt dừng |
| B ‖ D | ru, zh ‖ dọn nợ | A đóng | mỗi ngôn ngữ qua cổng riêng; D hết danh sách |
| C | độ bền, phát hành 4.0.0 | B, D đóng | bộ cài 4.0.0 audit đạt + chủ dự án kiểm bằng mắt |

Như v3: ngưỡng khóa **trước** khi đo bộ kiểm tra; bộ kiểm tra chỉ dùng một lần; Orchestrator không mở kịch bản kiểm tra.

## 3. A — ASR tiếng Anh với giọng người Việt
**Hiện trạng (đo, một giọng spk01):** Parakeet TDT 0.6B v2 int8; WER en 18-28 % (bộ phát triển), 18,3 % (t5); chốt câu en p95 1,4-1,5 s (bộ kiểm tra), 1,6-2,4 s (D-1a slow/mispron/disfluent), trong đó giải mã p95 ~590 ms, phần còn lại là chờ VAD. Dịch chỉ ~100 ms. Tiếng Việt: WER 2-6 %, chốt câu ≤ 0,8 s.

**Hướng cần khảo sát (chưa đo, chưa tra giấy phép):**
1. Mô hình ASR tiếng Anh khác chạy CPU qua sherpa-onnx (các họ Zipformer/Parakeet/Moonshine/Whisper-nhỏ dạng ONNX), so trên cùng bộ phát triển; lưu ý điều cấm 6 (Whisper không làm lõi) và điều cấm 5.
2. Tinh chỉnh VAD/điểm chốt câu cho tiếng Anh (ngưỡng im lặng theo ngôn ngữ, là dữ liệu cấu hình) — giảm độ trễ mà không cắt câu.
3. Thiên hướng từ vựng (hotwords/contextual biasing) từ bộ thuật ngữ, nếu engine nhận dạng hỗ trợ.
4. (Chỉ khi 1-3 không đủ) thích nghi mô hình với giọng Việt: cần dữ liệu thu riêng và chạy ngoài engine; chi phí lớn, quyết riêng.

**Dữ liệu:** bộ phát triển v3 (t1-t4) và D-1a dùng lại; **cần thêm người nói** (ít nhất 2-3 giọng Việt khác) để kết luận không chỉ đúng cho một giọng. Bộ kiểm tra mới cho A (t7+), soạn và đóng băng như t5/t6.

**Cổng dự kiến (khóa sau khảo sát):** WER en giảm rõ so với Parakeet trên cùng bộ, không tệ hơn ở tiếng Việt; chốt câu en p95 ≤ 1000 ms (mức khuyến nghị Bảng 7.2) hoặc giảm có ý nghĩa; RAM ≤ 12 GB; không vi phạm giấy phép.

## 4. B — thêm tiếng Nga và tiếng Trung
**Cần cho mỗi ngôn ngữ:** gói ASR (ru, zh), gói dịch và đường dịch tới vi/en, quy tắc hậu xử lý (dấu câu, viết hoa; tiếng Trung không có khoảng trắng → tách câu, ghép dấu, tốc độ đọc tính theo ký tự), bộ thuật ngữ, dữ liệu thu và người đọc kiểm (chủ dự án cần người nói/đọc được ru, zh để chấm Nghĩa/Tự nhiên).

**Việc phải làm trước (từ v3):**
- Bộ thuật ngữ của gói **không áp ở đường dịch hai chặng** (qua tiếng Anh): nếu vi↔ru, vi↔zh đi qua en thì phải sửa (`translate_text`).
- N làn ≥ 3 chưa kiểm thật (CLAUDE.md §1 ngoài phạm vi đến nay): bốn ngôn ngữ làm tình huống này thực tế; cân nhắc mở `max_lanes`.
- Hợp đồng: kiểm `shared_values` (mã ngôn ngữ, bố cục gói, quy tắc theo ngôn ngữ) — có thể cần bản 2.3.0; đề xuất trước, chủ dự án duyệt.

**Câu hỏi mở cho chủ dự án:** chiều dịch nào thật sự cần (ru↔vi, zh↔vi trực tiếp, hay qua en được)? Ai chấm bản dịch ru/zh?

## 5. D — dọn nợ (song song B)
- `v3_script_tool.py build`: dò thuật ngữ theo đúng ngôn ngữ nguồn của lượt (điểm thuật ngữ en→vi đang luôn 0/0).
- `build_installer.py`: quyết dùng lại `ui/dist` theo commit chạm mã sản phẩm, không theo mtime.
- Chạy lại **toàn bộ** test engine sau E-020 (lần cuối 2505 trước E-020).
- ui: nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên không hiện; test Space `u007b_listen` từng đỏ; kiểm nhãn ngôn ngữ dính chữ ("EN" + "I'd") nếu chủ dự án xác nhận thấy trên giao diện.
- `.docs` 03 cập nhật cho v2/v3; báo cáo Orchestrator v3.

## 6. C — độ bền và phát hành (sau cùng)
Kiểm trên máy tối thiểu thật (Bảng 7.2); nhiều giọng; gói tự cập nhật (hoặc ghi rõ vẫn ngoài phạm vi); ký số bộ cài (chi phí chứng chỉ; quyết riêng); so notices; bộ cài 4.0.0 (kích thước sẽ tăng vì thêm gói ru, zh: đặt ngưỡng mới).

## 7. Ngoài phạm vi v4
GPU; thu âm thanh hệ thống; phân biệt người nói; tự nhận ngôn ngữ; macOS/Linux/điện thoại; phát phụ đề qua mạng.
