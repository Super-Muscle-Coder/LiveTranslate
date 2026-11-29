# Nợ còn lại trước khi phát hành 5.0.0: danh sách tổng và kế hoạch dọn

> Orchestrator, 27/11/2026. Đầu vào:
> - các báo cáo `e032`, `u024`, `b023`, `s030`, `p011`, `p012`, `i001`;
> - `.plans/v5/release_5_0_plan.md` (N1–N18), `.plans/v5/acceptance_5_0_0.md` (N19–N21);
> - các biên bản audit wave 94 và P-012.
>
> Quyết định của chủ dự án (27/11): **làm N7**; tiếng Đức giọng nữ **không thu**, ghi là giới hạn; **phân tích lỗi chuyển làn** (chỉ đọc, sửa ở bản sau).

## 1. Danh sách nợ

Mã D = nợ mới của đợt này. Cột "Ai" là phiên sẽ xử lý.

### 1a. Mã và tài liệu: dọn hết trong đợt 96–97

| Mã | Layer | Nợ | Cách xử lý | Ai |
|---|---|---|---|---|
| D1 | ui | **N7**: logic nằm trong `screens/pages/session/` (`mic_access.ts`, `session_clock.ts`, `record_state.ts`) | Chuyển phần nào là logic sang `logic/` theo skill iWCA; test giữ nguyên kỳ vọng. Phần nào là ánh xạ sang kiểu của `kit` thì đúng ra thuộc `screens`; giữ lại và ghi lý do | U-025 |
| D2 | ui | Khối checkpoint `kit/index.ts` và `main.tsx` thiếu U-019…U-023 | Bổ sung từ báo cáo `u019b`…`u023` | U-025 |
| D3 | ui | Chú thích `connect_engine/services.ts:49` còn ghi "pinned at 2.3.0" (I-001 đã nêu) | Sửa thành 2.8.0 | U-025 |
| D4 | ui | `ui/` chưa có README | Thêm `ui/README_dev.md`: venv/node, lệnh test, lint, build, cách chạy web với engine | U-025 |
| D5 | ui | Checkpoint của 9 workflow `logic/` chưa được đối chiếu với hợp đồng 2.8.0 | Đọc từng khối, sửa câu sai | U-025 |
| D6 | bench | `score_longform/services.py` chưa có khối checkpoint | Viết từ B-015, B-022, B-022b | B-024 |
| D7 | bench | README thiếu mục `longform-score` | Thêm mục | B-024 |
| D8 | bench | `test_installed_packs` không có `LT_PACKS_DIR` thì bị bỏ qua với lý do khó hiểu "empty parameter set". Lời khai "cứng 4 gói v1" trong B-023 là **sai**: B-021 đã đọc dữ liệu, I-001 chạy 18 passed | Cho test bỏ qua với lý do rõ: "đặt `LT_PACKS_DIR`". Không đổi gì khi có biến | B-024 |
| D9 | bench | Có thể còn import thừa trong test (`test_sr_ui.py`, `test_main_b009.py`, …); checkpoint của 8 workflow chưa được đối chiếu với 2.8.0 | Kiểm và xóa import thừa; đọc từng khối | B-024 |
| D10 | packaging | 7 tệp chưa có checkpoint: `assemble_packs.py`, `notices_diff.py`, `p010_app_smoke.py`, `p010_upgrade_check.py`, `tests/test_p009.py`, `spikes/p008/probe.py`, `probe.spec` | Thêm khối theo giao thức 07 | P-013 |
| D11 | packaging | `assemble_packs.py:3` còn `\L` chưa thoát | Sửa | P-013 |
| D12 | packaging | Script kiểm khói app và cài đè ghi tệp với tiền tố cố định `p010_` | Thêm tham số `--prefix`, mặc định giữ `p010` để không đổi lệnh cũ | P-013 |
| D13 | packaging | `requirements-build.txt` chưa được kiểm gói thừa | Chỉ báo cáo | P-013 |
| D14 | scripts | README survey thiếu dòng nói venv nào chạy bộ test nào (K11); K5 chưa kiểm | Thêm một dòng; đối chiếu khóa cấu hình với chỗ đọc | S-031 |
| D15 | scripts → engine (bản sau) | Một đoạn tiếng Đức lọt sang làn en khi chuyển làn (P-010, P-012) | **Phân tích chỉ đọc** trên log có sẵn: tần suất, độ trễ quyết định làn, điều kiện xảy ra; đề xuất sửa cho bản sau. Không sửa engine | S-031 |
| D16 | engine | 67 tệp test có docstring "Đối chiếu … với hợp đồng 1.x/2.x" trong khi test thật chạy với 2.8.0 | Chỉ sửa câu khẳng định sai ("với hợp đồng X" thành "hợp đồng hiện hành; viết từ X"). Giữ câu lịch sử ("E-012 (hợp đồng 1.3.0): …"). Không đổi tên test | E-033 |
| D17 | engine | Các mục E-032 để "chưa kiểm": checkpoint 13 workflow đối chiếu 2.8.0 và E-031, mã bị chú thích bỏ, test trùng, `configs.toml` từng workflow (K5), bảng route kèm kiểm token/Host/Origin (K8), làm theo README từ đầu | Làm hết. Sửa phần máy móc; phần cấu trúc chỉ báo | E-033 |
| D18 | Orchestrator | `CLAUDE.md` mục 7, `roadmap_v5`, tài liệu 03, báo cáo Orchestrator v5, release notes | Viết song song; chốt sau nghiệm thu phần B | Orchestrator |

