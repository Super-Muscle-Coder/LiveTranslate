# E-025: thiết kế A2 — tách câu theo nghĩa khi chạy trực tiếp (chỉ thiết kế, không mã sản phẩm)

Phiên 035, wave 67, làn E-025, 21/11/2026. Hợp đồng đối chiếu: 2.5.0 (không sửa). Máy đo: i5-12450HX, CPU, Windows 11, Python 3.11.9.
Phạm vi ghi: chỉ `results/engine/e025_*` và `E:\LiveTranslate_work\e025_*`. Không đặt ngưỡng: mọi số "K, Y, N" dưới đây là **điểm khởi đầu của lưới đo**, không phải ngưỡng.

Tóm tắt một dòng: **khuyến nghị phương án A** (ghép câu ngay trong `recognize_speech`, mô hình dấu câu là một gói mới `kind='punct'`, cờ bật/tắt ở cấu hình engine, mặc định tắt). Lý do chính: giữ nguyên `segment_id`, khung WebSocket, ui và các phép nối của bench; hợp đồng 2.6.0 là mở rộng thuần.

---

## 0. Việc đã làm và nguồn

Đã đọc: `CLAUDE.md`; skill WCA (`SKILL.md`, `wca_theory_compressed.md`, các tiêu đề `03`/`05`/`07`) và iWCA (phần luồng dữ liệu, qua mã `ui/src/logic/workflows/show_subtitles`); hai tệp hợp đồng 2.5.0 (các đoạn liên quan); `.plans/v5_scope.md` mục 3; `a1_results.md`, `lock_a1_v5.md`; audit B-015 `-v3`; `s022_report.md`, `s023_report.md`; mã engine của bốn workflow, `main.py`, `manage_packs`; mã ui `show_subtitles` và `manage_packs_ui` (chỉ đọc); `bench/workflows/score_run`, `score_longform` (chỉ đọc).
Không mở `v5test-*` (chỉ dùng `v5dev-{vi,en,ru}-longform-v3`). Không sửa `engine/`, `ui/`, `bench/`, hợp đồng. Không cài gì vào venv của kho.

Tệp đo kèm (tất cả trong `results/engine/`): `e025_flores_check.py/.json`, `e025_ort_bench.py` + `e025_ort_bench_*.json` (ba lượt), `e025_coload.py`. Bản gốc và hai venv tạm ở `E:\LiveTranslate_work\e025_*`.

---

## 1. Luồng hiện tại (từ âm thanh tới phụ đề)

```
mic/tệp ─ capture_audio.chunk_sink ─▶ RecognizeSpeechService.accept            recognize_speech/services.py:299
        (khối 30 ms, mỗi lần chạy = một làn có hàng đợi riêng, làn đóng cổng bỏ khối khi xử lý)
   luồng nền _Run._work (548) ─▶ _process (608) ─▶ _feed ─▶ _advance (632)
        │  VAD Silero (0,5 / min_speech 250 / min_silence 450 ms, max_speech 30 s)     configs.toml:13-17
        │  VAD thấy lặng ≥ 450 ms ─▶ pop_completed ─▶ _on_vad_complete ─▶ _close_open (670) ─▶ _commit (732)
        │  đoạn mở > max_segment_ms = 9000 ─▶ _maybe_force_cut (679): cắt ở khung năng lượng thấp nhất trong 1500 ms cuối, forced=True
        │  _maybe_partial (695): chạy lại mô hình trên đoạn đang mở, khoảng = 2 x thời gian giải mã kẹp [min,max] của tuning
        │      ─▶ normalize_text (entities.py:198) ─▶ partial_segment (text, stable_prefix_chars = stable_prefix_length, entities.py:213)
        │  _commit: giải mã đoạn VAD ─▶ normalize_text (needs_punctuation: viết hoa đầu, **thêm "." cuối**) ─▶ final_segment
        │  _settle (583): làn bị đóng cổng chốt nốt câu dở bằng 700 ms im lặng nội bộ
   partial_sink/final_sink ─▶ TranslateLiveRouter ─▶ TranslateLiveService.on_partial (561) / on_final (576)   translate_live/services.py
        on_partial ─▶ publish_item(kind=source_partial, segment_id, text, stable_prefix_chars, stream_ms=start)
        on_final   ─▶ publish_item(kind=source_final, ..., stream_ms=end) và lane.queue.put((segment_id, text, end_ms))
   _translate_loop (1103, một luồng mỗi làn) ─▶ pipe.translate_sentence ─▶ publish_item(kind=translation, cùng segment_id, language đích)
   PublishSubtitlesService._publish (publish_subtitles/services.py:335): seq toàn cục, _history, _transcript (chỉ source_final+translation),
        Subscriber.push (182; hàng đợi đầy chỉ bỏ chữ tạm) ─▶ WS /ws/subtitles ─▶ ui show_subtitles
   ui: dòng khóa = session_id:segment_id; source_partial thay chữ tạm; source_final khóa dòng; translation gắn theo segment_id;
       dòng xếp theo thời điểm câu BẮT ĐẦU (startMs, segment_id), không theo thứ tự đến.
```

Nơi đo: `flicker_ratio` và `mean_revisions_per_segment` do **bench** tính ở `bench/workflows/score_run/services.py:341 (_flicker)` từ nhật ký `asr.partial_emitted` (text, count) và `commit.partial_revised` (count = số ký tự bị lùi, recognize_speech/services.py:720-727). ui không đo nhấp nháy. Số đo độ trễ: `final_emitted.value_ms` (từ dứt câu tới lúc chốt, trong engine) và `message_sent`/`ui_rendered` (ui). `score_longform` đọc `final_emitted` (text, stream_ms) và `speech_start/speech_end/forced_cut` để dựng đoạn (`score_longform/services.py:170-215`).

### Sự thật rút ra từ mã và dữ liệu (ràng buộc cho thiết kế)

