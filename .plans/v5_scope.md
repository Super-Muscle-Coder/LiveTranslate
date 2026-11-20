# Phạm vi v5 (bản nháp)

Orchestrator soạn ngày 19/11/2026, theo các quyết định của chủ dự án cùng ngày. Đầu vào lấy từ `.plans/v5_inputs.md`.
Trạng thái: **nháp**, chờ chủ dự án duyệt. Phạm vi chỉ chốt sau khi được duyệt, roadmap v5 soạn sau đó.

## 1. Mục tiêu

Phụ đề phải dễ đọc khi người nói nói dài và nói liền: ngắt đúng ý, có dấu câu, chốt câu kịp lúc. Thêm tiếng Đức làm ngôn ngữ thứ tư. LLM hậu xử lý chỉ mở khi có bằng chứng.

## 2. Quyết định đã chốt (chủ dự án, 19/11)

- **Trục chính:** chốt câu và dấu câu. **Làn phụ chạy song song:** tiếng Đức.
- **Không mở 4 làn.** `max_lanes` giữ ở 3. Tiếng Đức chỉ là thêm một lựa chọn ngôn ngữ, nên **hợp đồng không phải đổi phá vỡ vì 4 làn**.
- **Máy chuẩn:** i5-12450HX (8 nhân / 12 luồng, 32 GB) của chủ dự án. ThinkPad của ITM là máy đối chứng khi có kết quả, không phải máy đặt ngưỡng.
- **Không ký số** (quyết định 18/11).

## 3. Trục A — Chốt câu và dấu câu

Thứ tự theo thang. Mỗi bậc có cổng đo, chưa qua cổng thì không lên bậc sau.

| Bậc | Việc | Cổng |
|---|---|---|
| A0 | **Đo hiện trạng** trên bộ dữ liệu phát triển **nhiều giọng** (bài học S5-A). Đo: độ dài câu phụ đề; tỉ lệ câu dài hơn N giây hoặc N từ; ranh giới câu so với bản chuẩn (F1); dấu câu (F1 theo từng loại dấu); độ trễ chốt câu. Đo cho vi, en (giọng Việt) và ru. | Có số nền, và chủ dự án thấy số khớp với cảm nhận khi dùng thật |
| A1 | **Khôi phục dấu câu** bằng mô hình nhỏ chạy CPU, không PyTorch lúc chạy, giấy phép ghi được. Khảo sát ứng viên trước, đo sau. | Dấu câu F1 tăng rõ, trễ thêm p95 ≤ ngưỡng chốt ở A0 |
| A2 | **Tách câu theo ngữ nghĩa**, kết hợp với im lặng của VAD: câu nói liền dài phải được ngắt đúng ý. | Tỉ lệ câu quá dài giảm, F1 ranh giới tăng, không làm tăng câu bị cắt vụn |
| A3 | **ASR streaming cho tiếng Anh** (E4 ghi ở v4): chỉ làm nếu A0–A2 cho thấy chốt câu tiếng Anh vẫn là nút thắt. | Đạt mức chốt câu dài hạn 1 s trong Bảng 7.2 |

Ràng buộc:
- Có thể cần một workflow mới, hoặc thêm bước trong `recognize_speech`/`translate_live`. Phải xem xét theo WCA. Nếu đổi hợp đồng thì là thay đổi thêm, không phá vỡ, trừ khi được duyệt riêng.
- Không bịa dữ liệu. Bộ dữ liệu công khai (FLEURS, L2-ARCTIC) chỉ được dùng trong khuôn giấy phép của nó.
- Phần kiểm tra chỉ dùng một lần, như bài học v3.

## 4. Làn B — Tiếng Đức

| Bậc | Việc |
|---|---|
| B0 | Khảo sát ASR tiếng Đức chạy CPU qua sherpa-onnx, cùng dịch en↔de (OPUS-MT, `build_pack` đã dựng thẳng được). vi↔de đi qua tiếng Anh. Đo trên FLEURS-de / FLORES: WER, BLEU/chrF, decode p95, RAM khi chạy 3 làn có tiếng Đức. Theo mẫu B0 tiếng Nga. |
| B1 | Gói `asr-de`, `mt-opus-en-de`, `mt-opus-de-en`. Giao diện thêm nhãn ngôn ngữ de (bên cạnh vi/en/ru). Chủ dự án chạy thử 3 làn có tiếng Đức. |
| B2 | Bộ cài: `REQUIRED_LANGUAGES` thêm de. Ngưỡng kích thước bộ cài cần chủ dự án duyệt lại, vì 1,8 GB có thể không đủ (xem câu hỏi mở). |

Ngôn ngữ là dữ liệu gói (quy ước 5): **không ghi cứng "de" trong code**.

## 5. Cổng C — LLM hậu xử lý bản dịch

Chỉ mở khi có bằng chứng mô hình lõi đã **chạm trần**. Sau trục A, chất lượng dịch câu đã được ngắt và có dấu không còn cải thiện được bằng gia cố xung quanh (thuật ngữ, tiền xử lý, chọn mô hình khác cùng cỡ). Nếu mở thì vẫn phải chạy CPU, offline, giữ trong ngân sách trễ của Bảng 7.2. Tiêu chí "chạm trần" chốt cụ thể sau A0–A2.

## 6. D — Dọn nợ (chuyển từ v4)

- `build_installer.py` dùng lại `ui/dist` theo mtime. Bản phát hành phải luôn chạy `npm run build`.
- Lần cài đầu của exe mới bị hỏng, 4 trên 4 bộ cài: điều tra nguyên nhân (Inno Setup, diệt virus, cách smoke gọi bộ cài).
- 4 component chưa nhận theme U-017: `EditableTable`, `DropdownChecklist`, `ConfirmDialog`, `AlertDialog`.
- `v3_script_tool.py build` dò thuật ngữ sai ngôn ngữ ở lượt tiếng Anh (D-4).
- Ngưỡng Bảng 7.2 trên máy tối thiểu thật: dùng kết quả ITM khi có.

## 7. Ngoài phạm vi v5

- 4 làn.
- GPU.
- Thu âm thanh hệ thống.
- Phân biệt người nói.
- Tự nhận ngôn ngữ.
- Gói tự cập nhật.
- Ký số.
- Ngôn ngữ thứ năm.

## 8. Câu hỏi mở cho chủ dự án

1. Gói tiếng Đức có **kèm trong bộ cài** như tiếng Nga không? Nếu có, bộ cài vượt khoảng 2 GB. Nếu không, người dùng nhập gói riêng.
2. Bộ dữ liệu phát triển nhiều giọng cho A0: chỉ dùng dữ liệu công khai, hay chủ dự án thu thêm giọng người quen (cần phiếu đồng ý, như bộ D1)?
