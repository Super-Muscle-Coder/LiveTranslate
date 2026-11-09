# Roadmap v2 — Live Translate 2.0

Phiên bản 1.0 · 04/11/2026 · Orchestrator · Chính thức. Roadmap v1 (`.plans/roadmap.md`) **giữ nguyên làm nguồn truy vết**, không viết tiếp. Căn cứ: hợp đồng **2.0.0** (phá vỡ, chủ dự án ủy quyền Orchestrator duyệt 04/11), `.plans/v2_scope.md`, báo cáo E-013 và audit (`audit_engine_session020.md`, Đạt), phản hồi ITM, bàn bạc thiết kế 04/11.

## 1. Mục tiêu và nguyên tắc của v2

**Mục tiêu.** Đặt nền cho hội thoại **N ngôn ngữ trong một phiên** (mỗi ngôn ngữ một *làn*), kiểm thật với **N = 2**, đồng thời trả nợ các thiếu sót thiết kế của v1.

Nguyên tắc (chủ dự án chốt 04/11):
1. Giữ nền đã làm tốt của v1; đổi logic cho hợp với N ngôn ngữ; **không** thêm gói ngôn ngữ mới, **không** chạy theo hiệu năng/độ trễ. Hiệu năng, gói mới, số làn > 2 là việc của các bản sau (sửa 09/11: v3 chỉ làm chất lượng dịch; gói mới và số làn > 2 là **v4**).
2. Thiết kế tổng quát cho N: hợp đồng khai báo làn (`source_lang` + `target_langs`), `max_lanes` là hằng số có tên (giá trị 2 ở v2). Kiểm N ≥ 3 chỉ bằng adapter giả và ghi rõ "chưa kiểm bằng gói thật".
3. Người dùng chỉ làm **một thao tác** khi mở hội thoại: chọn tập ngôn ngữ; làn tự sinh (mỗi ngôn ngữ nghe, đích là các ngôn ngữ còn lại).
4. Một làn nghe tại một thời điểm; **Space** xoay vòng làn, phím số chọn thẳng, có trạng thái "không làn nào nghe"; làn chưa nạp xong bị khóa kèm hiệu ứng chờ.
5. Mỗi người xem chọn **ngôn ngữ đọc**; dòng thời gian chung sắp theo thời điểm câu bắt đầu; "Sao chép toàn bộ" theo ngôn ngữ đã chọn, mỗi câu một khối `[hh:mm:ss] Ngôn ngữ: …`.
6. Giao diện có ngôn ngữ chọn được (English / Tiếng Việt), mặc định theo ngôn ngữ hiển thị của Windows, lưu ở `user_settings.ui_language`.
7. Offline-first không đổi (không cloud). Gói không tự cập nhật là giới hạn đã biết: cập nhật bằng nhập tệp gói, nên v2 mở lại phần nhập/gỡ gói tối giản trong Cài đặt → Nâng cao.
8. Vẫn: một phiên, một layer; audit chạy lại số; Orchestrator không ghi vào `engine/ ui/ bench/ scripts/ results/ packaging/`; chủ dự án commit (`CAC:` / `OAC:`).

## 2. Điều kiện quyết định (từ E-013) và rủi ro chính

| # | Rủi ro | Cách xử lý trong v2 |
|---|---|---|
| R1 | Hai run dùng chung một mô hình CTranslate2 có an toàn luồng không (E-013 chưa kiểm) | **E-014a mở bằng Cổng G0** (mục 4): chưa đạt thì dừng, không viết mã sản phẩm |
| R2 | Lỗi đệm số 0 ở `recognize_speech` khi nhận dạng bắt đầu giữa dòng (0,14 s ở 30 s … 2,3 s ở 10 phút) — v1 không dính, mọi thiết kế làn dính | Sửa trong E-014a, test "bắt đầu giữa chừng" 30 s/120 s/10 phút |
| R3 | Làn dự phòng dựng lại chậm trên máy ít nhân (sim4/300 ms: p95 609 ms) | Khóa làn tới khi `ready`; đo trên máy thật qua tệp báo lỗi của ITM (mục 5) |
| R4 | RAM: hai ASR nạp đồng thời (~3,5 GB private/1,3 GB working set; đỉnh ~4,1 GB commit) trên máy 8 GB | Ngưỡng bộ nhớ định nghĩa lại (mục 6 Q10); làn thứ hai nạp ở nền; ghi trung thực |
| R5 | Nguyên nhân câu "giảm" ở im lặng 1500 ms (P1b và P2 giống nhau) chưa rõ | Điều tra ở G0; nếu là hành vi của chính recognize_speech thì ghi giới hạn |
| R6 | Chỉ một giọng đo, WER en 14,2% > 12% | Giữ ghi chú trung thực; không hứa giọng/vùng miền (v2_scope mục 2 số 6) |

