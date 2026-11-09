# Audit đợt 36 (v3 S1, phía engine và ui): E-018 (engine) và U-011 (ui)

09/11/2026, Orchestrator v3. Trạng thái: **ĐẠT** (09/11 21:30), kèm phát hiện F1 (mục 6) chuyển sang phiên engine kế tiếp. Chờ commit `CAC:` x2 và `OAC:`.

## 1. Đã tự kiểm (đọc diff thật, không dựa báo cáo)

| Mục | Kết quả |
|---|---|
| `check_scope.py --lanes-file wave36.toml check` (chạy lại bởi Orchestrator) | `ok: true`; E-018 21 tệp, U-011 8 tệp; ngoài làn / cấm / mơ hồ / vùng Orchestrator: không có |
| U-011 diff | Đúng ba tệp test ui, chỉ đổi ghim `2.0.0` → `2.1.0` (4 khẳng định + mô tả); không đụng mã sản phẩm hay chú thích `v2.0.0`; không nơi nào khác ghim. Agent tự nói chưa đối chiếu từng kiểu ngoài changelog: Orchestrator đã đối chiếu, các kiểu mới (`text_translation_*`, `text_eval_*`) ui không dùng |
| Test cũ bị đổi (E-018) | `test_translate_live_contract.py` và ba test bảng lệnh con (`import_pack`, `replay`, `web`): chỉ **thêm** `run_text_translation` / `"translate-text"` vào tập kỳ vọng. Không khẳng định nào bị xóa hay nới (điều cấm 11 giữ) |
| Baseline | 2 đỏ: đúng hai test hợp đồng `translate_live` mà Orchestrator dự đoán và chủ dự án đã chạy độc lập (09/11 16:52); `test_e2e_calibration` xanh ở baseline của agent (máy yên), khớp giả thuyết nhạy tải |
| Mã `run_text` | Khớp plan: `resolve_route` → `begin_translation` (lane 1, một đích, `log_text` false) → `translate_sentence` theo thứ tự, `segment_id` từ 1 → `end_translation` trong `finally` → ghi tệp nguyên tử chỉ khi mọi câu xong (tệp tạm cùng thư mục + `os.replace`, dọn tệp tạm khi lỗi). Router kiểm đơn trước mọi cổng (bốn khóa đúng, hai ngôn ngữ khác nhau, `mt_threads` ≥ 1, câu không rỗng, `output_path` tuyệt đối/thư mục cha có/không là thư mục) |
| Main | `build_text_translation_router` dựng riêng, các cổng thu âm/nhận dạng/phát phụ đề là `_port_not_wired`, import muộn; `translate-text` trong `CLI_COMMANDS`; web/desktop từ chối (như `replay`) |
| Nhật ký của agent | baseline `2 failed, 2429 passed, 3 skipped`; nhóm mới + bị ảnh hưởng x3: `472 passed` mỗi lần; toàn bộ `2505 passed, 3 skipped` (32:40); phép cắn 5 loại đều đỏ rồi khôi phục (hai lần đầu "nạp thư viện âm thanh" sống sót, agent nêu rõ và sửa phép cắn; lần ba đỏ) |
| Phạm vi cấm | Không đổi hợp đồng, `translated_segment`, `translation_begin`; không thư viện mới; không `app_version`/`engine_version` |

## 2. Quyết định của agent, Orchestrator xử lý

| Chỗ agent chọn | Kết luận |
|---|---|
| `MIN_MT_THREADS = 1`, không có cận trên | Chấp nhận (bên gọi là bench, tin cậy). Ghi nhận: giá trị rất lớn không bị từ chối |
| Tuning còn lại cố định `asr 1 / partials true / 500 / 1500` trong `configs.toml` của `translate_live` | Chấp nhận (`translate_text` chỉ đọc `mt_threads`) |
| Chiều dịch cùng ngôn ngữ nguồn và đích bị 400 | Chấp nhận |
| `pack_ids` bỏ trùng theo thứ tự chặng | Chấp nhận (hợp đồng nói "theo thứ tự chặng") |
| `resolve_route` đòi cả gói VAD và ASR nên thiếu gói nhận dạng vẫn 404 | Chấp nhận. **Ràng buộc cho B-008:** `pack_archives`/`engine_data_root` của `bench text-eval` phải có đủ bốn gói (VAD, ASR vi và en, dịch) dù lệnh chỉ dịch |
| Không có warm-up (phiên thật cũng không có; warm-up chỉ ở đường hiệu chuẩn) | Chấp nhận. **Ràng buộc cho phân tích S1:** `translate_ms` của câu đầu tiên mỗi lần chạy có thể gồm chi phí lạnh; báo trung vị có và không có câu đầu |

