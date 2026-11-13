# v3 thresholds (internal text gate, advanced tier, final gate)

Status: **Lock A LOCKED 11/11/2026, amended same day (A6/A7, owner decision on scope)** (approved by the owner, Trương Gia Nghi). Lock B: **LOCKED 13/11/2026** (section "Khóa B" below, Vietnamese, owner request). Sequence: `implementation_plan.md` section 1b. No loosening after a lock (`v3_scope` section 3). The SHA-256 of this file at lock time is recorded in the OAC commit of the lock.

## Lock A — text gate on the development set (applies to every translation-side variant: glossary, H1, H4, H2)

A variant passes the internal gate only if all rows hold:

| # | Rule |
|---|---|
| A1 | Comparison: variant and v2 on the **same blind sheet**, same sentences, graded by the owner (gate grader). The Orchestrator grades independently as second opinion. |
| A2 | Non-inferiority, Nghia: variant mean >= v2 mean − 0.10, **in each direction** (vi→en and en→vi separately). |
| A3 | Non-inferiority, Tu nhien khi noi: variant mean >= v2 mean − 0.10, in each direction. |
| A4 | Superiority: on Nghia **or** Tu nhien, pooled over both directions, variant mean − v2 mean >= +0.25 **and** one-sided sign test on per-sentence paired differences (ties dropped) p < 0.05. |
| A5 | Automatic metrics must agree in direction: COMET of the variant not lower than v2 by more than 0.005 in either direction. |
| A6 | Latency (any variant, base or replacement model): translate_ms p95 <= 1000 ms on the owner's machine (i5-12450HX, 8 cores / 12 threads, 32 GB), CPU only, first sentence excluded, thread count recorded. **Amended 11/11/2026 by the owner**: project is non-commercial research; ordinary 4-6 core machines are no longer a target. Original A6 (<= 300 ms, base pack) and A7 (advanced tier <= 1000 ms on 8-core 16 GB) superseded. |
| A7 | Memory: peak working set of the whole engine (ASR + MT) <= 12 GB on the owner's machine; reported with every result. |
| A8 | Report-only (never decide): Thuat ngu, Ngu canh, chrF++, terms-correct counts. |

Rationale: 0.25 equals the tie band of `v3_blind_sheet.py decode`; 0.10 is below the inter-grader difference observed on the M1 sheet (~0.15). Absolute levels moved by up to 0.5 between two passes of one grader (`m1_text_grading_v2.md`), so all rules are paired differences against v2.

Final v3 gate (S5, test set used once): the same rules A2-A5 applied to v3 vs v2 on the test set, graded blind by both graders; C2 roles as in `implementation_plan.md` 1b.

## Core selection rule (locked 11/11/2026, before any candidate number exists)
Applies to the screening session S-013 (automatic metrics on the development set, `eval_sentences.jsonl`, both directions).

| # | Rule |
|---|---|
| S1 | Eligible only if, at the chosen decoding config and thread count (2 or 4 threads, recorded), translate_ms p95 <= 1000 ms (A6) and MT-only peak RAM (working set) <= 8 GB, so that ASR + MT stays within A7. |
| S2 | Eligible candidates must beat v2 (envit5 greedy, `m1_text_results_v2.md`) by COMET >= +0.010 **in each direction**; otherwise no core change in v3 (keep envit5, go straight to reinforcement). |
| S3 | Knee rule: among candidates passing S1-S2, pick the **smallest** (parameters, then disk) whose mean COMET over both directions is within 0.005 of the best eligible candidate. |
| S4 | Decoding config per model: beam 4 only if it still meets S1 and adds >= +0.003 mean COMET over greedy; else greedy. Two threads preferred; four threads only if needed for S1. |
| S5 | The selected core goes to blind grading against v2 under Lock A (A1-A7). Only a Lock A pass changes the core. chrF++ and terms are reported, not used to select. |

## Lock B — full pipeline (after K-audio)
Superseded 13/11/2026 by section "Khóa B" at the end of this file.

