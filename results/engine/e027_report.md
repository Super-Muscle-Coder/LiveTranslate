# E-027: ghép câu theo nghĩa trong `recognize_speech` (v5, A2, phiên chính)

Phiên 037, wave 72, làn E-027, 22/11/2026. Hợp đồng 2.6.0 (không sửa). Máy: Windows 11, Python 3.11, venv `engine\.venv`, CPU.
Phạm vi ghi: `engine/**` và `results/engine/e027_*`. Không `git add/commit/push`, không `git worktree`, không ghi đè log (mọi log có dấu thời gian hoặc số lần chạy).
Không đo cổng A2 (việc của B-019). Không đọc `v5test-*`.

## 1. Hai điểm còn lại từ E-026

| Việc | Kết quả |
|---|---|
| `engine/requirements-nodeps.txt` | Tạo, chứa `tokenizers==0.23.3`; bỏ dòng này khỏi `requirements.txt`. Cài lại đúng quy ước 16 (`requirements.txt`, rồi `requirements-nodeps.txt --no-deps`). Kiểm venv: `torch` và `huggingface_hub` **không có**; `tokenizers` và `onnxruntime` có. |
| Detail của `pack_load_failed` | Đúng định dạng đã làm rõ: `<pack_id>@<version>;attempt=<n>/<m>;<Loại lỗi>: <thông điệp>`, cắt ở `load_detail_max_chars` (200, `recognize_speech/configs.toml`; `translate_text` đã có hằng này). `translate_text`: n/m là lần thử và tổng số lần thử; `recognize_speech` không thử lại nên luôn `attempt=1/1`. Test: `test_punct_pack.py` (định dạng, cắt 200), `test_translate_text_load_errors.py` (1/2, 2/2, 1/1). |

## 2. Thiết kế đã cài

### 2.1 Lớp và hàm

| Nơi | Thành phần | Vai trò |
|---|---|---|
| `entities.py` | `ledger_words(text)` | Chữ ASR -> từ của sổ: bỏ dấu câu và chữ hoa, `-` `/` tách từ, **không rẽ nhánh ngôn ngữ** (cùng quy tắc `norm_words` của S-024) |
| | `PunctResult`, `AssemblyParams`, `LedgerWord`, `Commit` | Kết quả một lần chạy mô hình (dấu, p_end, kiểu chữ, dấu kết câu tốt nhất cho mỗi từ); K, θ, `Y_max`, N, W; từ trong sổ (kèm đoạn ASR sinh ra nó); một câu chốt |
| | `SentenceAssembler` | Sổ từ của một làn + bốn quy tắc. API: `add_partial`, `add_final`, `advance`, `flush`, `known`. Thuần: không đồng hồ, không mô hình thật, mô hình được tiêm (`predict`), thời gian là ms trên đồng hồ dòng |
| | `render_sentence`, `interpolate_position` | Ghép chữ có dấu/hoa; ước lượng mốc từ theo số ký tự |
| | `RecognizeSpeechConfig` | Thêm `assembly_*` và `load_detail_max_chars` (kiểm miền giá trị) |
| `adapters.py` | `OnnxPunctuator.predict(words)` | onnxruntime + tokenizers: nhãn `<dấu>\|<kiểu chữ>` của token cuối từ; xác suất kết câu = tổng softmax của các nhãn `. ? !`; đọc `config.json` của gói (id2label, cls/sep) |
| `services.py` | `_GuardedPunct` | Một khóa cho mỗi mô hình dấu câu dùng chung mọi làn |
| | `_Run` (thêm) | `_predict_punct` (chạy mô hình + ghi `punct_applied`), `_assembled_partial`, `_assembled_final`, `_assembly_flush`, `_emit_commits`, `_emit_sentence_final`, `_emit_sentence_partial`, `_word_position` |
| | `_Open` | Thêm khóa đoạn ASR, độ dài các từ, mẫu cuối mà chữ mới nhất phủ |
| | `_Sentence` | Câu đang mở: `segment_id`, đầu câu đã báo, `update_index`, chữ hiển thị trước |

### 2.2 Luồng dữ liệu (khi `punct_pack` khác null)

