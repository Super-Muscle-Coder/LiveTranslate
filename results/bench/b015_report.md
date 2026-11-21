# B-015 — A0 đo nền: chốt câu và dấu câu trên lời nói dài (chỉ bộ dev)

**Nhãn bắt buộc:** FLEURS = dữ liệu dựng từ âm thanh thật, nối khác người nói cùng giới tính. L2-ARCTIC = dữ liệu dựng từ âm thanh thật, nối câu của cùng một người nói. Ranh giới là chỗ nối nhân tạo (nhịp nghỉ chọn theo hạt), không phải nhịp nói tự nhiên: đây là **số nền để so trước/sau A1, A2**, không đại diện lời nói tự nhiên.

**Kết luận:** xong phần đo. 8 lần chạy (4 bộ `v5dev-*` x 2 lần), engine 4.0.1, gói `packs_release_v4`, log_text bật, máy chuẩn i5-12450HX, chỉ CPU. Không chạy `v5test-*` (scorer cũng từ chối `dataset_id` bắt đầu bằng `v5test-`). Hợp đồng 2.4.0, workflow `score_longform`, lệnh `bench longform-score`. Test: bench toàn bộ **894 passed + 11 skipped** x3; contract + build_pack **235 passed**.

## Điều đáng chú ý
1. **Không câu nào dài hơn 9 s.** VAD cắt cưỡng bức khoảng mỗi 8 s (91 sự kiện `forced_cut` ở bộ en r0), nên tỉ lệ câu dài hơn 15 s là 0 ở cả 4 bộ. Vấn đề của lời nói dài lúc này là **cắt ở chỗ không đúng ý** (F1 ranh giới thấp), không phải câu quá dài theo giây. Theo số từ: vi 3,9% câu dài hơn 30 từ, en 1,2%, ru và en-l2vi 0.
2. **Số câu chốt nhiều hơn câu gốc** (vi 406/220, en 330/254, ru 348/222, en-l2vi 594/594). Precision ranh giới thấp (0,09-0,25 ở vi/en/ru) vì engine cắt thêm giữa câu (cắt cưỡng bức, nghỉ ngắn trong câu).
3. **Dấu câu:** ASR vi, en, ru sinh dấu `.`; en sinh thêm `,` (F1 0,74). `?` và `!` bằng 0 ở mọi bộ có dấu (ASR không sinh, hoặc bộ gốc có rất ít). ASR vi và ru không sinh `,`.
4. **ru F1 ranh giới 0,11, thấp bất thường.** Ở clip đầu, câu chốt của engine dứt sớm hơn ranh giới gốc 0,7-2,7 s (chưa điều tra nguyên nhân). Cửa sổ khoảng lặng rộng hơn ([position-500, next_start+500]) chỉ nâng lên 0,139, nên không phải do định nghĩa dung sai (`b015_diag_gap_window.txt`, chẩn đoán phụ ngoài hợp đồng).
5. **Hai lần chạy trùng nhau gần như tuyệt đối** (cùng số câu, cùng ranh giới; chỉ p95 chốt câu lệch tới 80 ms ở en). Độ dao động giữa các lần chạy nhỏ.

## Bảng chỉ số
| bộ | lần | câu chốt | giây trung vị/p90/p99/max | từ trung vị/p90/p99/max | >15 s | >30 từ | cắt vụn | F1 ranh giới (P/R) | chốt câu p50/p95 (ms) |
|---|---|---|---|---|---|---|---|---|---|
| v5dev-vi | r0 | 406 | 5.1/8.6/9.0/9.0 | 15/28/34/35 | 0.000 | 0.039 | 0.071 | 0.322 (0.24/0.49) | 547/1437 |
| v5dev-vi | r1 | 406 | 5.1/8.6/9.0/9.0 | 15/28/34/35 | 0.000 | 0.039 | 0.071 | 0.322 (0.24/0.49) | 547/1406 |
| v5dev-en | r0 | 330 | 5.8/8.6/9.0/9.0 | 14/24/31/33 | 0.000 | 0.012 | 0.073 | 0.286 (0.25/0.34) | 1421/2516 |
| v5dev-en | r1 | 330 | 5.8/8.6/9.0/9.0 | 14/24/31/33 | 0.000 | 0.012 | 0.073 | 0.286 (0.25/0.34) | 1422/2594 |
| v5dev-ru | r0 | 348 | 5.4/8.6/9.0/9.0 | 11/19/22/24 | 0.000 | 0.000 | 0.057 | 0.114 (0.09/0.15) | 547/1187 |
| v5dev-ru | r1 | 348 | 5.4/8.6/9.0/9.0 | 11/19/22/24 | 0.000 | 0.000 | 0.057 | 0.114 (0.09/0.15) | 547/1187 |
| v5dev-en-l2vi | r0 | 594 | 3.0/7.5/8.8/9.0 | 7/17/23/26 | 0.000 | 0.000 | 0.101 | 0.664 (0.66/0.66) | 968/2140 |
| v5dev-en-l2vi | r1 | 594 | 3.0/7.5/8.8/9.0 | 7/17/23/26 | 0.000 | 0.000 | 0.101 | 0.664 (0.66/0.66) | 969/2141 |

