# Báo cáo S-001b — quy tắc chia luồng CPU (nhận dạng, dịch, chạy đồng thời)

Soạn bởi coding agent, 21/10/2026, phiên 004 (S-001b-3). Tổng hợp dữ liệu phiên 002 (ASR), 003 (MT), 004 (đồng thời). Mọi số truy được về `tệp:dòng` (dòng 1-based của JSONL); bảng đầy đủ ở `s001b_report_tables.md` (sinh bằng `scripts/survey/s001b_make_report.py`). Đây là **số đo trên một máy** (i5-12450HX, bộ nhân giả lập bằng affinity, `core_limit_simulated: true`), không phải kết luận chọn mô hình; quy tắc ở mục 6 chỉ là **đề xuất** cho Orchestrator.

## 1. Đầu báo cáo

- Số dòng: ASR 37, MT 33, đồng thời 30 (24 cấu hình + 6 lượt lặp ô (3,2)). Tất cả `status: ok`, không cấu hình lỗi.
- `noisy_baseline`: 0 dòng trong cả ba tệp. `torch_imported`: 0 dòng true.
- Lệch bộ nhân so với plan: không (`SET_DEVIATIONS` rỗng).
- Dòng `low_sample` (dưới 10 câu dịch xong, đồng thời): 9 trên 30. Báo cáo này **không trích trung vị/p95 của các dòng đó**; chỉ nêu số câu xong và max.
- Biến thể đồng thời: `best_variant = default` ở cả ba bộ nhân (`s001b_best_variant.json`), nên không có cấu hình biến thể nào để đo trong phiên này.
- Sai lệch nhỏ cần biết: trường `session` của các dòng mt/concurrent ghi `S-001b-1` vì `s001b_common.py` (không được sửa) đặt cứng; giờ bắt đầu thực tế của đợt đo 1 là 19:25 (đã báo 19:30).
- Ngưỡng "xấu đi" trong Bảng A (trung vị > 1,15× trung vị tốt nhất của chuỗi) do báo cáo tự đặt để đánh dấu, không phải ngưỡng của hợp đồng hay Bảng 7.2.

## 2. Nhận dạng (Bảng A trong `s001b_report_tables.md`)

Quan sát có số, Zipformer-vi, đoạn 10 s:

| Bộ nhân (CPU logic / nhân vật lý) | Số luồng tốt nhất (RTF trung vị) | Từ đâu xấu hơn 1 luồng | Nguồn |
|---|---|---|---|
| P2 (2/2) | 1 (0,0209) | 2 luồng đã xấu hơn: 0,0335 | asr:1, asr:2 |
| P2HT (4/2) | 2 (0,0165) | 3 luồng 0,0357 (xấu hơn 1 luồng 0,0209) | asr:5, 6, 7 |
| P4 (4/4) | 2 (0,0149) | 3 luồng 0,0238 > 1 luồng 0,0208; 4 luồng 0,0608 | asr:10-13 |
| P4HT (8/4) | 2 (0,0179) | 4 luồng 0,0274 > 1 luồng 0,0235 | asr:16-18 |
| E4 (4/4) | 2 (0,0357) | 3 luồng 0,0875 > 1 luồng 0,0574; 6 luồng 0,1925 | asr:22-27 |

Parakeet 0.6B: P4 tốt nhất ở 2 luồng (0,0775, asr:29), 3 luồng 0,1027 (asr:30); E4 2-4 luồng gần ngang nhau (0,2264 / 0,2234 / 0,2299, asr:34-36), 6 luồng 0,4535 (asr:37) và 1 luồng 0,4321 (asr:33).

- Ở mọi bộ nhân, số luồng tốt nhất của Zipformer-vi là **2**, kể cả bộ 8 CPU logic (P4HT): nhiều hơn 2 luồng không nhanh hơn.
- `cpu_over_wall` của 1 luồng ≈ 1,0 (asr:10 0,993; asr:22 0,975). Với 2 luồng trên bộ 4 CPU logic là **3,9** (asr:11 3,909; asr:23 3,874), tức hai luồng nhận dạng làm tiến trình dùng gần đủ 4 CPU logic. Trên P4HT 4 luồng là 7,6 (asr:18). Quan sát này nhất quán với chờ bận nhưng **không chứng minh** (sherpa-onnx 1.13.8 không phơi tùy chọn tắt chờ bận, `s001b_spin_api_check.json`; chưa kiểm được trực tiếp).
- Số luồng hệ điều hành của tiến trình sherpa = 15 + 3·(t−1) (`s001b_os_threads.json`), tức không chỉ `num_threads` luồng tính.

## 3. Dịch envit5 vi-en (Bảng B)

