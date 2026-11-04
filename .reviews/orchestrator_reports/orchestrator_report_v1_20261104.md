# Báo cáo tổng kết của Orchestrator — Live Translate v1 và thiết kế v2

Ngày 04/11/2026 · Orchestrator (phiên đóng) · Người nhận: chủ dự án Trương Gia Nghi và Orchestrator kế nhiệm.
Chi tiết từng việc nằm ở biên bản audit (`.reviews/audits/`), roadmap v1 (`.plans/roadmap.md`), nhật ký hiện trạng cũ (`.plans/history/claude_md_status_log_v1.md`) và checkpoint trong mã. Báo cáo này chỉ giữ bức tranh chung, các quyết định có lý do, bài học và bàn giao.

## 1. Kết quả

- **Live Translate 1.0.0 đã giao.** Công cụ phụ đề và dịch lời nói trực tiếp chạy hoàn toàn trên máy Windows chỉ CPU, không cần mạng, không quyền admin. Bộ cài `LiveTranslate-Setup-9e9f46e-20261102.exe` (commit `9e9f46e`, 1069,6 MB, SHA-256 `c6bdfd0746a46134ed4233772e8b7efd2d023cf16b6253ed540c68a522dfcf7e`); smoke cài đặt PASSED; chủ dự án thử tay đạt; ITM (người dùng thật đầu tiên) cài và dùng được.
- Kiến trúc WCA/iWCA hoàn chỉnh: 18 workflow, ba layer (engine Python, ui React/TypeScript, bench), hợp đồng khóa và có bộ kiểm; engine 2197 test qua + 38 bỏ qua; ui 1289 test; mỗi phiên có plan, prompt, audit độc lập, phép cắn (kiểm tra test bắt được lỗi cố ý).
- Công nghệ chốt: sherpa-onnx (VAD Silero; Zipformer-vi cho tiếng Việt, Parakeet cho tiếng Anh), CTranslate2 (envit5 int8), FastAPI cục bộ + WebSocket, pywebview/WebView2, PyInstaller onedir + Inno Setup cài theo người dùng.
- **Bản 2.0 đã được thiết kế** (hợp đồng 2.0.0, roadmap v2, plan đợt 24, tài liệu 01/02/04 bản 2.0); chưa có dòng mã nào của v2.

## 2. Hành trình v1 (20/10 → 02/11, ~2 tuần)

| Chặng | Việc chính | Mốc |
|---|---|---|
| Thiết kế (20-22/10) | Tài liệu 01-04, hợp đồng 1.0.0, khảo sát S-001/S-001b (15 mô hình, quy tắc chia luồng R1-R6), công cụ thu dữ liệu, kịch bản 200 câu | Cổng 0a 22/10 |
| Chuỗi xử lý (23/10) | E-001..E-006 (khung, gói, thu âm, nhận dạng, dịch, điều phối), bench B-001..B-003; ba đợt song song engine ∥ bench | `engine replay` chạy đầu-cuối 23/10 |
| Ứng dụng web (24-27/10) | E-007a/b (máy chủ cục bộ, WebSocket), U-001..U-004, hợp đồng 1.2.0, B-004 (đo độ trễ tới màn hình) | giao diện chạy với engine thật |
| Độ bền (27-31/10) | E-008/E-009 (hiệu chuẩn máy, lỗi micro, chẩn đoán); E-009c-e (tìm ra Windows hạ tốc độ cửa sổ bị che → `process_qos`); O-3 chốt mô hình; B-005 chạy liên tục 3 giờ | p95 chốt câu ×1,05, RSS ×1,04, 0 chunk mất |
| Đóng gói (31/10-02/11) | P-001a/b, E-010 (chế độ desktop), P-002/b (bộ cài), E-011 (ngủ/thức), U-006a-e (cải tạo giao diện), E-012 (giữ cả phiên) | 1.0.0 giao ITM 02/11 |

## 3. Quyết định thiết kế lớn và lý do (để dùng cho báo cáo thực tập)

