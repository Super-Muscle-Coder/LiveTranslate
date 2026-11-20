# Báo cáo tổng kết của Orchestrator: Live Translate v4 và hướng v5

Ngày 20/11/2026 · Orchestrator (phiên đóng v4) · Người nhận: chủ dự án Trương Gia Nghi và Orchestrator kế nhiệm.

Chi tiết từng việc nằm ở biên bản audit (`.reviews/audits/`), `.plans/roadmap_v4.md`, `CLAUDE.md` mục 7 và checkpoint trong mã. Báo cáo này giữ bức tranh chung, các quyết định kèm lý do, bài học và phần bàn giao. Báo cáo v3 không được viết riêng; phần v3 tóm ở mục 2.

## 1. Kết quả

**Live Translate 4.0.1 đã giao** (P-007, commit `9f9f53e`).
- **Bộ cài:** `LiveTranslate-Setup-9f9f53e-20261119-2.exe`, 1 629 005 342 B, SHA-256 `b9bf99e623c886dbc4478501612d4198a2c82bc2605942fd7083fcf4e365b361`.
- **Nội dung:** vi/en/ru, 7 gói kèm sẵn, giao diện U-017.
- **Kiểm:** smoke cài 3/3, cài đè từ 4.0.0 đạt. Chủ dự án đã cài và xác nhận. Bản trước là 4.0.0 (`c40092c`).

**Tính năng v4:**
- **Tiếng Nga.** ASR Vosk zipformer; dịch OPUS-MT tc-big en↔ru; vi↔ru đi qua tiếng Anh.
- **Hội thoại tối đa 3 làn** (`max_lanes` = 3).
- **Thuật ngữ trên đường dịch hai chặng.** Thuật ngữ của gói áp theo từng chặng; thuật ngữ người dùng theo hướng tổng và thắng khi trùng.
- **Mức chốt câu riêng cho tiếng Anh giọng Việt.** Khuyến nghị 1,5 s, tối thiểu 2,5 s, áp khi chấm máy.
- **Giao diện.** Dòng điều khiển thu gọn với đồng hồ phiên (U-014/015). Theme có chiều sâu: nguồn sáng, viền ngà, màu trạng thái trầm (U-017).

**Hợp đồng 2.3.0:** `max_lanes` 3, thuật ngữ theo chặng. Hai lần làm rõ không đổi số phiên bản. 20 workflow ở trạng thái `đã_hoàn_thiện`. `check_contract.py` báo 0 lỗi.

**Số kiểm thử** (chủ dự án chạy lại trên Windows với gói thật):
- engine **2600 passed + 3 skipped, 0 failed** (19/11, 31 phút);
- ui **1628 passed** (19/11), sau đợt dọn dẹp là 1620 (chờ chạy lại);
- bench 228 (contract + build_pack) và 861 + 11 skipped (toàn bộ);
- packaging 135;
- scripts 230.

## 2. Hành trình

**v3 (10/11 → 15/11), tóm tắt.** Trục chất lượng dịch. Có bộ phát triển và bộ kiểm tra riêng, chấm mù, kết luận S5. Bản 3.0.0 "không kém đi", lõi dịch giữ envit5 1.1.0. Bài học: phần kiểm tra chỉ dùng một lần.

**v4 (15/11 → 20/11):**

| Chặng | Việc | Kết quả |
|---|---|---|
| A: tiếng Anh giọng Việt | S-017, B-011, Khóa A-v4, B-012, S-019 (L2-ARCTIC 4 người nói tiếng Việt), S5-A | E1 (Parakeet Unified) **không** tốt hơn E0 (WER 23,38 so với 22,53). Giữ gói 1.0.0 và ngưỡng 450 ms. Thêm hàng giọng Việt vào Bảng 7.2 |
| B: tiếng Nga (có cổng) | S-018 (B0) → **Làm**; hợp đồng 2.3.0; E-023 ‖ B-014; U-013 | Vosk ru: WER FLEURS 10,0 %, giải mã p95 0,43 s. Chủ dự án chạy thử 3 làn: đạt |
| Rà soát wave 45 | R-001..R-005 (5 làn chỉ đọc) | Sửa lệch giữa tài liệu, hợp đồng và trạng thái workflow |
| D: dọn nợ | D-1, D-2 (dựng Marian thẳng), D-3 (mức tiếng Anh), U-016 | Xong; D-4 dời sang v5 |
| Giao diện | U-014, U-015 (5 vòng góp ý), U-017 (tuner do chủ dự án tự chỉnh) | Dòng thu gọn, vũ đạo FLIP, theme có chiều sâu |
| Phát hành | P-006 (4.0.0), P-007 (4.0.1) | Bộ cài 1,63 GB |
| Dọn mã | Wave 59, C-001..C-005 (5 làn) | Không lệch hợp đồng; xóa mã chết đã được duyệt; sửa checkpoint |

## 3. Quyết định lớn và lý do