### 1b. Kiểm bằng mắt: chủ dự án, trên bộ cài dựng lại (P-014)

| Mã | Việc |
|---|---|
| V1 | Đổi Sáng / Tối / Theo Windows |
| V2 | Nút "Mở trang Gói ngôn ngữ" khi gói ASR hỏng (N8) |
| V3 | Tự kiểm gói khi mở app |
| V4 | Số phím tắt trên nút đang chọn (U-023) |
| V5 | Favicon trên tab trình duyệt |
| V6 | Logo ở lối tắt, thanh tác vụ, cửa sổ trình cài |

### 1c. Giới hạn đã biết: ghi trong release notes, không sửa trong 5.0.0

| Mã | Giới hạn | Lý do không sửa |
|---|---|---|
| L1 | Nói liền tiếng Anh (en, en-l2vi) chậm, p95 5,6–7,2 s (N12) | Đụng tham số A2 đã chốt; phải đo lại G1–G11 |
| L2 | WER tiếng Anh, giọng Việt (N13) | Giới hạn của mô hình |
| L3 | Tiếng Đức mới kiểm với giọng nam, mỗi bài một lần | Chủ dự án quyết không thu thêm (27/11) |
| L4 | Chuyển làn đôi khi nhầm một đoạn đầu (D15) | Sửa ở bản sau, dựa trên phân tích của S-031 |
| L5 | Bộ cài chưa ký số (N14): cảnh báo SmartScreen | Quyết định của chủ dự án |
| L6 | Lần cài đầu từng hỏng (N4) | P-010 và P-012 cài 10/10 lần đều đạt, không tái hiện được. Ghi cách khắc phục: đóng cửa sổ trình cài, chạy lại |
| L7 | Gói không tự cập nhật; bộ cài khoảng 2,2 GB | Ngoài phạm vi |
| L8 | Ngưỡng Bảng 7.2 trên máy tối thiểu thật (N15) | Nghiệm thu phần B trả lời |
| L9 | Các hằng giữ lại vì nghi ngờ (`FORM_WEBSOCKET`, `FORM_WS_MESSAGE`, `SETTINGS_KEYS_ADDED_IN_V2`, `MODE_STREAMING`, ui `initialLanguage`); tên test `*2_4_0` của bench | Là từ vựng có chủ đích, hoặc có báo cáo cũ trỏ tới; xóa không có lợi |

## 2. Thứ tự

| Đợt | Làn | Máy | Thời gian |
|---|---|---|---|
| **96** | U-025, B-024, P-013, S-031, song song | Không có test nạp mô hình; **không chạy test engine**, không mở app đã cài | Khoảng 1–1,5 giờ |
| **97** | E-033, **một mình** | Máy yên, không chạy gì khác. Bỏ baseline: mốc là lần chạy của chủ dự án lúc 13:57 (2772 + 3), engine không đổi kể từ `db9cd0a` | Khoảng 2,5 giờ (3 × 33 phút cộng phần rà) |
| **98** | P-014, dựng lại bộ cài, một mình | Máy yên. Bắt buộc vì D1 đổi mã ui | Khoảng 3 giờ |
| Sau 98 | Chủ dự án làm V1–V6 rồi nghiệm thu phần B (ITM, Lễ tân) | | |
| Cuối | Orchestrator chốt D18; chủ dự án commit mốc 5.0.0 | | |

Mỗi đợt: commit và audit xong mới mở đợt sau. P-014 dựng từ HEAD sạch và **không sửa mã** (bài học P-012).

