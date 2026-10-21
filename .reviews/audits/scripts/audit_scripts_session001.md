# Audit phiên 001 — scripts (khảo sát mô hình, phần 1)

Ngày: 20/10/2026 (tối, bản 1) và 21/10/2026 (bản 2, cuối) · Người audit: Orchestrator · Phiên được audit: `coding-agent@2026-10-20#001` · Đối chiếu: `.plans/scripts/session001_plan.md` bản 1.1; CLAUDE.md 1.0. Hợp đồng 1.0.0 không liên quan phiên này.

**Trạng thái biên bản: CUỐI (bản 2, 21/10/2026).** Bản 1 (20/10) đối chiếu số liệu và đọc mã. Bản 2 thêm kết quả chạy lại: Orchestrator không có shell trên máy dự án nên **chủ dự án bấm chạy** `audit_s001_rerun.bat` (bộ lệnh và công cụ so sánh do Orchestrator viết, agent S-001 không dính vào); Orchestrator đọc lại 33 tệp JSON từng lượt, không chỉ bản tóm tắt. Chi tiết ở mục 9.

## 1. Kết luận

**Đạt có điều kiện (cuối).** Công việc làm đủ 7/7 việc, trung thực về những chỗ không làm được; mọi con số tôi truy được khớp dòng JSONL (bản 1). **Chạy lại 3 lần (bản 2): 7/11 ô lệch trung vị ≤15%** (5/5 ô ASR, 2/3 ô MT; lệch ≤12%); 4 ô vượt: 1 ô MT (23,4%, ô agent tự gắn cờ nhiễu) và 3 ô đồng thời (18,0%; 18,8%; và ô 3+2 luồng trên `E4` suy biến, mục 9). Không có chỗ nào cho thấy agent bịa hay bóp số. Mọi sửa số nằm ở **bảng sửa số, mục 9.3**: từ nay trích số theo bảng đó. Chưa lên "Đạt" vì một điều kiện còn mở, không thuộc phần việc của agent:

| # | Điều kiện | Tình trạng |
|---|---|---|
| C1 | Chạy lại phép đo ≥3 lần, lệch trung vị ≤15% (hoặc giải thích được) | **Đóng (21/10)**: 7/11 ô đạt; 3 ô vượt giải thích được một phần, ô thứ 4 là hiện tượng suy biến chứ không phải lệch số (mục 9.2) |
| C2 | Giấy phép: Zipformer-vi và envit5 chưa có văn bản gốc của tác giả | **Mở**: cổng chặng 0 chưa đóng (mục 5, D2) |
| C3 | Sửa 3 điểm trong báo cáo (D1 phần lời giải thích, D4 chữ "p95", D3 dòng trùng) | **Đóng**: ghi thành bảng sửa số ở mục 9.3; không cần agent làm lại, và S-001b không được sửa tệp S-001 |

Tiêu chí hoàn tất của plan (bảng trong plan):

| Tiêu chí | Kết quả |
|---|---|
| `pip check` sạch, ghim chính xác | **Đạt (21/10)**: `pip check` = "No broken requirements found"; `requirements-survey.txt` 45 dòng ghim `==` |
| `verify_models.py` 0 lệch | **Đạt (21/10)**: 15 mô hình, 92 tệp băm, 0 lệch, 0 thiếu. SHA-256 tarball Zipformer-vi và Moonshine-base cũng trùng giá trị tôi tính độc lập (bản 1) |
| Giấy phép | 9/11 thành phần có văn bản; 2 mục "không đọc được" nằm đầu báo cáo, đúng yêu cầu trung thực của plan |
| 3 tệp JSONL đủ cấu hình, đủ trường | Đạt (300 / 24 / 12 dòng; tôi tự đếm; `torch_imported` false ở mọi dòng; `affinity_set`, `baseline_cpu_pct`, `noisy_baseline` có đủ) |
| Báo cáo truy được tới JSONL | Đạt (mục 2) |
| Không ghi ngoài phạm vi | **Đạt (21/10)**: `git status` chỉ có tệp sửa của Orchestrator (`.gitignore`, `CLAUDE.md`, roadmap, plan và prompt S-001) cùng 3 thư mục mới được phép (`.reviews/audits/scripts/`, `results/survey/`, `scripts/survey/`); không tệp cũ nào trong `scripts/` bị đổi. Số dòng JSONL lúc chạy lại (300/24/12/20/2) bằng lúc audit bản 1. Giới hạn: đếm dòng không phải băm; chưa có commit để so |
| Checkpoint | Đã đọc đầu `survey_main.py`: đủ EXPERIENCES, UNSOLVED_PROBLEMS, EVIDENCE; `last_updated_by` đúng dạng `#001`; thời điểm từ đồng hồ |
| Không dùng GPU | Không thấy dấu hiệu nào trong mã (`device="cpu"`) |

