# Phạm vi v5

Orchestrator soạn ngày 19/11/2026, theo các quyết định của chủ dự án cùng ngày. Đầu vào lấy từ `.plans/v5_inputs.md`.
Trạng thái: **đã chốt** (chủ dự án 20/11). Lộ trình: `.plans/roadmap_v5.md`.

## 1. Mục tiêu

Phụ đề phải dễ đọc khi người nói nói dài và nói liền: ngắt đúng ý, có dấu câu, chốt câu kịp lúc. Thêm tiếng Đức làm ngôn ngữ thứ tư. LLM hậu xử lý chỉ mở khi có bằng chứng.

## 2. Quyết định đã chốt (chủ dự án, 19/11)

- **Trục chính:** chốt câu và dấu câu. **Làn phụ chạy song song:** tiếng Đức.
- **Không mở 4 làn.** `max_lanes` giữ ở 3. Tiếng Đức chỉ là thêm một lựa chọn ngôn ngữ, nên **hợp đồng không phải đổi phá vỡ vì 4 làn**.
- **Máy chuẩn:** i5-12450HX (8 nhân / 12 luồng, 32 GB) của chủ dự án. ThinkPad của ITM là máy đối chứng khi có kết quả, không phải máy đặt ngưỡng.
- **Không ký số** (quyết định 18/11).
- **Tiếng Đức kèm sẵn trong bộ cài** (20/11). Ngưỡng kích thước bộ cài nâng từ 1,8 GB lên **2,5 GB**. Số chính xác sẽ đo ở B0.
- **Dữ liệu chỉ lấy từ nguồn công khai** (20/11). Không thu giọng người thật. Tận dụng dữ liệu có sẵn: FLEURS (vi/en/ru/de), L2-ARCTIC phần chưa dùng làm bộ kiểm tra, FLORES. Ghi giấy phép của từng bộ.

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
| B2 | Bộ cài: `REQUIRED_LANGUAGES` thêm de. Ngưỡng kích thước bộ cài ≤ 2,5 GB. |

Ngôn ngữ là dữ liệu gói (quy ước 5): **không ghi cứng "de" trong code**.

## 5. Cổng C — LLM hậu xử lý bản dịch

Chỉ mở khi có bằng chứng mô hình lõi đã **chạm trần**. Sau trục A, chất lượng dịch câu đã được ngắt và có dấu không còn cải thiện được bằng gia cố xung quanh (thuật ngữ, tiền xử lý, chọn mô hình khác cùng cỡ). Nếu mở thì vẫn phải chạy CPU, offline, giữ trong ngân sách trễ của Bảng 7.2. Tiêu chí "chạm trần" chốt cụ thể sau A0–A2.

## 6. D — Dọn nợ (chuyển từ v4)

- `build_installer.py` dùng lại `ui/dist` theo mtime. Bản phát hành phải luôn chạy `npm run build`.
- Lần cài đầu của exe mới bị hỏng, 4 trên 4 bộ cài: điều tra nguyên nhân (Inno Setup, diệt virus, cách smoke gọi bộ cài).
- 3 component chưa nhận theme U-017: `DropdownChecklist`, `ConfirmDialog`, `AlertDialog` (`EditableTable` đã xóa ở wave 59).
- ui có logic nằm ở screens (`mic_access.ts`, `session_clock.ts`, `record_state.ts`); `bench/tests/models/test_installed_packs.py` còn cứng các gói v1.
- Dịch hai chặng có lúc trả 422/RuntimeError khi máy tải nặng (wave 59). Tìm nguyên nhân gốc (D-6).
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

## 8. Ghi chú về dữ liệu cho A0

- **Câu nói dài và liền.** FLEURS là các câu rời có dấu câu chuẩn. Để có lời nói dài, liền mạch, ta nối nhiều câu của **cùng một người nói** với khoảng nghỉ ngắn có kiểm soát. Cách nối được ghi rõ, và ranh giới câu gốc dùng làm đáp án. Đây là dữ liệu dựng lại từ âm thanh thật, không phải âm thanh mô phỏng (điều cấm 4). Mọi báo cáo phải ghi rõ là dữ liệu dựng.
- **Tách bộ phát triển và bộ kiểm tra theo người nói.** Bộ kiểm tra chỉ dùng một lần. Bộ t7 của L2-ARCTIC đã dùng ở S5-A, nên không dùng lại làm bộ kiểm tra cho v5.

## 8. Kết quả v5 (bổ sung 30/11/2026, sau khi giao 5.0.0)

| Hạng mục | Kết quả | Nguồn |
|---|---|---|
| A0 | Đã có số nền trên bộ `-v3`. Lặng ngắn hơn 450 ms thì không ngắt câu; cắt cưỡng bức khoảng 8 s; tiếng Việt ngắt quá nhiều | `audit_bench_b015v3.md` |
| A1 | Chọn `horizon_small` (onnxruntime và tokenizers, không PyTorch) | `.plans/v5/a1_results.md`, `audit_scripts_s022.md` |
| A2 | Ghép câu theo nghĩa, phương án A, bật mặc định từ hợp đồng 2.8.0. G1 0,630; G2 0,522; G4 1,96 / 5,86 s; G5 0,96 / 3,69 s | `.plans/v5/a2_decision.md`, `lock_a2_v5.md` |
| A3 | **Không làm** trong v5. Nói liền tiếng Anh vẫn chậm (p95 5,6–7,2 s, giới hạn L1). Chuyển sang bản sau | `debt_5_0_final.md` |
| B0–B2 | Thêm tiếng Đức: fastconformer-de và OPUS-MT en↔de. Đạt D1–D5 khi bật ghép câu. Bộ cài 11 gói, 2,21 GB | `lock_de_v5.md`, `audit_scripts_s029.md`, `audit_packaging_p015.md` |
| C (LLM) | **Đóng.** Chủ dự án quyết không mở, vì chưa có bằng chứng chạm trần và ngân sách CPU/RAM đã dành cho A2 | `release_5_0_plan.md` N16 |
| D | D-5 (`npm run build`) xong ở P-009. D-6 đóng (không tái hiện, hợp đồng 2.5.0 khai 500). D-7 đóng (`process_qos` có từ E-009e). D-4 đóng kèm ghi chú. Logic trong `screens` (N7) đã chuyển (U-025). `test_installed_packs` đọc dữ liệu (B-021). Lần cài đầu hỏng (N4): không tái hiện, 15/15 lần đạt ở P-010, P-012 và P-015. Theme riêng cho 3 component của U-017: không theo dõi riêng ở v5, nghiệm thu giao diện 30/11 đạt | `release_5_0_plan.md`, `audit_wave87.md`, `audit_wave96.md` |
| Phát sinh | Giao diện sáng và tối, logo (N19), D19 bộ đệm trước 600 ms, ảnh trình cài, câu chào lấy từ dữ liệu bộ gói | `debt_5_0_final.md`, `audit_engine_e034.md`, `audit_packaging_p014.md` |
| Phát hành | **5.0.0** `a96f555`, giao ngày 30/11/2026. Nghiệm thu web W1–W11 và app A1–A8 đều đạt | `acceptance_5_0_0.md`, `release_notes_5_0_0.md` |

