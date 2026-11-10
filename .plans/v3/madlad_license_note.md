# Ghi chú giấy phép MADLAD-400-3B-MT (ứng viên H2 #1): ĐÃ DUYỆT phương án 1 (10/11/2026)

10/11/2026, Orchestrator v3. Theo `v3_scope.md` ("mỗi mô hình mới qua kiểm giấy phép riêng, chủ dự án duyệt từng cái"). Đọc từ trang Hugging Face và README công khai ngày 10/11; **chưa đọc tệp `LICENSE` gốc ở commit sẽ dùng** (việc của chủ dự án trước khi duyệt, hoặc của agent đợt 40 ở bước tải, dừng nếu khác).

| Mục | Nội dung |
|---|---|
| Mô hình | MADLAD-400-3B-MT (Google Research; arXiv 2309.04662), T5 mã hóa-giải mã, ~3 tỷ tham số, tệp F32 ~11,8 GB; thẻ ghi tiền tố đích dạng `<2xx>` (với tiếng Việt và tiếng Anh: `<2vi>`, `<2en>`; thẻ chỉ ví dụ `<2pt>`, `<2de>`, nên mã vi/en phải kiểm ở bộ tách từ) |
| Giấy phép | **Apache-2.0** (thẻ HF ghi cả nhãn lẫn mục "License"); thẻ không kèm văn bản giấy phép. Thẻ ghi: mô hình nghiên cứu, **chưa đánh giá cho dùng sản xuất**, huấn luyện trên dữ liệu web nên có thể sinh nội dung độc hại hoặc kém chất lượng |
| Dữ liệu huấn luyện | MADLAD-400 (`allenai/MADLAD-400`): thẻ dữ liệu ghi **hai nhãn không khớp** (`odc-by` ở metadata, "CC-BY-4.0" trong nội dung). Giấy phép dữ liệu không tự động ràng buộc trọng số mô hình, nhưng nên đọc để biết nghĩa vụ ghi công |
| Tiếng Việt | Có trong dữ liệu MADLAD-400 (`vi`) và trong danh sách ngôn ngữ ở metadata thẻ của kho gốc của người chuyển đổi (`jbochi/madlad400-3b-mt`); phần mô tả của kho `google/…` không nêu riêng tiếng Việt. **Chất lượng vi↔en chưa biết**, chỉ đo mới biết |
| **Vấn đề nguồn tải (điều cấm 8)** | Kho `google/madlad400-3b-mt` trên HF ghi: bản chuyển đổi trọng số và thẻ mô hình do **Juarez Bochi (không thuộc nhóm nghiên cứu)** làm. Điều cấm 8 cấm "bản chuyển đổi của cá nhân trên mạng". Nguồn gốc do Google công bố là **điểm kiểm (checkpoint) T5X** ở `github.com/google-research/google-research/tree/master/madlad_400` (kèm bộ từ vựng). Để theo đúng điều cấm 8 cần tải bản T5X gốc rồi tự chuyển sang HF/CTranslate2 bằng công cụ có sẵn (khả thi vì họ T5 nhưng **chưa thử**, có thể tốn thêm công và dung lượng) |
| Dự án | Phát miễn phí, phi thương mại. Apache-2.0 cho phép dùng thương mại nên không vướng điều cấm 5 ở mặt giấy phép |
| Cách dùng đề xuất | Đợt 40: tải, chuyển CT2 int8 trong `E:\LiveTranslate_models\` (ngoài kho), **chỉ đo** (chất lượng, thời gian, RAM). Chỉ nếu qua bốn cổng H2 (`implementation_plan.md` mục 2) mới bàn đóng gói, và khi đó ghi công (Apache-2.0 + trích dẫn bài báo + `NOTICE` nếu có) vào bộ notices |

## Quyết cho chủ dự án (một trong ba)

1. **Duyệt đo theo nguồn gốc Google (đề nghị):** agent đợt 40 tải điểm kiểm T5X gốc, tự chuyển. Rủi ro: công chuyển đổi lớn hơn dự kiến; nếu không chuyển được trong ngày thì dừng và báo.
2. **Duyệt dùng kho `google/madlad400-3b-mt` trên HF** như một ngoại lệ có ghi lý do (kho nằm dưới tổ chức Google nhưng người chuyển đổi là cá nhân): nhanh hơn nhưng trái chữ của điều cấm 8; cần ghi quyết định ngoại lệ vào hồ sơ.
3. **Không duyệt:** bỏ MADLAD; H2 chuyển sang ứng viên khác hoặc ghi cho v4.

**Quyết định (10/11/2026):** chủ dự án chọn **phương án 1**: đo MADLAD-400-3B-MT bằng điểm kiểm T5X gốc của Google Research, tự chuyển; không dùng kho HF do cá nhân chuyển đổi. Chỉ đo, không đóng gói. Đợt 40 vẫn chờ Khóa A; nếu không chuyển được trong một buổi thì agent dừng và báo, quay lại bàn phương án 2 hoặc 3. Việc đọc tệp LICENSE gốc tại commit đã ghim vẫn là bước 1 của S-013 (khác Apache-2.0 thì dừng).