F1 ranh giới theo mức khoảng lặng (lần r0; trong ngoặc: tp/fp/fn)

| bộ | 150 ms | 250 ms | 350 ms | 600 ms | 900 ms |
|---|---|---|---|---|---|
| v5dev-vi | 0.25 (11/47/20) | 0.37 (17/45/13) | 0.40 (21/51/12) | 0.21 (12/67/24) | 0.37 (27/68/23) |
| v5dev-en | 0.20 (12/61/36) | 0.35 (14/31/20) | 0.25 (14/50/32) | 0.45 (21/33/19) | 0.22 (11/43/35) |
| v5dev-ru | 0.16 (8/54/29) | 0.08 (4/61/35) | 0.03 (1/45/26) | 0.12 (7/64/34) | 0.16 (8/56/30) |
| v5dev-en-l2vi | 0.31 (28/42/81) | 0.45 (38/33/60) | 0.71 (91/45/31) | 0.82 (106/37/9) | 0.86 (105/29/5) |

F1 dấu câu (lần r0; precision/recall trong ngoặc)

| bộ | `.` | `,` | `?` | `!` |
|---|---|---|---|---|
| v5dev-vi | 0.69 (0.55/0.93) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) |
| v5dev-en | 0.86 (0.76/0.99) | 0.74 (0.76/0.72) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) |
| v5dev-ru | 0.81 (0.71/0.93) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) |
| v5dev-en-l2vi | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) | 0.00 (0.00/0.00) |

5 câu chốt dài nhất theo số từ (dev, lần r0 mỗi bộ, cắt tại 30 từ)

- v5dev-vi, 35 từ: Trong số một ngàn bốn trăm người tham gia thăm dò ý kiến trước kỳ bầu cử liên bang năm hai ngàn không trăm mười số người phản đối việc …
- v5dev-vi, 35 từ: Mặc dù vậy bất cứ tình huống yêu cầu hay điều chỉnh nào đều không được gửi trực tiếp đến khách sạn mà phải được xử lý trước tiên thông …
- v5dev-vi, 34 từ: Nó sử dụng công nghệ vệ tinh cơ sở trái ngược với công nghệ radar mặt đất cơ sở cho phép kiểm soát viên không lưu định vị máy bay …
- v5dev-vi, 34 từ: Liên hợp quốc cũng hy vọng thông qua một khoản ngân sách để hỗ trợ các quốc gia đang chịu ảnh hưởng của sự nóng lên toàn cầu và chống …
- v5dev-vi, 34 từ: Không chỉ có đầm lầy và rừng ngập mặn các khu rừng này còn bao gồm một số khu vực còn sót lại của những khu rừng hùng vĩ từng …


