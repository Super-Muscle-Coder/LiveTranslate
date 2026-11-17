# Plan phiên 031 — engine (E-023: ba làn và bộ thuật ngữ của gói ở đường hai chặng, hợp đồng 2.3.0)

Mã: E-023 (v4, nhóm B) · Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** · Làn E-023 (`.plans/lanes/wave50.toml`), **song song** B-014 (bench) · Ước 3-4 giờ · Trên máy (Windows), không cần mạng.
**Điều kiện mở:** `git status --short` trống; snapshot wave50. Đọc trước: `CLAUDE.md`, skill `wca-implementation` (`SKILL.md`, `04`, `07`, `08`), changelog 2.3.0 và mô tả `translate_text` trong `.contracts/data_schema.yaml`, `shared_values.max_lanes`, `.plans/v4/b0_results.md`, `engine/workflows/translate_text/` (mọi tệp, khối checkpoint), `engine/workflows/translate_live/` (chỉ đọc, phần làn), `engine/tests/translate_live/test_translate_live_lanes.py`, `tl_support.py`.

## Nguồn gốc
Cổng B0 kết luận thêm tiếng Nga; chế độ hội thoại cần ba làn (vi, en, ru) → hợp đồng 2.3.0 nâng `max_lanes` lên 3. vi↔ru đi qua tiếng Anh; hiện bộ thuật ngữ mặc định của gói chỉ áp ở đường một chặng (`TranslateTextService._applicable_terms`), nên vi→ru mất thuật ngữ v3 của gói `mt-envit5`.

## Phạm vi ghi
`engine/configs/shared_values.toml` (**chỉ** dòng `max_lanes`; plan này nêu tên, ngoại lệ có chủ ý của `ownership.md`), `engine/workflows/translate_text/**`, `engine/tests/translate_text/**`, `engine/tests/translate_live/**`. Không gì khác (không Main, không `engine.toml`, không requirements, không hợp đồng, không `engine/tests/contract/`).

## Việc
1. **`max_lanes` 3.** Sửa `engine/configs/shared_values.toml` cho trùng hợp đồng 2.3.0. Chạy `engine/tests/contract/` để thấy bộ đối chiếu xanh. Tìm mọi số `2` ghi cứng liên quan số làn trong `translate_live`, `recognize_speech`, `publish_subtitles` (grep, **chỉ báo**, không sửa ngoài phạm vi: ghi "Cần từ làn khác" trong NOTES nếu có).
2. **Test ba làn** (`engine/tests/translate_live/`): phiên 3 làn hợp lệ (ba `source_lang` khác nhau) chạy được; 4 làn → 400; đổi làn qua cả ba; làn không sẵn sàng → 409; câu dở của làn cũ chốt nốt khi đổi sang làn thứ ba; `segment_id` duy nhất toàn phiên với 3 làn. Dùng gói giả của `tl_support.py`.
3. **Thuật ngữ theo chặng** (`translate_text`): ở đường hai chặng, chặng k che và trả bộ mặc định của gói chặng k theo `hop_direction` của chặng đó; bộ người dùng giữ như hiện tại (chiều tổng, che trước chặng đầu, trả sau chặng cuối) và **thắng** khi trùng thuật ngữ nguồn với bộ mặc định của chặng đầu; ký hiệu giữ chỗ hỏng ở một chặng → dịch lại chặng đó không che (như luật hiện tại), ghi nhật ký. Đường một chặng **không đổi** hành vi.
4. **Test** (`engine/tests/translate_text/`): hai chặng có bộ mặc định ở chặng đầu (thuật ngữ hiện ở đầu ra chặng 1 rồi được dịch ở chặng 2); bộ mặc định ở cả hai chặng; trùng với bộ người dùng (người dùng thắng); `glossary_enabled` false (không che gì); ký hiệu hỏng ở chặng 2; đường một chặng giữ nguyên kết quả cũ (test cũ không sửa).
5. **Kiểm.** `engine\.venv\Scripts\python -m pytest engine\tests\translate_text engine\tests\translate_live engine\tests\contract -q` chạy 3 lần; 3 phép cắn (bỏ áp theo chặng; để `max_lanes` 2; người dùng thua bộ mặc định) mỗi phép làm ít nhất một test đỏ. Sau đó chạy **toàn bộ** `engine\tests` một lần (việc D tồn từ E-020) với `LT_PACKS_DIR`, `LT_MODELS_DIR` như CLAUDE.md §7; dán số passed/skipped/failed.

## Giao
Khối checkpoint ở đầu `translate_text/services.py` (giao thức 07); báo cáo cuối: tệp đã sửa, số test từng lệnh, phép cắn, kết quả toàn bộ `engine\tests`, grep số làn ghi cứng, **chưa kiểm** (chưa chạy phiên thật 3 làn với gói tiếng Nga: việc sau B-014).

## Không làm
Không sửa ngoài phạm vi ghi; không sửa test cũ để qua; không `git add/commit/push`; không `pip install`; không đọc/sửa `bench/` (làn B-014 đang chạy).

## Dừng và báo khi
Hợp đồng và mã mâu thuẫn ở hành vi thuật ngữ; cần sửa Main hoặc workflow khác; test toàn bộ đỏ ở phần ngoài phạm vi (ghi, không sửa).