```
chữ tạm (mỗi lần giải mã)  ─ stable_prefix_length(chữ tạm trước, chữ tạm này) ─▶ từ ổn định ─ ledger_words ─▶ add_partial ─┐
đoạn ASR chốt (VAD / cắt cưỡng bức / xả) ─ giải mã ─ ledger_words ─▶ add_final (thay từ của đoạn theo chỉ số) ───────────────┤
                                                                                                                         ▼
   SentenceAssembler: chạy mô hình trên W từ cuối ─▶ quy tắc 1 (nghĩa, K) ─▶ quy tắc 3 (độ dài, N) ─▶ danh sách Commit
   VAD báo hết tiếng: hẹn phép kiểm lặng (ngay) và Y_max (từ cuối âm thanh có tiếng + 3000 ms, theo đồng hồ dòng, kiểm mỗi khối)
   đóng làn / end_recognition / _flush: flush ─▶ quy tắc 4
                                                                                                                         ▼
   _emit_sentence_final: final_segment (id của câu, chữ có dấu/hoa, mốc ước lượng, forced_cut) + sentence_committed + final_emitted
   _emit_sentence_partial: partial_segment (từ trong sổ chưa chốt + đuôi chưa ổn định của đoạn ASR đang mở; hoa chữ đầu, không dấu) + partial_emitted (+ partial_revised)
```

Không có `final_segment` cho đoạn ASR; chỉ có cho câu. Khung ra giữ nguyên hình dạng.

### 2.3 Bốn quy tắc (đúng S-024b)

1. **Nghĩa:** một từ đã có ít nhất K từ phía sau trong cửa sổ, mang `. ? !` -> chốt từ đầu sổ tới từ đó (lặp cho mọi dấu như vậy, theo thứ tự). `reason=model`.
2. **Lặng có mô hình xác nhận:** khi VAD báo hết tiếng (đoạn ASR dứt bằng VAD, không phải cắt cưỡng bức), chạy mô hình trên cuối sổ; p_end của từ cuối ≥ θ -> chốt hết ngay và đặt dấu kết câu tốt nhất của mô hình nếu argmax chưa là dấu kết câu. Không thì đợi từ mới; từ mới huỷ phép kiểm và hẹn `Y_max`; quá `Y_max` kể từ cuối âm thanh có tiếng mà không có từ mới -> chốt hết (không ép dấu). `reason=pause`.
3. **Độ dài:** sổ vượt N từ -> cắt ở dấu `, . ? !` đã ổn định gần cuối nhất; không có thì ở từ đã ổn định cuối cùng và `forced_cut=true`. `reason=cap`.
4. **Xả:** đóng cổng làn (`_settle`), `end_recognition`, `_flush` -> chốt hết sổ. `reason=flush`. Trong `_settle` mốc câu không vượt âm thanh thật (E-016).

### 2.4 `segment_id`, `update_index`, `stable_prefix_chars` khi một câu kéo dài qua nhiều đoạn ASR

- Mỗi **câu** nhận một `segment_id` từ bộ đếm sẵn có của phiên (`next_segment_id`) ở **lần chữ tạm đầu tiên của câu**, giữ qua mọi đoạn ASR của câu; câu chốt dùng đúng id đó. Câu chưa từng hiện chữ tạm (gói `final_only`, chữ tạm tắt) nhận id lúc chốt. Sau mỗi lần chốt, phần còn lại của sổ mở **câu mới (id mới)** ngay trong cùng bước, nên ui thấy dòng cũ chốt và dòng mới hiện cùng lúc.
- `update_index` đếm **liên tục trong đời câu** (1, 2, 3, ...), không đặt lại khi sang đoạn ASR mới.
- `stable_prefix_chars` = `stable_prefix_length` của **hai chữ hiển thị liên tiếp của câu** (cùng hàm R7 của chữ tạm hôm nay). Chữ hiển thị = từ trong sổ chưa chốt + đuôi chưa ổn định của đoạn ASR đang mở; phần sổ đã ổn định ở đầu nên luôn nằm trong tiền tố chung.
- Không phải đổi kiểu `partial_segment` hay `final_segment`: không chạm điều kiện "dừng và báo".

### 2.5 Điểm chọn thêm (ngoài chữ của plan, để Orchestrator biết)

