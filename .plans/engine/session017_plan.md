# Plan phiên 017 — engine (E-009g: tìm hiểu phần bộ nhớ giữ chỗ của engine, giảm nếu an toàn)

Mã trong roadmap: E-009g · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

> **Dời sang đợt 16 (31/10, ưu tiên bộ cài):** đợt 15 giờ là E-010 ∥ P-001b. Mọi chỗ nhắc `wave15.toml`, `ownership 2n` và "P-001b là làn song song" dưới đây sẽ được cập nhật thành `wave16.toml`, `2o` và làn song song thật khi Orchestrator soạn đợt 16 (E-009g chạy cạnh U-005 và P-002, ba làn rời nhau).

**Căn cứ:** số đo tay của chủ dự án 31/10 (máy 32 GB, `--mode web`, hai chiều, đang mở nhiều ứng dụng khác): đỉnh working set 1894 MB, working set 1331 MB, **private 3548 MB, đỉnh commit 4094 MB**; tài liệu 02 Bảng 7.2 (RSS đỉnh ≤ 2 GB mức tối thiểu, ≤ 3 GB mức khuyến nghị); audit B-005 (`audit_b005_soak_run.md`: RSS ×1,04 trong 3 giờ); hợp đồng 1.2.0 (**không đổi**); `CLAUDE.md` quy ước 2, 5, 8, 11; điều cấm 3, 6, 7, 8, 11.

## Bối cảnh và phạm vi

Đỉnh working set 1894 MB nằm dưới ngưỡng 2048 MB nhưng chỉ dư ~7%. Trên máy tối thiểu (8 GB RAM, trình duyệt và hệ điều hành chiếm phần lớn) mức **private/commit 3,5-4 GB** còn đáng lo hơn working set, vì Windows có thể phải dùng tệp hoán đổi khi áp lực bộ nhớ, và working set bị cắt theo áp lực (số đo hiện tại có thể thấp hơn thật khi máy chật). Chưa ai biết phần giữ chỗ ~2 GB chênh giữa private và working set nằm ở đâu: vùng đệm onnxruntime (arena), bộ đệm CTranslate2, vùng nhớ Python, hay mô hình nạp cả hai chiều cùng lúc (`model_cache_max = 2`).

Phiên có **hai nấc**, nấc 2 chỉ làm nếu nấc 1 chỉ ra việc an toàn:

- **Nấc 1 (bắt buộc): đo và quy trách nhiệm.** Dựng bộ đo lặp lại được, ghi từng giai đoạn của vòng đời engine: private, working set, commit, và phân loại vùng nhớ. Kết luận bằng số: phần nào của ~3,5-4 GB thuộc về cái gì.
- **Nấc 2 (có điều kiện): giảm.** Chỉ những thay đổi (a) nằm trong cấu hình hoặc cách dùng thư viện đã ghim, (b) không đổi hợp đồng, ngưỡng, hành vi nghiệp vụ, (c) chứng minh giảm bằng số đo ≥ 3 lần và **không làm xấu** độ trễ chốt hay WER (đối chiếu bench hoặc bộ test có sẵn). Nếu không có thay đổi nào đạt, kết luận **"giải thích, không đổi"** là kết quả hợp lệ và đủ.

Điều kiện chặn cũ của chủ dự án (không đụng bộ nhớ khi chưa có số đo) **đã hết hiệu lực**: số đo 31/10 là căn cứ của phiên này.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave15.toml`, làn `E-009g`. **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009g_*`. Làn này là chủ mọi tệp dùng chung của engine.
- Làn song song: **P-001b** (`packaging/**`). Không làn nào đọc hay sửa tệp của làn kia. Dựng PyInstaller của P-001b nặng CPU/RAM; **số đo bộ nhớ của phiên này nhạy với tải nền ít hơn số đo thời gian**, nhưng chủ dự án vẫn nên hạn chế mở ứng dụng nặng khác trong lúc đo. Mỗi số đo ghi rõ có tiến trình nặng khác đang chạy không.
- Luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng. Pytest chỉ trên `engine/tests` (L2). Không `pip` (không thư viện mới; công cụ đo chỉ dùng thư viện chuẩn, `ctypes`, PowerShell có sẵn). Không tải công cụ ngoài (điều cấm 8): Sysinternals VMMap **không** dùng; tự duyệt vùng nhớ bằng `VirtualQueryEx` qua `ctypes`.