## 2. Tôi tự kiểm lại

| Phép kiểm | Cách làm | Kết quả |
|---|---|---|
| Số trong báo cáo so với JSONL (ASR) | Tự đọc `s001_asr_speed.jsonl`, đối chiếu 20 ô bảng 3.1, 5 ô nêu trong phần "Quan sát" (dòng 25, 57, 214, 33, 129), 12 ô bảng chữ tạm | **37/37 khớp** đến 3 chữ số thập phân |
| Số trong báo cáo so với JSONL (MT) | Đọc 24 dòng `s001_mt_speed.jsonl`, đối chiếu 16 ô bảng 3.2 và nạp lạnh/ấm | **Khớp tất cả** |
| Số trong báo cáo so với JSONL (đồng thời) | Đọc 12 dòng, đối chiếu cả 12 hàng bảng 3.3 gồm CPU p95, RSS, số câu | **Khớp tất cả** |
| Cờ `noisy_baseline` | Đếm lại | ASR 0/300; MT 5/24 (dòng 14, 20, 21, 22, 23); đồng thời 0/12. **Khớp báo cáo** |
| Trung vị/p95 tính lại từ mảng thô | `numpy` trên `rtf` và `decode_seconds` của từng dòng | Trung vị khớp trong sai số làm tròn 4 chữ số của mảng. "p95" của agent là xếp hạng gần nhất trên 10 mẫu, tức **bằng giá trị lớn nhất** (điểm D4) |
| SHA-256 tarball | Tôi tải tarball Zipformer-vi tại sandbox của tôi và tính trước (`48d0fdc9…1938`); Moonshine-base (`21870cec…4e5e`) | **Trùng** `s001_models.jsonl` dòng 2 và 16 |
| ID/commit mô hình | So bảng Việc 2 với `s001_models.jsonl` | 7/7 `revision_match: true` |
| Thời gian | So `mtime` tệp và `recorded_at` | ASR 14:28-16:23; MT 16:23-16:46, ngắt khi chủ dự án tắt máy, chạy tiếp 18:24-18:50; đồng thời 18:50-19:11. Khớp lời kể trong báo cáo. Mã `bench_mt.py`/`bench_concurrent.py` sửa lúc 16:46:53, ngay sau 13 dòng đầu: đúng như báo cáo (chỉ thêm cơ chế bỏ qua cấu hình đã ghi) |
| Đọc mã đo | `survey_common.py`, `bench_asr.py`, `bench_mt.py`, `bench_concurrent.py` | Mỗi cấu hình một tiến trình riêng; affinity đặt trước khi nạp mô hình; bỏ 1 lượt làm nóng; đo tải nền trước khi chạy; RSS đỉnh lấy trước lần nạp lại; không import torch (PhoWhisper dùng log-mel numpy). Không thấy lỗi phương pháp ở mức làm sai số |
| Đã kiểm ở bản 2 (21/10) | Chạy lại phép đo; `pip check`; `verify_models.py`; `git status`; tệp mô hình có trên đĩa | Mục 9 |
| **Vẫn không kiểm được** | Chất lượng chuyển đổi envit5 (CT2-int8 so với bản gốc) | Việc của S-002 (T-S001-5) |

## 3. Đối chiếu từng việc của plan

