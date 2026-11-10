# Rà soát độc lập kế hoạch v3 và hợp đồng 2.2.0

10/11/2026 · Người rà: Orchestrator phiên trước (v1–v2), theo yêu cầu của chủ dự án · Người nhận: Orchestrator v3.

**Đọc trước khi dùng tài liệu này.** Đây là ý kiến của một người rà độc lập. Mỗi đề xuất bên dưới là giải pháp tôi *nghĩ* là đúng, không phải chỉ thị, và có thể sai vì tôi không theo sát công việc hằng ngày như bạn. Hãy kiểm từng nhận định với tệp gốc. Chỗ nào bạn thấy tôi sai, thiếu hoặc có cách tốt hơn, hãy nói thẳng kèm lý do. Chủ dự án muốn hai bên thống nhất phương pháp trước khi làm tiếp, không muốn bạn làm theo chỉ vì đây là đề xuất.

**Phạm vi đã đọc:** `v3_scope.md` (mục 3–7), `roadmap_v3.md`, `v3/implementation_plan.md`, `v3/pre_recording_plan.md`, `v3/eval_protocol.md`, `v3/runbook_m1.md` (gồm phần đang sửa, chưa commit), `v3/contract_2_1_proposal.md`, `v3/contract_2_2_proposal.md`, `.plans/owner/v3_dev/` (README + 4 chủ đề), `.contracts/` (đã tự chạy `check_contract.py`), audit đợt 39.

**Quyết định đã có của chủ dự án (10/11):** với vấn đề 1 bên dưới, chọn **phương án b** (sửa tài liệu cho đúng nghĩa; không viết lại tham chiếu).

---

## A. Điều đang làm tốt (nên giữ)

1. **Hợp đồng sạch.** `check_contract.py`: 0 lỗi; 20 workflow, 65 điểm giao tiếp, 124 kiểu, khớp đề xuất 2.2.0. 2.1.0 và 2.2.0 đều là mở rộng, changelog ghi rõ người duyệt. Mô tả `text_translation_order` đã ghi giữ thứ tự câu, ngữ cảnh là mở rộng sau, `output_path` là nơi duy nhất chữ được ghi ra.
2. **Đo đúng sản phẩm.** `engine translate-text` đi qua đúng đường gói dịch của phiên thật, không gọi CTranslate2 trực tiếp. Đây là quyết định đúng và là nền cho mọi số đo S1.
3. **Tách lỗi theo ba mức** (chữ đúng / cả chuỗi / công cụ so sánh) và phân bổ ASR / tách đoạn / dịch cho từng câu: đúng câu hỏi cần trả lời trước khi chọn hướng cải tiến.
4. **Thang chấm bốn tiêu chí** có ví dụ cụ thể, không cộng gộp điểm, chấm mù với tham chiếu trước: tốt.
5. **Trung thực về giới hạn:** ghi chú nguồn gốc bộ phát triển trong `runbook_m1.md`, số luồng sửa 4 → 2 có dẫn nguồn, NLLB 600M không lọt mức `minimum`, audit đợt 39 nêu cả phần chưa kiểm.
6. **Kỷ luật vận hành:** mỗi đợt có snapshot, `check_scope`, audit, `CAC:` rồi `OAC:`; không chạy hai việc nặng CPU cùng lúc; mỗi mô hình mới kiểm giấy phép riêng.

---

## B. Vấn đề cần xử lý (xếp theo mức rủi ro)

Mỗi vấn đề có bốn phần: **Hiện trạng** (đang thế nào), **Vì sao là rủi ro**, **Trạng thái đích** (như thế nào thì coi là hết rủi ro về sau), **Đề xuất của tôi** (tương đối, bạn cân nhắc).

### 1. Ý nghĩa của `||*` mâu thuẫn giữa ba nơi — CHẶN M1

- **Hiện trạng:**
  - Hợp đồng `data_schema.yaml` (chú thích `text_score_meta`): `owner_reference` true = "bản dịch tham chiếu do chủ dự án tự viết lại".
  - `.plans/owner/v3_dev/README.md`: hướng dẫn chủ dự án đổi `||` thành `||*` khi tự viết lại bản dịch; "xếp hạng chọn cấu hình sẽ dựa thêm vào tập con này vì nó không do mô hình soạn".
  - `runbook_m1.md` (mục Provenance, chưa commit): chủ dự án chỉ viết lại **36 câu nguồn tiếng Việt** (chủ đề 1–2); **mọi** bản dịch tham chiếu, kể cả sau `||*`, do AI viết; en-source `||*` = 0.
  - `v3_scope.md` mục 4.5 (đã duyệt 09/11) và `eval_protocol.md` mục 3 dựa vào tập này để chống thiên lệch tham chiếu; `implementation_plan.md` mục 2 và 4 cũng vậy.