| # | Sự thật | Bằng chứng |
|---|---|---|
| F1 | **Dấu câu cuối đoạn của ASR là vật phẩm, không phải thông tin.** Nhật ký B-015 `-v3`: câu chốt vi 716/716 và ru 401/401 kết thúc bằng "." do `normalize_text` thêm (kể cả đoạn bị cắt cưỡng bức). en (Parakeet): 354/424 kết thúc "." (đoạn bị VAD cắt giữa câu vẫn có "."), 12 kết thúc ",", 58 kết thúc bằng chữ (cắt cưỡng bức). | đếm ký tự cuối `final_emitted.text`, `E:\LiveTranslate_work\engine_data_b015v3_{vi,ru,en}` |
| F2 | `segment_id` duy nhất cả phiên, **do recognize_speech giữ một bộ đếm** (`_own_ids`, services.py:266/435); không có điểm giao tiếp nào để xin số từ ngoài (hợp đồng 2.0.0). | services.py:435, data_schema mandatory_rules |
| F3 | ui giữ một dòng cho mỗi `segment_id`; câu chốt khóa dòng; bản dịch gắn theo `segment_id` và có thể đến trước. | `show_subtitles/services.ts:16-20, 232, 270-278` |
| F4 | bench nối `final_emitted` ↔ `message_sent` ↔ `translate_done` bằng `segment_id`; `score_run._latency` đòi `detail` đúng dạng `decode_ms=<x.y>`. | `score_run/services.py:238-277` |
| F5 | ui **kiểm enum chặt** `kind` và `engine_type` của `installed_pack`: `PACK_KINDS = ['vad','asr','mt']`, `ENGINE_TYPES` bốn giá trị; giá trị lạ làm `readInstalledPack` lỗi. | `ui/.../manage_packs_ui/adapters.ts:32-33, 66-72`; `choose_session/entities.ts:13` |
| F6 | `manage_packs._kind_rules` coi mọi kind không phải vad/asr là `mt` (else); `KINDS`, `resolve_route`, `get_language_support` chỉ biết ba kind. | `manage_packs/services.py:121, 270-285, 706-730` |
| F7 | Adapter ASR chỉ trả `stream.result.text` — **không có mốc thời gian từng từ** (sherpa-onnx có `result.timestamps` nhưng adapter chưa dùng; chưa kiểm cho từng loại mô hình). | `recognize_speech/adapters.py:77-81` |
| F8 | Tại một thời điểm chỉ **một làn nhận âm thanh** (cổng làn); làn kia chỉ chốt nốt rồi yên. Nên 3 làn không có nghĩa tải mô hình dấu câu gấp 3. | services.py:249-357, hợp đồng 2.0.0 |
| F9 | Mô hình dấu câu Horizon là **một mô hình đa ngôn ngữ**: một bản nạp dùng chung mọi làn, ngôn ngữ chỉ là dữ liệu của gói. | `a1_results.md`, `models.py:24-40` |
| F10 | Lỗi nạp mô hình ở recognize_speech vẫn bị báo là `PackInvalid` (422): `services.py:414 "cannot load model"`. E-024 chỉ sửa translate_text (500 + `pack_rejected` detail `load_failed;...` ở `translate_text/services.py:439`, dùng sai tên sự kiện). | mã |
| F11 | Tốc độ nói trên bộ dev `-v3` (từ ở `reference_text` / thời lượng câu, không tính lặng): vi 2,85 từ/s, en 2,59, ru 2,11, en-l2vi 2,41 (gộp); p10-p90 từng câu 1,7-3,9. Câu gốc trung vị: vi 27 từ, en 20, ru 17, en-l2vi 9. | `answer_key.json` của bốn bộ dev (tính trực tiếp) |
| F12 | Tần suất câu chốt hiện nay thấp: 5-15 lần/phút (S-023: vi 15,2; en 5,9; ru 5,0; en-l2vi 10,2 lần cắt/phút). | `s023_report.md` |

---

## 2. Phần chung của mọi phương án: "sổ từ" (word ledger) và quy tắc chốt câu

Đây là lõi thuật toán; ba phương án chỉ khác nhau ở **chỗ đặt** và **nguồn cấp chữ**.

**Đầu vào thống nhất, không nhánh ngôn ngữ.** Sổ từ của một làn là danh sách từ (tách khoảng trắng) với dấu câu và chữ hoa đã **bị bỏ** (đúng cách S-022 đo). Hậu quả: dấu "." do `normalize_text` hay do Parakeet thêm ở cuối đoạn (F1) không ảnh hưởng quyết định. Cờ `needs_punctuation` của gói nhận dạng **không rẽ nhánh** trong A2 (xem 2.4). Gói dấu câu được chọn theo dữ liệu: `source_lang ∈ punct_pack.languages`; không có thì làn chạy như hiện nay.

**Cửa sổ.** Chạy mô hình trên `W` từ cuối (điểm khởi đầu W = 64, như S-022; chỉ lấy dấu cho các từ ở giữa cửa sổ, từ rìa phải coi là "chưa chắc").

**Từ "đã ổn định" (settled).** Dấu của từ thứ i chỉ được tin khi đã thấy thêm ít nhất `K` từ phía sau trong cửa sổ (điểm khởi đầu K ∈ {3, 4, 6}). Lý do: số F1 0,785 của A1 là **ngoại tuyến**, mô hình thấy cả phần sau; ở từ cuối văn bản mô hình luôn thiên về đặt ".".

**Chốt câu khi** (cái nào tới trước):
1. **Theo nghĩa:** có từ settled mang dấu `. ? !` ⇒ chốt câu từ đầu sổ tới từ đó; phần còn lại ở lại sổ.
2. **Theo lặng:** lặng liên tục ≥ `Y` kể từ lúc VAD báo hết nói (điểm khởi đầu Y ∈ {450, 700, 1000} ms) mà không có từ mới ⇒ chốt hết sổ (người nói đã dừng). Y = 450 nghĩa là "chốt ngay khi VAD cắt", như hiện nay.
3. **Theo độ dài:** sổ chờ quá `N` từ (khởi đầu N ∈ {40, 60, 80}) mà không có ranh giới settled ⇒ cắt ở dấu `,`/`.` settled gần cuối nhất; nếu không có thì cắt ở từ settled cuối cùng và đặt `forced_cut=true`.
4. **Xả:** đóng cổng làn (`_settle`), `end_recognition`/`_flush`: chốt hết sổ (hợp đồng: làn tạm dừng phải chốt nốt câu dở).

**Cắt cưỡng bức 8-9 s của ASR.** Giữ ở đây vì nó bảo vệ thời gian giải mã (`max_segment_ms` 9000, cấu hình `recognize_speech`). Khi ghép câu bật, nó **không còn là ranh giới câu**: chỉ là "giải phóng một đoạn âm thanh" đẩy chữ vào sổ. `forced_cut` của `final_segment` chỉ còn nghĩa "cắt vì quá dài" của quy tắc 3. Có thể hạ `max_segment_ms` (vd 5 s) để chữ vào sổ sớm hơn; đánh đổi (ASR mất ngữ cảnh ở chỗ cắt) **chưa đo**, đưa vào lưới đo A2.

**Mốc thời gian câu.** Phần lớn câu chốt không trùng ranh giới đoạn ASR. Giai đoạn 1: nội suy tuyến tính theo số ký tự trong đoạn ASR [start, end]; sai số chưa đo. Nâng cấp: adapter trả `timestamps` của sherpa-onnx (F7; chưa kiểm cho Parakeet/FastConformer/Zipformer).

### 2.1 Độ trễ thêm (ước tính từ F11, chưa đo trên engine thật)

Chờ K từ phía sau: `K / v`.

| K | vi (2,85 từ/s) | en (2,59) | ru (2,11) |
|---|---|---|---|
| 3 | 1,05 s | 1,16 s | 1,42 s |
| 4 | 1,40 s | 1,54 s | 1,90 s |
| 6 | 2,11 s | 2,32 s | 2,84 s |

