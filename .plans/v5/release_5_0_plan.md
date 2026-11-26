# Kế hoạch phát hành 5.0.0: dọn nợ, kiểm tích hợp, đóng gói

Soạn: Orchestrator, 25/11/2026. Hợp đồng **2.8.0**. Chủ dự án yêu cầu làm triệt để. 5.0.0 nhiều khả năng là bản cuối và không tự cập nhật, nên **mọi nợ đều phải có một trong ba kết cục**: *sửa*, *đóng có bằng chứng*, hoặc *ghi vào ghi chú phát hành như giới hạn đã biết*. Không để nợ treo không tên.

## 0. Hiện trạng sau 25/11

| Hạng mục | Trạng thái |
|---|---|
| A2 (ghép câu và dấu câu) | đạt bộ test; **bật mặc định**; ngoại lệ G8 vi (`a2_decision.md`) |
| G10 RAM 3 làn | đạt (+220 MB đỉnh, E-030) |
| D-7 lõi E | đóng: không tái hiện, `process_qos` đã có từ E-009e |
| Gói `punct` lỗi | làn lùi về đường 4.0.x (E-031, hợp đồng 2.8.0) |
| Giao diện hai chế độ | xong, chủ dự án nghiệm thu bản web (U-019B, U-020, U-021) |
| Tiếng Đức (B1) | 3 gói ở `packs_v5`; **ghép câu chưa đo cho de** (khóa A2 chỉ có vi, en, ru) |
| Ghim hợp đồng | engine và ui ở 2.8.0; **bench còn 2.6.0, test đỏ** |
| `roadmap_v5.md`, `CLAUDE.md` mục 7 | **chưa cập nhật từ 22/11** |

## 1. Danh sách nợ và kết cục đề xuất

| # | Nợ | Kết cục đề xuất | Ở đâu |
|---|---|---|---|
| N1 | Ghim hợp đồng bench vẫn 2.6.0 | Sửa | B-021 |
| N2 | `bench/tests/models/test_installed_packs.py` cứng 4 gói v1 | Sửa: đọc danh sách gói mong đợi từ dữ liệu (manifest, `REQUIRED_LANGUAGES`) | B-021 |
| N3 | `build_installer.py` dùng lại `ui/dist` theo mtime (D-5, D-3 của C-003) | Sửa: bản phát hành **luôn** chạy `npm run build` trong venv/node sạch; ghi hash của `dist` vào nhật ký dựng | P-009 |
| N4 | Lần cài đầu của bộ cài mới hỏng (4/4 bộ cài v4; 1/5 ở 2.0.0) | Điều tra có tái hiện; sửa nếu tìm ra nguyên nhân, không thì ghi rõ cách khắc phục cho người dùng | P-009 |
| N5 | Tiếng Đức với ghép câu bật | **Đo trước khi phát hành** (mục 3). Trượt thì tắt ghép câu cho de **bằng dữ liệu gói**: bỏ `de` khỏi ngôn ngữ của gói `punct`. Không rẽ nhánh trong code (điều cấm 13) | S-028 → B-022 → S-029 |
| N6 | Giấy phép và notices cho thành phần mới: `onnxruntime`, `tokenizers`, horizon punct, fastconformer-de, OPUS-MT de | Sửa: notices đầy đủ, so với 4.0.1 | P-009 |
| N7 | ui có logic trong `screens` (`mic_access.ts`, `session_clock.ts`, `record_state.ts`) | **Chủ dự án quyết**: chuyển nguyên trạng sang `logic/` (test không đổi kỳ vọng), hoặc ghi là nợ kiến trúc đã biết | U-022 (nếu làm) |
| N8 | Nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên không bao giờ hiện (trang Gói đã gộp vào Cài đặt) | Sửa: trỏ tới Cài đặt › Nâng cao, hoặc bỏ nút | U-022 |
| N9 | Test Space `u007b_listen` từng đỏ một lần trên Windows | Chạy lặp 20 lần; đỏ lại thì sửa, không thì đóng có bằng chứng | U-022 |
| N10 | `v3_script_tool.py build` dò thuật ngữ sai ngôn ngữ ở lượt tiếng Anh (D-4) | Đóng có ghi chú: công cụ dựng dữ liệu đo của v3, không vào sản phẩm, không dùng ở v5 | Orchestrator |
| N11 | D-6 (dịch hai chặng 422/RuntimeError khi tải nặng) | Đóng: E-024 không tái hiện; hợp đồng 2.5.0 khai 500. Ghi giới hạn đã biết | Orchestrator |
| N12 | Nói liền ở en và en-l2vi chậm (p95 5,6–7,2 s) | Ghi giới hạn đã biết trong ghi chú phát hành | Orchestrator |
| N13 | WER tiếng Anh 14,2 % > 12 % (một giọng); giấy phép Zipformer-vi, envit5 theo thẻ mô hình | Ghi giới hạn đã biết | Orchestrator |
| N14 | Bộ cài chưa ký số | Ghi giới hạn đã biết; hướng dẫn qua cảnh báo SmartScreen | P-010 / ghi chú |
| N15 | Ngưỡng Bảng 7.2 trên máy tối thiểu thật **chưa kiểm** | ITM chạy bộ cài 5.0.0 trên ThinkPad yếu; kết quả vào ghi chú phát hành | sau P-010 |
| N16 | Cổng C (LLM hậu xử lý) | **Chủ dự án quyết**: đóng cho 5.0 (không có bằng chứng "chạm trần"; ngân sách CPU và RAM đã dùng cho A2) | quyết định |
| N17 | Tài liệu: `roadmap_v5`, `CLAUDE.md` mục 7, báo cáo Orchestrator v5, tài liệu 03 chưa cập nhật từ v2 | Sửa ở bước cuối | Orchestrator |
| N18 | 8 test engine bị bỏ qua khi `LT_PACKS_DIR=packs` (cần `packs_v5`) | Lượt tích hợp G11 chạy **cả hai** bộ gói, mỗi test chạy ít nhất một lần | G11 |

