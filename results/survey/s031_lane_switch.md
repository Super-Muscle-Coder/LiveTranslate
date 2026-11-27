# S-031 phần B — phân tích lỗi chuyển làn (D15 / L4), chỉ đọc

Ngày 27/11/2026 · phiên S-031 (đợt 96) · Không sửa engine, không chạy engine, không mở app đã cài. Chỉ đọc `results/` và mã engine. Chỉ dùng mã đoạn, thời gian và số từ; không in chữ nào. Script: `scripts/lane_switch_review/lane_switch_review.py`; số thô: `results/survey/s031_lane_switch_data.json`.

## Kết luận ngắn

1. **Không có đoạn hay bản dịch bị mất** trong bất kỳ bằng chứng nào (điều kiện dừng của plan **không** thỏa). Chi tiết ở mục 1, cột "mất".
2. "Một đoạn tiếng Đức lọt sang làn en" ở P-010 và P-012 là **lỗi lịch trình của kịch bản thử**, không phải đua thời gian: hai đoạn de đầu phát **15 s và 7,7 s trước** khi lệnh chuyển sang làn 3 được gửi. Phân loại **(a)**. Hai báo cáo chỉ đếm **một** lần chạy ở 27/11 hai lần (tệp JSON của P-012 trùng từng byte với của P-010).
3. Phân tích tìm ra một hiện tượng thật mà các báo cáo chưa nêu: **làn mới không có tiền đệm âm thanh**. Những từ đầu người nói đã nói *trước* khi lệnh tới bị bỏ (làn cũ không đủ để chốt, làn mới không nhận). Gần như chắc chắn nhưng **chưa đo trực tiếp** (mục 3, loại **(c)**). Mất từ ở đầu một đoạn, không mất đoạn.
4. Loại **(b)** (đoạn đang mở lúc chuyển bị chốt vào làn cũ): đó là hành vi hợp đồng quy định (làn cũ chốt nốt câu dở), 0 lỗi trong 173/173 ở G1 sau sửa. Không thấy trường hợp nào là lỗi.

## 1. Tần suất: mọi bằng chứng có sẵn

| Nguồn | Tổng đoạn | Đoạn nhầm làn | Mất đoạn / mất bản dịch | Nhầm nằm ở đâu |
|---|---|---|---|---|
| `p010_app_lanes3_20261126_173350.json` (26/11, lần đầu) | 15 | n/a: không có lệnh chuyển, chỉ làn 1 nghe (P-010 đã ghi, không dùng) | 0 / 0 | — |
| `p010_app_lanes3_20261126_173632.json` (P-010, 26/11) | 20 | **2** (đoạn 18, 19: de ở làn en) | 0 / 0 (20 final = 20 dịch, id liền, `chunks_dropped` 0) | cả hai nằm **trước** lệnh sang làn 3, cách lệnh 15 s và 7,5 s sau khi clip de bắt đầu |
| `p010_app_lanes3_20261127_142946.json` (27/11) | 18 | **1** (đoạn 17: hai clip de gộp thành một đoạn 20 từ) | 0 / 0 (18 = 18, id liền, 0 chunk rớt) | như trên (cách lệnh 15,1 s và 7,7 s) |
| `p012_app_lanes3_20261127_142946.json` (P-012) | 18 | **cùng một lần chạy** với dòng trên: SHA-256 `887e6fcd…438bf` giống hệt, cùng `session_id`, cùng `wall_ms`; script P-012 ghi tệp với tiền tố cố định `p010_` (D12) | — | — |
| G1 v2.0.0 trước sửa, `g1.jsonl`, `full` và `sim4` | 87 mỗi cấu hình | "lẫn làn" 3 mỗi cấu hình (cùng ba lượt 15, 39, 45) | báo cáo G1 ghi "mất 3"; E-016 chứng minh **không mất** (xem dưới) | nhóm lệnh đến 0-100 ms sau cuối tiếng nói, đoạn cuối của lượt en |
| `e016_diag.jsonl` (mã chưa sửa) | 87 | 4 (lượt 9, 15, 39, 45) | cùng 4 mục, chẩn đoán: có `final_emitted` 1,1-2,5 s sau lệnh | cùng nhóm; `stream_ms` = cuối lượt + 791..799 ms |
| `e016_g1_rerun_v1_clamp_decode.jsonl` (mã thử, bị thay) | 87 mỗi cấu hình | 0 | 0 mất, 1 "giảm" (lượt 45) | — |
| `e016_g1_rerun.jsonl` (mã cuối, `full` và `sim4`, 132 lần đổi mỗi cấu hình) | **173 mỗi cấu hình** | **0** | 0 / 0; final = `final_emitted` = dịch (67+106 mỗi cấu hình), `translation_on_wrong_lane` 0 | — |
| Các phiên `oneway`, `brokenpunct`, `upgrade` của P-010/P-012 | — | không áp dụng: một làn, `lane_switched` không có trong `event_counts` | — | — |