Cộng thêm: chạy mô hình (đo lại ở mục 5: p50 66-90 ms ở 32 từ, p95 117-140 ms; 64 từ p95 204-241 ms; S-022 báo 107 ms ở 64 từ), và **độ trễ của nguồn chữ**:
- *Nguồn chỉ là câu chốt ASR* (giai đoạn 1): chữ chỉ vào sổ khi đoạn kết thúc, tối đa `max_segment_ms` = 9 s sau khi nói. Với lời nói liền, câu có thể phải chờ tới 9 s + K/v. **Không cải thiện vấn đề 2 của A0** nếu không hạ `max_segment_ms`.
- *Nguồn gồm cả tiền tố ổn định của chữ tạm* (giai đoạn 2): từ chỉ vào sổ khi đã thuộc `stable_prefix_chars`; trễ nguồn ≈ (2-3 từ chưa ổn định)/v + nửa khoảng chữ tạm (300-800 ms) ≈ 1,3-1,6 s (**giả định, chưa đo**). Khi đó câu liền chốt sau khoảng `K/v + 1,3..1,6 s` ≈ 2,7-4,5 s tính từ từ cuối của câu.

So với hiện nay: trường hợp **có lặng**: hôm nay chốt sau 450 ms + giải mã (hồ sơ máy: `finalize_ms` 852 ms) ≈ 0,5-1 s; mới = Y − 450 ms + chạy mô hình (+0,1-0,25 s với Y = 450). Trường hợp **nói liền**: hôm nay không có ranh giới (F1 0,08-0,23 ở lặng 150-350 ms), câu chỉ bị cắt giữa ý ≤ 9 s; mới = 2,7-4,5 s nhưng đúng ranh giới. Đây là sự đánh đổi chính của A2; số cuối phải đo.

### 2.2 Phụ đề tạm

Dòng của **câu đang mở**: chữ hiển thị = từ trong sổ chưa chốt (đã nhận từ các đoạn trước) + chữ tạm hiện tại của đoạn ASR đang mở, định dạng như hôm nay (hoa chữ đầu, không dấu). `stable_prefix_chars` = độ dài phần sổ + tiền tố ổn định của chữ tạm (phần sổ không đổi nếu mô hình không cắt lại). Khi một ranh giới được chốt giữa chữ:
- phát `source_final` cho câu (chữ có dấu, có hoa) rồi tiếp `source_partial` của câu kế với phần còn lại. ui xử lý được bằng cơ chế hiện có (F3); nhược điểm: **dòng cũ co lại một lần** và dấu/hoa hiện ra một lần lúc chốt.
- Biến thể ("dấu dần"): chữ ở vùng settled hiện luôn có dấu của mô hình, chỉ phần đuôi chưa chắc là chữ thô. Giảm "bật dấu" lúc chốt nhưng tăng rủi ro lật dấu; để vào lưới đo, không đưa vào bản đầu.
- Số đo `flicker_ratio` hiện tính theo "ký tự bị lùi so với tiền tố chung" nên **sẽ bị thổi phồng** bởi hoa/dấu bật ra lúc chốt; A2 cần thêm số đo "lật dấu" (mục 7).

### 2.3 Dịch

Dịch **theo câu đã chốt** như hôm nay (`lane.queue.put` sau `on_final`); chữ tạm **không** dịch. Dịch từng chữ tạm làm số lần gọi dịch tăng khoảng 5-10 lần (mỗi 0,3-0,8 s) và thêm nhấp nháy; không đề xuất ở A2. Câu dài hơn (trung vị 17-27 từ so với đoạn ngắn hôm nay) làm mỗi lần dịch lâu hơn; `translate_ms` đã đo chỉ là 93 ms (hiệu chuẩn, câu mẫu ngắn), **chưa có số cho câu 20-30 từ** (đưa vào mục 7).

### 2.4 Xử lý dấu câu ASR sinh sẵn (thống nhất mọi ngôn ngữ)

Quy tắc đề xuất: **luôn bỏ dấu và hoa của chữ ASR trước khi vào sổ, rồi để mô hình đặt dấu** (đúng cách A1 đo). Không `if language`, không phụ thuộc `needs_punctuation`. Lý do: F1 cho thấy dấu cuối đoạn của cả ba nguồn đều không đáng tin.
Cờ `needs_punctuation` (gợi ý của plan) chỉ có thể dùng thêm cho **tối ưu CPU về sau**: "gói có dấu sẵn ⇒ giữ dấu giữa đoạn, bỏ qua mô hình". Tối ưu này chỉ được phép nếu phép đo A2 cho thấy dấu giữa đoạn của Parakeet (en) và FastConformer (de) **không kém** mô hình. Đây là khoảng trống của A1: số nền 0,533 của en là ranh giới do engine cắt, **chưa ai đo dấu "." giữa đoạn của Parakeet như một bộ dự đoán ranh giới**. Đưa thành nhánh đo trong A2 (mục 7), không quyết ở đây.

### 2.5 Cờ bật/tắt (phát hành sau cờ, mặc định tắt)

Hai lớp, đều không đụng hình dạng kiểu hiện có:
1. **Gói có mặt hay không.** Không có gói `punct` dùng được cho `source_lang` của làn ⇒ `punct_pack = null` ⇒ làn chạy y như 4.0.1. Đây là công tắc "dữ liệu" (quy ước 5).
2. **Khóa `environment_config`** (mở rộng, đúng chỗ Main đọc, như `data_root_env_var`): `sentence_assembly` trong `engine/configs/engine.toml`, mặc định `false`, kèm biến môi trường ghi đè (vd `LT_SENTENCE_ASSEMBLY=1`) để bench chạy hai nhánh (tắt/bật) trên cùng bộ dữ liệu bằng `engine replay` **mà không đổi** `replay_order`/`run_manifest`. Main chỉ trao `punct_pack` cho recognize_speech khi cờ bật. Không thêm trường vào `session_tuning`/`user_settings` (bench và ui đang kiểm chặt các kiểu này).
Chưa đưa lên giao diện người dùng ở 2.6.0.

---

## 3. Ba phương án tích hợp

### Phương án A — ghép câu **trong `recognize_speech`** (khuyến nghị)

*Chỗ đặt.* Sổ từ và quy tắc chốt câu là logic thuần ở `entities.py` của recognize_speech (đã chứa `normalize_text`, `stable_prefix_length`, `find_cut_point`); lời gọi mô hình là một adapter mới `OnnxPunctuator` ở `adapters.py` (onnxruntime + tokenizers); điều phối ở `services.py` trong `_Run` (nơi đã có VAD, đoạn mở, chữ tạm, `_settle`, `_flush`). Mô hình nạp qua bộ nhớ đệm `_models` và bọc `_GuardedModel` sẵn có (một bản cho mọi làn, F9). Hợp đồng hiện **đã giao** cho recognize_speech việc "chốt câu ... thêm dấu câu và chữ hoa theo quy tắc của gói" nên đây là mở rộng đúng nơi.

*Ghép câu.* Như mục 2. Nguồn chữ: giai đoạn A.1 chỉ câu chốt ASR (kèm lưới `max_segment_ms`); giai đoạn A.2 thêm tiền tố ổn định của chữ tạm (cùng tiến trình, đã có `segment.last_text`). Gọi mô hình khi: (i) đoạn ASR chốt, (ii) sổ ổn định tăng ≥ M từ mới (M ≈ 4-6, chỉ A.2), (iii) hết hẹn giờ Y, (iv) xả.