- Mặc định: nhanh nhất ở 4 luồng trên cả ba bộ (P4 0,0718 s/câu mt:9; P2HT 0,0864 mt:4; E4 0,1380 mt:14), 6 luồng xấu đi (P4 0,1228 mt:10; E4 0,1733 mt:15; P2HT 0,1278 mt:5). Từ 1 lên 2 luồng cải thiện lớn (P4 0,1485 → 0,0894, mt:6, mt:7).
- Biến thể tắt chờ bận (`OMP_WAIT_POLICY=PASSIVE`, `KMP_BLOCKTIME=0`; cả hai áp dụng được với `libiomp5md.dll`): `cpu_over_wall` giảm (P4 2 luồng 1,44 so với 1,97) nhưng **chậm hơn** ở mọi ô, ví dụ P4 2 luồng 0,1353 / 0,1334 so với 0,0894 (mt:19, mt:28 so với mt:7); E4 2 luồng 0,2894 / 0,2743 so với 0,1618 (mt:22, mt:31 so với mt:12). Kết luận có số: tắt chờ bận ở CTranslate2 không cải thiện tốc độ dịch khi chạy riêng; chưa đo nó có chữa quá tải khi chạy cùng nhận dạng không (ngoài phạm vi: `best_variant = default` nên plan không đo).

(`mt:N` = `s001b_mt_threads.jsonl:N`; `asr:N` = `s001b_asr_threads.jsonl:N`.)

## 4. Chạy đồng thời Zipformer-vi + envit5 (Bảng D)

Dịch s/câu (trung vị), số câu xong trong 60 s ở ngoặc; chỉ trích dòng không `low_sample`:

| (ASR,MT) | Tổng luồng | P2HT | P4 | E4 |
|---|---|---|---|---|
| (1,1) | 2 | 0,178 (325) c:1 | 0,176 (327) c:2 | 0,283 (205) c:3 |
| (1,2) | 3 | 0,151 (372) c:4 | 0,111 (513) c:5 | 0,191 (300) c:6 |
| (1,3) | 4 | 0,127 (436) c:7 | **0,099 (568)** c:8 | 0,163 (349) c:9 |
| (2,1) | 3 | 0,256 (225) c:10 | 0,314 (191) c:11 | 0,345 (170) c:12 |
| (3,1) | 4 | 0,352 (164) c:13 | 0,354 (165) c:14 | 0,493 (120) c:15 |
| (2,2) | 4 | 1,037 (58) c:16 | suy biến (7) c:17 | suy biến (3) c:18 |
| (3,2) | 5 | suy biến (6) c:19 | 1,762 (21) c:20 | suy biến (1) c:21 |
| (4,2) | 6 | suy biến (1) c:22 | suy biến (1) c:23 | suy biến (1) c:24 |

(`c:N` = `s001b_concurrent_threads.jsonl:N`.)

- Các cặp **ASR 1 luồng** (ba hàng đầu) cho dịch 0,10-0,28 s/câu và RTF nhận dạng 0,023-0,065 ở mọi bộ nhân, kể cả khi tổng luồng bằng số CPU logic (cặp (1,3), tổng 4).
- Cặp **ASR ≥ 2 luồng** kém hơn rõ: (2,1) 0,26-0,35 s/câu dù chỉ tổng 3 luồng; (2,2) tổng 4 = số CPU logic đã suy biến ở P4 và E4 (7 và 3 câu xong, max 17,5 s và 33,0 s, c:17, c:18) và chỉ 58 câu ở P2HT (trung vị 1,037 s, p95 2,214 s, c:16).
- Tổng luồng bằng số CPU logic **không đủ** để an toàn: (1,3) tốt, (2,2) suy biến, cùng tổng 4. Khác biệt nằm ở số luồng nhận dạng, khớp với `cpu_over_wall` của nhận dạng 2 luồng ≈ 3,9 ở mục 2.
- `cpu_over_wall` của cả tiến trình ở mọi dòng đồng thời đều gần số CPU logic (1,9 → 3,98), nên chỉ số này **không phân biệt** cấu hình tốt và xấu ở chế độ đồng thời; phân biệt bằng số câu dịch xong.
- RTF nhận dạng trong chế độ đồng thời vẫn rất thấp (≤ 0,11 ở mọi dòng, c:24 cao nhất 0,110), tức nhận dạng hầu như không bị ảnh hưởng; người chịu thiệt là dịch.

### Độ lặp lại ô quá tải (3,2) — 3 lượt mỗi bộ nhân

| Bộ nhân | Lượt 1 (câu xong; trung vị) | Lượt 2 | Lượt 3 |
|---|---|---|---|
| P2HT | 6 (suy biến) c:19 | 10; 4,991 s c:25 | 10; 4,478 s c:28 |
| P4 | 21; 1,762 s c:20 | 14; 3,724 s c:26 | 15; 3,221 s c:29 |
| E4 | 1 (suy biến) c:21 | 1 (suy biến) c:27 | 1 (suy biến) c:30 |

Trung vị của ô P4 chênh gấp 2,1 lần giữa ba lượt (1,76-3,72 s), vì vậy **không trích một con số cho vùng quá tải**; chỉ trích "6-21 câu dịch xong trong 60 s ở P2HT/P4, 1 câu ở E4, trung vị từ 1,8 s trở lên". Ô E4 suy biến cả ba lượt (max 60,7-61,3 s).

