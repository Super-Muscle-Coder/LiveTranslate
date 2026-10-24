# Prompt mở đầu — phiên 010, engine (E-009: `export_diagnostics`, sửa phép gộp hiệu chuẩn, lỗi micro qua web)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy **song song** với U-002 (layer ui) theo `.plans\lanes\wave6.toml`, sau khi đợt 5 đã commit. Dự kiến 4-6 giờ. Phần hiệu chuẩn thật cần máy yên; U-002 cũng chạy engine thật, nên hai phiên đừng đo cùng lúc.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng 1.1.0 đã duyệt). Engine web đã chạy được phiên dịch thật (E-008). Phiên **E-009**:
- sửa cách gộp số đo hiệu chuẩn cho đúng p95 của Bảng 7.2 (có lần dịch khởi động);
- làm workflow cuối cùng còn thiếu, `export_diagnostics` (không âm thanh, không chữ);
- khóa đường báo lỗi micro tới giao diện qua WebSocket.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/engine/session010_plan.md`. **Chỉ ghi** trong `allow` của làn E-009 (plan, mục "Làn và phạm vi ghi"). Mọi nơi khác chỉ đọc. Trước khi bắt đầu (một lần, **chung cho cả hai làn — chỉ làm nếu người vận hành chưa chụp**):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave6.toml snapshot
```

Bạn là chủ `engine\requirements*.txt`, `engine\main.py`, `engine\configs\engine.toml`, `engine\README_dev.md`. Không dự kiến thêm thư viện (`zipfile` của thư viện chuẩn).

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → plan 010 (toàn bộ) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) → hợp đồng 1.1.0 (các mục Việc 0) → khối checkpoint của `translate_live/services.py`, `capture_audio/services.py`, `main.py`, `web_server/app.py`; README_dev mục "Máy và hiệu chuẩn". **Không đọc** `.reviews/audits/`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Bảng quyết định K1-K5, D1-D5, M1-M2 là chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán hợp đồng, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Phép gộp mới (max + lần dịch khởi động) **không** phải nới ngưỡng; ngưỡng Bảng 7.2 giữ nguyên. Không tạo âm thanh (cấm 4); đoạn mẫu ghép từ `test_wavs` như E-008.
2. Gói chẩn đoán: mọi `text` của nhật ký thành `null`, kể cả phiên đo. Không token, không âm thanh. Dòng hỏng bị bỏ, không chép thô.
3. Chế độ web: `target_path` khác `null` → 400. Tên tải về chỉ theo đúng mẫu, chặn `..` và dấu phân cách.
4. Không thêm tên sự kiện nhật ký (cấm 3); hợp đồng không có tên cho việc xuất chẩn đoán.
5. `mic_lost` không được dừng phiên.
6. Test cần API Windows đánh dấu `skipif(sys.platform != "win32")`; test logic phải chạy được mọi nơi.
7. Sửa test hợp đồng của workflow mình đổi là trong `allow`; mọi test khác đổi vì tiền đề hết hiệu lực thì ghi NOTES.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `bench/`, `scripts/`, `results/`, `ui/`, workflow khác ngoài `translate_live` và `export_diagnostics` (mã `assess_machine`, `inspect_hardware`, `capture_audio` chỉ sửa khi test chứng minh lỗi). Không `pip install` ngoài `engine\.venv`. Không `git add/commit/push/stash/checkout/reset/clean`; không giết tiến trình theo mẫu tên (L10). Chỉ chạy pytest trên thư mục test của làn. Không sửa test hay ngưỡng cũ cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint theo Việc 6; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#010`.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave6.toml check
```

Dán kết quả thật; phần chưa kiểm ghi "chưa kiểm" kèm lý do.