*Độ trễ thêm.* Mục 2.1. Cắt cưỡng bức ASR: giữ, hạ có điều kiện.

*Phụ đề tạm / dịch / dấu ASR / cờ.* Mục 2.2-2.5. `segment_id` giữ nguyên bộ đếm của recognize_speech: dòng câu mở nhận id ở lần chữ tạm đầu, giữ qua nhiều đoạn ASR, `update_index` tăng liên tục; ranh giới giữa chữ cấp id mới.

*Lời gọi mô hình chạy ở đâu.* Mặc định **trong luồng nền của làn**, cùng chỗ giải mã ASR (giải mã đã chặn luồng 80-500 ms; hàng đợi 256 khối ≈ 7,7 s hấp thụ được). Cộng thời gian mô hình vào phép tính `next_due` (2 x thời gian giải mã) để nhịp chữ tạm không bị lệch. Biến thể A': một luồng riêng cho mô hình, trả kết quả về luồng làn qua `put_control` (mẫu `_Gate` đã có); phức tạp hơn, chỉ làm nếu đo thấy chặn.

*Thay đổi hợp đồng.* Mục 4: mọi thứ là mở rộng; `final_segment`, `partial_segment`, `display_item`, khung WebSocket **không đổi hình dạng**.

*Rủi ro.* (1) `recognize_speech` phình (761 dòng + khoảng 300-400); giữ logic thuần ở `entities.py`, test đột biến. (2) Luồng làn chặn thêm ≤ 0,25 s mỗi lần gọi. (3) `_settle` và gỡ cổng phải xả sổ đúng (E-016: lỗi gán sai câu vì end ngoài âm thanh thật; sổ phải kẹp `end` vào `_real_end`). (4) Mốc thời gian nội suy. (5) onnxruntime trong bộ cài (mục 5).

*Ui cần làm.* Chỉ enum gói (F5). Ngoài ra kiểm: dòng câu dài (40-60 từ) có tràn vùng phụ đề không; tốc độ đọc (M5 của bench dùng giới hạn chữ/s).

### Phương án B — workflow mới `assemble_sentences` giữa `recognize_speech` và `translate_live`

*Chỗ đặt.* Workflow nghiệp vụ mới, đủ năm lớp: adapter onnxruntime, sổ từ theo làn, luồng riêng mỗi làn; nhận `partial_segment`/`final_segment` từ recognize_speech, phát `sentence_partial`/`sentence_final` cho translate_live. translate_live cũng phải báo đổi cổng/dừng làn cho workflow này để xả sổ (trùng lặp logic `_settle`).

*Ghép câu, trễ, dấu ASR, cờ.* Như mục 2; nguồn chữ thực tế là chữ tạm ổn định + câu chốt (đã đi qua ranh giới hợp đồng nên A.2 là đường tự nhiên).

*Phụ đề tạm.* Như 2.2, nhưng id: workflow này phải cấp `segment_id` **riêng** cho câu (F2: không có điểm xin số từ recognize_speech) trong khi id ASR vẫn xuất hiện trong nhật ký `asr.*`. Hai không gian id ⇒ `final_emitted`/`message_sent`/`translate_done` không còn nối được bằng `segment_id` (F4); bench phải đổi cách nối.

*Thay đổi hợp đồng.* Workflow mới + khoảng 4 kiểu + 5-6 điểm giao tiếp; `consumed_by` của `partial_segment`/`final_segment` đổi từ translate_live sang workflow mới. Vẫn là mở rộng nhưng lớn nhất.

*Rủi ro.* Hai nơi giữ trạng thái làn; luồng thêm mỗi làn; đồng bộ cổng làn qua hai ranh giới; id kép.

*Ui.* Như A (enum gói) cộng: dòng câu có id mới, không còn khớp nhật ký ASR (chỉ ảnh hưởng chẩn đoán).

### Phương án C — mô hình là workflow **không trạng thái** `punctuate_text`, máy trạng thái ghép câu nằm trong `translate_live`

*Chỗ đặt.* Giống `translate_text` (begin/punctuate/end, bộ nhớ đệm mô hình, khóa theo mô hình): workflow chỉ nhận danh sách từ, trả dấu. Sổ từ và quy tắc chốt câu ở `translate_live/services.py` (đã có luồng dịch theo làn, hàng đợi, `on_partial`/`on_final`, biết đổi làn).

*Ghép câu, trễ, dấu ASR, cờ.* Như mục 2; nguồn chữ qua `on_partial`/`on_final`.

*Phụ đề tạm.* Như 2.2. Id: `translate_live` không được cấp id (F2); phải tạo không gian id riêng như B (hoặc mượn id đoạn ASR đầu tiên và tạo id phụ cho câu thứ hai trong cùng đoạn, mong manh). 

*Thay đổi hợp đồng.* Workflow mới nhỏ (3 điểm giao tiếp, 3 kiểu) + `translate_live` nhận thêm đầu vào; `consumed_by` giữ nguyên. Mở rộng.

*Rủi ro.* `translate_live` đã 1163 dòng và gánh cả hiệu chuẩn, phiên tệp, phiên chữ; thêm máy trạng thái ghép câu làm nó thành nơi chứa nghiệp vụ nhận dạng (đi ngược mô tả "điều phối"). Id kép như B. Lời gọi mô hình đi qua thêm một hop, thêm khóa.

*Ui.* Như B.

### Bảng so sánh

| Tiêu chí | A (trong recognize_speech) | B (workflow ghép câu mới) | C (punctuate_text + máy trạng thái ở translate_live) |
|---|---|---|---|
| Mô hình đặt ở | adapter recognize_speech | adapter workflow mới | adapter workflow mới không trạng thái |
| Logic ghép câu ở | entities/services recognize_speech | workflow mới | services translate_live |
| `segment_id`, khung WS, ui | **giữ nguyên** | id kép, ui giữ khung nhưng nhật ký lệch | id kép |
| Nối `final_emitted`↔`message_sent`↔`translate_done` của bench | giữ | phải sửa bench | phải sửa bench |
| Xả sổ khi đóng cổng/dừng | cùng luồng (`_settle`, `_flush`) | thêm điểm giao tiếp | translate_live tự biết |
| Thay đổi hợp đồng | nhỏ nhất (1 kind, 1 engine_type, 1 trường pack_route + recognition_begin, 3 sự kiện) | lớn (workflow + ~4 kiểu + ~6 điểm) | vừa (workflow + 3 kiểu + 3 điểm) |
| Phá vỡ? | không | không | không |
| Phù hợp mô tả hiện hành của workflow | **có** (recognize_speech đã "chốt câu, thêm dấu câu") | thêm nghiệp vụ mới | lệch (translate_live = điều phối) |
| Rủi ro chính | recognize_speech phình, luồng làn chặn ≤0,25 s/lần | trạng thái làn ở hai nơi | translate_live phình, hop thêm |
| Ước tính số phiên (engine/ui/bench/đóng gói) | 4 / 1 / 2 / 1 = **8** | 6 / 2 / 3 / 1 = 12 | 5 / 1 / 3 / 1 = 10 |
| Cơ hội đo A/B bằng cờ | dễ (cờ ở Main, bench không đổi kiểu) | dễ | dễ |

