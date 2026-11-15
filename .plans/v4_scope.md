# Phạm vi v4

Soạn: Orchestrator, 15/11/2026 · **Bản 1.0** (chờ chủ dự án duyệt) · Nền: bản 3.0.0 (`5ab7fc9`), hợp đồng 2.2.0. Đầu vào: CLAUDE.md §7, `.plans/v3/s5_results.md`, `.plans/v3/m1_audio_results.md`, **khảo sát `.plans/v4/research/asr_ru_survey_v4.md`** (15/11, bốn hướng song song, chưa tải, chưa đo). Lộ trình: `.plans/roadmap_v4.md`.

## 1. Quyết định của chủ dự án (15/11)
- Thứ tự **A → (B ‖ D) → C**.
- **A:** nhận dạng tiếng Anh của người Việt (chất lượng và độ trễ chốt câu).
- **B:** thêm **duy nhất tiếng Nga**, có cổng khảo sát: không có mô hình phù hợp thì không làm; có nhưng chưa thật phù hợp thì cân nhắc; có và phù hợp mới làm. Không thêm ngôn ngữ khác trong v4.
- Không có người nói hay đọc tiếng Nga: **bỏ thu âm và chấm tay cho ru**; chấm bằng dữ liệu công khai có tham chiếu và chỉ số tự động.
- **D** chạy song song B; **C** sau cùng, khi chốt v4.
- Giữ quy ước v3: ngưỡng khóa trước khi đo bộ kiểm tra; bộ kiểm tra chỉ dùng một lần; Orchestrator không mở kịch bản kiểm tra.

## 2. Kết quả khảo sát (tóm tắt, xem tài liệu khảo sát)
- **Tiếng Nga khả thi để đưa vào đo.** ASR: GigaAM v2 RNN-T có bản sherpa-onnx chính thức, cùng kiểu transducer engine đang chạy (MIT theo nhà phát hành; không dấu câu, chữ thường). Dịch en↔ru: OPUS-MT tc-big (CC-BY-4.0, FLORES-101 BLEU 32,7 en→ru, 35,2 ru→en), cần thẻ đích `>>rus<<`. vi↔ru: mặc định đi qua tiếng Anh (hợp đồng đã có đường hai chặng); mô hình thẳng 2020 chỉ đo để so. Chỗ hở là **tích hợp**, không phải thiếu mô hình: khôi phục dấu câu tiếng Nga, thẻ đích trong gói, bộ thuật ngữ ở đường hai chặng.
- **Tiếng Anh: đổi mô hình có dư địa nhỏ.** Giọng Việt là nhóm khó nhất ở L2-ARCTIC với mọi hệ thử (WER ~12-16 % kể cả hệ lớn); Parakeet v2 đã gần trần mô hình mở. Về độ trễ, số đo của dự án (S5, t5 en) cho thấy chờ VAD tiếng Anh (~515 ms) gần bằng tiếng Việt (~453 ms), còn **giải mã** tiếng Anh p95 ~593 ms so với ~125 ms của tiếng Việt: phần chênh của tiếng Anh nằm chủ yếu ở **thời gian giải mã của Parakeet**, sau đó mới tới ngưỡng im lặng (hiện `vad_min_silence_ms = 450`). Vì vậy mô hình giải mã nhanh hơn (Unified được công bố RTF thấp hơn v2 nhiều lần, phải đo lại) và ngưỡng im lặng đều là đòn bẩy; hotwords chỉ giúp thuật ngữ và có lỗi đã báo trên Windows; tinh chỉnh theo giọng có lợi lớn nhất nhưng cần GPU lúc huấn luyện và dữ liệu nhiều giọng có đồng ý.
- **Rủi ro chung:** Parakeet v3 tự nhận ngôn ngữ, không ép được; giấy phép NVIDIA ghi khác nhau giữa thẻ HF và trang NVIDIA (ghi cả hai); RAM 3 làn chưa có số công bố.