1. **Offline-first, không cloud/API.** ITM đề nghị chạy cloud cho nhẹ. Giữ offline vì đó là cam kết cốt lõi (không gửi âm thanh/chữ ra ngoài, chạy khi mất mạng, không chi phí vận hành). Đánh đổi: bộ cài ~1,07 GB, cần RAM, phụ thuộc máy.
2. **Chuyên ngôn ngữ chạy CPU thay Whisper/GPU.** Số đo trên máy mạnh có GPU không đại diện máy phổ thông; chuyển sang mô hình nhỏ chuyên ngôn ngữ, đo trên số nhân giả lập.
3. **Ngôn ngữ và mô hình là dữ liệu của gói** (`manifest.json`), không ghi cứng trong code. Thêm hoặc cập nhật ngôn ngữ = nhập gói.
4. **Hợp đồng là nguồn sự thật**, phải khóa trước khi viết code; thay đổi qua phiên bản (1.1.0 → 1.3.0 mở rộng, 2.0.0 phá vỡ có chủ đích).
5. **Giao diện tối giản, chỉ hiện thứ người dùng làm được gì đó.** Gỡ cửa sổ phụ đề riêng; đo máy chạy ngầm hoàn toàn, không hiện kết quả; giữ và sao chép cả phiên thay vì 50 dòng.
6. **Web trước, đóng gói sau cùng** và bỏ kịch bản đo trên máy thử: giao cho người dùng thật dùng tự do, lỗi lộ ra thì sửa.
7. **Tách phần chọn lựa mô hình (60%) và phần kiểm tra (40%) theo câu**, vì chỉ một người nói; kiểm tra dùng một lần.
8. **v2: một phiên nhiều làn** (mỗi làn một ngôn ngữ nghe, đích là các ngôn ngữ còn lại), kiểm N = 2, thiết kế cho N; phương án P2 (hai run có cổng, dùng chung mô hình) theo số đo E-013.

## 4. Sự cố và bài học (cấp dự án)

- **Windows hạ tốc độ cửa sổ bị che (EcoQoS):** nhận dạng chậm 4-7 lần khi cửa sổ bị che → hiệu chuẩn sai thành `below_minimum`. Hệ quả cho mọi phép đo và test nặng: chạy khi cửa sổ ở phía trước (test ui nặng có `HEAVY_TEST_TIMEOUT_MS = 60 000`). Engine tự tắt điều tiết của chính nó (E-009e).
- **Số đo máy mạnh không đại diện**; phép hiệu chuẩn chỉ tương đối → không hiển thị cho người dùng, đo lại một lần khi kết quả xấu.
- **Thiết kế đi từ kỹ thuật, không từ kịch bản sử dụng:** "trò chuyện hai người" có trong tài liệu từ đầu nhưng không ai đếm thao tác; người dùng thật lộ ra ba thao tác mỗi lượt. Cửa sổ phụ đề riêng và trang kiểm tra máy làm xong rồi mới bỏ. Từ v2, mỗi tình huống chính có kịch bản + số thao tác tối đa (tài liệu 01 mục 5.4).
- **Lỗi ngủ sẵn lộ khi dùng theo cách mới:** đệm số 0 của `stream_ms` (E-013).
- **Audit phải dựng cây từ commit** (`git archive`), vì cây làm việc không thấy tệp bị `.gitignore` bỏ qua (mã U-003 và B-001 từng nằm ngoài git nhiều ngày).
- **PyInstaller gom mọi thứ import được** → venv sạch, cấm PyTorch ở engine.
- **Lời báo cáo của agent là lời khai:** các phát hiện hay gặp là test chập chờn, phép cắn sống sót, số đo trên tải bão hòa, hằng số hai nơi lệch nhau. Luôn tự chạy lại ≥ 3 lần.
- **Agent hay hợp thức hóa điều lệch plan:** đọc kỹ báo cáo tìm chỗ "đã giải thích" nhưng không có bằng chứng.
- **AVG báo nhầm bộ cài chưa ký:** khôi phục từ Quarantine, kiểm SHA-256 bằng `certutil`. Chưa ký số là quyết định có chủ đích.

## 5. Giới hạn đã biết và điều chưa kiểm

- Chỉ **một giọng** được đo; WER tiếng Anh 14,2% > ngưỡng 12% (Parakeet trên LibriSpeech test-clean đạt 1,93%, nên chênh do dữ liệu/giọng, không do chuỗi chấm).
- **Chưa kiểm** ngưỡng Bảng 7.2 trên máy tối thiểu thật (4 nhân, 8 GB); chưa kiểm Defender (tiêu chí 5); chưa kiểm micro thật trong mọi tình huống ngoài kiểm tay của chủ dự án.
- Bộ nhớ: working set đỉnh ~1,9 GB nhưng commit 3,5-4,1 GB (hai ASR nạp); ngưỡng 2 GB của v1 mơ hồ (v2 định nghĩa lại).
- Giấy phép Zipformer-vi và envit5 chỉ theo thẻ model card (rủi ro chấp nhận; xác minh lại trước phát hành cho doanh nghiệp).
- Gói ngôn ngữ **không tự cập nhật** (cập nhật bằng nhập tệp gói; v1.0.0 đã ẩn trang nhập gói, v2 mở lại).
- Bộ cài lớn (~1,07 GB).