(Số phiên là ước lượng thô của tôi, không đo.)

---

## 4. Bản nháp thay đổi hợp đồng 2.6.0 (cho phương án A; **chưa sửa tệp hợp đồng**)

### Changelog (dạng dòng như đầu tệp)

```
v2.6.0 — [Clause A, THÊM] Mở rộng, không phá vỡ (đề xuất; chủ dự án duyệt trước khi sửa): ghép câu theo nghĩa khi chạy trực tiếp (v5 A2).
         pack_kind thêm 'punct'; engine_type thêm 'onnx_token_classifier'; shared_values.pack_file_layouts thêm mục onnx_token_classifier;
         pack_route và recognition_begin thêm punct_pack (pack_runtime_info|null); log_event_names thêm commit.sentence_committed,
         commit.punct_applied, pack.pack_load_failed; session_start.detail thêm khóa cuối punct=<pack|none>; environment_config thêm khóa
         sentence_assembly (mặc định false) và biến môi trường ghi đè.
v2.6.0 — [Clause B, SỬA] recognize_speech: mô tả chốt câu theo nghĩa (ghép nhiều đoạn VAD, hoặc một phần của đoạn) khi punct_pack khác null;
         final_segment.forced_cut nghĩa 'cắt vì quá dài' (quy tắc độ dài) giữ nguyên; start/end_stream_ms của câu là mốc ước lượng nội suy.
         begin_recognition thêm 500 ERR_INTERNAL (lỗi nạp mô hình không do gói hỏng, như begin_translation ở 2.5.0, D-6).
         manage_packs: gói 'punct' hợp lệ khi languages không rỗng, directions rỗng, commit_mode null; resolve_route trả punct_pack theo source_lang.
v2.6.0 — [Giá trị ui] ui (bên gọi external) phải thêm 'punct' và 'onnx_token_classifier' vào enum đọc installed_pack TRƯỚC khi bộ cài mang gói punct (F5).
```

### Dòng kiểu (dạng `data_schema.yaml`)

```yaml
pack_kind: "'vad' | 'asr' | 'mt' | 'punct'"
# punct: gói khôi phục dấu câu đa ngôn ngữ. languages = ngôn ngữ ĐÃ KIỂM của gói (không phải toàn bộ 88 ngôn ngữ mô hình hỗ trợ);
# directions rỗng; commit_mode null; needs_punctuation false (nghĩa chỉ có với gói nhận dạng).
engine_type: "'silero_vad' | 'sherpa_offline_transducer' | 'sherpa_streaming' | 'ct2_seq2seq' | 'onnx_token_classifier'"

shared_values.pack_file_layouts.value:
  onnx_token_classifier: { required_files: [model.onnx, tokenizer.json, config.json] }
  # build_pack đổi onnx/model_quantized.onnx của nhà phát hành sang model.onnx (đúng quy tắc 'tên chuẩn' của hợp đồng).

pack_route:        "object { direction, pivot_used, vad_pack, asr_pack, punct_pack: pack_runtime_info|null, mt_hops }"
recognition_begin: "object { session_id, lane_id, language, vad_pack, asr_pack, punct_pack: pack_runtime_info|null, tuning, log_text }"
# punct_pack null = không ghép câu cho làn này (chạy như 4.0.1): gói không có cho source_lang, hoặc sentence_assembly tắt.

log_event_names.value:
  commit: [partial_revised, sentence_committed, punct_applied]
  pack:   [pack_verified, pack_imported, pack_rejected, pack_removed, pack_loaded, pack_load_failed]
# Ý nghĩa (thêm vào chú thích log_event_names):
#   commit.sentence_committed: segment_id; stream_ms = end_stream_ms của câu; value_ms = từ từ cuối của câu tới lúc chốt (đồng hồ đơn điệu);
#     detail = 'reason=<model|pause|cap|flush>;words=<n>;segments=<m>;lookahead=<k>;mark=<. ? ! ,|none>'.
#   commit.punct_applied: mỗi lần gọi mô hình; value_ms = thời gian chạy mô hình; count = số từ trong cửa sổ; detail = 'lane=<lane_id>'.
#   pack.pack_load_failed: lỗi nạp mô hình KHÔNG do gói hỏng; detail = '<pack_id>@<version>;<tên lỗi>'; (dùng cả cho translate_text,
#     thay cho việc dùng pack_rejected với detail 'load_failed;...' hiện nay: nợ D-6 / E-024).
#   session.session_start: detail thêm khóa cuối 'punct=<pack_id|none>' (bên ghi được thêm khóa ở cuối).
environment_config (engine.toml): sentence_assembly: boolean (mặc định false); sentence_assembly_env_var: string (tên biến môi trường ghi đè).
```

### Kiểm tra "mở rộng, không phá vỡ"

- Không đổi/bỏ/đổi tên kiểu, trường, điểm giao tiếp, mã lỗi hiện có (`500` ở `begin_recognition` đã ngầm có theo luật 401/500; khai báo rõ như 2.5.0).
- `punct_pack` thêm vào hai kiểu **trong tiến trình** (`pack_route` là đầu ra của manage_packs, bên tiêu thụ bỏ qua trường thừa; `recognition_begin` là đầu vào của recognize_speech, người gửi duy nhất là translate_live, cùng layer, cùng lần phát hành). Đây là điểm cần chủ dự án xác nhận là "mở rộng": tiền lệ v2.0.0 đã coi thêm trường ở kiểu nội bộ cùng với bên gọi duy nhất là cập nhật đồng bộ.
- Hai enum mới (`pack_kind`, `engine_type`) là giá trị mới của kiểu mà **ui đọc** (F5). Hợp đồng gọi "thêm engine_type = thêm adapter" là mở rộng; vì ui kiểm enum chặt nên ui phải đi **trước** (một phiên ui nhỏ), nếu không trang/lệnh liệt kê gói bị lỗi ngay khi bộ cài có gói `punct`.
- `display_item`, `stream_message`, `partial_segment`, `final_segment`, `session_request`, `user_settings`, `session_tuning`: **không đổi**. bench không phải đổi kiểu nào để chạy A/B (chỉ thêm bên đọc các sự kiện mới).

### Nếu chọn B hoặc C (khác biệt)

Thêm một Mục workflow (B: `assemble_sentences`; C: `punctuate_text`), các kiểu `sentence_*` hoặc `punctuation_*`, điểm giao tiếp in_process `begin_/…/end_`; B còn sửa `consumed_by` của hai kiểu nhận dạng; cả hai phải thêm cách đối chiếu id (hoặc kiểu mới mang cả id đoạn ASR và id câu). Vẫn là mở rộng nhưng lớn hơn rõ rệt.

---

## 5. Kích thước cài thật của onnxruntime (venv tạm ngoài kho)