| Việc | Đánh giá |
|---|---|
| 1 Môi trường | Đúng plan. `s001_env.jsonl` 2 dòng, `deviations` rỗng. Dòng 2 ghi `torch 2.14.1+cpu` trong venv (plan cho phép, chỉ để chuyển đổi). Chấp nhận |
| 2 Tải mô hình | Đúng plan, có sai khác nhỏ: `s001_models.jsonl` có 20 dòng cho 15 mô hình vì tệp là append-only (envit5 có 3 dòng: 1 thất bại, 2 thành công; 3 mô hình CT2 khác có hai dòng do `hash_converted.py` ghi thêm). Plan ghi "một dòng cho mỗi mô hình": **sai khác nhẹ, chấp nhận** vì không mất thông tin (D3) |
| 3 Giấy phép | Đúng tinh thần plan, **trung thực**: hai mục không đọc được, bản chụp Apache của Zipformer-vi được ghi rõ là văn bản chuẩn từ apache.org chứ không phải của nhà phát hành |
| 4 Tốc độ ASR | Đúng plan: 5 mô hình × 3 bộ nhân × 4 mức luồng × 2 độ dài + chữ tạm cho 2 mô hình + nạp lạnh/ấm. Hạn chế đã tự nêu: Moonshine đoạn 10 s bị **cắt** từ âm thanh của nhà phát hành (0,418 vòng) |
| 5 Tốc độ MT | Đúng plan: 24 cấu hình, greedy, tiền tố envit5 được cắt ở đầu ra, 0 đầu ra rỗng |
| 6 Đồng thời | Đúng plan: 4 cấu hình × 3 bộ nhân. Báo cáo tự nêu ASR giải mã liên tục là tải nặng hơn thực tế |
| 7 Báo cáo | Đúng khuôn. Điểm cần sửa: D1 (lời giải thích), D4 |
| Dừng và báo khi | Không vi phạm điều nào cần dừng. Cần chú ý: agent **không hỏi** và tự xử lý chặn TLS của AVG bằng bộ chứng chỉ xuất từ kho Windows (vẫn xác minh chứng chỉ, không tắt diệt virus, không `--trusted-host`). Chấp nhận: đúng "phương án an toàn nhất" của mục quy tắc quyết định |
| Ghi ngoài phạm vi | Không thấy. `_ca_bundle.pem` nằm trong `E:\LiveTranslate_models\` (được phép) |

## 4. Phép cắn

| Phép cắn | Kết quả |
|---|---|
| Công cụ so sánh của tôi (`summarize_audit.py`) bắt được số chạy lại lệch >15% | **Bắt được**: thử bằng dữ liệu giả lập, ô lệch 36,7% bị gắn `FAIL` |
| Cờ `noisy_baseline` có bật khi máy bận không | **Bắt được (21/10)**: bước 5 chạy 10 tiến trình đốt CPU rồi đo: `baseline_cpu_pct` 84,19% → `noisy_baseline=true`. Trong 33 lượt chạy lại, tải nền 2,3-12,1%, không lượt nào bị cờ |
| Phiên khảo sát không có kiểm thử đơn vị để cắn | Không áp dụng |

## 5. Điểm lệch và nhận xét

| # | Điểm | Bằng chứng | Mức | Đề xuất |
|---|---|---|---|---|
| D1 | **Lời giải thích sai/không đủ bằng chứng về "đồng thời chậm"**. Báo cáo viết "luồng ASR chiếm hầu hết CPU". Dữ liệu cho thấy một hiện tượng khác: **tranh chấp khi tổng luồng vượt số nhân**. E4: tổng 4 luồng (3+1) dịch 0,635 s [conc 2]; tổng 5 luồng (3+2) dịch 7,075 s [conc 3]: chậm gấp 11 lần khi thêm 25% luồng. P4: 0,431 s [6] lên 2,948 s [7]. Chia CPU công bằng chỉ cho chậm khoảng 1,25 lần. `full` (12 nhân logic) không bị. Cùng dấu hiệu ở phép đo ASR riêng lẻ: Zipformer E4 2 luồng 0,036 [9], 4 luồng 0,126 [25] (gấp 3,5 lần). Giả thuyết mạnh nhất: các luồng chờ bận (spin-wait) của ONNX Runtime/CTranslate2 giành nhân khi quá tải. Đây **chưa phải kết luận**, cần thử | `s001_concurrent.jsonl` dòng 2-3, 6-7; `s001_asr_speed.jsonl` dòng 9, 17, 25, 41, 49, 57 | **Cao**: quyết định cách chia luồng của engine (E-001, E-004, E-005) | Phiên nhỏ S-001b (mục 8): thử tắt chờ bận (`session.intra_op.allow_spinning=0` của ORT qua sherpa nếu có; `OMP_WAIT_POLICY=PASSIVE` cho CTranslate2), đo lại 6 ô. Giữa lúc chờ, coi **tổng luồng ≤ số nhân vật lý − 1** là quy tắc tạm cho Configs của engine |
| D2 | **Giấy phép chưa đóng**. (a) Zipformer-vi: kho nguồn chỉ có thẻ `apache-2.0` (README 31 byte), không LICENSE; nhà phát hành sherpa-onnx không ghi giấy phép. (b) envit5: thẻ `openrail` không xác định văn bản; không có danh sách hạn chế sử dụng để chép | `s001_license_check.md` | **Trung** (cổng chặng 0 có điều kiện "giấy phép gốc đã đối chiếu") | Orchestrator không kết luận pháp lý. Việc cần làm: mở thảo luận (Community tab) trên hai kho HF hỏi tác giả; trong lúc chờ, chủ dự án quyết định có chấp nhận "thẻ model card + văn bản Apache chuẩn" làm mức đối chiếu hay không (phương án dự phòng sạch nhất theo văn bản: PhoWhisper-small, có `LICENSE` BSD-3 của VinAI; OPUS-MT cũng chỉ mức thẻ như Zipformer-vi). Ghi thêm: dữ liệu huấn luyện 70k giờ của Zipformer-vi không rõ nguồn, nằm ngoài phạm vi phiên này |
| D3 | `s001_models.jsonl` 20 dòng cho 15 mô hình; báo cáo ghi "15 mô hình có bản ghi" | Mục 3, Việc 2 | Thấp | Ghi vào sổ; khi tổng hợp lấy dòng mới nhất mỗi tên |
| D4 | "p95" tính trên 10 lượt bằng xếp hạng gần nhất bằng giá trị lớn nhất, không phải phân vị thật | `survey_common.stats`; mảng thô | Thấp | Từ nay đọc "p95 của 10 lượt" là "max của 10 lượt"; phép đo quyết định cuối (O-4) dùng ≥100 mẫu |
| D5 | **Chuyển đổi envit5 chưa kiểm chất lượng**: `ct2-transformers-converter` hỏng với `transformers` 5.20.2; agent dựng tokenizer thay thế; cảnh báo `tie_word_embeddings` chưa điều tra; mới nhìn 3 câu mỗi chiều | `s001_models.jsonl` dòng 9, 13; báo cáo mục 1.3 | Trung | S-002 phải so đầu ra greedy của CT2-int8 với bản gốc `transformers` trên ≥100 câu (tỷ lệ trùng khớp). Khi viết plan B-001, ghim `transformers` 4.x để dùng được trình chuyển đổi chính thức, không dùng tokenizer thay thế |
| D6 | Nạp lạnh không tách được khỏi cache hệ điều hành; diệt virus chạy nên số "nạp lạnh" gần bằng "nạp ấm" (ví dụ 2,106 s so 1,989 s). **Không** kết luận được tiêu chí "khởi động lần đầu ≤ 25 s" | `s001_asr_speed.jsonl` dòng 8 | Thấp | Đo ở máy thử sạch/khởi động lại (O-4) |
| D7 | Tải nền các phép đo đồng thời là 12-14% (chỉ dưới ngưỡng 15%), dòng 5 là 5,2%. Máy chưa thật sự "yên" | `s001_concurrent.jsonl` | Thấp | Khi chạy lại, đóng thêm ứng dụng; so kết quả hai lần |
| D8 | Phát hiện thực chất đáng ghi nhận (không phải lỗi): Parakeet 0.6B giải mã lại cửa sổ 8 s trên `E4` 2 luồng mất p95 **1,845 s** [111], vượt ngưỡng 1,5 s; trên `P4` 0,775 s [143]. Zipformer-vi cùng điều kiện 0,316 s [15]. PhoWhisper-small `E4` 1 luồng RTF **0,956** [265], sát 1 | JSONL | Thông tin | Đưa vào O-3: đây là dữ liệu cho mục (2) danh sách cắt "chữ tạm trên máy tối thiểu" |

Điểm tốt đáng ghi: agent không tự ý rút ngắn ma trận đo khi bị hỏi (giữ đủ 60 cấu hình), không tắt diệt virus, tự nêu giới hạn của giả lập, và gắn nhãn dòng nhiễu thay vì xóa.

## 6. Việc tồn đọng

| Mã | Việc | Ai | Trạng thái |
|---|---|---|---|
| T-S001-1 | Chạy lại ≥3 lần, so với JSONL (C1) | Chủ dự án chạy bộ lệnh, Orchestrator đọc | **Đóng 21/10** (mục 9) |
| T-S001-2 | Hỏi tác giả Zipformer-vi (`zzasdf`) và envit5 (VietAI) về văn bản giấy phép (D2) | Chủ dự án | **Mở** |
| T-S001-3 | Phiên S-001b: thử tắt chờ bận, tìm quy tắc chia luồng (D1) | Orchestrator viết plan, coding agent chạy | **Mở**: plan sẵn (`session002_plan.md`, đã siết ngưỡng tải nền còn 10% sau bản 2); làm trước E-001 |
| T-S001-4 | Sửa tài liệu 02 Bảng 4.2 (Moonshine streaming small, Parakeet 110M không có trên sherpa-onnx) | Orchestrator | **Mở**, làm sau O-3 |
| T-S001-5 | So khớp CT2-int8 với bản gốc envit5 ≥100 câu (D5) | S-002 | **Mở** |
| T-S001-6 | Ghi "p95 của 10 lượt = max" và dòng trùng `s001_models.jsonl` (D3, D4) | Orchestrator | Đã ghi trong biên bản này |

## 7. Đề xuất sửa hợp đồng

Không. Phiên không đụng hợp đồng. Lưu ý cho thiết kế: số luồng cho ASR/MT là giá trị cấu hình (Configs của engine), không phải trường hợp đồng.

## 8. Tiếp theo

1. **Chủ dự án commit toàn bộ S-001** (`results/survey/`, `scripts/survey/`, `.reviews/audits/scripts/`, các tệp đã sửa) trước khi mở S-001b: cho mốc git sạch để lần sau so được "tệp S-001 không đổi".
2. **Mở S-001b** bằng `session002_opening_prompt.md`. Không cần chờ gì thêm (plan đã siết ngưỡng tải nền còn 10%, mục 9.4).
3. **Hỏi tác giả về giấy phép** (T-S001-2, điều kiện C2): Zipformer-vi (`zzasdf`) và envit5 (VietAI), qua Community tab của kho Hugging Face. Chủ dự án quyết định có chấp nhận mức "thẻ model card + văn bản chuẩn" hay không.
4. Sau S-001b: cổng chặng 0 xét lại (mô hình mặc định, giấy phép, quy tắc chia luồng); rồi plan E-001.

## 9. Kết quả chạy lại (bản 2, 21/10/2026)

### 9.1 Điều kiện chạy và độ tin của lần chạy lại

- Chạy 08:33-11:50 ngày 21/10, cắm sạc (`PowerLineStatus=Online`), overlay nguồn "Best performance" (GUID `ded574b5-…`). Cấu hình y hệt lần của agent: 11 ô × 3 lượt = 33 lượt + 1 lượt "cắn".
- Tải nền của 33 lượt: **2,3-12,1%**, 0 lượt `noisy_baseline`. Chủ dự án có dùng máy một phần (trò chuyện với Orchestrator, mở một phiên Claude Code khoảng 09:19) nhưng cờ tải nền không bật.
- Thời gian tường 3 giờ 17 phút, hơn dự kiến (75-90 phút). Khoảng 1 giờ 45 phút là **khoảng trống giữa các lượt** (khoảng 08:54-09:45, 09:49-09:57, 10:02-10:49; đối chiếu `mtime` của tệp `.err`/`.json`). Nguyên nhân chưa xác định; nghi cửa sổ lệnh bị tạm dừng khi bấm vào, hoặc máy ngủ. Khoảng trống nằm giữa các lượt nên không làm sai số đo nhưng lần sau không bấm vào cửa sổ lệnh.
- Giới hạn: tôi không tự chạy; chạy bằng tay chủ dự án bằng bộ lệnh tôi viết. Độc lập với agent S-001, nhưng không độc lập với máy và chủ dự án.

### 9.2 Kết quả từng ô (trung vị; ngưỡng đạt ≤15%)

| Ô | Agent | Chạy lại (3 lượt) | Lệch tối đa | Kết luận |
|---|---|---|---|---|
| ASR Zipformer-vi `E4` 1 luồng, RTF 10 s | 0,0543 | 0,0537; 0,0539; 0,0562 | 3,4% | Đạt |
| ASR Zipformer-vi `E4` 4 luồng | 0,1264 | 0,1270; 0,1279; 0,1227 | 3,0% | Đạt (xác nhận luồng 4 chậm gấp 2,3 lần luồng 1) |
| ASR Parakeet 0.6B `E4` 2 luồng | 0,2250 | 0,2280; 0,2276; 0,2277 | 1,3% | Đạt |
| ASR PhoWhisper-small `E4` 1 luồng | 0,9565 | 0,9613; 0,9685; 0,9179 | 4,0% | Đạt: RTF **0,92-0,97**, lặp lại được, sát 1 |
| ASR Moonshine-base `P4` 1 luồng | 0,0481 | 0,0423; 0,0425; 0,0517 | 12,0% | Đạt (sát ngưỡng; ô ngắn nên nhiễu hơn) |
| MT envit5 vi-en `E4` 1 luồng | 0,2568 | 0,2804; 0,2711; 0,2720 | 9,2% | Đạt (chạy lại chậm hơn) |
| MT envit5 en-vi `E4` 2 luồng | 0,1907 | 0,1902; 0,1789; 0,1789 | 6,2% | Đạt (chạy lại nhanh hơn) |
| MT OPUS-MT en-vi `P4` 1 luồng | 0,0920 | 0,0745; 0,0706; 0,0705 | 23,4% | **Vượt, giải thích được** (a) |
| Đồng thời 2+1 luồng `E4`, dịch s/câu | 0,4124 | 0,3413; 0,3383; 0,3420 | 18,0% | **Vượt, giải thích một phần** (b) |
| Đồng thời 3+1 luồng `P4` | 0,4310 | 0,3537; 0,3501; 0,3551 | 18,8% | **Vượt, giải thích một phần** (b) |
| Đồng thời 3+2 luồng `E4` | 7,0749 | 30,5; 60,9; 61,1 | 763% | **Hiện tượng suy biến, không phải lệch số** (c) |

(a) Ô của agent là dòng 21 của `s001_mt_speed.jsonl`, **do chính agent gắn `noisy_baseline: true`** (tải nền 17,7%) và đã đánh † trong báo cáo. Chạy lại có tải nền 7,7-9,8%, ba lượt chụm trong 6%. Dùng giá trị chạy lại.

(b) Ba lượt chạy lại chụm trong 1,5% mỗi ô, đều nhanh hơn số của agent 18%. Tải nền của agent ở hai ô này là 12,2% và 11,2% (dưới ngưỡng cờ 15% nên không bị gắn), tải nền chạy lại 4,0-4,8% và 2,3-3,8%; báo cáo cũng ghi diệt virus và Claude Code chạy lúc đo. Có thể tải nền làm chậm thật, nhưng **đây là giả thuyết chưa chứng minh**: ô envit5 vi-en `E4` có tải nền agent 14,2% mà số agent lại nhanh hơn chạy lại 6-9%, nên quan hệ không đơn giản. Kết luận thận trọng: sai số của ô ngắn, đo đồng thời trên máy này lên tới ±20%, ngưỡng cờ 15% quá lỏng.

(c) Chạy lại: tải nền **2,4-3,0%** (thuộc nhóm thấp nhất của cả đợt), nên không thể đổ cho máy bận. Trong 60 s mỗi lượt chỉ hoàn thành **2, 1, 1 câu dịch** (agent: 9 câu; ô 2+1 luồng cùng bộ nhân: 141-174 câu). Trung vị của 1-2 mẫu không có ý nghĩa thống kê; điều có ý nghĩa là thông lượng dịch rơi từ khoảng 2,9 câu/s (2+1 luồng) xuống 0,02-0,03 câu/s khi tổng luồng (5) vượt số CPU của tập (4). Chạy lại xác nhận và **làm nặng thêm** phát hiện D1: chậm bất ổn đến mức số "7,07 s" của agent đã là lạc quan.

Các ô quá tải khác (đồng thời 4+2 `E4`, 3+2 `P4`, 4+2 `P4`) không chạy lại; số của agent là một lượt ở vùng bất ổn.

### 9.3 Bảng sửa số (từ nay trích theo bảng này)

| Ô | Báo cáo của agent | Trích từ nay |
|---|---|---|
| Mọi ô ASR (kể cả 15 ô không chạy lại) | Như báo cáo | Giữ số của agent; sai số lặp ≤4% (≤12% Moonshine). "p95 của 10 lượt" đọc là **max của 10 lượt** (D4) |
| MT envit5 | Như báo cáo | Giữ; sai số lặp ±10% |
| MT OPUS-MT, dòng †-nhiễu (dòng 14, 20, 21, 22, 23) | 0,0920 (en-vi `P4` 1 luồng) và các dòng † khác | Không trích số †; ô en-vi `P4` 1 luồng trích **0,07 s/câu** (0,0705-0,0745) |
| Đồng thời 2+1 luồng `E4` | 0,412 s/câu | **0,34-0,41** (khoảng, không phải điểm) |
| Đồng thời 3+1 luồng `P4` | 0,431 s/câu | **0,35-0,43** |
| Đồng thời 3+2 luồng `E4` | 7,075 s/câu | **Không trích số.** Ghi: "suy biến: 1-9 câu dịch xong trong 60 s, trung vị 7-61 s" |
| Đồng thời 4+2 `E4`, 3+2 `P4`, 4+2 `P4` | 12,4; 2,9; 16,1 s/câu | **Không trích số** (một lượt, vùng bất ổn) |
| `s001_models.jsonl` | "15 mô hình có bản ghi" | 20 dòng cho 15 mô hình; lấy dòng mới nhất mỗi tên (D3) |

### 9.4 Hệ quả cho thiết kế và cho các phiên sau

1. **Quá tải luồng là kết quả vững nhất của S-001**, không phải nhiễu: tái lập ở máy yên, mạnh hơn lần đầu. S-001b là điều kiện trước E-001 (đã nằm trong roadmap).
2. **Quy tắc tạm cho Configs của engine** (đến khi S-001b xong): tổng luồng ASR + MT ≤ số nhân vật lý của tập − 1. Dữ liệu hiện có (tập 4 CPU): tổng 3 luồng dịch 0,2-0,4 s/câu; tổng 4 luồng 0,35-0,64 s (chậm 1,5-2 lần); tổng 5 luồng ≥7 s. Chỉ có bằng chứng trên tập 4 CPU.
3. **Sai số lặp đo trên máy này là ±10% thông thường, tới ±20% ở ô ngắn hoặc đồng thời.** Với O-3: chênh dưới 25% giữa hai ứng viên coi là hòa, không dùng làm lý do chọn.
4. **PhoWhisper-small `E4` 1 luồng RTF 0,92-0,97** lặp lại được: gần như không có biên an toàn trên tập 4 nhân yếu, mới tính riêng ASR, chưa tính dịch và phần còn lại chạy cùng. Thông tin cho O-3.
5. **S-001b siết ngưỡng tải nền còn 10%** (plan `session002_plan.md`, bảng "Quy tắc quyết định": chờ tối đa 120 s cho tới khi ≤10%, nếu không thì chạy tiếp với `noisy_baseline: true`). Lý do: (b) ở trên.
6. Với phiên chạy lại sau này: nhắc "không bấm vào cửa sổ lệnh"; bộ lệnh in thêm giờ bắt đầu từng ô.