## 3. Phiên và đợt

Mã phiên như v1 (`E` engine, `U` ui, `P` đóng gói, `O` Orchestrator, `D` chủ dự án). Mỗi đợt: `git status --short` trống → `check_scope.py --lanes-file .plans\lanes\wave<N>.toml snapshot` → mở phiên → audit → commit.

| Mã | Việc | Layer | Phụ thuộc | Trạng thái |
|---|---|---|---|---|
| O-8 | Hợp đồng 2.0.0 (nhiều làn) | Orchestrator | E-013 Đạt | **Xong 04/11**, `check_contract` 0 lỗi (18 workflow, 61 điểm, 111 kiểu) |
| E-014a | **Cổng G0** (an toàn luồng CT2, nguyên nhân "giảm"); sửa gốc `stream_ms` theo từng run; `recognize_speech` nhiều run + cổng làn (`set_lane_gate`); `translate_text` theo làn, nhiều đích, dùng chung kết quả trung gian, khóa theo làn; `translate_live` chỉ vừa đủ để chạy một làn (`lane_id = 1`) | engine | O-8; E-013 | **Xong 06/11**: code Đạt (đợt 24c); **G0 đạt** (audit `audit_engine_session021g.md`) |
| U-007a | Ngôn ngữ giao diện (en/vi, mặc định theo Windows, chọn ở Cài đặt); trang Mở phiên hai chế độ (Một chiều / Hội thoại) và dựng `lanes` từ tập ngôn ngữ (`GET /packs/languages`); xóa mã chết (Thuật ngữ, trang ẩn không dùng); nhãn N-3 | ui | O-8 (code theo hợp đồng bằng adapter giả) | **Xong 05/11**, Đạt (đợt 24c + vá 011f) |
| E-014b | `translate_live` N làn: dựng làn, nạp làn nền + notice `lane_ready`, `set_active_lane` (`POST /session/lane`), `lane_gate`, `segment_id` toàn phiên, chuyển làn ghi `lane_switched`; `manage_packs.get_language_support`; `session_request.lanes`; cài đặt cũ tương thích; transcript/publish mang `lane_id`; e2e gói thật 2 làn; 50 lần chuyển không rò | engine | E-014a Đạt | Code **xong 06/11** (đợt 25c, Đạt); **G1 ĐẠT 07/11** (E-014b-G1 đo, E-016 sửa và chạy lại; audit `audit_engine_session025.md`, `audit_engine_session026.md`) |
| U-007b | Màn phiên hội thoại: nút làn (khóa + hiệu ứng chờ), Space xoay vòng, phím số, trạng thái không làn; dòng thời gian chung sắp theo thời điểm; ngôn ngữ đọc; Sao chép toàn bộ theo định dạng chốt; mở lại nhập/gỡ gói tối giản (Cài đặt → Nâng cao) | ui | U-007a Đạt; E-014b (code bằng adapter giả; Orchestrator kiểm tích hợp) | **Xong 05/11**, Đạt (đợt 25c); tích hợp với engine thật kiểm ở G1/D-2 |
| E-015 | Dọn nợ nhỏ: N-2 (assess 500 khi đo lại lỗi loại khác), test khóa các tình huống "chồng nhau" còn thiếu, bệnh chia luồng khi hai ASR chồng (R1–R6 mở rộng, kiểm lại ở nhịp thực), bộ nhớ: báo cả commit đỉnh và working set | engine | E-014b | Phần sửa test và nợ nhỏ **xong 06/11**, Đạt (`audit_engine_session024.md`); chia luồng ASR chồng và bộ nhớ commit/working set chuyển sang G1 |
| P-003 | Smoke đóng gói báo thư mục thử bẩn thay vì ghi cứng `unins000.exe`; dựng `--release` 2.0.0 từ cây sạch; smoke; kiểm tay; giao ITM | packaging | E-014b, U-007b, E-015 | **Xong 07/11**, Đạt (đợt 31; bộ cài `d9b00e9`, smoke cài 3/3 + 81 OK ở lần trước); bộ cài `d9b00e9` thay bằng `1373a82` (P-004) |
| U-008 | Sửa thiết kế Hội thoại sau D-2 (08/11): khóa Bắt đầu khi < 2 ngôn ngữ, dropdown Languages cuộn nội bộ, bỏ "Đọc phụ đề bằng", khung phụ đề chung gốc + dịch có màu theo ngôn ngữ, chọn lượt nghe gộp vào cửa sổ Phụ đề, định dạng sao chép mới | ui | P-003 | **Xong 08/11** về mã, Đạt (đợt 32; 1482 test x3); D-2 lần 2 chủ dự án xác nhận bằng mắt 08/11 |
| U-009 | Thanh điều hướng co giãn theo cửa sổ và ẩn/hiện được (trượt, trang lấp chỗ), ngăn kéo khi rất hẹp | ui | U-008 | **Xong 08/11** về mã, Đạt (đợt 33; 1494 test x3); chủ dự án nhìn bằng mắt và duyệt 08/11 |
| P-004 | Bộ cài và bộ gỡ tiếng Anh; dựng `--release` 2.0.0 từ cây sạch với giao diện đã chốt; smoke x3; cài đè từ 1.0.0; giao ITM | packaging | U-009 | **Xong 09/11**, Đạt (bộ cài `1373a82`; smoke lần 1 FAIL chưa giải thích, 4 lần sau + bản sao đạt; ITM đã cài và dùng được) |
| D-2 | Chủ dự án kiểm tay hội thoại 2 ngôn ngữ (kịch bản ở mục 7); nhờ ITM dùng rồi bấm "Lưu tệp báo lỗi" gửi lại | Chủ dự án + ITM | P-003 | **Xong 08-09/11**: hai lần kiểm tay (dẫn tới U-008, U-009); ITM dùng bản P-004 |
| O-9 | Tài liệu 01/02/04 bản 2.0 (gọn, kèm kịch bản sử dụng và số thao tác) | Orchestrator | Hợp đồng 2.0.0 | **Xong 04/11** (bản gọn) |
| O-4 | Đo chất lượng cuối trên phần kiểm tra 40% (dùng một lần); điền Phần 9 tài liệu 03; danh sách phát hành | Orchestrator + chủ dự án | P-003 | **Chuyển sang v3**, dời về lần đo cuối (sửa 09/11; xem `.plans/v3_scope.md`) |