- **Vì sao là rủi ro:** `bench text-score` sẽ tính `owner_rewritten` và gắn nhãn `owner_reference`. Ai đọc số (kể cả chính bạn sau vài tuần, hay người đọc báo cáo thực tập) sẽ hiểu là "điểm trên tham chiếu do người viết", trong khi thật ra là tham chiếu AI trên câu nguồn do người viết. Biện pháp chống thiên lệch đã duyệt (mục 4.5) vì thế không có tác dụng như được mô tả, nhưng tài liệu vẫn nói là có. Đây là kiểu lệch giữa tài liệu và dữ liệu khó phát hiện về sau.
- **Trạng thái đích:** hợp đồng, README, runbook, `v3_scope` 4.5, `eval_protocol` 3, `implementation_plan` cùng nói một điều đúng với dữ liệu; tên/chú thích chỉ số không gợi ý điều không có thật; tài liệu nêu rõ biện pháp chống thiên lệch thực sự còn lại là gì.
- **Đề xuất của tôi (chủ dự án đã chọn hướng b):**
  1. Sửa chú thích `text_score_meta` trong `data_schema.yaml` thành: `owner_reference` true = **câu nguồn** do chủ dự án tự viết lại; bản dịch tham chiếu của bộ phát triển đều do AI soạn. Tên trường giữ nguyên để không phá vỡ (đổi tên là thay đổi phá vỡ, không đáng). Đây là làm rõ chú thích, không đổi hình dạng; theo tiền lệ v2 có thể không nâng số phiên bản, nhưng **báo chủ dự án trước khi commit** như đã thỏa thuận. Nếu bạn thấy nên nâng 2.2.1, nêu lý do.
  2. Sửa README bộ phát triển: `||*` = câu nguồn bạn tự viết; bỏ câu "vì nó không do mô hình soạn" áp cho tham chiếu.
  3. Viết lại `v3_scope` 4.5 và `eval_protocol` 3 cho đúng: tập `owner_rewritten` chỉ kiểm **thiên lệch phong cách câu nguồn**, không kiểm thiên lệch tham chiếu, và chỉ có ở hướng vi→en. Biện pháp chống thiên lệch tham chiếu thực sự còn lại: (a) chấm tay mù không xem tham chiếu là tín hiệu chính; COMET/chrF++ là phụ; (b) bộ kiểm tra do chủ dự án viết toàn bộ, chạy một lần ở cuối, là bằng chứng duy nhất không do AI chi phối.
  4. Ghi một quy tắc: trên bộ phát triển, **không chọn biến thể chỉ vì COMET/chrF++ cao hơn**; chênh lệch chỉ số tự động phải đi kèm chấm mù cùng chiều. Lý do: biến thể nào có văn phong gần mô hình AI soạn tham chiếu sẽ được cộng điểm giả.
  5. Làm xong 1–4 **trước** khi chạy M1, để mọi báo cáo M1 dùng đúng cách gọi.

### 2. Thời điểm khóa ngưỡng: hai tệp nói ngược nhau, và lệch với `v3_scope` — CHẶN đợt 40/41

- **Hiện trạng:**
  - `v3_scope` mục 3: ngưỡng đặt "sau S1 và **trước khi thử cải tiến**", không nới về sau.
  - `implementation_plan` dòng K: khóa C2, C3, tầng nâng cao ở K, **trước** đợt 40+.
  - `pre_recording_plan` mục 0 và 2: đợt 40 (đo ứng viên H2) và đợt 41 (làm H1) chạy **trước** K-audio; C2/C3 "chỉ khóa một lần, sau K-audio". Ngưỡng tầng nâng cao đề xuất ở K-text, sau khi đã thấy số NLLB.
- **Vì sao là rủi ro:** nếu số của biến thể cải tiến đã được nhìn thấy trước khi khóa ngưỡng, ngưỡng có thể (dù không cố ý) bị đặt vừa đủ để biến thể đó đạt. Đây đúng là điều quy tắc "khóa trước khi thử" muốn chặn. Ngoài ra hai tệp mâu thuẫn làm người đọc sau không biết tệp nào đúng.
- **Trạng thái đích:** một trình tự duy nhất được ghi ở một tệp nguồn (tệp kia chỉ trỏ tới); mọi ngưỡng dùng để công nhận cải tiến được khóa và ghi kèm ngày **trước** khi có số đo đầu tiên của bất kỳ biến thể cải tiến nào; ngưỡng nào phải khóa muộn (vì cần bản thu) thì chỉ áp cho phần đo cần bản thu, và tài liệu nói rõ điều đó.
- **Đề xuất của tôi:** tách ngưỡng theo nguồn số liệu thay vì theo thời điểm:
  - **Ngưỡng phần văn bản** (C2 trên chữ đúng, ngưỡng tầng nâng cao về chất lượng và thời gian dịch): khóa ngay sau T5 / K-text, dựa trên số nền T1–T4, **trước khi** mở đợt 40 và 41.
  - **Ngưỡng phần cả chuỗi** (C2/C3 trên đường âm thanh, C5 độ trễ phụ đề): khóa sau M1-B / K-audio, trước khi đo cả chuỗi bất kỳ biến thể nào.
  - Nếu bạn thấy cách khác an toàn hơn (ví dụ dời đợt 40/41 ra sau K-audio), nêu lý do; điều quan trọng là thứ tự "khóa → mới nhìn số biến thể", không phải cách chia cụ thể của tôi.

