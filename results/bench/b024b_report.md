# B-024b: report (28/11/2026)

Sửa `_punctuation` (score_longform) trả `None` khi đáp án hoặc ASR không có dấu câu, đúng data_schema dòng 526. Chỉ ghi `bench/**` và `results/bench/b024b_*`. Không git add/commit/push.

## 1. Diff mã
```diff
diff --git a/bench/workflows/score_longform/services.py b/bench/workflows/score_longform/services.py
index 1ec56ed..1549787 100644
--- a/bench/workflows/score_longform/services.py
+++ b/bench/workflows/score_longform/services.py
@@ -3,6 +3,6 @@
 # clause: clause_c_bench
 # component: services
-# last_updated_by: coding-agent@2026-11-27#B-024
-# last_updated_at: 2026-11-27T14:30:00+07:00
+# last_updated_by: coding-agent@2026-11-28#B-024b
+# last_updated_at: 2026-11-28T09:00:00+07:00
 #
 # EXPERIENCES:
@@ -26,11 +26,12 @@
 #       1,5 s là tham số của lệnh chấm lấy từ plan, không phải ngưỡng sản phẩm. B-022 và B-022b dùng lệnh này với tham số như B-015v3 trên
 #       bộ tiếng Đức, cờ ghép câu tắt/bật; `replay_order` chỉ có một direction mỗi lượt nên B-022 là de-vi, B-022b là de-en.
+#   - id: score_longform-EXP-005
+#     content: >
+#       B-024b (28/11/2026) sửa `_punctuation` theo data_schema 2.4.0 (làm rõ 21/11; trước là UP-001 của B-024): trả None khi chữ chốt của
+#       ASR HOẶC đáp án (ghép reference_text) không có dấu nào thuộc punctuation_marks. Đổi kết quả ở đúng một trường hợp: đáp án không dấu
+#       + ASR có dấu (bộ en-l2vi), từ danh sách F1 0 sang null; ba trường hợp còn lại giữ nguyên. Có ba test và phép cắn (bỏ nhánh mới thì
+#       test đáp án-không-dấu đỏ). Số cũ en-l2vi của B-015, B-015v3, B-019, B-019b không sửa; không khóa v5 nào dùng F1 dấu câu này.
 #
 # UNSOLVED_PROBLEMS:
-#   - id: score_longform-UP-001
-#     content: >
-#       Hợp đồng data_schema 2.4.0 (làm rõ 21/11/2026) nói `punctuation` là null cả khi reference_text của đáp án không có dấu câu; mã
-#       `_punctuation` chỉ trả None khi chữ chốt của ASR không có dấu nào. Bộ en-l2vi (đáp án không dấu) vì vậy vẫn nhận danh sách điểm 0.
-#       Chưa sửa: đổi hành vi, cần Orchestrator quyết (phát hiện khi viết khối này, B-024; chưa có test và phép đo xác nhận).
 #   - id: score_longform-UP-002
 #     content: >
@@ -66,5 +67,5 @@
 #   - content: >
 #       Khối này viết ở B-024 (dọn nợ D6) chỉ từ các báo cáo B-015, B-022, B-022b, không chạy lại phép đo. B-015v3 (bộ -v3) không dùng
-#       làm nguồn. Mã không đổi ở B-024. F1 ranh giới và F1 dấu câu của B-022 là mức thời gian +-500 ms, không phải F1 mức chữ.
+#       làm nguồn. Mã không đổi ở B-024 (B-024b sửa `_punctuation`, EXP-005). F1 ranh giới và F1 dấu câu của B-022 là mức thời gian +-500 ms, không phải F1 mức chữ.
 # ===WCA-CHECKPOINT-END===
 
@@ -325,4 +326,5 @@ class ScoreLongformService:
         totals = {m: Counts() for m in marks}
         any_mark = False
+        any_reference_mark = False
         for cs in clips:
             hypothesis = " ".join(s.text for s in cs.segments)
@@ -330,7 +332,10 @@ class ScoreLongformService:
                 any_mark = True
             reference = " ".join(u.reference_text for u in cs.clip.utterances)
+            if any(ch in marks for ch in reference):
+                any_reference_mark = True
             for m, counts in punctuation_counts(reference, hypothesis, marks).items():
                 totals[m].add(counts)
-        if not any_mark:
+        # Hợp đồng data_schema (làm rõ 21/11): null khi chữ chốt của ASR HOẶC đáp án không có dấu câu.
+        if not any_mark or not any_reference_mark:
             return None
         return [{"mark": m, "score": prf(totals[m])} for m in marks]
```