## Disclosed before locking
- 10/11/2026: NLLB-200-distilled-600M numbers on the draft script (comparison system, not a variant).
- 10-11/11/2026: envit5 v2 numbers (M1-text, `m1_text_results_v2.md`) and the blind grading of v2 / NLLB / Google (`m1_text_grading_v2.md`). No number of any improvement variant had been seen when Lock A was set.
- Before Lock B (13/11/2026): dev-set numbers of v3c (text-eval, blind sheet 2: A4 fails on dev) and M1-audio of the v3 engine (`m1_audio_results.md`) had been seen. No number of the test set had been seen (test set frozen by hash, never run).

## Khóa B — ngưỡng phần âm thanh cho S5 (KHÓA 13/11/2026, chủ dự án Trương Gia Nghi duyệt)

### Bối cảnh
Khóa A (`thresholds.md`) quyết chất lượng dịch và vẫn là luật quyết định ở S5. v3 chỉ thay phía dịch: envit5 + hậu xử lý E-020 + tệp glossary `E:\LiveTranslate_work\engine_data_v3\glossary.json` (giữ nguyên từ lúc đo bộ phát triển, không thêm mục riêng cho bộ kiểm tra). Nhận dạng, VAD và tách đoạn giống hệt v2. Vì vậy Khóa B chỉ **canh chuỗi xử lý không hỏng**, không chấm chất lượng nhận dạng. Mốc so: `m1_audio_results.md` (bộ phát triển, engine v3, 12/11).

### Quy trình S5 (bộ kiểm tra, dùng một lần)
1. **Phần chữ (quyết định):** `text-eval` + `text-score` của v2 và v3 trên các câu bộ kiểm tra; một phiếu chấm mù (v2, v3, NLLB-600M beam 4), toàn bộ câu, khoảng 10 % câu lặp ẩn; chủ dự án chấm (điểm cổng), Orchestrator chấm ý kiến thứ hai; áp Khóa A A2–A5 theo `thresholds.md` (gồm A4, không nới).
2. **Phần âm thanh (canh hỏng):** `bench run` engine v3 trên `v3test-t5`, `v3test-t6`, hai chiều, `repeat_count = 4`, bỏ lần lặp 0, cùng cấu hình M1-audio (asr 1 / mt 2 / partials bật), máy yên; tổng hợp bằng `summarize`.

### Luật Khóa B (phần âm thanh)
| # | Luật |
|---|---|
| B1 | Toàn vẹn: mọi lần chạy hoàn tất; 0 sự kiện lỗi; 0 chunk mất; 0 ký hiệu giữ chỗ hỏng (`TERM{n}` lọt ra bản dịch); báo `unassigned_segments`. Vi phạm bất kỳ = trượt. |
| B2 | Bộ nhớ: bộ nhớ đỉnh của engine ≤ 12 GB (A7). |
| B3 | Tốc độ dịch trong chuỗi: `translate_ms` p95 ≤ 1000 ms ở mọi lần chạy (A6). |
| B4 | Chỉ báo cáo (không quyết): tỷ lệ lỗi từ/ký tự của nhận dạng, COMET và chrF++ của nhận dạng→dịch, độ trễ chữ đầu tiên / chốt câu / tới bản dịch, các ngưỡng Bảng 7.2 bị vượt, độ dễ đọc, và chênh lệch so với mốc bộ phát triển. Dự kiến lỗi từ tiếng Anh vượt 12 % (một người Việt đọc): ghi là hạn chế đã biết và hướng v4. |

### Cách kết luận
- **v3 đạt S5** khi Khóa A A2–A5 đạt trên phiếu bộ kiểm tra và B1–B3 đạt.
- **A2, A3, A5 và B1–B3 đạt nhưng A4 trượt:** v3 ghi là **"không kém v2, có sửa lỗi có chọn lọc"** (thuật ngữ, dấu câu), không gọi là cải thiện rõ rệt; **vẫn được phát hành 3.0.0** như bản không làm tệ đi. *(Chủ dự án quyết 13/11/2026, trước khi có số đo bộ kiểm tra.)*
- **Bất kỳ A2, A3, A5 hay B1–B3 trượt:** không phát hành; điều tra nguyên nhân.

### Khóa
Đã khóa 13/11/2026; SHA-256 của `thresholds.md` lúc khóa ghi trong commit OAC. Không nới sau khi khóa (`v3_scope` mục 3).