## Ràng buộc

- Không đổi: hợp đồng, ngưỡng Bảng 7.2, bố cục gói, mô hình mặc định, số luồng (R1-R6 của audit S-001b), `data_root`. Không thêm thư viện. Không bật `torch`.
- Không sửa test hay nới ngưỡng để qua. Bộ test engine hiện xanh phải **vẫn xanh 3 lần liên tiếp** sau thay đổi.
- Đo bằng gói mô hình thật của dự án (đang ở `data_root` mặc định của chủ dự án; đọc, không sửa). Không ghi âm thanh hay chữ ra đĩa (quy ước 6); tệp kết quả chỉ chứa số.
- Mọi số đo ghi: phiên bản thư viện, CPU, RAM, số nhân dùng, các ứng dụng nặng đang mở (quy ước 8).
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2n.
2. Skill WCA `SKILL.md`, `04`, `06`, `07`.
3. `engine/workflows/recognize_speech/` và `engine/workflows/translate_text/` (khối checkpoint, `adapters.py`, `services.py`, `configs.toml`: `model_cache_max`, số luồng); `engine/workflows/assess_machine/`; `engine/main.py`, `engine/README_dev.md`.
4. Tài liệu 02 Bảng 7.2 và mục về bộ nhớ.

## Việc A — Vá nhỏ sau audit E-010 (C1, làm trước nấc 1)

Audit E-010 (`audit_engine_session016.md`, mục 4) quyết định: cầu nối `native_dialogs` chưa kiểm nguồn của cửa sổ. Thêm một lớp phòng thủ nhỏ, trong `engine/cross_cutting/native_dialogs/` và `desktop_shell/`, không đụng hợp đồng:

1. Mỗi phương thức công khai của cầu nối (`pick_pack_archive`, `pick_save_path`, `open_system_settings`) trước khi làm gì kiểm `window.get_current_url()` của cửa sổ pywebview: nguồn (scheme + host + cổng) phải **bằng** nguồn của máy chủ engine (`http://127.0.0.1:<cổng>`). Khác, hoặc không lấy được URL → trả lỗi định dạng đúng kiểu hiện có (không mở hộp thoại, không mở trang cài đặt). Nguồn đúng được trao vào qua Configs/tham số dựng (không đọc biến toàn cục); hàm lấy URL đứng sau cổng giả để test.
2. Test: URL cùng nguồn → qua; nguồn khác (`https://example.com/`, `http://127.0.0.1:<cổng khác>`, `http://localhost:<cổng>` nếu chủ đích không cho), URL rỗng/không có cửa sổ → từ chối cả ba phương thức. Phép cắn: bỏ kiểm → test đỏ.
3. Chạy thật: mở `--mode desktop` như e2e hiện có (`LT_DESKTOP_E2E=1`) và chứng minh cầu nối vẫn dùng được khi cửa sổ ở trang của ta (gọi `pick_pack_archive` bằng cách khác với hộp thoại thật khó tự động: chỉ cần chứng minh kiểm nguồn trả đúng ở mức đơn vị và không làm hỏng e2e).
4. Không đổi tên/hình dạng ba lối vào (U-005 và giao diện dựa vào đó). Bộ test engine xanh 3 lần. Không tính vào thời gian nấc 1.

## Việc 1 — Bộ đo (nấc 1)

Tạo công cụ đo trong thư mục **mới** `engine/tools/memprobe/` hoặc nơi bố cục engine cho phép đặt công cụ phát triển không vào bộ cài (nếu bố cục không có chỗ phù hợp, đặt trong `engine/tests/memprobe/` và ghi lý do; **không** đưa vào đường import của sản phẩm, để PyInstaller không gom). Công cụ:

1. Khởi `--mode web` (hoặc `cli`) như tiến trình con có kiểm soát, **chỉ kết thúc tiến trình do chính nó mở**.
2. Lấy mẫu mỗi 1 giây và ghi JSONL: thời điểm đồng hồ đơn điệu, `PrivateUsage`, `WorkingSetSize`, `PeakWorkingSetSize`, `PagefileUsage` (commit), `PeakPagefileUsage` (qua `GetProcessMemoryInfo`, `ctypes`), cộng cây tiến trình con.
3. Ở các mốc, duyệt vùng nhớ bằng `VirtualQueryEx` và cộng `MEM_COMMIT` theo loại (`MEM_PRIVATE`, `MEM_MAPPED`, `MEM_IMAGE`) và theo "đã chạm / chưa chạm" nếu phân biệt được qua working set tối thiểu; ghi tổng theo loại và 15 vùng lớn nhất (kích thước, loại, bảo vệ). Không cần gán tên mô-đun cho mọi vùng; cần nhận ra vùng nào thuộc DLL mô hình/onnxruntime/ctranslate2 khi có thể (`GetMappedFileName`).
4. Mốc vòng đời cố định: (m0) ngay sau dòng `listening:`; (m1) sau nạp bộ nhận dạng tiếng Việt; (m2) sau nạp bộ dịch một chiều; (m3) giữa phiên một chiều (60 s nói, dùng âm thanh thử **có sẵn** của dự án phát qua đường phát lại của bench, không bịa âm thanh, điều cấm 4); (m4) sau đổi sang chiều ngược lại (nạp hai chiều, `model_cache_max = 2`); (m5) giữa phiên chiều ngược; (m6) sau kết thúc phiên, nghỉ 30 s; (m7) sau gọi `POST /machine/assess` một lần (nặng, ~80 s; ghi riêng vì đo máy có thể là nguồn đỉnh).
5. Mỗi cấu hình chạy ≥ 3 lần; báo trung vị và khoảng min-max từng mốc.

Test: bộ đo có test đơn vị cho phần phân tích số (đã có mẫu giả có chủ đích, ghi rõ là mẫu cấu trúc, không phải số đo giả) và phần kết thúc đúng tiến trình con.

## Việc 2 — Quy trách nhiệm (nấc 1)

Dựa số Việc 1, lập bảng `results/engine/e009g_attribution.md`: mỗi mốc, mỗi loại vùng, ước lượng phần do (a) mô hình nhận dạng, (b) mô hình dịch, (c) vùng đệm của onnxruntime/CTranslate2, (d) Python và thư viện, (e) hạ tầng web. Phân biệt rõ **đo trực tiếp** với **suy luận**. Kết luận trả lời ba câu: (1) ~2 GB chênh giữa private và working set là vùng chưa chạm hay đã bị cắt? (2) đỉnh nằm ở mốc nào và vì sao? (3) nạp hai chiều tốn thêm bao nhiêu so với một chiều?

Kiểm thêm một giả thuyết cụ thể, mỗi giả thuyết một thí nghiệm có đối chứng, chỉ bằng cấu hình đã có hoặc biến môi trường của thư viện (không sửa thư viện): giảm số luồng onnxruntime/CTranslate2 có làm đổi vùng đệm? `model_cache_max = 1` giảm bao nhiêu (chỉ để **đo**, chưa đổi mặc định)?

## Việc 3 — Giảm (nấc 2, có điều kiện)

Làm chỉ khi Việc 2 chỉ ra phần giảm được **và** thuộc điều kiện nấc 2. Ứng viên (không bắt buộc, chỉ khi số đo ủng hộ): trả mô hình chiều không dùng sau một khoảng nghỉ xác định bằng con số có tên ở Configs; tắt vùng đệm CPU không cần thiết của thư viện nếu thư viện cho cấu hình; giới hạn bộ đệm dịch. Mỗi thay đổi:

1. Đứng riêng một commit logic trong báo cáo (tệp, dòng, lý do), kèm số đo trước/sau ≥ 3 lần.
2. Chứng minh không làm xấu: chạy lại phép kiểm độ trễ chốt và dịch của bộ test/bench hiện có (lệnh nêu trong báo cáo), p95 không tăng quá 5%; WER bộ kiểm khói không đổi.
3. Phép cắn: gỡ thay đổi, số đo quay về cũ (chứng minh thay đổi là nguyên nhân).
4. Không đổi chiều dịch đổi-nhanh: đổi chiều trong phiên phải vẫn nằm trong ngưỡng hiện tại (nếu trả mô hình làm đổi chiều chậm hơn, ghi số và **dừng, báo**).

Nếu không thay đổi nào đạt: ghi "giải thích, không đổi", nêu thẳng điều gì chặn.

## Điểm dễ sai

1. `PeakWorkingSetSize` là đỉnh toàn đời tiến trình; so sánh các mốc bằng giá trị tức thời, đỉnh chỉ dùng cho tổng.
2. Working set bị hệ điều hành cắt khi áp lực bộ nhớ: trên máy 32 GB đang mở nhiều ứng dụng vẫn có thể bị cắt nhẹ; ghi bộ nhớ trống của máy lúc đo.
3. Tệp ánh xạ (`MEM_MAPPED`) của mô hình có thể nằm trong commit hoặc không tùy cách thư viện mở; phân loại, đừng cộng gộp.
4. Số đo trên máy 32 GB không đại diện máy 8 GB (bài học cấp dự án): kết luận phải ghi "đo trên máy 32 GB", và nêu dự đoán hành vi trên máy chật như **dự đoán**, không như số đo.
5. Kết thúc tiến trình theo tên là cấm (có thể có engine của chủ dự án đang chạy): chỉ kết thúc tiến trình do chính bộ đo mở.
6. Khối checkpoint ở mọi tệp mã mới.

## Dừng và báo khi

- Cần đổi hợp đồng, ngưỡng, hoặc ghi ngoài vùng cho phép.
- Thay đổi giảm bộ nhớ làm xấu độ trễ chốt hoặc đổi chiều quá ngưỡng hiện tại (báo số, không tự nới).
- Phải thêm thư viện hoặc công cụ ngoài để đo.
- Test cũ đỏ vì thay đổi này (không sửa test cho qua).
- Số đo ba lần lệch nhau > 25% ở cùng một mốc mà không giải thích được (báo, không chọn lần đẹp).

## Tiêu chí hoàn tất

1. Việc 1-2 xong: tệp số đo thô `results/engine/e009g_*.jsonl`, bảng `e009g_attribution.md` trả lời ba câu, mỗi mốc ≥ 3 lần.
2. Nếu có Việc 3: số trước/sau, phép cắn, bằng chứng không xấu độ trễ/WER; bộ test engine xanh 3 lần liên tiếp (dán số).
3. Nếu không có Việc 3: kết luận "giải thích, không đổi" kèm lý do cụ thể; test engine vẫn xanh 3 lần.
4. `check_scope --lanes-file .plans\lanes\wave15.toml check`: ghi chỉ trong `engine/**` và `results/engine/e009g_*`.
5. Phần chưa kiểm ghi thẳng: máy 8 GB thật, áp lực bộ nhớ thật, hai thanh RAM, Windows 10.

## Ghi chú bàn giao

Khối checkpoint ở tệp mới, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E009g`; `engine/README_dev.md`: thêm mục "Bộ nhớ" (cách chạy bộ đo, kết luận, cách đọc kết quả).

## Báo cáo

Kết luận một dòng; danh sách tệp tạo/sửa/xóa; lệnh và đầu ra thật; bảng giai đoạn × (private, working set, commit) với trung vị và min-max; trả lời ba câu của Việc 2; nếu có giảm: trước/sau, phép cắn; "Cần Orchestrator biết"; điều chưa kiểm.