Venv tạm `E:\LiveTranslate_work\e025_ort_venv2` (Python 3.11.9, pip hệ thống `--python` đích venv, không `--trusted-host`), cài `--no-deps` đúng các gói dưới đây trên nền numpy 1.26.4 (đã có trong engine). Đo tổng byte tệp:

| Gói (bản) | Thêm vào engine | Ghi chú |
|---|---|---|
| `onnxruntime` 1.32.0 (cp311-win_amd64) | **54,96 MB** | `onnxruntime_pybind11_state.pyd` 23,5 MB + `onnxruntime.dll` 22,7 MB + `onnxruntime_providers_shared.dll` 22 KB + mã Python |
| `flatbuffers` 25.12.19 | 0,23 MB | phụ thuộc bắt buộc của onnxruntime |
| `packaging` 26.3 | 1,04 MB | phụ thuộc bắt buộc |
| `protobuf` 7.36.2 | 2,75 MB | phụ thuộc bắt buộc |
| (`numpy`) | đã có | |
| **Cộng chồng onnxruntime** | **≈ 59,0 MB** | |
| `tokenizers` 0.23.3 (`--no-deps`) | 8,33 MB | import được khi **không** có `huggingface_hub` (đã kiểm: `huggingface_hub` không nằm trong `sys.modules`) |
| **Tổng thêm vào engine** | **≈ 67,4 MB (đĩa, chưa nén)** | |

Nếu cài `tokenizers` **kèm phụ thuộc** (mặc định của pip) kéo theo `huggingface_hub`, `hf_xet`, `httpx2`, `httpcore2`, `fsspec`, `filelock`, `tqdm`, `truststore`, ... thêm khoảng 29 MB (đo ở venv thứ nhất: ort + tokenizers kèm phụ thuộc = +96,8 MB so với numpy riêng, so với 67,4 MB khi ghim tay; riêng `huggingface_hub` 7,8 MB và `hf_xet` 9,3 MB). Khuyến nghị: ghim tay từng gói trong `requirements.txt` (kiểu của engine: "kể cả mọi thư viện kéo theo"), không để pip kéo chuỗi HF.
Ước tính (không đo): nén trong bộ cài ≈ 30-35 MB. Mô hình `horizon_small` zip 231,6 MB (S-022 P7). Mốc bộ cài hiện tại 2,15 GB (đã gồm de và mô hình dấu câu) cộng chồng này vẫn dưới 2,5 GB: **không chạm điều kiện dừng**.

onnxruntime cài được **không cần PyTorch**: danh sách phụ thuộc của wheel chỉ có numpy, flatbuffers, packaging, protobuf (`sympy`, `ml_dtypes` chỉ là extra).

**Va chạm hai bản onnxruntime (phát hiện thêm).** `sherpa-onnx-core` 1.13.8 mang `onnxruntime.dll` riêng (17,8 MB, `sherpa_onnx/lib/`) trong khi wheel `onnxruntime` 1.32.0 mang bản khác. Đã thử trong một tiến trình (`e025_coload.py`, VAD Silero qua sherpa + Horizon qua onnxruntime): **cả hai thứ tự import chạy được và cho cùng dấu** (`marks` giống nhau). Chỉ kiểm trong venv, **chưa kiểm trong gói PyInstaller**. Đưa vào việc của phiên đóng gói (kiểm khói trên bản dựng thật; hai tệp `onnxruntime.dll` cùng tên khác thư mục).

### CPU và RAM khi chạy

Đo bằng `e025_ort_bench.py` trên máy chuẩn: Horizon small `model_quantized.onnx`, onnxruntime 1.32.0, `intra_op_num_threads = 1`, cửa sổ lấy ngẫu nhiên (seed 20261121) từ chữ tham chiếu của ba bộ dev vi/en/ru (đã bỏ dấu và hoa), 60 lần mỗi cỡ (bỏ 3 lần đầu). Tải nền CPU của máy khi đo: khoảng 5-20 % (không đạt "dưới 15 % lúc kết thúc" nghiêm ngặt, số chỉ để tham khảo).

| Cửa sổ (từ) | lượt 2 p50 / p95 (ms) | lượt 3 p50 / p95 (ms) |
|---|---|---|
| 16 | 27,4 / 44,5 | 30,1 / 47,1 |
| 32 | 65,9 / 129,7 | 70,6 / 117,1 |
| 48 | 138,1 / 207,3 | 102,6 / 165,8 |
| 64 | 163,8 / 240,6 | 120,4 / 203,9 |
| 96 | 223,8 / 376,6 | 179,6 / 268,1 |

Lượt 1 (RSS chưa đo được do lỗi tệp đo, đã sửa): 64 từ p50/p95 118,9 / 218,2 ms. **Cao hơn số S-022 (p95 106,9 ms ở 64 từ) khoảng 2 lần**; chưa điều tra (khác tiến trình, cửa sổ vi có nhiều token/từ hơn, tải nền). Ngân sách A2 nên dùng số cao (0,2-0,25 s ở 64 từ) cho tới khi hòa giải.
Ba luồng gọi liên tục cùng lúc trên **một** phiên chạy chung (tình huống xấu nhất, không có trong thực tế vì chỉ một làn nghe): 32 từ p50 77-86 / p95 116-137 ms; 64 từ p50 141-167 / p95 230-267 ms; tiến trình dùng ≈ 2,9 nhân.
RAM: nền Python 55 MB, sau khi nạp 412 MB (**+357 MB**, khớp S-022 P6 = 353 MB), đỉnh 497 MB, **một bản dùng chung mọi làn** (F9); trạng thái mỗi làn chỉ là danh sách từ. Nạp mô hình 1,65 s.
Tải ước tính trong dùng thật (một làn nghe): 0,2-0,6 lần gọi/s (F12 cho giai đoạn A.1 là ≤ 0,25/s) x 0,07-0,16 s ≈ **1-10 % của một nhân** khi đang nói.
Máy yếu 4 nhân: **chưa đo.** Nếu mô hình chậm gấp 2 (giả định), cửa sổ 64 từ ≈ 0,4-0,5 s p95 và chiếm tới 10-25 % một nhân; vì ASR (1 luồng) và dịch (2 luồng) cùng chạy, nên ngân sách trễ ở A2 đo trên máy chuẩn **và** trên ThinkPad ITM khi có.
RAM trọn engine với 3 làn + mô hình dấu câu **chưa đo** (cần chạy thật, mục 7).

---

## 6. Kiểm FLEURS ↔ FLORES-200 (bộ dev, chỉ đọc)

Mục đích: lấy bản dịch tham chiếu sang ngôn ngữ khác cho câu FLEURS (đo chất lượng dịch của cổng A2). Chạy `e025_flores_check.py` trên `answer_key.json` của `v5dev-{vi,en,ru}-longform-v3` (không mở `v5test-*`), so với `flores200_dataset/{dev,devtest}/<lang>.<split>`. Khớp bằng chữ chuẩn hóa (NFKC, bỏ hoa, bỏ dấu câu, gộp khoảng trắng).