## 2. Thứ tự

Mỗi đợt chỉ mở khi đợt trước đã audit và commit.

**Đợt 87, dọn nợ, chạy song song, không cần máy yên:**

| Làn | Việc | Ghi |
|---|---|---|
| B-021 (bench) | N1, N2 | `bench/**` |
| U-022 (ui) | N8, N9, (N7 nếu chủ dự án chọn làm) | `ui/**` |
| P-009 (packaging, chuẩn bị) | N3, N4 (điều tra), N6, cập nhật script dựng cho tiếng Đức (`REQUIRED_LANGUAGES`), gói `punct`, `onnxruntime`, `tokenizers` cài `--no-deps`. **Chưa dựng bộ cài phát hành** | `packaging/**` |
| S-028 (scripts) | Dựng bộ kiểm `v5chk-de-longform-v3` từ phần test của FLEURS-de có sẵn trên máy, theo đúng công cụ và quy tắc của S-020d | `scripts/a0_data/**` |

**Đợt 88–89, tiếng Đức với ghép câu (B-022 ở đợt 88 cần máy yên khoảng 1,5 giờ; S-029 ở đợt 89):**
- **Khóa de** (Orchestrator, trước khi đo; mục 3).
- **B-022:** chạy `v5chk-de-longform-v3`, cờ tắt rồi cờ bật.
- **S-029:** chấm bằng mã S-025b.
- Trượt: sửa dữ liệu gói `punct` (bỏ `de`) qua B-021b, dựng lại gói, rồi chạy kiểm khói. Không đo lại.

**Đợt 90–91, G11 tích hợp (cùng các phiên sửa nếu cần), chủ dự án chạy theo kịch bản Orchestrator soạn:**
1. Dựng cây sạch từ commit (`git archive`), như bài học đợt 8.
2. Chạy, có gói thật:
   - engine toàn bộ hai lượt: `LT_PACKS_DIR=packs` và `packs_v5`;
   - ui toàn bộ và build;
   - bench toàn bộ;
   - `scripts/punct_survey`, `scripts/log_tools`;
   - packaging.
3. Kiểm hợp đồng.
4. So tổng số test với số các agent đã khai.

Đỏ ở đâu thì mở phiên sửa của đúng layer đó.

**Đợt 92, P-010, dựng bộ cài 5.0.0** (máy yên lúc kiểm khói):
1. `npm run build` mới; PyInstaller onedir; Inno Setup; ghi kích thước (trần **2,5 GB**) và SHA-256.
2. **Kiểm khói app:**
   - chế độ desktop (pywebview);
   - mở phiên một chiều và hội thoại ba làn, có một làn de;
   - có dấu câu;
   - tự kiểm gói chạy khi mở;
   - sáng/tối/theo Windows.
3. **Kiểm khói cài:** ×5 lần liên tiếp, đếm lần đầu (N4).
4. **Cài đè từ 4.0.1:**
   - `settings.json` cũ được bổ sung `ui_theme`;
   - gói cũ còn nguyên;
   - gói mới vào đúng chỗ;
   - phiên mở được.
5. **Gỡ cài:** sạch, giữ dữ liệu người dùng theo cách 4.0.1 đã làm.
6. **Notices:** đầy đủ, so với 4.0.1.

**Đợt 93, nghiệm thu và phát hành:**
- Chủ dự án nghiệm thu bằng mắt trên app cài thật.
- ITM chạy trên máy yếu (N15).
- Orchestrator tự chạy lại số đo kiểm khói.
- Viết ghi chú phát hành gồm mọi giới hạn đã biết (N10–N15).
- Cập nhật `CLAUDE.md`, `roadmap_v5`, báo cáo Orchestrator v5 và tài liệu 03.
- Chủ dự án commit mốc `5.0.0`.

## 3. Khóa tiếng Đức (soạn và khóa trước khi chạy B-022)

Bộ: `v5chk-de-longform-v3`. Không có bộ test, nên đây là khóa **an toàn để bật**, không phải khóa tối ưu. **Không chỉnh tham số** cho de; tham số đã chốt sau bộ test vi, en, ru.