## 5. Quan sát tổng hợp

1. Số luồng nhận dạng tốt nhất là 2 khi chạy riêng, nhưng khi phải chạy cùng dịch thì **1 luồng** cho kết quả tốt nhất cho dịch với RTF nhận dạng vẫn rất thấp.
2. Dịch hưởng lợi đến 3-4 luồng (mục 3) và 6 luồng xấu đi; trong chế độ đồng thời, (1,3) là cấu hình dịch nhanh nhất ở P4 và P2HT.
3. Mọi cấu hình có ASR ≥ 2 luồng và MT ≥ 2 luồng (cặp (2,2), (3,2), (4,2)) rơi vào vùng suy biến hoặc rất chậm trên cả ba bộ.
4. Số nhân vật lý của bộ (`physical_cores_in_set`) không giải thích riêng được dữ liệu: P2HT (2 nhân, 4 CPU logic) và P4 (4 nhân, 4 CPU logic) đều tốt ở (1,3). E4 chậm hơn P-core 1,5-2 lần ở mọi cặp tốt (c:3, c:6, c:9).

## 6. Đề xuất quy tắc chia luồng (chỉ là đề xuất)

| # | Ứng viên quy tắc | Bằng chứng | Hạn chế |
|---|---|---|---|
| R1 | Nhận dạng chạy cùng dịch: `asr_threads = 1` | (1,x) tốt ở cả ba bộ (c:1-9); (2,1) và (3,1) tệ hơn (c:10-15); (2,x≥2) suy biến (c:16-18) | Một lượt mỗi ô; RTF 1 luồng 0,021-0,057 đo bằng đoạn 10 s (asr:10, asr:22) |
| R2 | `mt_threads = min(3, số CPU logic khả dụng − 1)` khi chạy cùng nhận dạng | (1,3) dịch nhanh nhất (c:8: 0,099 s) và 568 câu/60 s | Chỉ kiểm trên bộ 4 CPU logic; chưa đo (1,4) hay trên bộ 6-8 CPU |
| R3 | Dịch chạy một mình: 4 luồng, không quá 4 | mt:9, mt:4, mt:14 tốt nhất; 6 luồng xấu (mt:5, 10, 15) | Một lượt, 10 lượt bên trong |
| R4 | Nhận dạng chạy một mình: 2 luồng (1 luồng nếu chỉ 2 CPU logic không HT) | asr:6, 11, 17, 23 tốt nhất; P2 là 1 (asr:1) | Chỉ có ích nếu không chạy cùng dịch (R1) |
| R5 | Không dùng `OMP_WAIT_POLICY`/`KMP_BLOCKTIME` làm biện pháp tăng tốc | mt:16-33 chậm hơn mặc định ở mọi ô | Chưa đo tác dụng trong chế độ đồng thời |
| R6 | Tổng luồng ≤ số CPU logic **không** thay cho R1 | (1,3) tốt, (2,2) suy biến cùng tổng 4 (c:8, c:17) | — |

Quy tắc tạm của audit S-001 (tổng ≤ số nhân vật lý − 1) quá chặt so với dữ liệu: (1,3) tổng 4 trên P4 chạy tốt.

## 7. Chưa kết luận được

- **Độ lặp lại:** mọi dòng vùng quá tải (cặp (2,2), (4,2) và (3,2) ngoài 3 lượt lặp) chỉ một lượt; các ô tốt cũng một lượt (sai số lặp ô ngắn đã biết ±20% từ audit S-001).
- Máy 4-6 nhân thật (không giả lập bằng affinity, không hybrid P/E): chưa có; chưa biết (1,3) có giữ trên CPU thật 4 nhân không HT.
- Ảnh hưởng của tiến trình nền thật (trình duyệt, họp video, Avast chạy; tải nền lúc đo 2-10%).
- Nguyên nhân gốc (chờ bận của ONNX Runtime) chưa chứng minh: không tắt được trong sherpa-onnx; DLL ONNX Runtime có khóa `session.intra_op.allow_spinning` nhưng sherpa không đặt (`s001b_spin_api_check.json`).
- Chưa đo (1,4) và các cặp có ASR 1 luồng ở bộ 8 CPU (P4HT).

## 8. Kết quả kiểm tùy chọn tắt chờ bận

- sherpa-onnx 1.13.8: không có tùy chọn từ Python (`sherpa_spin_option_reachable_from_python: false`); không đo nhận dạng tắt chờ bận.
- CTranslate2 4.8.3 dùng `libiomp5md.dll`; `OMP_WAIT_POLICY` và `KMP_BLOCKTIME` đều tìm thấy trong DLL và đều **có tác dụng đo được** (giảm `cpu_over_wall`), nhưng làm dịch chậm hơn (mục 3). Không giúp cải thiện chạy riêng; chưa đo chạy đồng thời.