- **Mốc thời gian câu là ƯỚC LƯỢNG**, nội suy theo số ký tự trong đoạn ASR (độ lệch chưa đo so với đáp án). Đầu câu giữ đúng giá trị đã báo ở chữ tạm đầu tiên (dòng không nhảy chỗ), không lùi trước cuối câu trước; cuối câu không nhỏ hơn đầu.
- **Chữ cái đầu câu luôn hoa**, các từ khác theo kiểu chữ của mô hình (`Cap` / `UPPER` / `lower`). Từ nằm ngoài cửa sổ W (khi sổ > W) không có dấu và là chữ thường.
- **Dấu kết câu chỉ được ép** ở phép kiểm lặng đã xác nhận (p_end ≥ θ) mà argmax chưa là dấu kết câu: dùng dấu `. ? !` có xác suất lớn nhất. `Y_max`, xả và độ dài giữ nguyên dấu mô hình đặt (có thể không có).
- **`final_emitted` của câu** vẫn được ghi (bench nối bằng `segment_id`): `value_ms` = từ từ cuối tới lúc chốt, `detail` = `decode_ms=<tổng thời gian giải mã ASR kể từ câu trước>;lane=<n>` (đúng khuôn `decode_ms_pattern`).
- **Nhớ kết quả mô hình:** phép kiểm lặng và xả dùng lại kết quả của lần chạy trên đúng cửa sổ đó (không gọi lại khi không có từ mới). Sau một lần chốt cửa sổ ngắn lại thì chạy lại (đúng như mô phỏng).
- **Không làm** (ghi vì E-025 có nêu): cộng thời gian chạy mô hình vào `next_due` của chữ tạm; biến thể A' (luồng riêng cho mô hình). p95 `punct_applied` 46 ms trong phiên thật cho thấy chưa cần; B-019 sẽ đo cổng G9.

## 3. Tham số (`recognize_speech/configs.toml`, không ghi cứng trong mã)

| Khóa | Giá trị | Ý nghĩa |
|---|---|---|
| `assembly_min_lookahead_words` | 2 | K |
| `assembly_pause_confirm_prob` | 0,7 | θ |
| `assembly_pause_max_ms` | 3000 | `Y_max` |
| `assembly_max_ledger_words` | 60 | N |
| `assembly_window_words` | 64 | W |
| `load_detail_max_chars` | 200 | cắt detail của `pack_load_failed` |

Nguồn chữ: S (chữ tạm đã ổn định cộng câu ASR đã chốt). Một `segment_id` mỗi câu. Sự kiện mới: `commit.sentence_committed` (`reason=<model|pause|cap|flush>;words=;segments=;lookahead=;mark=`), `commit.punct_applied` (`lane=<n>`, `value_ms`, `count` = số từ trong cửa sổ).

## 4. Test

### 4.1 Cờ tắt = 4.0.x

`tests/recognize_speech/test_flag_off_equivalence.py` (6 test) + `golden_flag_off.json`. Golden sinh bằng `capture_flag_off_golden.py` **trên cây 4.0.x** (`git archive HEAD engine`, tức commit `edab807` trước mọi sửa của E-027), 5 kịch bản đầu vào giả (hai lời có chữ tạm và log_text, nói liền 20 s có cắt cưỡng bức, gói `final_only`, `end` giữa đoạn, ba lời không chữ tạm). Test chạy lại cùng kịch bản trên mã hiện tại với `punct_pack = null` và so **từng khung** `partial_segment`/`final_segment`, **từng sự kiện nhật ký** (mọi trường), và danh sách lỗi: trùng khớp. Ngoài golden, toàn bộ test cũ của `recognize_speech` giữ nguyên xanh.

### 4.2 Test mới

| Tệp | Số test | Nội dung |
|---|---|---|
| `test_assembler.py` | 29 | Sổ từ thuần, mô hình giả tất định: bốn quy tắc, sổ rỗng, câu một từ, nhiều dấu liên tiếp, dấu không phải kết câu, θ bao gồm biên, Y_max, từ mới huỷ phép kiểm, xả giữa câu, xả huỷ hẹn, thay từ chữ chốt theo chỉ số, cửa sổ W, mốc nội suy, `ledger_words` đa ngôn ngữ |
| `test_sentence_assembly.py` | 24 | Qua `RecognizeSpeechRouter` với VAD, nhận dạng, dấu câu giả: một câu qua hai đoạn ASR giữ một `segment_id`, `update_index` liên tục, `stable_prefix_chars`, câu mới mở ngay sau lần chốt, mốc không chồng nhau, kiểm lặng được xác nhận/không, Y_max theo đồng hồ dòng, từ mới huỷ Y_max, xả khi `end` và khi đóng làn, mốc không vượt âm thanh thật, cắt theo độ dài (có/không dấu), dấu và chữ hoa ASR không vào sổ, cùng quy tắc cho vi/ru/en, `final_only`, `log_text`, định dạng sự kiện, không chạy lại mô hình trên cửa sổ trùng, lỗi mô hình dấu câu |
| `test_assembler_vs_simulation.py` | 3 (`-m models`) | Mục 5 |
| `tests/e2e/test_replay_sentence_assembly.py` | 2 (`-m e2e`) | Mục 6 |
| `test_punct_pack.py` / `test_translate_text_load_errors.py` | sửa + thêm | Định dạng `pack_load_failed`; bỏ test "đầu ra không đổi khi có punct_pack" (hết đúng từ E-027, thay bằng golden cờ tắt) |