Ghi chú về "mất" của G1: `results/engine/e016_report.md` đã giải thích. `end_stream_ms` của đoạn en cuối nằm sau âm thanh thật tới 0,8 s (im lặng nội bộ của `_settle`), nên harness gán nhầm sang lượt vi kế. Không có đoạn nào không được chốt. Đã sửa vị trí báo ra (kẹp vào `_real_end`, `recognize_speech/services.py:937-938`).

**Tần suất nói gọn.** Hai lần chạy 3 làn độc lập (26/11 và 27/11): 2/20 và 1/18 đoạn sai làn, đều là clip de đến khi lệnh chưa tới. G1 sau sửa: 0/173 ×2 cấu hình, nhưng G1 **chỉ đổi làn ở quãng nghỉ** giữa các lượt (đổi trước hoặc sau cuối tiếng nói 50-1500 ms; E-016 ghi tường minh "mẫu đổi làn đang giữa lúc nói: chưa kiểm"). Vì vậy **chưa có phép đo nào cho tần suất nhầm khi người nói đang nói lúc lệnh đến**.

## 2. Cơ chế (đọc mã, có dòng)

Chuỗi sự kiện khi `POST /session/lane`:

- `engine/workflows/translate_live/services.py:997-1030` (`set_active_lane`): giữ `lane_lock`; làn đích phải `ready`; gọi `self._pipe.set_lane_gate(...)` (dòng 1018) rồi đặt `session.active_lane_id`; chỉ ghi `lane_switched` với `value_ms` = thời gian từ lúc nhận lệnh tới lúc cổng đổi (0,0 ms ở mọi lần: chỉ đặt mục điều khiển vào hàng đợi).
- `engine/workflows/recognize_speech/services.py:447-462` (`set_gate`): dưới `order_lock`, gọi `run.set_gate_open(...)` cho **mọi** làn: làn đích mở, các làn còn lại đóng.
- `recognize_speech/services.py:724-729`: mục `_Gate` được đưa vào **chính hàng đợi khối âm thanh** của từng làn, đúng sau các khối đã vào hàng và trước khối kế (EXP-006, dòng 36-41). Thứ tự tuyệt đối: mọi khối đến trước lệnh thuộc về làn cũ; mọi khối sau lệnh thuộc về làn mới.
- Làn **cũ** (`_on_gate` → `_settle`, dòng 761-791): chốt nốt đoạn đang mở bằng im lặng nội bộ (`pause_settle_silence_ms = 700`, rồi `_flush`), xả bộ ghép câu (`_assembly_flush`), đặt lại VAD, bộ đệm và `_origin`. Đây là quy tắc của hợp đồng ("làn bị tạm dừng chốt nốt câu dở", `data_schema.yaml:554, 106`). Độ trễ chốt ở G1: p50 1430 ms, max 3114 ms (mã cuối, `full`).
- Làn **mới**: `_process` (dòng 795-796) `if not self.gate_open: return`. Khối đến khi cổng đóng bị **bỏ ngay**; không có bộ đệm cho làn đóng. Khi cổng mở, VAD, bộ đệm mới và `_origin` đặt lại ở **khối đầu tiên sau lệnh** (dòng 799-803). Làn mới chỉ thấy âm thanh *từ lúc lệnh tới*.

