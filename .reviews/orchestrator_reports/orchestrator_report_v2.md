# Báo cáo tổng kết của Orchestrator — Live Translate v2 và hướng v3

Ngày 09/11/2026 · Orchestrator (phiên đóng) · Người nhận: chủ dự án Trương Gia Nghi và Orchestrator kế nhiệm.
Chi tiết từng việc ở biên bản audit (`.reviews/audits/`), `.plans/roadmap_v2.md`, `CLAUDE.md` mục 7 và checkpoint trong mã. Báo cáo này giữ bức tranh chung, quyết định có lý do, bài học và bàn giao. Báo cáo v1 (04/11) vẫn đúng cho phần v1.

## 1. Kết quả

- **Live Translate 2.0.0 đã giao.** Bộ cài `LiveTranslate-Setup-1373a82-20261109.exe`, 1 069 641 810 B, SHA-256 `22891de1d9996d5e9a6ab20231039c6c3ad0ad3d4da078bfd37ff2a5eb5b7c06`; cài đặt/gỡ bằng tiếng Anh; ITM cài và dùng được trên máy Lenovo ThinkPad: giao diện gọn, dễ dùng, mượt; nạp gói lần đầu chậm nhưng chỉ một lần.
- **Tính năng v2:** hội thoại N ngôn ngữ trong một phiên (kiểm N = 2, `max_lanes = 2`); mỗi làn một ngôn ngữ nghe, đích là các ngôn ngữ còn lại; Space/phím số đổi làn; một cửa sổ phụ đề chung, mỗi lượt nói là một khung (câu gốc + bản dịch có màu và nhãn); ngôn ngữ giao diện English/Tiếng Việt; thanh điều hướng co giãn và ẩn được; sao chép cả phiên theo khung.
- **Hợp đồng 2.0.0**, hai lần làm rõ không đổi phiên bản (05/11, 06/11): 18 workflow, 61 điểm giao tiếp, 111 kiểu; bộ kiểm 0 lỗi.
- **Số kiểm thử (tự chạy lại trên Windows với gói thật):** engine 2431 passed + 3 skipped (x3); ui 1495 passed (x3), build xanh; bench + log_tools 637 passed + 9 skipped (05/11); packaging 131.
- **Cổng G0 và G1 đạt** (trên tệp âm thanh thật, một giọng): hai luồng dịch đồng thời cho kết quả y hệt tuần tự; 132 lần đổi làn, 173/173 câu đúng làn và thứ tự, 0 mất, 0 lẫn; chuyển làn p95 32-47 ms; đỉnh commit ~3,7 GB; dừng phiên tối đa 0,38 s. `translate_model_lock` giữ `per_model` (không nhanh hơn khi tắt).

## 2. Hành trình v2 (04/11 → 09/11)

| Chặng | Việc | Kết quả |
|---|---|---|
| Thiết kế | Hợp đồng 2.0.0, roadmap v2, E-013 (thăm dò hai làn) | N làn, mô hình dùng chung, làn tạm dừng chốt nốt câu dở |
| Engine | E-014a/b/c (cổng làn, N làn, `set_active_lane`, `GET /packs/languages`), E-015, E-016 | G0, G1 đạt |
| ui | U-007a/b/c | ngôn ngữ giao diện, trang hội thoại, bản English |
| Đóng gói | P-003, E-017 (`app_version` 2.0.0), P-004 | bộ cài 2.0.0 |
| Kiểm tay D-2 (08/11) | 6 kịch bản đúng chức năng; lỗi **thiết kế** luồng thao tác | U-008 (nút Bắt đầu, dropdown Languages, khung phụ đề chung, gộp chọn lượt nghe), U-009 (thanh điều hướng) |
| Giao | P-004: bộ cài tiếng Anh, smoke, cài đè từ 1.0.0, ITM thử | 2.0.0 xong 09/11 |

## 3. Quyết định lớn và lý do