### 4.3 Phép cắn (sửa tạm một dòng, chạy `test_assembler.py` + `test_sentence_assembly.py` với `-x`, khôi phục; script `bite.py` của phiên)

Plan đòi ít nhất 4; làm 13, **đều bị test bắt**:

| # | Phép cắn | Test đỏ đầu tiên |
|---|---|---|
| M1 | tin ngay từ cuối, không cần K | `test_meaning_rule_waits_for_k_words_after_the_mark` |
| M2 | bỏ điều kiện θ | `test_pause_below_theta_waits_then_ymax_commits_everything` |
| M3a | không xả khi đóng làn | `test_closing_the_lane_gate_flushes_the_open_sentence` |
| M3b | không xả khi kết thúc/`_flush` | `test_pause_without_confirmation_waits_and_end_flushes_before_ymax` |
| M4 | quên bỏ dấu ASR trước khi vào sổ | `test_ledger_words_strip_marks_and_case` |
| M5 | từ mới không huỷ phép kiểm lặng | `test_a_new_word_cancels_the_pause_check_and_the_ymax_timer` |
| M6 | không kẹp `end` vào `_real_end` | `test_a_flushed_sentence_never_ends_after_the_real_audio` |
| M7 | `forced_cut` luôn false | `test_length_rule_without_any_mark_...` |
| M8 | dùng kết quả mô hình cũ khi cửa sổ đổi | `test_meaning_rule_waits_for_k_words_after_the_mark` |
| M9 | không lùi chỉ số cửa sổ sau mỗi lần chốt | `test_consecutive_marks_give_one_commit_each_in_order` |
| M10 | mỗi đoạn ASR một `segment_id` | `test_sentence_spans_two_asr_segments_with_one_segment_id_and_one_final` |
| M11 | `stable_prefix_chars` luôn 0 | `test_update_index_counts_continuously_...` |
| M12 | không thêm dấu kết câu khi mô hình xác nhận | `test_pause_confirmed_by_model_commits_everything_immediately` |

Lần chạy đầu M6 (kẹp ở `_emit_sentence_final`) **sống sót**: đó là kẹp thừa (đoạn ASR đã bị kẹp ở `_assembled_final`). Đã bỏ phần thừa, chuyển phép cắn sang chỗ kẹp thật; lần chạy lại đỏ.

## 5. Đối chiếu với mô phỏng S-024b

`test_assembler_vs_simulation.py`: cùng dữ liệu đầu vào (dòng thời gian nhật ký B-015 `-v3` qua `s024_data.load_set`, chỉ bộ `v5dev-*`), nguồn chữ S, K = 2, θ = 0,7, `Y_max` = 3000, N = 60, W = 64, **cùng một hàm mô hình** (mô hình dấu câu thật của engine) cho hai bên. Bên mô phỏng là `simulate_b` của `scripts/punct_survey/s024b_sim.py` (không sửa); bên engine chạy cùng dòng sự kiện qua `SentenceAssembler`.

| Clip | Ranh giới mô phỏng | Ranh giới engine | Khác nhau | Độ lệch thời điểm chốt |
|---|---|---|---|---|
| vi `vi-dev-001` (274 từ, 23 đoạn ASR) | 14 | 14 | 0 | 0 ms |
| en clip đầu (`en`, 9 ranh giới) | 9 | 9 | 0 | 0 ms |

So từng ranh giới theo (chỉ số từ cuối, số từ, lý do, thời điểm chốt): **trùng hoàn toàn, độ lệch 0**. Không có lệch do quy đổi thời điểm vì hai bên dùng chung dòng thời gian đã quy đổi sẵn của S-024. Test thứ ba: `OnnxPunctuator.predict` khớp `HorizonProbRunner.predict_marks_p` của mô phỏng trên bốn cửa sổ (dấu giống hệt, p_end sai khác tối đa 1e-6).
**Giới hạn (ghi rõ):** đối chiếu này kiểm **logic quy tắc và adapter**, không kiểm đường thời gian thật của `_Run` (đồng hồ dòng, VAD thật). Đường đó được kiểm bằng test dịch vụ (mục 4.2) và phiên thật (mục 6).