Hệ quả cơ học: **làn được chọn theo thời điểm lệnh tới trong dòng âm thanh, không theo lúc người nói bắt đầu**. Tín hiệu duy nhất là lệnh của người dùng (`POST /session/lane`); engine không có nhận dạng ngôn ngữ, không có mốc "bắt đầu nói" nào để gán lùi.

Hai điều kiện nảy sinh:

- Đoạn bắt đầu *trước* lệnh được làn cũ nhận trọn (kể cả nếu người đó đã nói tiếng của làn mới).
- Phần tiếng nói của đoạn mới *trước lệnh*: làn cũ nhận nhưng nếu ngắn hơn `vad_min_speech_ms = 250` thì VAD không mở đoạn nên không có câu nào; làn mới không nhận (không tiền đệm). Từ rơi khỏi cả hai làn.

### Đối chiếu với dấu thời gian của JSON

Mốc thời gian của clip trong tệp trộn 3 làn (`packaging/p010_app_smoke.py:build_wav`, dòng 41-52 và 199-201; độ dài clip đọc một lần từ phần đầu tệp WAV, ngoài `results/`): vi cắt ở 60 s + 1 s im lặng; en 45,80 s (**không phải 60 s**: `min(độ dài, 60)`); de 6,37 s ×3 mỗi lần cách 1 s. Tổng 129,91 s, khớp `audio_duration_ms` 129930 trong nhật ký.

| Clip | Bắt đầu – kết thúc (s, trong dòng) |
|---|---|
| vi (cắt) | 0 – 60,0 |
| en | 61,0 – 106,8 |
| de #1 | 107,8 – 114,17 |
| de #2 | 115,17 – 121,54 |
| de #3 | 122,54 – 128,91 |