## 3. Giới hạn đã biết (không chặn)

- Trường hợp `glossary_enabled=false` đi chung đường `engine replay`, chưa có test riêng (S1 chưa cần so bật/tắt thuật ngữ).
- Báo cáo agent không nêu số test mới; tổng chênh so với baseline là +74 (2505 − 2431). Tường thuật của agent nhắc "82 test mới": chưa khớp, nhẹ; người vận hành đếm bằng `--collect-only` nếu muốn.
- E2E thật chỉ 6 câu mỗi chiều (đủ kiểm hình dạng, thứ tự, riêng tư, tái lập); chưa dùng để đo chất lượng.

## 4. Việc cần chạy lại (người vận hành, Windows, máy yên)

1. ui: `npm run check` x3 (kỳ vọng 93 tệp, 1508 passed) và `npm run build`.
2. engine: nhóm mới + bị ảnh hưởng x3 (kỳ vọng 472 passed mỗi lần) và **toàn bộ `engine\tests` một lần** (kỳ vọng `2505 passed, 3 skipped`; nhắc: máy yên, ~33 phút).
3. Một phép cắn Orchestrator chọn (khôi phục sau): trong `adapters.py` thay `if not os.path.isabs(path):` bằng `if False:`; `test_text_translation.py` phải đỏ.

## 5. Kết luận

Mã đúng hợp đồng 2.1.0 và plan, trong phạm vi, test cũ không bị nới. Chưa tuyên bố "Đạt" cho tới khi có mục 4. Sau đó: `CAC:` E-018, `CAC:` U-011, `OAC:` (biên bản này + CLAUDE.md mục 7); rồi push cả đợt, vì khi đó hợp đồng, engine và ui cùng khớp 2.1.0.

## 6. Kết quả mục 4 (người vận hành, Windows, 09/11 21:19) và phát hiện

| Phép | Kết quả |
|---|---|
| ui `npm run check` x3 + build | 93 tệp, **1508 passed** mỗi lần; build xanh. Khớp báo cáo agent |
| engine, nhóm `translate_live`+`main`+`contract`+`e2e/test_e2e_translate_text.py` x3 | **566 passed** mỗi lần (56,1 s / 55,0 s / 56,6 s). Kỳ vọng "472" của Orchestrator sai: 472 là nhóm của agent, lệnh của Orchestrator chọn thư mục khác (rộng hơn). Ba lần ổn định, không có đỏ |
| engine toàn bộ một lần | **2505 passed, 3 skipped** (35:44), khớp nhật ký agent; không còn test hiệu chuẩn đỏ (máy yên) |
| Phép cắn Orchestrator (`isabs` → `if False`) | **SỐNG SÓT** (48 passed), khôi phục sạch (`fc /b` không khác biệt), xanh lại |

**F1 — test không phân biệt luật "output_path tuyệt đối".** Test `output_path_relative` (dòng 178 `test_text_translation.py`) chỉ dùng tên trần `"out.json"`; khi `isabs` bị tắt, kiểm tra kế tiếp (thư mục cha) vẫn bắt vì `dirname("")` không là thư mục, nên vẫn 400. Đường dẫn tương đối kèm thư mục có thật (ví dụ `sub/out.json` với `sub` có trong thư mục làm việc) sẽ lọt qua. Mức độ thấp: chỉ bench gọi và bench luôn truyền đường dẫn tuyệt đối; không sai hành vi với đầu vào hợp lệ. **Xử lý:** thêm một ca "tương đối kèm thư mục có thật" (đổi thư mục làm việc về thư mục tạm, tạo `sub`) vào bộ test; làm trong phiên engine kế tiếp, không mở phiên riêng. Chấp nhận đạt đợt này vì không phải lỗi hành vi.
