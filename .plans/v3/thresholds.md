# Ngưỡng v3 (C2, C3, cổng nội bộ, tầng nâng cao)

Trạng thái: **CHƯA KHÓA** (10/11/2026). Trình tự: `implementation_plan.md` mục 1b. Mỗi lần khóa: ghi ngày, người duyệt, và băm SHA-256 của tệp này vào audit/commit của lần khóa. Không nới sau khi khóa (`v3_scope` mục 3).

## Khóa A — phần văn bản (sau K-text, trước đợt 40/41)
_(chưa điền)_ Sẽ gồm: cổng nội bộ trên chữ đúng (Nghĩa, Tự nhiên khi nói); biên "không kém về Nghĩa"; phép kiểm và mức ý nghĩa C3 (sign test một phía, bỏ câu ngang, Tự nhiên gộp hai hướng); vai trò C2/C3 theo hướng (vi→en: C3 quyết định, C2 báo cáo; en→vi: cả hai quyết định); ngưỡng thời gian dịch và RAM của tầng nâng cao trên máy 8 nhân, 16 GB.

## Khóa B — phần cả chuỗi (sau K-audio)
_(chưa điền)_ C2/C3 cả chuỗi bộ phát triển; C5 (độ trễ phụ đề, ổn định, RAM).

## Công khai những gì đã thấy trước khi khóa
- 10/11/2026: Orchestrator đã thấy số NLLB-200-distilled-600M (S-012, trên bản nháp kịch bản): vi→en beam 4 chrF++ 53,7 / COMET 0,824; en→vi beam 4 50,6 / 0,869; thời gian 0,7-1,1 s/câu ở 2 luồng. NLLB là hệ so sánh (CC-BY-NC, không thể là ứng viên H2), không phải số của biến thể cải tiến; ghi lại vì số thời gian này đã gợi ý ngưỡng tầng nâng cao.
- 10/11/2026: số envit5 đợt 38 trên bản nháp kịch bản (vi→en chrF++ 54,4 / COMET 0,845; en→vi 52,2 / 0,874), số tạm.
