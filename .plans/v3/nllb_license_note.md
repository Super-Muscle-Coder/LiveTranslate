# Ghi chú giấy phép NLLB-200 (mốc so sánh S1) — ĐÃ DUYỆT 10/11/2026 (chủ dự án, cách dùng như bảng dưới)

10/11/2026, Orchestrator v3. Theo `v3_scope.md` ("mỗi mô hình mới qua kiểm giấy phép riêng, chủ dự án duyệt từng cái").

| Mục | Nội dung |
|---|---|
| Mô hình | `facebook/nllb-200-distilled-600M` (kho Hugging Face chính thức của Meta). Bản chưng cất 600M là bản nhỏ nhất đủ chạy trên máy phát triển; không dùng 1.3B/3.3B (nặng, không thêm giá trị cho một mốc so sánh) |
| Giấy phép | CC-BY-NC-4.0 (ghi trên thẻ mô hình, trùng `.docs/…02_KyThuat.md` Bảng 6.1 dòng NLLB-200: "Chỉ dùng trong bench để so sánh"). Thẻ mô hình ghi thêm: là mô hình nghiên cứu, không phát hành cho triển khai sản phẩm |
| Dự án | Phát miễn phí, phi thương mại (`CLAUDE.md` mục 1), nhưng điều cấm 5 vẫn xếp NLLB vào nhóm "không làm mặc định, chỉ so sánh trong bench" vì bản phát hành về sau có thể được doanh nghiệp dùng |
| Cách dùng đề xuất | **Chỉ đo so sánh** trên máy phát triển: chạy trên chữ của kịch bản thử do chủ dự án viết, lấy **con số** (điểm, thời gian). Không đưa vào gói ngôn ngữ, bộ cài, hay bất kỳ thứ gì phát hành; không đẩy trọng số lên git (nằm ở `E:\LiveTranslate_models\`, ngoài kho); không dùng bản dịch của nó làm tham chiếu hay dữ liệu huấn luyện |
| Ghi công | Ghi trong báo cáo S1 và báo cáo cuối: tên mô hình, commit, giấy phép, "dùng chỉ để so sánh" |
| Nguồn tải | Đúng một kho `facebook/nllb-200-distilled-600M`, ghim commit hash đầy đủ lúc tải (agent đọc từ HF API, ghi vào nhật ký như `fetch_hf.py`); không dùng bản chuyển đổi cá nhân (điều cấm 8). Chuyển sang CTranslate2 int8 cục bộ bằng `ct2-transformers-converter` |
| Thay thế nếu không duyệt | Bỏ NLLB; mốc so sánh chỉ còn v2 (envit5) và Google dán tay. S1 vẫn đủ (C1 chỉ đòi số nền v2); mất một mốc "ngoài họ mô hình" |

**Quyết định (10/11/2026):** chủ dự án duyệt NLLB-200-distilled-600M làm mốc so sánh chỉ trong phép đo, theo đúng cách dùng ở bảng trên, và duyệt việc chạy ở `scripts/baseline` (đợt 39, S-012) thay cho B-010 ở bench.