1. **Đo trước, đổi sau.** E1 hứa hẹn trên giấy nhưng thua trên L2-ARCTIC, nên giữ gói cũ. Cổng B0 có kết luận "Làm / cân nhắc / không làm" được khóa trước khi đo.
2. **3 làn, không 4.** Đủ cho vi+en+ru. RAM và giao diện còn trong ngân sách.
3. **vi↔ru đi qua tiếng Anh**, không đóng gói mô hình dịch thẳng: ít gói hơn, chất lượng đo ngang.
4. **Mức chốt câu theo ngôn ngữ nằm trong cấu hình** (`finalize_overrides`), không phải nhánh code (quy ước 5).
5. **Thẩm mỹ do người quyết, AI dựng công cụ** (U-017). Ba hướng AI tự chọn đều bị loại. Bảng chỉnh (tuner) cho chủ dự án tự kéo thanh trượt, AI chỉ kiểm tương phản và hiệu năng.
6. **Hiệu năng thắng trang trí.** Lớp hạt mịn bị bỏ sau 3 vòng đo xen kẽ (blend, `will-change`, nền gộp), vì nó làm tăng số khung hình chậm.
7. **Không ký số** (phi thương mại, chỉ cài trên máy chủ dự án và một máy sạch).
8. **Ảnh chụp không vào kho** (20/11): `results/**/*.png|jpg|…` bị bỏ qua.

## 4. Sự cố và bài học

- **Một giọng chọn sai mô hình.** Bộ phát triển một giọng ủng hộ E1, bộ nhiều giọng bác bỏ. Từ v5, A0 phải dùng bộ nhiều giọng.
- **`git worktree remove --force` có junction bên trong đã xóa `engine\.venv` thật.** Từ đó plan cấm `git worktree`; phải `rmdir` junction trước khi xóa thư mục.
- **Lỗi của chính Orchestrator:**
  - đề xuất ngưỡng 600 ms và hợp đồng 3.0.0 mà chưa đối chiếu Bảng 7.2;
  - đưa lệnh `--force` với worktree;
  - để lọt việc chạy toàn bộ test engine sau D-3 (phát hiện và chạy bù ngày 19/11);
  - lệnh test thiếu `LT_MODELS_DIR` làm 45 test bị skip;
  - viết plan mơ hồ ("page light").
- **Bằng chứng giao diện phải đúng cỡ cửa sổ và mức zoom thật,** và đo `scrollWidth` thay vì `clientWidth`.
- **Tương phản trên nền có nguồn sáng phải lấy mẫu ở điểm sáng nhất.** Báo cáo đầu tiên của U-017 lấy mẫu lệch 22 px và bỏ sót 2 cặp màu trượt.
- **Lần cài đầu của exe mới hỏng ở 4/4 bộ cài** (P-003, P-004, P-006, P-007). Hai lần Setup dở dang để lại `.dat` rỗng; chạy lại thì sạch; Defender không ghi gì. Nguyên nhân chưa rõ.
- **`build_installer.py` dùng lại `ui/dist` theo mtime.** P-007 suýt đóng gói nhầm giao diện cũ.
- **Không ghi đè log** (P-006 làm mất log 18 FAIL ban đầu). Từ đó mỗi lần chạy ghi ra một tệp tên mới.
- **Một test ghi đè `results/` khi pytest import nó** (`scripts/survey/test_unicode_path.py`). Đã đổi tên ở wave 59.

## 5. Bàn giao cho v5

- **Phạm vi nháp:** `.plans/v5_scope.md`, cùng bản trong Project.
  - Trục A: chốt câu và dấu câu (A0 đo nền nhiều giọng → A1 dấu câu → A2 tách theo ngữ nghĩa → A3 streaming tiếng Anh nếu cần).
  - Làn B: tiếng Đức, giữ tối đa 3 làn, không đổi hợp đồng.
  - Cổng C: LLM, chỉ mở khi có bằng chứng chạm trần.
  - D: dọn nợ.
- **Máy chuẩn:** i5-12450HX của chủ dự án. ThinkPad của ITM để đối chứng.
- **Câu hỏi mở:**
  - Gói tiếng Đức có kèm trong bộ cài không? Nếu có, bộ cài vượt khoảng 2 GB.
  - Bộ dữ liệu nhiều giọng: chỉ dùng nguồn công khai, hay thu thêm giọng người quen?
- **Nợ chuyển sang** (CLAUDE.md mục 7, `audit_wave59.md`):
  - dist cũ trong bản dựng;
  - lỗi lần cài đầu;
  - 3 component chưa nhận theme;
  - logic nằm trong screens (ui);
  - D-4;
  - `test_installed_packs` còn cứng gói v1;
  - ngưỡng trên máy yếu.
- **Sắp xếp tài liệu (20/11):**
  - tài liệu v1–v3 dời vào `.plans/history/v1..v3/`;
  - lane cũ wave 24–44 vào `.plans/lanes/history/`;
  - audit wave cũ vào `.reviews/audits/history/`;
  - không xóa tệp nào.