Đợt 24: E-014a ∥ U-007a. Đợt 25: E-014b ∥ U-007b. Đợt 26: E-015. Đợt 27: P-003 + tích hợp. Thứ tự này đặt phần rủi ro (an toàn luồng, nhiều run) lên trước; ui chạy song song bằng adapter giả đúng hợp đồng 2.0.0.

## 4. Cổng

- **G0 (trong E-014a, chặn):** hai run dịch đồng thời trên cùng mô hình CT2 cho kết quả **y hệt chạy tuần tự** qua ≥ 2 000 câu × 2 luồng và không treo/hỏng; nguyên nhân câu "giảm" 1500 ms đã nêu (hoặc ghi "chưa rõ" kèm bằng chứng). Chưa đạt → agent **dừng và báo**, Orchestrator quyết (phương án dự phòng: một run dịch dùng hàng đợi tuần tự, mất ~vài trăm ms ở lần dịch chồng).
- **G1 (hết E-014b):** phiên 2 làn trên gói thật, **qua `translate_live`/HTTP** (không chỉ Router): 0 câu mất ở chuyển làn khi im lặng ≥ 300 ms, ≤ 1 câu ở 0–300 ms; chuyển làn ≤ 300 ms phía engine (p95) = từ lúc nhận `POST /session/lane` tới lúc cổng làn đổi xong (chốt 06/11; thời gian làn cũ chốt nốt câu p95 ≈ 1,7–2,0 s ở mức Router là hành vi theo thiết kế, chỉ báo thông tin); 50 lần chuyển không rò (đỉnh commit ≤ ~4,1 GB, đo trong tiến trình sạch); e2e số câu chốt = số sự kiện `final_emitted`; thời gian `stop_session` có đủ làn so với hạn 75 s của ui. Ở mức Router G0 đã cho: 66/66 đúng, 0 mất, cổng 0 ms.
- **G2 (phát hành 2.0.0):** như Cổng chặng 4 của v1 (bộ cài, smoke, kiểm tay) + kịch bản hội thoại mục 7 đạt.

Ngưỡng Bảng 7.2 trên máy tối thiểu thật vẫn **chưa kiểm**; ghi rõ ở báo cáo, không ghi đạt.

## 5. Máy thật và người dùng thật

Không kịch bản đo trên máy ITM (giữ quyết định 31/10). Sau khi giao 2.0.0, ITM dùng hội thoại tự do rồi bấm **Lưu tệp báo lỗi** (nhật ký không chứa chữ) gửi chủ dự án; `scripts/log_tools/latency_from_log.py` (S-005) tính độ trễ; thêm số đo chuyển làn (`lane_switched.value_ms`).

## 6. Quyết định thiết kế đã chốt (04/11)