| Bộ dev | Câu FLEURS duy nhất | Khớp chữ với FLORES | Tỉ lệ | Tách FLORES |
|---|---|---|---|---|
| vi | 141 | 141 | **100 %** | `devtest` 141, `dev` 0 |
| en | 148 | 148 | **100 %** | `devtest` 148 |
| ru | 141 | 141 | **100 %** | `devtest` 141 |
| en-l2vi | — | không áp dụng | — | nguồn L2-ARCTIC, không có `source_id` FLEURS |

Về **`id`**:
- Trường `source_id` của câu FLEURS **không bằng** số dòng FLORES (thử 0-based và 1-based, cả `dev` lẫn `devtest`): 0 khớp. Mỗi ngôn ngữ có 128-135 độ lệch `id − dòng` khác nhau, nên **không có phép dịch id bằng hằng số**.
- Nhưng `source_id` FLEURS **nhất quán giữa các ngôn ngữ**: dòng FLORES có mặt ở hai bộ dev khác nhau luôn mang cùng `source_id` (vi↔en 139/139, vi↔ru 133/133, en↔ru 139/139).
- Kết luận: lấy tham chiếu bằng **khớp chữ** (100 % trên bộ dev) rồi lấy cùng dòng ở `eng_Latn`/`rus_Cyrl`/`vie_Latn`/`deu_Latn` (cả bốn có `devtest` đủ 1013 dòng, mỗi tệp 1 dòng trống cuối); hoặc xây bảng `source_id → dòng FLORES` một lần từ bộ vi. Không dựa vào `id` như số dòng.
- Phần tách FLORES: toàn bộ câu của dev FLEURS rơi vào `devtest` FLORES (không thuộc `dev` FLORES). Chỉ để biết; không ảnh hưởng việc dùng làm tham chiếu dịch.
- Tiếng Đức: chưa có bộ dev `v5dev-de-*` trong `datasets` (có `fleurs_de` công khai); FLORES `deu_Latn` có đủ dòng. Tỉ lệ khớp cho de **chưa kiểm** vì chưa có bộ dev de dựng sẵn.
- Giới hạn: khớp sau chuẩn hóa; không đếm số câu khớp **nguyên văn** (chưa kiểm). en-l2vi không có tham chiếu FLORES; cần cách khác nếu muốn đo dịch cho lượt tiếng Anh giọng Việt.

---

## 7. Đề xuất phép đo cho Khóa A2 (mức thời gian, engine thật; không đặt ngưỡng)

**Dữ liệu.** `v5dev-{vi,en,ru,en-l2vi}-longform-v3` (lời nói dài dựng từ âm thanh thật, ghi rõ là dữ liệu dựng). Chỉnh tham số trên dev; **bộ kiểm tra `v5test-*` chạy một lần** sau khi khóa tham số (bài học v3).

**Cách chạy.** `bench replay` (`engine replay`) với cờ tắt (nền, đã có B-015 `-v3`) và bật (`LT_SENTENCE_ASSEMBLY=1`), tuning như B-015 (asr_threads 1, mt_threads 2, tải nền CPU ghi lại), 3 lần lặp, `bench longform-score` như hiện nay cho cả hai nhánh. Chạy thêm một lượt 3 làn thật (vi+en+ru, đổi làn) để đo CPU/RAM.

**Lưới tham số khởi đầu** (một lần quét; không phải ngưỡng): K ∈ {3, 4, 6}; Y ∈ {450, 700, 1000} ms; N ∈ {40, 60, 80}; nguồn chữ ∈ {chỉ câu chốt, câu chốt + tiền tố ổn định}; `max_segment_ms` ∈ {9000, 5000}. Nhánh đối chứng en/de: dấu của ASR giữa đoạn so với dấu mô hình (mục 2.4).

**Chỉ số** (cái nào đã có / cần thêm):

| Chỉ số | Có sẵn trong `longform-score` | Cần thêm |
|---|---|---|
| Độ dài câu phụ đề; tỉ lệ câu dài hơn N giây/N từ | có | — |
| F1 ranh giới theo khoảng lặng, theo từng mức nối (150/250/350/600/900 ms) | có | — |
| F1 dấu câu từng loại (`.`, `,`, ...) | có | — |
| Tỉ lệ câu cắt vụn (câu gốc bị chia mấy đoạn: vi nền 716/215) | có | — |
| **Độ trễ chốt sau từ cuối của câu thật** (đúng cho cả có lặng và nói liền) | một phần: `finalize_ms` đo từ dứt đoạn | **mới**: `sentence_committed.value_ms` (đo trong engine) và độ trễ so với mốc đáp án (`end_ms` + `clip_offsets`), phân theo mức lặng |
| **Dịch**: chrF/BLEU (và COMET trong venv riêng) của bản dịch ghép theo clip so với FLORES tương ứng | không | **mới** ở `bench` (mức clip, tránh gióng câu hypothesized-với-reference; tham chiếu lấy bằng khớp chữ ở mục 6); so với nhánh nền cùng bộ |
| **Nhấp nháy**: `flicker_ratio` hiện có + "lật dấu" (từ đổi dấu giữa hai lần hiện) + "co dòng khi chốt" | `flicker_ratio` có nhưng bị thổi phồng bởi dấu/hoa lúc chốt | **mới** từ `partial_emitted.text` + `sentence_committed`/`punct_applied` (cần `log_text` bật trong phép đo) |
| **CPU/RAM**: `punct_applied.value_ms` p50/p95/số lần, `resource_samples` (cpu_p95, rss_peak) | `resources` có | đọc `punct_applied` mới; so nhánh tắt/bật |
| Số lần gọi dịch và độ trễ dịch câu dài (`translate_done.value_ms` theo số từ) | `translate_only_ms` | nhóm theo độ dài câu |
| Đo tách riêng: phân bố độ dài khoảng lặng của ranh giới **thật** và **sai** (chỉ vi) | không | một script VAD ngoại tuyến (không cần engine) để chọn Y có cơ sở; S-023 chưa trả lời |

**Cần mở rộng bench hay hợp đồng:** hợp đồng 2.6.0 (mục 4) đã thêm hai sự kiện để bench đọc; bench cần (1) `score_longform` đọc `sentence_committed`, (2) metric độ trễ theo đáp án, (3) metric dịch theo clip với tham chiếu FLORES, (4) metric lật dấu, (5) `build_pack` biết `kind='punct'`/`engine_type='onnx_token_classifier'`. Không cần đổi `replay_order`/`run_manifest` nếu dùng biến môi trường (mục 2.5).

---

## 8. Khuyến nghị

**Chọn phương án A**, làm theo hai giai đoạn sau một cờ.

Lý do:
1. Hợp đồng và mã đã đặt "chốt câu" và "thêm dấu câu" ở recognize_speech; A mở rộng đúng nơi, giữ **`segment_id`, khung WebSocket, ui và phép nối của bench** (F2-F4). B và C buộc tạo id thứ hai hoặc đổi cách nối của bench.
2. Hợp đồng 2.6.0 nhỏ nhất và là mở rộng thuần; bench A/B chạy được bằng biến môi trường mà không đổi kiểu bench đang kiểm chặt.
3. `_settle`/`_flush`/cổng làn nằm cùng chỗ với sổ từ, nên hợp đồng "làn tạm dừng phải chốt nốt" được giữ mà không thêm điểm giao tiếp.
4. Một mô hình dùng chung mọi làn (F9) khớp bộ nhớ đệm `_models` của recognize_speech.