## 3. Quy tắc chung

- Theo `.plans/v5/cleanup_policy_v5.md`. Mục 4b (K1–K12) vẫn áp dụng, kể cả luật dừng ngay ở K7 và K8.
- Không đổi hành vi, trừ D1 (chuyển tệp, test giữ kỳ vọng) và D8 (chỉ đổi lý do bỏ qua) và D12 (thêm tham số, mặc định cũ).
- Không xóa test. Không đổi tên test có báo cáo cũ trỏ tới.
- Test ×3 sau lần sửa cuối, log mới trong `results/<layer>/<mã phiên>_*`. Mtime của log cuối phải mới hơn mọi tệp đã sửa.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## 4. Bổ sung 28/11, sau khi chủ dự án cài thử bộ cài P-012

| Mã | Nợ | Cách xử lý | Ai |
|---|---|---|---|
| D20 | Trang chào, trang cài và trang hoàn tất của trình cài vẫn hiện ảnh mặc định của Inno (hộp và đĩa CD). Biểu tượng của exe, cửa sổ, thanh tác vụ, lối tắt, Settings và trình gỡ đều đã đúng logo | Khai `WizardImageFile` và `WizardSmallImageFile` bằng các ảnh trong `.plans/v5/brand/wizard/`, đúng các cỡ ISCC 7 hỗ trợ; đối chiếu với tài liệu của ISCC đang cài. Ảnh lớn có thể đổi nền cho hợp với panel trái của WizardStyle modern; nếu đổi thì ghi lý do | P-014 |
| D21 | `WelcomeLabel2` ghi "Vietnamese, English and Russian language packs are included", **thiếu tiếng Đức**, trong khi 5.0.0 có gói de. Thêm vào đó, câu "Click Next to install." lặp ý với câu mặc định "Click Next to continue…" của Inno | Sửa chữ cho đúng bộ gói của bản phát hành (vi, en, ru, de), bỏ câu lặp. Nếu sinh được danh sách ngôn ngữ từ `pack_set.toml` vào `generated.inc` thì làm theo cách đó (quy ước 5: ngôn ngữ là dữ liệu). Thêm test để chữ chào khớp với bộ gói | P-014 |
| — | Lối tắt Desktop hiện biểu tượng mặc định ở lần cài trước | Ở lần cài lại ngày 28/11 đã đúng. Nguyên nhân là bộ đệm biểu tượng của Windows (cùng đường dẫn với bản cũ không có logo). P-014 khai `IconFilename` cho từng lối tắt để chắc chắn | P-014 |

## 5. Bổ sung 28/11: D19 sửa trong 5.0.0

- E-033 đã đo (`results/engine/e033_d19_measure.json`). Khi cổng làn mở muộn Δ = 500 ms, trung vị số từ bị mất ở tiếng Việt là 38 %.
- Chủ dự án quyết **sửa trong 5.0.0 theo phương án F1**: làn đang đóng cổng giữ một bộ đệm trước (pre-roll).
- Hợp đồng đã được làm rõ ngày 28/11, không đổi số phiên bản, không thêm kiểu hay điểm giao tiếp.
- Phiên thực hiện: **E-034** (`.plans/engine/session044_plan.md`, wave 97b). Chạy trước P-014.
- **L4** trong danh sách giới hạn đổi nội dung. Phần mất tiếng nói đầu câu sẽ do F1 xử lý. Phần còn lại là làn cũ vẫn chốt các từ đầu câu của người nói mới thành chữ sai ngôn ngữ. E-034 đo phần này; nếu còn, ghi là giới hạn đã biết của 5.0.0.

## 6. Bổ sung 29/11 (sau P-015)

| Mã | Giới hạn | Ghi vào release notes |
|---|---|---|
| L10 | Cài với `/DataRoot` tùy chọn rồi mở `LiveTranslate.exe` trực tiếp (không qua lối tắt) thì app dùng `%LOCALAPPDATA%\LiveTranslate` | Mở app bằng lối tắt Start Menu/Desktop |
| L11 | Bộ đệm trước 600 ms: đổi làn muộn hơn khoảng 0,6 s sau khi người kia bắt đầu nói thì vẫn mất đầu câu | Bấm đổi làn sớm; tăng lên 1000 ms ở bản sau (cần đo lại G1) |
| — | RAM phiên ba làn cao hơn P-012 khoảng 150 MB, chưa rõ nguyên nhân | Theo dõi ở nghiệm thu phần B |