| Q | Quyết định |
|---|---|
| 1 | Làn = ngôn ngữ nghe + danh sách đích; N làn; v2 `max_lanes = 2` |
| 2 | Trang Mở phiên: Một chiều (chọn nguồn, đích) / Hội thoại (chọn tập ngôn ngữ, làn tự sinh) |
| 3 | Nút làn gắn tên ngôn ngữ, không "Làn 1/2" |
| 4 | Space xoay vòng; phím 1–9 chọn thẳng; trạng thái không làn nào nghe |
| 5 | Làn chưa sẵn sàng: khóa + hiệu ứng chờ; 409 chỉ để chặn lời gọi sai |
| 6 | Dòng thời gian sắp theo thời điểm câu bắt đầu |
| 7 | Sao chép: mỗi câu một khối `[hh:mm:ss] Ngôn ngữ: …` |
| 8 | Ngôn ngữ giao diện mặc định theo Windows, đổi ở Cài đặt (`ui_language`) |
| 9 | Mở lại nhập/gỡ gói tối giản (Cài đặt → Nâng cao); xóa Thuật ngữ và mã chết của trang ẩn (engine/hợp đồng giữ nguyên workflow glossary) |
| 10 | Ngưỡng bộ nhớ: báo cả commit đỉnh và working set đỉnh; ghi ngưỡng v1 2 GB là chưa đạt; ngưỡng v2 theo "máy 8 GB có trình duyệt mở", đo trên máy thật |
| 11 | Nhờ ITM gửi tệp báo lỗi |
| 12 | Hiệu chuẩn lấy chiều nặng hơn; `machine_profile` giữ hình dạng |
| 13 | Tài liệu 01/02/04 bản 2.0 gọn, có kịch bản sử dụng |
| 14 | Phạm vi nhỏ gọn nhưng thiết kế chuẩn cho mở rộng; N1 ngôn ngữ đọc theo người xem; N2 trần số làn thực tế theo hồ sơ máy để sang v4; N3 N ≥ 3 kiểm bằng giả lập |
| H | Hợp đồng 2.0.0 là thay đổi phá vỡ nhưng giữ `direction` ở `file_session_request`/`run_manifest`, nên bench không đổi |

## 7. Kịch bản kiểm tay hội thoại (cho D-2, tối đa 15 phút)

1. Mở app → Hội thoại → chọn Anh + Việt: **một thao tác**, Bắt đầu. Làn đầu nghe ngay, làn thứ hai hiện vòng chờ rồi sẵn sàng.
2. Nói tiếng Việt → thấy câu Việt + bản dịch Anh; bấm Space; nói tiếng Anh → câu Anh + bản dịch Việt; lặp 10 lượt.
3. Đổi làn ngay sau khi vừa nói xong (không chờ): câu cuối của làn cũ vẫn hiện đủ và đúng thứ tự.
4. Phím 1/2 chọn thẳng; Space khi làn chờ nạp bị bỏ qua; trạng thái không làn nghe.
5. Đổi ngôn ngữ đọc; Sao chép toàn bộ dán vào Notepad đúng định dạng và thứ tự.
6. Chuyển giao diện English ⇄ Tiếng Việt; chế độ Một chiều vẫn như v1.
7. Tắt phiên, mở lại: không lỗi; kiểm bộ nhớ trong Task Manager sau 20 lần đổi làn.

## 8. Việc để sau v2 (không làm ở v2)

> Sửa 09/11/2026: phiên bản sau v2 chia lại. **v3 = chất lượng dịch** (`.plans/v3_scope.md`). **v4 = thêm ngôn ngữ.** Dòng dưới giữ nguyên danh sách gốc, kèm nơi từng việc sang.

Gói ngôn ngữ mới (Nga, Hàn, Nhật, Trung…) và thử N ≥ 3 bằng gói thật (**v4**); trần số làn theo hồ sơ máy (**v4**); tối ưu độ trễ/RAM/độ mượt (không làm riêng ở v3; v3 chỉ phải không thụt lùi, tiêu chí C5); điều tiết làn nền khi máy yếu (**v4**); tự cập nhật gói qua mạng (nếu có chính sách; chưa xếp); WER tiếng Anh (ngoài trục v3; chỉ xét nếu S1 cho thấy nhận dạng là nguyên nhân chính của dịch kém, khi đó chủ dự án quyết riêng); dữ liệu nhiều giọng (D-1b; chưa xếp); cửa sổ phụ đề thứ hai native (B3; chưa xếp); rà soát toàn bộ mã nguồn (đã làm 09/11).

## 9. Danh sách cắt khi trễ

(1) Phím số chọn thẳng làn (chỉ giữ Space); (2) Sao chép theo ngôn ngữ đọc (chỉ định dạng cố định); (3) mở lại nhập gói trong Cài đặt (dời v3); (4) E-015 chỉ giữ N-2. **Không cắt:** cổng G0, G1, sửa gốc `stream_ms`, khóa làn khi chưa sẵn sàng, bảo vệ máy chủ cục bộ, không ghi chữ ra đĩa/nhật ký.