1. **Một phiên, nhiều làn** (không nhiều phiên độc lập): mô hình dùng chung, bộ nhớ không nhân đôi, một micro, một làn nghe tại một thời điểm.
2. **Thiết kế từ kịch bản sử dụng:** D-2 cho thấy luồng đúng về chức năng vẫn khó dùng (hai thao tác ở hai nơi mỗi lượt nói). Gộp lượt nghe vào chính cửa sổ phụ đề, bỏ "ngôn ngữ đọc": một thao tác mỗi lượt. Hợp đồng không đổi (trường `read_language` còn, giao diện không dùng).
3. **Offline-first, không cloud** (giữ từ v1). ITM nhắc lại không phải điều cần đổi.
4. **Một trục cải thiện mỗi phiên bản** (chủ dự án, 09/11): v3 = chất lượng dịch; v4 = thêm ngôn ngữ; phần nào chắc thì mới xây tiếp.
5. **Bộ cài tiếng Anh** (theo ITM): chỉ ghi đè `WelcomeLabel2`, còn lại dùng `Default.isl`; lối tắt `Live Translate - Licenses`; `[InstallDelete]` dọn lối tắt cũ khi cài đè.

## 4. Sự cố và bài học (cấp dự án)

- **Phiên cloud bỏ qua các test cần gói thật** (36 test): "0 đỏ" trên cloud chưa đủ; luôn chạy lại trên Windows với `LT_PACKS_DIR`/`LT_MODELS_DIR` (E-017 lần đầu thiếu điều này).
- **`check_scope.py check` cần `snapshot` chụp sẵn khi cây sạch**, kể cả phiên trên máy; dùng đúng `--lanes-file` của đợt (agent P-004 chạy ra làn khác).
- **Giả thuyết sai của chính Orchestrator:** E-016 (cổng `_settle` giữ đuôi VAD) bị đo bác bỏ; nguyên nhân thật là dấu thời gian `end_stream_ms` của câu chốt. Đo trước khi tin giả thuyết.
- **Audit B-006 bỏ sót** "test hợp đồng bench đã đỏ", lộ ra ở lần chạy Windows; đã sửa ở B-007.
- **Test chập chờn thật:** hai lệnh dừng đồng thời (engine), phím Space (ui, `useLayoutEffect`); mỗi lỗi tái hiện bằng tải trước khi sửa. Agent phải lưu nhật ký thô `npm`/`pytest` vào `results/`.
- **Smoke cài đặt lần đầu sau một bản dựng mới FAIL hai lần liền** (P-003 lần 1, P-004 lần 1): trình gỡ thứ hai `unins001`, `unins000.dat` 0 byte; chín lần chạy sau đều đạt; nguyên nhân **chưa giải thích**; giả thuyết diệt virus quét lần chạy đầu không được ủng hộ. Rủi ro theo dõi: nếu ITM báo thư mục cài có hai `unins*.exe` thì lấy `Setup Log` trong `%TEMP%`.
- **Cảnh báo `ISCC /Q` ẩn cảnh báo biên dịch:** muốn kiểm phải biên dịch riêng với `/O` và `/F` tên khác, tuyệt đối không ghi đè bộ cài giao.
- **Phép cắn chạy trước khi sửa cấu trúc không được chạy lại** (U-009): ghi nhận, rủi ro thấp.

## 4b. Điều chưa giải quyết hoặc chưa kiểm

- Máy tối thiểu thật (4 nhân, 8 GB): chưa kiểm; chỉ có máy dev, ThinkPad của ITM (chưa biết cấu hình) và các lần đo giả lập.
- Chỉ một giọng được đo; WER tiếng Anh 14,2% > 12% (giọng không bản ngữ).
- Giấy phép Zipformer-vi và envit5 theo thẻ model card; xác minh lại trước phát hành doanh nghiệp.
- Gói ngôn ngữ không tự cập nhật (nhập tệp gói).
- Bộ cài ~1,07 GB, chưa ký số (AVG/SmartScreen có thể chặn: khôi phục rồi đối chiếu SHA-256).
- Tồn đọng nhỏ (gom thành chặng 0 của v3): nạp lại trang sau khi hội thoại kết thúc hiện bảng kiểu Một chiều; nhãn Cài đặt "Hiện câu gốc" chỉ áp dụng Một chiều; câu "giảm" ở im 1500 ms chưa rõ nguyên nhân (không xuất hiện trên cổng sản phẩm); câu ngắn có thể dịch giống nguồn (ví dụ "Bye, yeah"); tiếng ồn `_ProactorBasePipeTransport` ở `sim4`; tài liệu 03 cho v2 chưa cập nhật; `setReadLanguage` còn trong `manage_settings_ui` không ai gọi (giữ theo hợp đồng).