## 6. `engine replay` thật (gói thật, onnxruntime thật)

`tests/e2e/test_replay_sentence_assembly.py`: clip dev `v5dev-vi-longform-v3/audio/vi-dev-001.wav` (88 s, thời gian thực), hướng vi -> en (gói `vad-silero`, `asr-vi-zipformer`, `mt-envit5` của `packs_release_v4`, `punct-horizon-small` của `packs_v5`), `LT_SENTENCE_ASSEMBLY=0` rồi `=1`, `log_text` bật. Log chạy đầu: `results/engine/e027_replay_run1.log` (chạy đầu thất bại ở dòng **in** mẫu câu vì mã hóa console cp1258, sau mọi `assert`; đã sửa bằng `ascii(...)`, chạy lại, mục 7).

| | Cờ tắt | Cờ bật |
|---|---|---|
| Câu chốt | 24 (đoạn ASR) | **14** (câu) |
| `sentence_committed` | 0 | 14 (`pause` 10, `model` 4) |
| Từ mỗi câu | không đo | trung vị 17 (10-42) |
| `punct_applied` | 0 | 118 lần; p50 16 ms, p95 46 ms |
| `final_segment_count` = `translated_segment_count` | 24 = 24 | 14 = 14 |
| `chunks_dropped`, `error_code` | 0, null | 0, null |

Câu mẫu (cờ bật): "Nền ẩm thực của Maak cũng giống như những khu vực tương tự trong vùng địa Trung Hải, chủ yếu bao gồm bánh mì, rau củ và thịt, nhất là thịt heo và dầu ô liu được sử dụng rộng rãi." Đây là kiểm chức năng trên **một clip**, không phải số đo cổng (G1-G10 là việc của B-019; `punct_applied` đo ở máy yên một lượt, không ghim lõi, không giới hạn nhân).

## 7. Kiểm thử toàn bộ

Sáu thư mục (`recognize_speech`, `translate_live`, `translate_text`, `contract`, `manage_packs`, `main`) với `LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5`, `LT_MODELS_DIR=E:\LiveTranslate_models`, ba lần liên tiếp: **1236 passed, 8 skipped, 0 failed** mỗi lần (1022 s, 980 s, 987 s). Log: `results/engine/e027_pytest_20261122_123912_run{1,2,3}.log` và `..._summary.log`. 8 skip trùng số của E-026 (không do E-027).
Bài replay thật chạy lại sau khi sửa lỗi in: **2 passed** (189 s), cùng số liệu mục 6 (p95 `punct_applied` 47 ms); log `results/engine/e027_replay_run2.log`.
Chưa chạy toàn bộ `engine/tests` (các thư mục khác không bị chạm; chủ dự án chạy khi cần).

## 8. Chưa kiểm

- Số đo cổng A2 (G1-G10): việc của B-019. Mọi số ở mục 6 là kiểm chức năng một clip một lượt, không phải số đo.
- Phiên **nhiều làn** với gói punct thật (khóa `_GuardedPunct` giữa các làn chỉ kiểm bằng mô hình giả); RAM đỉnh ba làn; thời gian chạy mô hình khi engine bị đẩy sang lõi E (nợ D-7).
- Ngôn ngữ en, ru, en-l2vi với engine thật: chỉ có vi chạy thật; en chỉ qua mô phỏng; ru, en-l2vi chưa chạy.
- Độ chính xác của mốc thời gian nội suy so với mốc đáp án; độ trễ chốt câu thật (G4, G5) và F1 ranh giới (G1-G3).
- Hai `onnxruntime.dll` trong bản dựng PyInstaller (đóng gói); gói punct trong bộ cài (chưa có phiên đóng gói nào mang nó).
- Chất lượng dịch câu dài 10-42 từ (G7) và nhấp nháy `flicker_ratio` (G8): chưa đo; ui chưa kiểm dòng phụ đề 40-60 từ.
- Nhánh `dừng và báo`: không chạm. Giữ một `segment_id` qua nhiều đoạn ASR **không** đòi đổi kiểu `partial_segment`/`final_segment`; đường cờ tắt giữ y hệt 4.0.x (mục 4.1).
