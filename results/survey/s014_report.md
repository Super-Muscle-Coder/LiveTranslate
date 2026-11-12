# S-014 report: previous-sentence context for envit5 (facts only, no screen applied)

Generated 2026-11-12T09:19:04.783859+07:00 by `scripts/context_survey/run_s014.py report`. Numbers: `s014_summary.csv`, runs: `s014_runs.jsonl`.

## Setup

- Model: `envit5_ct2_int8` (CTranslate2 int8, CPU), greedy (beam 1), 2 threads, one sentence per call, warm-up discarded.
- Context = previous sentence(s) of the same language in the same topic (sentence_id prefix `t<n>-`); none for the first of a topic.
- X1/X2: source = `<src>: ` + context + ` ` + current; decoder `target_prefix` = tokens of `<tgt>: ` + X0 translation(s) of the context; output = text generated after the forced prefix.
- Forced prefix counts inside CTranslate2 `max_decoding_length`; its length is added to the 256 budget so the current sentence has the same budget as X0.
- Scoring: `bench text-score` unchanged. Run directories: `E:\LiveTranslate_models\s014_runs`.

## Environment (from `environment.json` of the X0 run)

- CPU 12th Gen Intel(R) Core(TM) i5-12450HX, 8 physical / 12 logical cores, RAM 32475 MB, Windows-10-10.0.26300-SP0, Python 3.11.9
- Libraries: {"ctranslate2": "4.8.3", "transformers": "5.20.2", "torch": "2.14.1+cpu", "sentencepiece": "0.2.2", "huggingface_hub": "2.2.0"}

## Machine quiet check (overall CPU load sampled before each run; quiet = below 15%)

| run | cpu % before | quiet |
|---|---|---|
| envit5-x0-b1-t2-vi | 12.4 | yes |
| envit5-x0-b1-t2-en | 8.2 | yes |
| envit5-x1-b1-t2-vi | 9.2 | yes |
| envit5-x1-b1-t2-en | 11.5 | yes |
| envit5-x2-b1-t2-vi | 14.7 | yes |
| envit5-x2-b1-t2-en | 12.6 | yes |

## X0 versus engine v2 output

- vi:en: 170/170 identical (1.0000); reference `v2-vi-1-*`
- en:vi: 174/174 identical (1.0000); reference `v2-en-1-*`

## Summary table

| variant | direction | chrf_plus_plus | comet | terms_correct | terms_total | translate_ms_p50 | translate_ms_p95 | x0_vs_engine_match | empty_outputs | differs_from_x0 | cpu_busy_pct_before |
|---|---|---|---|---|---|---|---|---|---|---|---|
| x0 | vi:en | 52.861 | 0.8439 | 12 | 27 | 94.0 | 187.0 | 170/170 | 0 | 0 | 12.4 |
| x0 | en:vi | 52.159 | 0.8738 | 18 | 37 | 109.0 | 203.0 | 174/174 | 0 | 0 | 8.2 |
| x1 | vi:en | 40.486 | 0.7367 | 11 | 27 | 171.0 | 297.0 |  | 46 | 136 | 9.2 |
| x1 | en:vi | 36.489 | 0.7302 | 15 | 37 | 172.0 | 375.0 |  | 49 | 148 | 11.5 |
| x2 | vi:en | 48.084 | 0.8028 | 13 | 27 | 250.0 | 422.0 |  | 19 | 137 | 14.7 |
| x2 | en:vi | 48.891 | 0.8398 | 18 | 37 | 281.0 | 563.0 |  | 17 | 144 | 12.6 |

## Sentence pairs where X1 differs from X0 (10 per direction)

Choice rule fixed before looking: the sentences whose X1 output differs from X0, `10` positions evenly spaced over that list in file order. Not judged here.

### vi:en: 136 of 170 sentences differ

**#1** source: Hôm nay chúng ta sẽ trao đổi ba nội dung chính: tiến độ sprint, lỗi thanh toán và kế hoạch chuyển dữ liệu.
- reference: Today we'll cover three main topics: sprint progress, the payment issue, and the data migration plan.
- X0: Today we're going to talk about three things: the sprint schedule, the billing error and the data transfer plan.
- X1: Today we're going to talk about three things: the sprint timeline, payment errors, and the data transfer plan.

**#15** source: Có, kế hoạch hoàn tác đã được đưa vào tài liệu chuyển dữ liệu mà nhóm mình vừa hoàn thiện.
- reference: Yes, the rollback plan is included in the migration document the team has just completed.
- X0: Yes, the undo plan has been put into the data transfer document that our team has just completed.
- X1: Yes, the undo plan has been put into the data transfer document our team has just completed.

**#33** source: Tài khoản thử nghiệm thì chúng mình xóa bằng một tập lệnh vào sáng thứ Sáu.
- reference: We delete the test accounts with a script on Friday morning.
- X0: Test accounts we delete with a script on Friday morning.
- X1: The beta account we delete with a script on Friday morning.

**#48** source: Nhưng em xin lỗi, hiện phòng nhìn ra biển chưa dọn xong ạ.
- reference: But I'm sorry, the sea view room hasn't been cleaned yet.
- X0: But I'm sorry, the room with the view of the ocean is not ready yet.
- X1: But I'm sorry, the one with the view of the ocean isn't ready yet.

**#64** source: Dạ, em thành thật xin lỗi chị vì sự bất tiện này ạ.
- reference: I sincerely apologize for the inconvenience.
- X0: Yes, I'm really sorry for the inconvenience.
- X1: 