## 5. Hướng v3 (đã thống nhất với chủ dự án 09/11, chi tiết ở `.plans/v3_inputs.md` và tài liệu phạm vi v3)

- **Trục duy nhất: chất lượng dịch** (đúng nghĩa, tự nhiên, thuật ngữ, câu không bị cắt vụn; thử dịch theo ngữ cảnh). Thêm ngôn ngữ (Nga, Nhật, Hàn, Trung...) để v4.
- Bắt đầu bằng **đo nền của v2** (O-4 + bộ đánh giá dịch có tham chiếu, tách phần phát triển và phần kiểm tra dùng một lần), rồi mới cải tiến; ngưỡng đặt **trước** khi thấy kết quả.
- Chấm bằng chỉ số và so sánh mù do chủ dự án và Orchestrator cùng chấm trên một kịch bản hội thoại dài do chủ dự án biên soạn; dán biên bản sao chép của ứng dụng để chấm.
- Chủ dự án chấp nhận **nới cấu hình** để chọn công nghệ thoải mái hơn, đổi lại phạm vi máy chạy mượt thu hẹp; ranh giới mới (CPU-only hay có GPU, mức RAM/nhân tối thiểu) phải chốt rõ vì chạm `CLAUDE.md` mục 1 và điều cấm 6.

## 6. Bàn giao cho Orchestrator kế nhiệm

**Đọc theo thứ tự:** `CLAUDE.md` → `.plans/v3_inputs.md` → tài liệu phạm vi v3 → báo cáo này và báo cáo v1 → hợp đồng 2.0.0 → `.plans/roadmap_v2.md`.

**Cách vận hành (không đổi):** Orchestrator không ghi vào `engine/ ui/ bench/ scripts/ results/ packaging/`; chủ dự án commit (`CAC:` rồi `OAC:`); agent không `git add/commit/push`; `.claude/` chỉ đề xuất. Mỗi phiên: plan + prompt + tệp làn → `check_scope.py` (`py -3.11`; chụp `snapshot` khi cây sạch) → audit (tự chạy lại ≥ 3 lần, phép cắn, tự đọc dấu vết trên đĩa) → commit. Lệnh commit gửi từng khối riêng, có hai dòng `--trailer`. Dựng bản phát hành: `py -3.11 packaging\build_installer.py --release --packs-dir E:\LiveTranslate_models\packs` từ cây sạch; smoke: `packaging\smoke_installer.py installer --installer <exe> --clean-work`. Chạy web: `npm run build` ở `ui`, rồi `engine\.venv\Scripts\python engine\main.py --mode web --data-root E:\LiveTranslateData` (nhập gói bằng `--mode cli ... import-pack --archive_path`). Không dán địa chỉ có token vào chat.

**Cách làm việc với chủ dự án:** tiếng Việt khi trao đổi, tài liệu kỹ thuật theo quy ước dự án; chủ dự án đưa thiết kế riêng và muốn được xác nhận rồi mở rộng; hãy là cố vấn kỹ thuật độc lập (chỉ ra chỗ agent hợp thức hóa, chỗ chủ dự án đã chọn mà có rủi ro, kèm lý do); câu hỏi thiết kế đánh số kèm khuyến nghị; chủ dự án tự kiểm tay bằng mắt và dán kết quả; không tự xóa tệp, chủ dự án xóa.