| Tệp | Lệnh sang làn 2 (lệch so với đầu clip en) | Lệnh sang làn 3 (lệch so với đầu de #1 / #2 / #3) |
|---|---|---|
| P-010 26/11 | 62,3 s (+1,3 s) | 122,7 s (+14,9 / +7,5 / **+0,16** s) |
| 27/11 (P-010 = P-012) | 61,5 s (+0,5 s) | 122,9 s (+15,1 / +7,7 / **+0,36** s) |

Kịch bản đặt lệnh thứ hai ở 122,5 s theo giả định "en dài 60 s" (60+1+60+1 = 122). Clip en thật chỉ 45,8 s, nên de #1 và de #2 phát trong lúc làn en vẫn nghe, đúng như quan sát. `lane_switched` ghi `mono_ms` nhưng không ghi `stream_ms` (hợp đồng, `data_schema.yaml:607`); lệnh được tính vào dòng âm thanh bằng `at_s` của harness (cho phép lệch vài chục ms; G1 đo p95 38 ms).

## 3. Phân loại nguyên nhân

| Loại | Kết luận | Bằng chứng |
|---|---|---|
| **(a)** người nói bắt đầu trước khi lệnh tới, hành vi đúng theo hợp đồng | **Phải: đây là nguyên nhân của đoạn de ở làn en**, cả P-010 lẫn P-012 | Hai (lần 26/11) hoặc một đoạn gộp (lần 27/11) de, đúng bằng số clip de kết thúc **trước** lệnh (`de_clips_ended_before_lane3_cmd = [1, 2]`), id 18+19 và 17. Đoạn de #3, bắt đầu **sau** mốc chuyển, ở làn 3 (id 20 và 18), 0 đoạn de ở làn en sau lệnh. Kịch bản sai lịch ở **tầng harness** (P-010 báo "không phải lỗi sản phẩm"; được xác nhận) |
| **(b)** đoạn đang mở lúc chuyển bị chốt vào làn cũ | **Không thấy là lỗi** | Là quy tắc hợp đồng. G1 sau sửa: 173/173 đúng làn ở hai cấu hình, `wrong_lane` 0, `translation_on_wrong_lane` 0, `timeline_order_inversions` 0. Mọi "lẫn làn" cũ của G1 là cùng các mục "mất" và do vị trí báo `end_stream_ms` (E-016), đã sửa |
| **(c)** lỗi khác | **Một khoảng trống thiết kế, mất từ ở đầu đoạn, chưa đo trực tiếp** | Không có tiền đệm cho làn mới (mục 2). Dấu hiệu gián tiếp, nhất quán qua hai biến: (i) đoạn de #3 ở làn 3 dài **11 từ** khi lệnh tới +0,16 s, **9 từ** khi tới +0,36 s (cùng một clip, tất định); P-010 báo nghe đủ phần mở đầu ở lần 26/11. (ii) Hai đoạn đầu của làn en: **14 từ** khi lệnh +1,3 s, **16 từ** khi +0,5 s (đồng hướng). (iii) Đoạn vi cuối: **20 từ** (lệnh +1,3 s) so với **18 từ** (+0,5 s): làn vi nhận thêm đầu clip en, làn en mất đúng chỗ đó. Cả ba là số từ, tổ hợp tách đoạn có thể khác nhau; **cần stream_ms và chữ đoạn đầu để khẳng định** (không có trong `results/`) |

**Loại (c) có mất đoạn hay mất bản dịch không?** Không: mọi lần chạy 3 làn có final = dịch (20=20, 18=18), id liền (1..N), `chunks_dropped` 0, G1 `lost` 0. Chỉ mất **từ ở đầu** một đoạn. Điều kiện dừng của plan ("mất đoạn hoặc mất bản dịch") **không** thỏa; ghi ở đây để Orchestrator thấy rõ, vì mất từ ở đầu câu có thể bị người dùng cuối coi là lỗi.

## 4. Đề xuất cho bản sau (không viết code)

| # | Đề xuất | Đụng hợp đồng? | Ghi chú |
|---|---|---|---|
| F1 | **Tiền đệm cho làn đóng cổng**: `recognize_speech` giữ vòng đệm `GATE_PREROLL_MS` (hằng có tên trong `configs.toml`, đề xuất khởi điểm 800-1000 ms, **chốt bằng đo**) cho làn đóng; khi cổng mở, đưa đoạn đệm vào VAD mới trước khối đầu. Nên chỉ phát lại phần đệm **từ điểm im lặng cuối cùng** (hoặc từ lúc làn cũ mở đoạn đang dở) để khỏi nhồi đuôi lời người nói trước vào làn mới | **Không đổi kiểu hay điểm giao tiếp.** Chú thích `data_schema.yaml:554` ("làn nào được nhận âm thanh *mới*") nên được Orchestrator đọc lại; có thể giữ nguyên hoặc làm rõ. Cần đồng ý của chủ dự án nếu thêm câu vào hợp đồng | Sửa nhỏ, gói trong một workflow. Rủi ro: câu của người nói trước bị đọc hai lần (một ở làn cũ, một ở làn mới) nếu phần đệm bao cả đuôi |
| F2 | **Gán theo lúc bắt đầu nói** (tùy chọn): khi lệnh tới và làn cũ có đoạn mở bắt đầu < `B` ms trước, giao đoạn đó cho làn mới (hủy ở làn cũ) | **Có**: đổi quy tắc "làn tạm dừng chốt nốt câu dở" ở `data_schema.yaml:106, 554`; phải mở lại Điều khoản | Làm đúng khi người dùng bấm muộn; làm sai khi người nói kế tiếp nói chồng đuôi người trước. Chỉ làm nếu F1 đo xong vẫn chưa đủ |
| F3 | Sửa **kịch bản kiểm khói P-0xx**: lịch lệnh lấy từ độ dài clip thật (`build_wav` đã biết độ dài; ghi `stream_ms` dự kiến của từng đầu clip vào JSON) thay vì số cứng 61,5/122,5; thêm dấu `stream_ms` vào bản tóm tắt `final_texts` | Không (packaging) | Nếu không sửa, mỗi lần chạy 3 làn lại sinh một "đoạn lọt làn" giả. Cũng sửa tiền tố tệp (D12) để tệp P-012 khỏi trùng tệp P-010 |
| F4 | Release notes 5.0.0 (L4): nêu rằng khi bấm đổi làn **sau** khi người nói bắt đầu, vài từ đầu có thể bị bỏ hoặc nhận nhầm sang làn cũ; bấm trước khi người kế tiếp nói khoảng một giây | Không | Mô tả đúng hành vi hiện tại |

**Cần đo gì để kiểm bản sau:**

1. **G1 lặp lại với nhóm D "đổi khi vừa bắt đầu nói"**: lệnh tới +0, +0,2, +0,5, +1,0, +1,5 s sau đầu tiếng nói của lượt kế, đủ hai chiều (vi→en, en→vi) và thêm de. Đo: số đoạn sai làn (kỳ vọng 0), **số từ đầu bị mất so với phiên một làn cùng clip** (đếm từ, không in chữ), số đoạn/bản dịch mất (kỳ vọng 0).
2. **Bộ chồng nhau**: lượt kế bắt đầu 100-700 ms trước khi lượt trước dứt. Kiểm F1 không làm trùng câu (mỗi `segment_id` một lần, `final_emitted` = bản dịch) và F2 (nếu làm) không hủy câu của người trước.
3. **Phiên 3 làn sửa lịch (F3)**, mỗi tổ hợp lệnh/clip ≥ 10 lần để có phương sai (hiện chỉ 1 lần mỗi mốc; hai mốc +0,16 s và +0,36 s đã cho 2 từ chênh nhau).
4. Giữ các tiêu chí cũ của G1: p95 chuyển làn (a) ≤ 300 ms, 0 mất câu, `wrong_lane` 0, `seq` WS liền, RAM.

## Chưa kiểm

- Chữ của đoạn đầu clip và `stream_ms` của từng đoạn trong phiên 3 làn (nằm ở nhật ký engine trong thư mục dựng ngoài `results/`; không đọc theo quy tắc phiên). Vì vậy loại (c) là suy luận từ số từ.
- Phản ứng của làn mới khi lệnh đến giữa lúc nói ở mọi bộ dữ liệu khác (G1 không phủ).
- Nhãn ngôn ngữ của đoạn (de/en) trong script là heuristic đếm từ dừng; chỉ dùng để gắn nhãn. Khớp với lịch clip về **số lượng** (số đoạn nhãn de ở làn en = số clip de kết thúc trước lệnh; đoạn nhãn de ở làn 3 = 1), không đối chiếu từng đoạn với clip vì thiếu `stream_ms`.
- Độ dài clip (vi/en/de) đọc từ tiêu đề WAV một lần, ngoài `results/`; tổng khớp nhật ký 129,91 s so với 129,93 s.
- Chỉ một giọng, ba nguồn vi/en/de; de chỉ giọng nam (L3).

## Khối checkpoint

```
workflow: scripts/lane_switch_review (ngoài layer; chỉ đọc results/)
phiên: S-031 (đợt 96), 27/11/2026
xong: bảng tần suất 5 tệp lanes3 + 4 tệp G1; cơ chế (translate_live/services.py:997-1030, recognize_speech/services.py:447-462, 724-729, 761-803); phân loại a/b/c; đề xuất F1-F4
chưa kiểm: loại (c) bằng stream_ms và chữ; đổi làn giữa lúc nói (không có dữ liệu)
không làm: không sửa engine, không chạy engine, không in chữ
```