### 3. Bộ kiểm tra chưa có trong lịch — rủi ro tiến độ

- **Hiện trạng:** S5 cần 2 chủ đề do chủ dự án tự viết, tự dịch tham chiếu và tự thu âm (D7, D8). `implementation_plan` và `pre_recording_plan` chỉ xếp lịch cho bộ phát triển; dòng S5 chỉ ghi "bộ kiểm tra đã thu".
- **Vì sao là rủi ro:** đây là việc tay của chủ dự án, mất vài buổi (viết khoảng 200 câu, dịch, thu âm), rơi vào cùng giai đoạn chủ dự án phải chấm mù và theo dõi các đợt. Không có hạn thì dễ dồn về cuối và đẩy S5 qua 31/12.
- **Trạng thái đích:** bảng đợt có một dòng riêng cho bộ kiểm tra với hạn viết, hạn thu, người làm, đầu ra (tệp kín, chỉ băm SHA-256 công khai để chứng minh không sửa sau), và quy tắc Orchestrator không mở nội dung.
- **Đề xuất của tôi:** đặt hạn thu bộ kiểm tra trước khi bắt đầu đợt cải tiến cuối cùng (khoảng giữa S3), để S5 không phải chờ. Kèm phiếu hướng dẫn viết riêng cho bộ kiểm tra (độ dài lượt, phân bố thuật ngữ, cùng khuôn tệp), nhưng phiếu không chứa ví dụ câu cụ thể để không dẫn dắt nội dung. Bạn ước lại khối lượng cho hợp với sức chủ dự án.

### 4. Tham chiếu tiếng Anh của bộ kiểm tra do chủ dự án viết

- **Hiện trạng:** D8: phần kiểm tra do chủ dự án viết toàn bộ, gồm cả bản dịch tham chiếu tiếng Anh cho hướng vi→en. Chủ dự án không phải người bản ngữ tiếng Anh.
- **Vì sao là rủi ro:** với vi→en, COMET/chrF++ trên bộ kiểm tra sẽ đo độ giống với tiếng Anh của chủ dự án, không hẳn là chất lượng. Một bản dịch tự nhiên hơn tham chiếu có thể bị chấm thấp. Nếu C2 vi→en được dùng làm cổng, có thể trượt hoặc đạt vì lý do không liên quan chất lượng.
- **Trạng thái đích:** ghi trước (trước khi viết bộ kiểm tra) vai trò của từng tiêu chí theo hướng: tiêu chí nào quyết định, tiêu chí nào chỉ tham khảo.
- **Đề xuất của tôi:** với vi→en, C3 (chấm mù A/B) là tiêu chí quyết định, C2 chỉ báo cáo. Với en→vi, cả C2 và C3 đều quyết định (tham chiếu tiếng Việt do người bản ngữ viết). Đây không phải lý do đổi D8.

### 5. Quá nhiều điều kiện ngưỡng trên mẫu nhỏ

- **Hiện trạng:** `eval_protocol` mục 2: "ngưỡng C2/C3 sẽ chốt trên từng tiêu chí". Có 4 tiêu chí chấm tay × 2 hướng, cộng COMET, chrF++, thuật ngữ; mẫu chấm nền khoảng 100 câu, bộ kiểm tra khoảng 200 câu cả hai hướng. Chưa có phép kiểm thống kê hay cách xử lý câu "ngang".
- **Vì sao là rủi ro:** càng nhiều điều kiện độc lập cùng phải đạt, càng dễ trượt vì nhiễu; ngược lại nếu chỉ cần "đạt vài cái" thì dễ đạt vì may. Không chọn trước phép kiểm thì lúc có số dễ chọn cách tính có lợi.
- **Trạng thái đích:** trước khi khóa ngưỡng, tài liệu ghi rõ: tiêu chí nào là cổng, tiêu chí nào chỉ báo cáo; phép kiểm thống kê và mức ý nghĩa cho C3; cách xử lý câu ngang và câu bất đồng giữa hai người chấm; hiệu C2 tính trên ghép cặp câu.
- **Đề xuất của tôi:** cổng chỉ gồm **Nghĩa** và **Tự nhiên khi nói** (hai tiêu chí người dùng cảm nhận trực tiếp, đúng với phản hồi "dịch chay"); Hợp ngữ cảnh, Thuật ngữ, COMET, chrF++ báo cáo. C3: sign test trên các câu không ngang, mức chọn trước (ví dụ p < 0,05 một phía), kèm điều kiện "v3 không kém hơn ở Nghĩa" để tránh v3 tự nhiên hơn nhưng sai nghĩa. Bạn xem cỡ mẫu có đủ cho phép kiểm này không và chỉnh.