## 3. A — tiếng Anh của người Việt
**Mục tiêu:** giảm WER tiếng Anh và đưa chốt câu en p95 về ≤ 1000 ms (mức khuyến nghị Bảng 7.2) mà không làm hỏng tiếng Việt, không cắt câu quá mức.
**Ứng viên đo (thứ tự):** E0 Parakeet TDT 0.6B v2 (nền) · E1 Parakeet Unified EN 0.6B (thay thư mục mô hình, không sửa mã) · E2 Parakeet TDT 0.6B v3 (đa ngữ; rủi ro nhận nhầm ngôn ngữ) · E3 Moonshine v2 base-en (nhanh; cần adapter mới nếu chọn) · E4 Nemotron streaming EN 0.6B (chỉ ghi nhận, đổi kiến trúc sang streaming là việc lớn).
**Đòn bẩy đo cùng:** ngưỡng im lặng chốt câu (nhiều mức) với tỉ lệ cắt đôi câu; hotwords với `modified_beam_search` (thử nhỏ, ghi lỗi nếu gặp).
**Dữ liệu:** bộ phát triển v3 (t1-t4, tiếng Anh) và phần `selection` của D-1a. Bộ kiểm tra t5/t6 **đã dùng ở S5, không dùng lại**. Khuyến nghị (việc của chủ dự án, tuỳ chọn): thêm 2-3 người Việt đọc kịch bản phát triển tiếng Anh, có phiếu đồng ý; một giọng thì chênh WER nhỏ có thể chỉ là nhiễu. Bộ kiểm tra A mới (t7) soạn và đóng băng như t5/t6.
**Cổng (khóa sau S-017, trước t7):** dự kiến WER en không tệ hơn E0, chốt câu en p95 giảm rõ, tỉ lệ cắt đôi câu không tăng quá mức sẽ khóa; RAM ≤ 12 GB.
**Ngoài A:** tinh chỉnh theo giọng (cần GPU, dữ liệu) chỉ xét nếu đòn bẩy rẻ không đủ, quyết riêng.

## 4. B — tiếng Nga (có điều kiện)
**Tập ngôn ngữ v4:** vi, en, ru → 6 chiều. Conversation đủ ba ngôn ngữ cần **3 làn** → `max_lanes` 2 → 3.
**B0 — phiên đo (cổng):** ASR ru (GigaAM v2 RNN-T, Parakeet v3, Vosk ru; GigaAM v3 nếu tự chuyển được) trên FLEURS ru và Golos test; dịch en↔ru (tc-big) và vi↔ru (qua tiếng Anh và thẳng) trên FLORES+ devtest; khôi phục dấu câu tiếng Nga (tìm mô hình ONNX hoặc chọn Parakeet v3); RAM 3 làn. Kết luận: làm / cân nhắc / không làm.
**Chấm không cần người bản ngữ:** FLORES+ (CC BY-SA 4.0, cần đăng nhập, không đưa vào git), FLEURS (CC-BY-4.0, giọng đọc cùng câu FLORES), Golos (kiểm chéo ASR, giấy phép phải đọc); chỉ số WER/CER, COMET, chrF++; CometKiwi chỉ ở bench (CC-BY-NC-SA, ghi lại); kiểm dịch vòng vi→ru→vi kèm kiểm chữ/ngôn ngữ đầu ra. Orchestrator chấm mù một mẫu nhỏ, ghi hạn chế (một người, là AI). Nhãn kết luận: **"đánh giá tự động, sơ bộ; chưa người bản ngữ kiểm"**.
**Nếu làm:** hợp đồng 2.3.0 (đề xuất trước, chủ dự án duyệt): `max_lanes` 3; thẻ đích của gói dịch; có thể cần bước dấu câu. Engine: bộ thuật ngữ ở đường hai chặng, thẻ đích, 3 làn. bench: gói ru. ui: tiếng Nga, 3 làn.

## 5. D — dọn nợ (song song B)
`v3_script_tool.py build` dò thuật ngữ đúng ngôn ngữ nguồn; `build_installer.py` dùng lại `ui/dist` theo commit chạm mã sản phẩm; chạy lại **toàn bộ** test engine sau E-020; ui: nút "Mở trang Gói ngôn ngữ" không hiện, test Space `u007b_listen` từng đỏ, nhãn ngôn ngữ dính chữ nếu xác nhận; `.docs` 03 cho v2/v3; báo cáo Orchestrator v3.

## 6. C — độ bền và phát hành (sau cùng)
Máy tối thiểu thật (Bảng 7.2); nhiều giọng; gói tự cập nhật hoặc ghi rõ ngoài phạm vi; ký số (quyết riêng); notices; bộ cài 4.0.0 (ngưỡng kích thước mới nếu có gói ru).

## 7. Ngoài phạm vi v4
GPU lúc chạy; ngôn ngữ thứ tư; thu âm thanh hệ thống; phân biệt người nói; tự nhận ngôn ngữ; macOS/Linux/điện thoại; phát phụ đề qua mạng.