## 6. Bàn giao cho Orchestrator kế nhiệm

**Đọc theo thứ tự:** `CLAUDE.md` (bản gọn 04/11) → `.plans/roadmap_v2.md` → hợp đồng 2.0.0 → báo cáo này → `results/engine/e013_report.md` và `audit_engine_session020.md`.

**Việc ngay (chủ dự án đã quyết):**
1. Chủ dự án commit: `CAC:` E-013 (`engine/tests/spikes`, `results/engine/e013_*`) rồi `OAC:` (audit E-013 đã sửa thành Đạt, hợp đồng 2.0.0, roadmap v2, plan/prompt/lanes đợt 24, tài liệu 01/02/04, CLAUDE.md, lịch sử, báo cáo này).
2. Chụp snapshot đợt 24, mở **E-014a ∥ U-007a**.
3. Audit E-014a (kiểm Cổng G0 thật: chạy lại số), audit U-007a; soạn plan E-014b ∥ U-007b (đợt 25) sau đó.

**Việc còn treo:** xóa bộ cài cũ `8f2c5b4`, `bd4bcd5` khi chủ dự án chắc; smoke đóng gói ghi cứng `unins000.exe` (báo thư mục thử bẩn); N-2 E-012 (assess 500 khi đo lại lỗi khác loại); O-4 (đo chất lượng cuối); sửa lại tài liệu 03 (quy trình) cho khớp (chưa cập nhật bản 2.0); thư mục chưa thấy: `E:\LiveTranslateData`, `E:\lt_desk_test`, `E:\installer`; rà soát toàn bộ mã nguồn (kiểm kê mã chết trước, xóa sau); B3 (cửa sổ phụ đề native thứ hai) chưa quyết, đề xuất để v3; lỗi bảng thuật ngữ EN→VI (UI Thuật ngữ gỡ ở U-007a, workflow còn).

**Cách vận hành (đã chạy ổn):**
- Orchestrator không ghi vào `engine/ ui/ bench/ scripts/ results/ packaging/`; chủ dự án commit (`CAC:` / `OAC:`), agent không `git add/commit/push`. `.claude/` chỉ đề xuất.
- Mỗi phiên: plan + prompt + tệp làn (`wave<N>.toml`) → `check_scope.py` (chạy bằng `py -3.11`, VM của Orchestrator chỉ có Python 3.10) → audit (tự chạy lại ≥ 3 lần, phép cắn của Orchestrator) → commit.
- Lệnh commit gửi từng khối riêng: `cd /d E:\LiveTranslate`, `git add …`, `git commit -m "…" --trailer "Co-Authored-By: …" --trailer "Claude-Session: …"`, `git push`, `git status --short` (phải trống).
- Dựng bản phát hành: `py -3.11 packaging\build_installer.py --release` (cây sạch); smoke: `packaging\smoke_installer.py installer --installer <exe>` (gỡ bản cài thật trước).
- Ghi tệp vào máy chủ dự án qua cầu thiết bị (`device_commit_files`) hoặc `device_bash`; thư mục dữ liệu bắt đầu bằng `E:\LiveTranslate`.

**Cách làm việc với chủ dự án:** trao đổi bằng tiếng Việt, tài liệu kỹ thuật bằng tiếng Anh/Việt như quy ước; chủ dự án đưa mẫu thiết kế riêng và muốn được **xác nhận rồi mở rộng**, không bị thay thế; hãy đóng vai cố vấn kỹ thuật độc lập, chỉ ra chỗ agent hợp thức hóa hoặc bỏ sót, kèm đề xuất và lý do; câu hỏi thiết kế đánh số kèm khuyến nghị để chủ dự án trả lời nhanh.

## 7. Hướng v2 (tóm tắt, chi tiết ở `.plans/roadmap_v2.md`)

Hội thoại N ngôn ngữ trong một phiên (kiểm N = 2): làn, Space xoay vòng, khóa làn chưa nạp, dòng thời gian chung, ngôn ngữ đọc, sao chép biên bản; ngôn ngữ giao diện en/vi; dọn nợ thiết kế v1 (tài liệu, trang ẩn, mã chết, ngưỡng bộ nhớ); cổng G0 chặn trước (an toàn luồng CT2). v3: gói mới, N ≥ 3 làn bằng gói thật, tối ưu hiệu năng/độ trễ/RAM.