## Cách tính (ghi rõ để so sau này)
- Câu phụ đề = `final_emitted` có chữ; bắt đầu = `stream_ms - value_ms` của `speech_end` cùng `stream_ms`; nếu câu dứt bằng `forced_cut` thì bắt đầu = lần cắt hoặc `speech_start` gần nhất trước nó (bản đầu của scorer tính sai chỗ này, cho câu dài 25-31 s; đã sửa, có test và phép cắn M7).
- Ranh giới của engine = điểm dứt từng câu, trừ câu cuối của đoạn. Ranh giới gốc = `position_ms` trong `answer_key`. Ghép một-một, ưu tiên cặp gần nhất, dung sai +-500 ms. Mỗi câu thừa không khớp tính cho mức khoảng lặng của ranh giới gốc gần nhất.
- Cắt vụn = câu ngắn hơn 1,5 s mà điểm dứt không nằm trong +-500 ms của ranh giới gốc hay cuối đoạn; mẫu số = tổng số câu chốt.
- Dấu câu: gióng từ bằng `difflib` giữa `reference_text` và chữ chốt của cả đoạn; chỉ so dấu ở từ gióng được. Từ không gióng được bị bỏ (chưa đo tỉ lệ từ gióng được).
- Độ trễ chốt câu = `value_ms` của `final_emitted`, p95 theo thứ hạng gần nhất.
- Số liệu thô: `results/bench/b015_scores_<bộ>.json`, `b015_scores/<bộ>/<run_id>/longform_score.json`; log chạy `b015_run_all.log`, `b015_run_rest.log`; test `b015_tests_1..3.txt` (`b015_tests_prefix_*` là hai lần chạy trước khi sửa lỗi bắt đầu câu và cập nhật test bảng lệnh, giữ lại làm bằng chứng).

## Chưa kiểm / hạn chế
- **Dấu câu en-l2vi không dùng được:** chữ gốc L2-ARCTIC **không có dấu câu** (0 dấu), còn ASR sinh dấu, nên F1 bằng 0 là do bộ đáp án, không phải lỗi engine. Scorer chỉ trả `null` khi *ASR* không có dấu, chưa có trường hợp "đáp án không có dấu". Đề nghị Orchestrator quyết định (vd. trả null khi đáp án không có dấu; đây sẽ là sửa mô tả hợp đồng).
- Bộ vi chỉ có giọng nam (FLEURS không có giọng nữ cho vi); FLEURS không có mã người nói nên không kiểm được trùng người nói; en giọng Việt chỉ có dev. Số nền là của các giọng này.
- Chưa tìm nguyên nhân ru ranh giới lệch 0,7-2,7 s (mục 4).
- Chưa đo tỉ lệ từ gióng được khi tính F1 dấu câu; chưa nghe âm thanh dựng; chưa kiểm tiếng lách cách ở chỗ nối.
- Chưa đối chiếu cảm nhận của chủ dự án với số nền (cổng của bậc A0).
- Chưa kiểm tải nền: S-021b có thể đã chạy song song ở một số lần (không ghi lại tải); độ trễ p95 của en cao hơn vi (2,5 s so với 1,4 s) nên chưa kết luận về tải máy.
- Chưa chạy bộ `v5test-*` (đúng theo plan).
- Ngưỡng 15 s / 30 từ / 1,5 s và dung sai 500 ms là tham số của lệnh chấm (lấy từ plan), không phải ngưỡng sản phẩm.

## Kiểm
- `bench\.venv\Scripts\python -m pytest bench\tests -q` x3: 894 passed, 11 skipped (94,9 s; 95,6 s; 95,4 s).
- Test mới: `tests/score_longform/test_sl_flow.py` (26 test), `tests/contract/test_b015_contract.py` (7 test). Phép cắn M1-M7 đều bị bắt (`b015_mutation.txt`).
- Sửa test cũ có lý do: `test_b008/test_b009` ghim hợp đồng 2.4.0; `test_main_b003` bảng lệnh có `longform-score` (tám lệnh).

## Khối checkpoint (giao thức 07)
```
# ===WCA-CHECKPOINT-START===
# workflow: score_longform
# clause: C
# component: adapters, services, routers (+ main.py lệnh longform-score)
# last_updated_by: coding-agent@2026-11-21#B-015
# EXPERIENCES:
#   - VAD cắt cưỡng bức ~8 s: câu sau forced_cut bắt đầu tại chỗ cắt, không phải speech_start cũ (lỗi đã bắt kịp, có test).
#   - Đáp án L2-ARCTIC không có dấu câu: F1 dấu câu en-l2vi vô nghĩa.
# UNSOLVED_PROBLEMS:
#   - ru: điểm dứt câu của engine lệch 0,7-2,7 s so với ranh giới gốc (chưa rõ nguyên nhân).
#   - Quy ước null của punctuation khi đáp án không có dấu cần Orchestrator quyết.
# EVIDENCE:
#   - pytest bench/tests -q x3: 894 passed, 11 skipped; contract+build_pack 235 passed; 8 lần chạy dev đã chấm.
# NOTES:
#   - Không chạy v5test-*. Số đo thô ở results/bench/b015_*.
# ===WCA-CHECKPOINT-END===
```