### 6. Tài liệu lỗi thời và nguồn sự thật bị chia

- **Hiện trạng:**
  - `roadmap_v3.md` vẫn là bản 0.1 ngày 09/11: "B-008 theo ghi chép, cần kiểm lại"; "S-012 cho `dataset_tools`" (thực tế S-012 dùng cho NLLB); rủi ro "chờ chủ dự án xác nhận 4.5" (đã duyệt).
  - `eval_protocol` mục 3: "chờ chủ dự án xác nhận mục 4.5".
  - `implementation_plan` dòng D: "`||*` ≥ ~30 câu/chiều", trong khi chủ dự án đã quyết không viết lại câu nguồn tiếng Anh.
  - Ba tệp kế hoạch (`roadmap_v3`, `implementation_plan`, `pre_recording_plan`) chồng lấn nhau về thứ tự và thời điểm khóa ngưỡng.
- **Vì sao là rủi ro:** người đọc sau (agent, chủ dự án, người chấm báo cáo) gặp hai tệp nói khác nhau và không biết tin tệp nào; đây chính là kiểu lệch mà quy tắc quay lui của WCA yêu cầu để lại dấu vết ở tài liệu gốc.
- **Trạng thái đích:** một tệp là nguồn cho thứ tự và trình tự khóa (tôi nghĩ `implementation_plan`); `roadmap_v3` rút gọn còn tổng quan và trỏ sang; `pre_recording_plan` là phần chi tiết của một giai đoạn, không định nghĩa lại thứ tự; mọi dòng "chờ xác nhận" đã giải quyết thì ghi ngày và kết quả.
- **Đề xuất của tôi:** như trạng thái đích. Bạn chọn tệp nguồn nếu thấy tệp khác hợp hơn.

---

## C. Góp ý nhỏ (không chặn, bạn quyết có làm hay không)

7. **So NLLB với envit5:** NLLB chạy beam 1 và beam 4, envit5 greedy. Bảng so phải ghi cấu hình giải mã từng hệ; không kết luận "mô hình A tốt hơn B" khi khác cả beam lẫn mô hình. Nếu muốn so công bằng, thêm envit5 beam 4 qua cùng đường (cần làm rõ "dịch greedy" trong hợp đồng, P4).
8. **Ghim phiên bản hợp đồng ở test ui:** mỗi lần nâng hợp đồng tốn một phiên ui chỉ để đổi số (U-011, U-012). Nếu v3 còn đổi hợp đồng cho H1/H2, cân nhắc để test đọc phiên bản từ chính tệp hợp đồng. Đánh đổi: test mất khả năng bắt trường hợp ui chưa được cập nhật theo hợp đồng mới; bạn cân nhắc.
9. **H2 `quality_tier` khi giao diện đóng băng:** vẫn mở việc người dùng bật gói nâng cao bằng cách nào. Chưa gấp, nhưng cần quyết trước khi mở đợt H2.
10. **Lịch chủ dự án quanh 15/11:** T0–T3 (máy chạy), T4 (chấm mù 2–3 giờ) và thu âm bộ phát triển cùng rơi vào tuần này. Nên xếp T0–T3 chạy nền sớm, chấm mù chia buổi, thu âm cuối tuần.

---

## D. Yêu cầu phản hồi

Bạn đọc kỹ, kiểm với tệp gốc, rồi trả lời theo khuôn sau cho **từng mục 1–10**:

- **Đồng ý / Không đồng ý / Đồng ý một phần**
- **Lý do** (dẫn tệp và dòng nếu được)
- **Đề xuất của bạn** (giữ đề xuất của tôi, sửa, hay cách khác hẳn)

Thêm một mục cuối: **những rủi ro bạn thấy mà tôi chưa nêu**.

Chưa sửa tệp nào trước khi chủ dự án gửi phản hồi của bạn cho tôi và hai bên thống nhất. Riêng mục 1 chủ dự án đã chọn hướng b; bạn vẫn được góp ý cách triển khai hướng đó.