| Cổng | Ngưỡng |
|---|---|
| D1: F1 ranh giới mức chữ | bật ≥ tắt + 0,10 (như G3) |
| D2: cắt vụn | bật ≤ tắt |
| D3: chrF++ de→en và de→vi | bật không thấp hơn tắt quá 1 điểm |
| D4: độ trễ chốt | p95 ≤ 6,5 s (nói liền) và ≤ 4,5 s (có lặng), từng bộ |
| D5: kỹ thuật | không crash, `chunks_dropped` 0, có `punct_applied` |

**Đạt cả 5:** giữ de trong gói `punct`. **Trượt bất kỳ cổng nào:** de chạy đường 4.0.x qua dữ liệu gói. Ghi vào ghi chú phát hành.

## 4. Quy tắc chung cho mọi phiên của kế hoạch này

- **Thứ tự test:** test chạy **sau** lần sửa cuối; log cuối mới hơn mọi tệp đã sửa. Orchestrator tự đọc mtime và dòng cuối của log, không tin lời khai.
- **Gói thật:** lệnh test engine và bench luôn kèm `LT_PACKS_DIR` và `LT_MODELS_DIR` đúng bộ cần.
- **Ghim hợp đồng:** không đổi số phiên bản hợp đồng trong kế hoạch này. Chỉ được làm rõ không đổi số; nếu buộc phải đổi số thì dừng và báo.
- **Bộ test:** không dùng lại bộ test vi, en, ru.
- **Kho:** ảnh và tệp dựng không vào kho; đầu ra dựng ở `E:\LiveTranslate_build\`.

## 5. Quyết định của chủ dự án (25/11/2026)

1. **N7:** không làm. Ghi là nợ kiến trúc đã biết.
2. **N16:** đóng cổng C cho 5.0.
3. **N5:** đồng ý đo tiếng Đức trước khi phát hành, theo khóa mục 3. Bộ kiểm là `v5chk-de-longform-v3`, dựng từ phần test của FLEURS-de ở máy. Tham số ghép câu chưa từng chỉnh trên de, nên dùng phần này được.
4. **N15:** máy ITM luôn sẵn sàng. Nghiệm thu thêm trên khoảng 4 máy Lễ tân, cấu hình chưa rõ, nhiều khả năng là máy văn phòng tầm trung. Ghi cấu hình từng máy (CPU, nhân, RAM, Windows) cùng kết quả.

## 6. Tệp của đợt 87

| Làn | Plan | Prompt |
|---|---|---|
| B-021 | `.plans/bench/session023_plan.md` | `.reviews/prompts/bench/session023_opening_prompt.md` |
| U-022 | `.plans/ui/session029_plan.md` | `.reviews/prompts/ui/session029_opening_prompt.md` |
| P-009 | `.plans/packaging/p009_plan.md` | `.reviews/prompts/packaging/p009_opening_prompt.md` |
| S-028 | `.plans/scripts/session029_plan.md` | `.reviews/prompts/scripts/session029_opening_prompt.md` |

Làn: `.plans/lanes/wave87.toml`.

## 7. Đã làm

- **Đợt 87** xong ngày 25/11, audit đạt (`.reviews/audits/audit_wave87.md`). Khóa tiếng Đức: `.plans/v5/lock_de_v5.md`.
- **Việc chuyển cho P-010:**
  - đổi `app_version` sang 5.0.0;
  - chạy thật `--release` từ cây sạch;
  - kiểm ca `ERR_PACK_INVALID` với gói ASR hỏng.
- **Việc chuyển cho ghi chú phát hành:**
  - bộ kiểm tiếng Đức chỉ có giọng nam;
  - câu chữ hướng dẫn khi lần cài đầu báo lỗi (N4 chưa tái hiện).
- **Đợt 88, 88b, 89** xong ngày 26/11. Khóa tiếng Đức **đạt cả 5 cổng** (`.reviews/audits/scripts/audit_scripts_s029.md`): `de` giữ trong gói `punct`, ghép câu bật cho tiếng Đức.
- **Đợt 90: I-001**, kiểm tích hợp G11 do agent chạy (`.plans/integration/i001_plan.md`).
- **Đợt 90 (I-001) xong 26/11: G11 đạt** (`.reviews/audits/integration/audit_integration_i001.md`). Test e2e engine chạy trên thư mục gói gộp (v1 + v5). Bench lệch 2 test chỉ do đường mặc định tương đối theo vị trí kho. Đợt 91 không cần.
- **Đợt 92: P-010** (`.plans/packaging/p010_plan.md`).
- **Đợt 92 (P-010) xong 26/11, đạt phần tự động** (`.reviews/audits/packaging/audit_packaging_p010.md`). Bộ cài `LiveTranslate-Setup-d4c3ac1-20261126.exe`, 2,21 GB.
- **Đợt 93:** nghiệm thu theo `.plans/v5/acceptance_5_0_0.md`.