Hai giai đoạn: **A.1** nguồn chữ là câu chốt ASR (có thể hạ `max_segment_ms`), đo để biết ngay vi và en-l2vi có hết cắt vụn và lặng ngắn có được ngắt không; **A.2** thêm tiền tố ổn định của chữ tạm nếu A.1 cho trễ lời nói liền quá lớn (ước tính 2.1: tối đa 9 s + K/v).

Ước tính số phiên (thô): engine 4 (E-026 gói `punct`/manage_packs/cấu hình/nạp ort; E-027 sổ từ + ghép câu trong recognize_speech + test đột biến; E-028 nối translate_live, sự kiện nhật ký, cờ, replay; E-029 A.2/hạ `max_segment_ms`/tinh chỉnh sau đo); ui 1 (enum gói, đọc `installed_pack`, kiểm dòng dài), chạy **trước** bộ cài có gói; bench 2 (`build_pack` cho `punct`; `score_longform` + dịch FLORES + lật dấu); đóng gói 1 (PyInstaller cho onnxruntime + tokenizers, kiểm khói hai `onnxruntime.dll`, kích thước ≤ 2,5 GB, gói 231,6 MB).

**Việc chủ dự án cần duyệt riêng (P8 của lock A1):** thêm `onnxruntime` 1.32.0 (+ `flatbuffers` 25.12.19, `packaging` 26.3, `protobuf` 7.36.2) và `tokenizers` 0.23.3 vào `engine/requirements.txt`, tổng ≈ 67,4 MB đĩa; đồng thời xác nhận hai điểm mở rộng ở mục 4 (kiểu nội bộ `punct_pack`, enum ui).

---

## 9. Chưa kiểm

- **Không có phép đo engine thật** nào trong phiên này (đúng phạm vi thiết kế): độ trễ chốt, chất lượng dịch, nhấp nháy, CPU/RAM 3 làn đều là ước tính hoặc để lại cho mục 7.
- F1 0,785 của A1 là ngoại tuyến, mức chữ, mô hình thấy phần sau; **F1 khi chỉ có K từ phía sau chưa đo** (có thể thấp hơn).
- Dấu "." giữa đoạn của Parakeet (en) và FastConformer (de) như bộ dự đoán ranh giới: chưa đo (mục 2.4).
- Thời gian chạy mô hình: số của tôi (p95 64 từ 204-241 ms) gần gấp đôi S-022 (106,9 ms); chưa hòa giải; tải nền 5-20 %. Máy yếu 4 nhân: chỉ giả định x2.
- `sherpa-onnx` `result.timestamps` có dùng được cho cả ba loại mô hình ASR chưa kiểm; nội suy theo ký tự chưa kiểm sai số.
- Trễ nguồn của tiền tố ổn định (1,3-1,6 s) là giả định.
- Hai `onnxruntime.dll` cùng tên trong gói PyInstaller: chỉ kiểm trong venv, chưa kiểm bản dựng.
- Nén trong bộ cài của onnxruntime+tokenizers (≈ 30-35 MB): ước tính.
- Phân bố độ dài lặng của ranh giới thật vs sai ở tiếng Việt: chưa đo; nguyên nhân vi cắt vụn (người nói, âm cuối, ngưỡng VAD) vẫn chưa rõ (S-022 đã ghi).
- Tiếng Đức: chưa có bộ dev de dựng sẵn; tỉ lệ khớp FLEURS-de↔FLORES chưa kiểm. Khớp nguyên văn (không chuẩn hóa) chưa đếm.
- Tốc độ dịch câu 20-30 từ (chỉ có `translate_ms` 93 ms của hiệu chuẩn).
- Hiển thị câu dài 40-60 từ trong ui: chưa xem màn hình.
- Chưa chạy bất kỳ test nào của kho (không có mã thay đổi). Các tệp đo ở `results/engine/e025_*` là script/JSON của phiên này; chạy lại bằng `E:\LiveTranslate_work\e025_ort_venv2\Scripts\python.exe` (cần gói dấu câu ở `E:\LiveTranslate_models\punct_horizon_small`).

<!--
===WCA-CHECKPOINT-START===
workflow: recognize_speech (thiết kế A2; không sửa mã)
clause: clause_b_engine
component: design
last_updated_by: coding-agent@2026-11-21#E025
last_updated_at: 2026-11-21T23:00:00+07:00

EXPERIENCES:
  - id: recognize_speech-EXP-E025
    content: >
      Dấu câu cuối đoạn của ASR là vật phẩm (vi/ru 100 % kết thúc "." do normalize_text; en 354/424): ghép câu phải bỏ dấu và hoa chữ ASR rồi mới đưa vào mô hình.
      ui kiểm enum pack_kind/engine_type chặt (manage_packs_ui/adapters.ts:32-33): thêm kind/engine_type mới phải đi cùng một phiên ui trước bộ cài.
      Chỗ đặt ghép câu quyết định cách nối id: ngoài recognize_speech phải có không gian segment_id thứ hai (không có điểm xin số).

UNSOLVED_PROBLEMS:
  - id: E025-U1
    content: F1 ranh giới khi chỉ có K từ phía sau và độ trễ chốt thật chưa đo; số thời gian chạy mô hình chưa hòa giải với S-022.

EVIDENCE:
  - claim: kích thước cài onnxruntime 1.32.0 + phụ thuộc + tokenizers 0.23.3 = 67,4 MB đĩa; import cùng sherpa-onnx 1.13.8 chạy được cả hai thứ tự (venv).
    how: e025_ort_venv2 (venv tạm ngoài kho), pip --python ... install --no-deps; E:\LiveTranslate_work\e025_scripts\coload.py
    result: tổng byte 67,37 MB; coload hai thứ tự cho cùng marks.
    recorded_at: 2026-11-21
  - claim: khớp FLEURS-FLORES theo chữ 100 % (vi 141/141, en 148/148, ru 141/141); id FLEURS không bằng số dòng FLORES nhưng nhất quán giữa ngôn ngữ.
    how: results/engine/e025_flores_check.py -> e025_flores_check.json
    recorded_at: 2026-11-21
  - claim: thời gian chạy Horizon small 1 luồng, 64 từ p50 120-164 ms, p95 204-241 ms; +357 MB RAM, đỉnh 497 MB.
    how: results/engine/e025_ort_bench.py (ba lượt, tải nền 5-20 %)
    recorded_at: 2026-11-21

NOTES:
  - Không sửa engine/, ui/, bench/ hay hợp đồng; không git add/commit/push; không git worktree; không ghi đè log (tệp đo có dấu thời gian).
  - Hai venv tạm: E:\LiveTranslate_work\e025_ort_venv (có chuỗi HF) và e025_ort_venv2 (ghim tay). Có thể xóa khi không cần.
===WCA-CHECKPOINT-END===
-->
