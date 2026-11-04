# Prompt mở đầu — E-014a (Cổng G0, nền nhiều làn ở nhận dạng và dịch)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 24, làn E-014a**, chạy **song song** với U-007a (ui): `.plans\lanes\wave24.toml`. Dự kiến 6-8 giờ. Cần gói thật (`LT_PACKS_DIR`, `LT_MODELS_DIR`) cho Cổng G0 và đo; không cần micro thật.
> - Trước khi dán: đã commit OAC (hợp đồng 2.0.0, roadmap v2, plan đợt 24) và CAC E-013; `git status --short` trống; đã chụp snapshot đợt 24.

## 1. Vai trò

Bạn là coding agent engine của Live Translate, làm theo **WCA**. Hợp đồng **2.0.0** (phá vỡ so với 1.3.0): một phiên có N làn; mỗi làn một ngôn ngữ nghe và các đích dịch; một làn nghe tại một thời điểm; làn tạm dừng chốt nốt câu dở; mô hình dùng chung. Phiên này làm **nền** ở `recognize_speech` và `translate_text` theo phương án **P2** đã đo ở E-013, sửa lỗi đệm số 0 của `stream_ms`, và chỉ chỉnh `translate_live` vừa đủ chạy một làn. **Việc đầu tiên là Cổng G0 (an toàn luồng CT2): chưa đạt thì dừng và báo.**

## 2. Phạm vi

Làm Việc 0-6 của `.plans/engine/session021_plan.md`. **Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`, `.venv`; **không sửa** `engine/tests/spikes/**`, chỉ đọc) và tệp **mới** `results/engine/e014a_*`. Không sửa `ui/` (U-007a chạy song song).

## 3. Đọc trước khi viết

`CLAUDE.md` (2, 4, 5, 6); plan; hợp đồng 2.0.0 (changelog 2.0.0; luật "Nhiều làn trong một phiên" và "Thứ tự và định danh"; các kiểu `lane_*`, `translation_target`; `recognize_speech.set_lane_gate`, `translate_text.translate_sentence`); `results/engine/e013_report.md`; skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`). **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Quyết định đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Gốc `stream_ms` theo từng lần chạy, nhưng đầu ra vẫn là vị trí trong dòng của phiên.
2. Làn tạm dừng phải **chốt nốt câu dở**, không rơi chunk, không `audio_dropped`.
3. Không nạp bản sao thừa mô hình; không còn khóa toàn dịch vụ làm hai làn chạy tuần tự.
4. Trung gian tiếng Anh dùng chung giữa các đích của một câu.
5. `segment_id` toàn phiên do translate_live cấp.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không thêm thư viện, không `pip install` ngoài venv engine (quy ước 16). Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test hay nới ngưỡng cho qua.

**Từ sự cố các phiên trước:** (a) không tiến trình nền ngoài repo; máy chủ thử dừng **đúng PID**; (b) **cấm `taskkill /IM <tên>`** (phiên ui chạy song song); (c) không tệp/thư mục tạm ngoài repo; (d) đo hiệu năng lúc máy yên, cửa sổ chạy ở phía trước.

## 7. Bàn giao

Khối checkpoint ở mỗi tệp sửa: `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E014a`.

## 8. Báo cáo cuối phiên

Vào `results/engine/e014a_report.md` và dán cho Orchestrator: kết luận một dòng; **kết quả G0** (đạt/dừng, số liệu); pytest mốc đầu và ×3 cuối (kèm danh sách test đỏ hợp đồng đã dự báo); bảng phép cắn (a)-(j); số đo 50 lần đổi cổng (RAM, p95); e2e (hoặc "chưa kiểm"); và

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave24.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