## 2. Test và phép cắn
Ba test mới ở `bench/tests/score_longform/test_sl_flow.py` (thêm tham số `texts` cho `answer_key`):
- `test_punctuation_is_a_list_when_both_reference_and_asr_have_marks` — danh sách, F1 = 1 cả bốn dấu;
- `test_punctuation_is_null_when_reference_has_marks_but_asr_has_none` — null (như cũ);
- `test_punctuation_is_null_when_reference_has_no_marks_even_if_asr_has_them` — null (trường hợp mới).

Phép cắn: đổi tạm `if not any_mark or not any_reference_mark:` thành `if not any_mark:`. Kết quả (`results/bench/b024b_bite.txt`): **1 failed, 28 passed**, đỏ đúng test thứ ba. Đã trả mã lại (grep xác nhận nhánh mới có mặt). Có mã sửa: 29 passed.

## 3. Báo cáo cũ bị ảnh hưởng (chỉ báo cáo, không sửa)
Quét `longform_score.json` của en-l2vi: cả 5 đều có `punctuation` là danh sách F1 0,0 x4; với mã mới sẽ là `null`:
- results/bench/b015_scores/en-l2vi/b015-en-l2vi-r0-20261121t024506/ và .../b015-en-l2vi-r1-20261121t032820/
- results/bench/b015v3_scores/en-l2vi/b015v3-en-l2vi-r0-20261121t093239/
- results/bench/b019_scores/en-l2vi_on/b019-en-l2vi_on-r0-20261123t035708/
- results/bench/b019b_scores/en-l2vi_on/b019b-en-l2vi_on-r0-20261123t141947/
Báo cáo văn bản nhắc F1 dấu câu: b015_report.md, b015v3_report.md (cùng các b015*_tables/scores_en-l2vi.json, b019*_scores_en-l2vi_on.json là bản tổng hợp của các tệp trên). b020_report.md, b022/b022b không bị ảnh hưởng (bộ có đáp án dấu, de/vi/ru).

**Không khóa nào dùng F1 dấu câu của en-l2vi.** lock_a2_v5.md: G1-G3 là F1 ranh giới mức chữ (mã S-024), F1 mức thời gian của longform-score chỉ để tham khảo; G9 là thời gian chạy. lock_de_v5.md: D1-D5 là F1 mức chữ, kỹ thuật. Không cần dừng.

## 4. Kiểm cuối x3 (LT_PACKS_DIR không đặt)
```
lần 1: 909 passed, 8 skipped in 121.83s (0:02:01)
lần 2: 909 passed, 8 skipped in 134.74s (0:02:14)
lần 3: 909 passed, 8 skipped in 113.44s (0:01:53)

2026-11-28 09:24:51.919723800 results/bench/b024b_bite.txt
2026-11-28 09:27:27.101035900 results/bench/b024b_tests_1.txt
2026-11-28 09:29:43.217413700 results/bench/b024b_tests_2.txt
2026-11-28 09:31:38.124949600 results/bench/b024b_tests_3.txt
```
Kỳ vọng 906 + 3 = 909 passed, 8 skipped: đạt cả ba lần.

## 5. Checkpoint
Khối D6 ở đầu `bench/workflows/score_longform/services.py`: UP-001 chuyển sang EXPERIENCES thành EXP-005 (mã B-024b, nêu trường hợp đổi: đáp án không dấu + ASR có dấu, danh sách F1 0 -> null), cập nhật last_updated, NOTES.