**#81** source: Trong trường hợp chị về trễ hơn dự kiến thì cứ gọi cho em nhé, em sẽ trao đổi với tài xế để hỗ trợ chị tốt nhất có thể.
- reference: If you happen to return later than expected, just give me a call and I'll coordinate with the driver to assist you as best as possible.
- X0: If you're late, call me, and I'll talk to the driver and I'll help you out as much as I can.
- X1: In case you're late, call me, I'll talk to the driver and give you the best support I can.

**#99** source: Lần trước tao đợi mày gần nửa tiếng ngoài cổng luôn.
- reference: Last time I waited for you outside the gate for almost half an hour.
- X0: I waited for you at the gate for half an hour last time.
- X1: Last time I waited half an hour outside the gate.

**#116** source: Chắc cuối tuần này phải làm thêm một chút.
- reference: I'll probably have to work a little extra this weekend.
- X0: I guess I'll have to do a little extra work this weekend.
- X1: I'm gonna have to work a little extra this weekend.

**#129** source: Có gì thay đổi thì báo liền.
- reference: If anything changes, let me know right away.
- X0: Let me know if anything changes.
- X1: 

**#148** source: Họ cũng thắc mắc bao lâu thì thu hồi được vốn.
- reference: They also wonder how long it takes to get their money back.
- X0: They also wondered how long it would take to recover the capital.
- X1: They also wonder how long it will take to pay back the money.

### en:vi: 148 of 174 sentences differ

**#1** source: Before we go into the payment issue, can I ask how you're testing the new release?
- reference: Trước khi bàn về lỗi thanh toán, tôi hỏi một chút: bên chị đang kiểm thử bản phát hành mới như thế nào?
- X0: Trước khi chúng ta bàn về vấn đề thanh toán, tôi có thể hỏi anh đang thử nghiệm bản phát hành mới thế nào không?
- X1: Trước khi chúng ta đi vào vấn đề thanh toán, tôi có thể hỏi cô đang thử nghiệm bản phát hành mới như thế nào?

**#18** source: If the database locks up, one person can't handle both the fix and the updates to the customers.
- reference: Nếu cơ sở dữ liệu bị khóa, một người không thể vừa sửa lỗi vừa cập nhật tình hình cho khách hàng.
- X0: Nếu cơ sở dữ liệu khóa, một người không thể xử lý cả sửa chữa và cập nhật cho khách hàng.
- X1: một người không thể xử lý cả sửa chữa và cập nhật cho khách hàng.

**#35** source: Disabling the button is a quick win, and it solves most of the problem for now.
- reference: Khóa nút là một cải thiện nhanh và giải quyết phần lớn vấn đề trước mắt.
- X0: Vô hiệu hoá nút bấm là một chiến thắng nhanh chóng, và nó giải quyết hầu hết các vấn đề hiện tại.
- X1: Vô hiệu hóa nút bấm là một chiến thắng nhanh chóng, và nó giải quyết hầu hết vấn đề hiện tại.

**#52** source: It's one large suitcase and a small backpack.
- reference: Có một vali lớn và một ba lô nhỏ.
- X0: Một va li lớn và một cái ba lô nhỏ.
- X1: Một vali to và một ba lô nhỏ.

**#68** source: The tour bus picks me up at six fifteen.
- reference: Xe tour đón tôi lúc sáu giờ mười lăm.
- X0: Xe buýt đưa tôi lên lúc 6 giờ 15.
- X1: 

**#85** source: Nothing big, just a family brunch.
- reference: Không có gì lớn đâu, chỉ là bữa brunch với gia đình.
- X0: Không có gì lớn, chỉ là bữa ăn gia đình.
- X1: 

**#100** source: I bet it's totally different now.
- reference: Tao cá giờ nó khác hoàn toàn rồi.
- X0: Tôi cá là giờ mọi chuyện đã hoàn toàn khác.
- X1: Tôi cá là giờ mọi thứ đã khác.

**#117** source: Is that okay with you?
- reference: Mày thấy được không?
- X0: Anh thấy thế có ổn không?
- X1: 

**#135** source: However, these batteries gradually lose capacity, and after roughly four thousand charge cycles they retain only about eighty percent of the original capacity.
- reference: Tuy nhiên, các loại pin này dần mất dung lượng, và sau khoảng bốn nghìn chu kỳ sạc chúng chỉ còn khoảng tám mươi phần trăm dung lượng ban đầu.
- X0: Tuy nhiên, các pin này dần dần mất công suất, và sau khoảng bốn nghìn chu kỳ sạc chúng chỉ giữ lại khoảng tám mươi phần trăm công suất ban đầu.
- X1: tuy nhiên, những cục pin này dần mất công suất, và sau khoảng 4000 chu kỳ sạc chúng chỉ giữ lại khoảng 80% công suất ban đầu.

**#158** source: Second, lithium iron phosphate batteries offer the best balance of safety, cost and lifespan today.
- reference: Thứ hai, pin lithium sắt phosphate hiện mang lại sự cân bằng tốt nhất giữa an toàn, chi phí và tuổi thọ.
- X0: Thứ hai, pin liti sắt phosphat mang lại sự cân bằng tốt nhất về an toàn, chi phí và tuổi thọ ngày nay.
- X1: Thứ hai, pin lithium sắt phốt phát mang lại sự cân bằng tốt nhất về an toàn, chi phí và tuổi thọ ngày nay.

