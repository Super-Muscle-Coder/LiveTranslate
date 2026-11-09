# Audit đợt 35 (chặng 0): U-010 (ui) và S-011 (scripts)

09/11/2026, Orchestrator v3. Trạng thái: **ĐẠT** (09/11 18:24). Điều kiện ở mục 3 đã đủ. Chờ commit `CAC:` x2 và `OAC:`.

## 1. Đã tự kiểm (đọc diff thật, không dựa báo cáo)

| Mục | Kết quả |
|---|---|
| `check_scope.py --lanes-file wave35.toml check` (chạy lại bởi Orchestrator, cây Windows qua mount) | `ok: true`; U-010 17 tệp, S-011 2 tệp; ngoài làn / cấm / mơ hồ / vùng Orchestrator: không có |
| S-011 diff | Chỉ docstring đầu `scripts/survey/convert_ct2.py` (6 dòng thêm, 1 dòng cũ đẩy xuống); không đổi dòng mã; nội dung đúng với phát hiện "hai công cụ khác nhau". Báo cáo nói "5 dòng", thực tế 6 thêm / 1 bớt: lệch nhỏ, vô hại |
| U-010 logic | Khớp quy tắc plan: không chạy phiên + cài đặt đã đọc + bảng có ≥1 dòng → `restoreConversation(savedMode, savedLanguages)`; hội thoại khi `savedMode==='conversation'`, có ngôn ngữ nói, mọi ngôn ngữ nói ∈ danh sách; còn lại một chiều; đọc cài đặt lỗi → null → bảng một chiều. Logic ở `show_subtitles/services.ts`, hook chỉ gọi. Rút `applyConversation` dùng chung với `setConversation` (hành vi cũ giữ nguyên) |
| Phạm vi cấm | Không `localStorage`, không trường cài đặt mới, không sửa hợp đồng, không điều kiện dừng nào bị kích hoạt |
| Nhãn | vi "Hiện câu gốc (một chiều)", en "Show the original sentence (one-way)"; khóa `settings.show_source` giữ nguyên; chỉ chuỗi trong test cũ / walkthrough đổi, không nới khẳng định (đã đọc diff từng dòng) |
| Nhật ký của agent | 3 tệp `u010_check_*.txt` đều: 93 tệp, 1508 passed (1495 + 13 test mới = 7 + 5 + 1 ✓); build exit 0. Đây là bằng chứng nhật ký, chưa phải số Orchestrator tự chạy |
| Chất lượng test | `restore_u010` dùng services + routers thật (bảng 7 ca: i-iv, bảng rỗng, một ngôn ngữ trong hội thoại, mã sai); `u010_reload` kiểm đối số hook gọi, kể cả null và ca phiên đang chạy. Chưa có test ghép hook với services thật; chấp nhận được vì hai đầu cùng kiểm với đối số đã khớp |

## 2. Giới hạn đã biết (không chặn)

- Lựa chọn đã lưu là lần gần nhất ở trang Mở phiên. Nếu sau một phiên một chiều, người dùng đổi sang hội thoại ở trang Mở phiên rồi nạp lại trước khi bắt đầu phiên mới, và ngôn ngữ trên bảng nằm trong danh sách, bảng cũ sẽ hiện thẻ. Đã nằm trong quy tắc plan và trong checkpoint của agent; chấp nhận. Nếu chủ dự án thấy trong dùng thật thì đề xuất `session_transcript.lanes` (P5).
- Nạp lại với engine thật chưa ai kiểm.

## 3. Việc cần chạy lại / nhìn (người vận hành)

1. Windows, `ui\`: `npm run check` x3 (kỳ vọng 93 tệp, 1508 passed) và `npm run build`; dán 3 dòng tổng.
2. Một phép cắn do Orchestrator chọn (khôi phục sau): trong `services.ts` `restoreConversation` đổi `.every(` thành `.some(`; test (iv) phải đỏ.
3. Nhìn bằng mắt, engine thật: (a) phiên hội thoại vi↔en, nói vài câu cả hai bên, dừng, F5 → thẻ hội thoại; (b) phiên một chiều, F5 → bảng một chiều; (c) cài đặt hiện đúng "Hiện câu gốc (một chiều)" và bản tiếng Anh.

## 4. Kết luận

Mã đúng plan và trong phạm vi. Chưa tuyên bố "Đạt" cho tới khi có mục 3. Sau đó: mỗi làn một `CAC:` riêng (`check_scope.py paths --lane U-010` / `--lane S-011`), rồi một `OAC:` cho biên bản này và cập nhật CLAUDE.md mục 7.

## 5. Kết quả mục 3 (người vận hành, Windows, 09/11)

1. `npm run check` x3: **93 tệp, 1508 passed, 0 failed** mỗi lần (15:33, 15:33, 15:34); `npm run build` xanh, cùng mã băm CSS với nhật ký agent. Khớp báo cáo.
2. Phép cắn Orchestrator (`[...spoken].every(` → `.some(`): `restore_u010` **1 failed | 6 passed**, đỏ đúng test (iv); khôi phục, `fc /b` không khác biệt, **7 passed**.
3. Nhìn bằng mắt, engine thật: (a) hội thoại → F5 → thẻ hội thoại; (b) một chiều → F5 → bảng một chiều; (c) nhãn vi và en đúng. Chủ dự án báo đúng như kỳ vọng.

Lưu ý: ba phép (a)(b)(c) là lời báo của chủ dự án, không có ảnh chụp. Giới hạn đã biết (mục 2) vẫn còn.
