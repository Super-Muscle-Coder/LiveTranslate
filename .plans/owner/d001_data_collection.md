# Kế hoạch D-1 — Thu bộ dữ liệu thử

Việc của chủ dự án · Soạn: Orchestrator, 22/10/2026 · Bản 1.1 · Căn cứ: tài liệu 03 Phần 4 (Bảng 4.1, mục 4.2, 4.3); hợp đồng `data_schema` 1.0.0, kiểu `dataset_manifest`, `dataset_clip`; roadmap 1.1.

## 1. Vì sao cần, và cần tới đâu

Không có dữ liệu thật thì không đo được chất lượng (tỷ lệ lỗi từ, COMET), nên không chốt được mô hình mặc định (O-3, Cổng 0b) và bench không chấm điểm được (B-002). Đây là việc dài nhất còn lại vì cần người khác tham gia.

Chia hai đợt để không chặn lâu:

| Đợt | Gồm | Để làm gì | Khi nào |
|---|---|---|---|
| **D-1a** | Câu theo kịch bản (tiếng Việt, tiếng Anh) có thuật ngữ; im lặng và nhiễu; hai đoạn hiệu chuẩn | S-002, O-3, B-002 | Ngay khi có kịch bản (O-5) và công cụ thu (S-003) |
| D-1b | Micro khác nhau; lời nói tự nhiên 30 phút có bản chép | Báo cáo cuối, B-005, chặng 3 | Trước chặng 3 (khoảng tuần 7-8) |

Kế hoạch này chi tiết cho D-1a; D-1b chỉ ghi khung ở mục 8.

## 2. Ai làm gì

| Việc | Ai | Ghi chú |
|---|---|---|
| Soạn kịch bản 100 câu Việt + 100 câu Anh, 50 thuật ngữ, bản dịch tham chiếu (O-5) | Orchestrator soạn nháp | Kịch bản hư cấu, không thông tin thật của người hay tổ chức nào |
| Đọc duyệt kịch bản, sửa câu gượng, sửa bản dịch tham chiếu | Chủ dự án | Bắt buộc: bản dịch tham chiếu phải được người duyệt (tài liệu 03 Bảng 4.1 "do người viết"); xem lưu ý mục 7 |
| Viết công cụ thu (S-003) | Coding agent | Chạy song song với E-001 |
| Mời người nói, ký phiếu đồng ý, thu âm, nghe lại | Chủ dự án | Mục 3-6 |
| Kiểm bộ dữ liệu đúng hình dạng hợp đồng | Công cụ S-003 (dựng manifest) rồi bench (B-002, `validate_dataset`) | |

## 3. Người nói

- **Ít nhất 5 người**, càng khác nhau càng tốt: giới tính, giọng vùng miền (Bắc, Trung, Nam), tuổi. Người đọc câu tiếng Anh là người Việt nói tiếng Anh (đúng người dùng thật của công cụ); nếu có một người đọc tiếng Anh tốt thì thêm vào.
- **Chia theo người nói (tài liệu 03 mục 4.2, CLAUDE.md mục 9):** 3 người cho phần chọn lựa (`split: selection`, khoảng 60%), 2 người cho phần kiểm tra (`split: test`, khoảng 40%). Phần kiểm tra **chỉ dùng một lần** ở O-4 (tuần 10-11); không ai nghe hay chấm phần này trước đó. Chọn ai vào phần kiểm tra **bằng bốc thăm** sau khi đã thu xong, không chọn theo giọng hay/dở.
- Mỗi người đọc **khoảng 40 câu: 20 tiếng Việt + 20 tiếng Anh**, mỗi câu chỉ một người đọc. Thời gian mỗi người: 20-30 phút kể cả đọc lại câu vấp.
- Tổng: 100 câu Việt + 100 câu Anh, 50 thuật ngữ nằm trong các câu đó (công cụ S-003 chia câu cho người nói theo danh sách).

## 4. Phiếu đồng ý (bắt buộc trước khi thu)

Công cụ S-003 **không cho thu** người nói chưa có trong sổ phiếu đồng ý. Phiếu giấy hoặc ảnh chụp phiếu đã ký giữ **ngoài kho mã** (ví dụ `E:\LiveTranslateData\consent\`), không bao giờ `git add`.

### 4.1. Mẫu phiếu (in hoặc gửi bản điện tử, mỗi người một phiếu)

> **PHIẾU ĐỒNG Ý THAM GIA THU ÂM DỮ LIỆU THỬ — DỰ ÁN LIVE TRANSLATE**
>
> Mã phiếu: `consent-<số thứ tự>` · Người nói: ............ · Mã người nói (do chủ dự án ghi): `spk<số>`
>
> 1. **Mục đích:** đo độ chính xác của công cụ phụ đề và dịch lời nói chạy trên máy tính (đồ án thực tập, phi thương mại). Bản ghi chỉ dùng để chạy thử và chấm điểm công cụ.
> 2. **Nội dung đọc:** câu do dự án soạn, hư cấu, không có thông tin cá nhân. Tôi không phải nói thông tin riêng của mình.
> 3. **Nơi lưu:** máy tính của chủ dự án (Trương Gia Nghi), thư mục riêng ngoài kho mã nguồn; không đăng lên mạng, không đưa vào kho mã công khai, không đưa vào bộ cài.
> 4. **Dịch vụ đám mây:** bản ghi **không** được gửi lên dịch vụ đám mây nào.
> 5. **Ngoại lệ (đánh dấu nếu đồng ý):** ☐ Tôi đồng ý cho dùng một đoạn khoảng 10 giây giọng của tôi làm **đoạn hiệu chuẩn đi kèm bộ cài** của công cụ.
> 6. **Thời gian lưu:** tới khi kết thúc dự án, chậm nhất 31/12/2027, sau đó xóa.
> 7. **Quyền rút lui:** tôi có thể yêu cầu xóa bản ghi của mình bất cứ lúc nào, không cần nêu lý do, bằng cách nhắn cho chủ dự án.
>
> Ngày: ........ · Chữ ký người nói: ........ · Chữ ký chủ dự án: ........

### 4.2. Sổ phiếu đồng ý

Tệp `E:\LiveTranslateData\consent\consent_register.csv` (ngoài kho mã), mỗi người một dòng:

```
speaker_id,consent_ref,signed_date,calibration_ok,withdrawn
spk01,consent-01,2026-10-25,yes,no
```

`consent_ref` trong `dataset_manifest` (hợp đồng: một giá trị cho cả bộ) ghi là `register:consent_register.csv`; từng người tra theo `speaker_id` trong sổ. Người rút lui: đổi `withdrawn` thành `yes`, xóa tệp âm thanh của người đó, dựng lại manifest.

## 5. Thu âm

### 5.1. Chuẩn bị

| Mục | Quy định | Lý do |
|---|---|---|
| Micro | **Micro trong laptop** (máy phát triển), không dùng micro rời ở D-1a | Đúng thiết bị người dùng phổ thông; micro khác để D-1b |
| Phòng | Phòng làm việc bình thường, đóng cửa, tắt quạt mạnh; không cần phòng thu | Gần điều kiện thật, nhưng không quá ồn để chữ tham chiếu đúng |
| Khoảng cách | Người nói ngồi trước laptop, cách 40-60 cm, nói tự nhiên như nói chuyện | |
| Máy | Cắm sạc; đóng ứng dụng gây tiếng (thông báo, nhạc) | |
| Định dạng | Công cụ tự ghi WAV mono 16 bit theo tần số gốc của micro; không chuyển đổi hay lọc nhiễu | Engine tự chuyển 16 kHz như khi chạy thật |
| Nơi lưu | `E:\LiveTranslateData\` (ngoài `E:\LiveTranslate`); công cụ từ chối ghi vào trong kho mã | Âm thanh không vào git |

### 5.2. Mỗi người nói

1. Kiểm sổ phiếu đồng ý có người này.
2. Mở công cụ S-003 với mã người nói và danh sách câu được chia; công cụ cho thu thử 5 giây và báo mức âm (quá nhỏ hay vỡ tiếng).
3. Mỗi câu: người nói đọc thầm một lần, chủ dự án bấm thu, người nói đọc, bấm dừng. Có thể nghe lại ngay.
4. **Vấp hay đọc sai:** thu lại. Nếu người nói đọc khác kịch bản nhưng vẫn tự nhiên (đổi một từ, thêm "à"), không cần thu lại: gõ câu **thực sự đã nói** vào công cụ khi được hỏi. Chữ tham chiếu phải là câu đã nói, không phải câu kịch bản.
5. Nghỉ 1-2 phút sau mỗi 15 câu.

### 5.3. Im lặng và nhiễu (5 phút)

Thu bằng chế độ "im lặng/nhiễu" của công cụ, mỗi đoạn 1 phút, tại nơi dùng thật: phòng làm việc có điều hòa, gõ phím liên tục, nhạc nền nhỏ, tiếng nói xa không rõ lời (một đoạn), phòng yên tĩnh. Không ai nói gần micro. Công cụ ghi `expect_silence: true`.

### 5.4. Hiệu chuẩn (2 × 10 giây)

Chọn một câu tiếng Việt và một câu tiếng Anh đã thu, dài 8-12 giây, của người đã đánh dấu đồng ý ở ô 5 phiếu. Chọn sau khi thu xong, từ người thuộc phần chọn lựa.

## 6. Sau khi thu

1. Công cụ S-003 dựng `dataset_manifest.json` cho từng bộ (`scripted_speech`, `terminology` nếu tách, `silence_noise`, `calibration`), gán `split` theo danh sách người nói phần kiểm tra (bốc thăm, mục 3).
2. Chủ dự án nghe lại ngẫu nhiên 20 câu đối chiếu chữ tham chiếu; sai từ 2 câu trở lên thì nghe lại toàn bộ bộ đó.
3. Sao lưu `E:\LiveTranslateData\` sang ổ khác hoặc ổ USB (không lên đám mây).
4. Báo Orchestrator: số câu, số người, đường dẫn; Orchestrator chạy kiểm hình dạng rồi mở plan S-002.

## 7. Lưu ý kỹ thuật (đọc trước khi duyệt kịch bản)

- **Bản dịch tham chiếu do AI soạn nháp có thể thiên vị** cách dịch của chính nó, làm điểm COMET/chrF++ lệch về phía mô hình dịch giống phong cách đó. Vì vậy chủ dự án phải sửa bản dịch cho tự nhiên theo cách người Việt viết, không chỉ duyệt lướt. Tối thiểu sửa lại 30 câu mỗi chiều theo cách của mình.
- **Không được** dùng mô hình đang so sánh (envit5, OPUS-MT) để soạn hay sửa bản dịch tham chiếu.
- Số lượng 100 câu mỗi ngôn ngữ phân biệt được chênh khoảng 1,5 điểm COMET hoặc 3 điểm chrF++ (tài liệu 03 mục 5.7). Nhỏ hơn thì coi là hòa và chọn theo tốc độ (quy tắc 7.1 bước 4).

## 8. D-1b (khung, chi tiết sau)

- **Micro khác nhau:** 30 câu mỗi ngôn ngữ, thu cùng lúc bằng micro laptop, tai nghe có dây, tai nghe Bluetooth (cần chế độ nhiều thiết bị của công cụ; plan riêng sau).
- **Lời nói tự nhiên 30 phút:** một buổi trao đổi thật có đồng ý của mọi người. Bản chép: dùng một mô hình lớn chạy trên máy phát triển (không lên mạng) làm bản nháp, người sửa lại từng câu. Không gửi âm thanh lên dịch vụ đám mây.

## 9. Ước lượng công sức của chủ dự án (D-1a)

| Việc | Thời gian |
|---|---|
| Đọc duyệt và sửa kịch bản, bản dịch | 2-3 giờ |
| Mời người nói, ký phiếu | Tùy lịch người nói (1-5 ngày) |
| Thu 5 người × 25 phút | khoảng 2-2,5 giờ |
| Im lặng và nhiễu | 15 phút |
| Nghe lại kiểm tra, sao lưu | 1 giờ |

## 10. Danh sách kiểm (D-1a xong khi)

- [ ] Sổ phiếu đồng ý có ≥ 5 người, mỗi người có phiếu đã ký lưu ngoài kho mã.
- [ ] 100 câu tiếng Việt và 100 câu tiếng Anh đã thu, mỗi câu có chữ tham chiếu là câu thực nói và bản dịch tham chiếu đã người duyệt.
- [ ] 50 thuật ngữ có danh sách cách dịch chấp nhận được.
- [ ] 5 đoạn im lặng/nhiễu, mỗi đoạn khoảng 1 phút.
- [ ] Hai đoạn hiệu chuẩn từ người đã đồng ý ô 5.
- [ ] Phần kiểm tra (2 người) đã bốc thăm và đánh dấu trong manifest.
- [ ] Không tệp âm thanh hay phiếu nào nằm trong `E:\LiveTranslate` (`git status` không thấy).
- [ ] Đã sao lưu.

## 11. Điều chỉnh 22/10/2026 16:09 (quyết định của chủ dự án): một người nói, nhiều sắc thái

**Quyết định:** kịch bản `d001_script.jsonl` (200 câu) đã được chủ dự án duyệt toàn bộ. Toàn bộ dữ liệu D-1a do **một người** (chủ dự án, `spk01`) thu, cố ý đọc theo nhiều sắc thái để làm khó engine. Mục 3 (≥ 5 người nói, tách phần theo người) **không còn áp dụng cho D-1a**; chuyển thành việc của D-1b.

**Hệ quả đã xử lý:**

| Vấn đề | Cách xử lý |
|---|---|
| Không tách phần chọn lựa/kiểm tra theo người được | Tách **theo câu**: 60/40 phân tầng, một tệp `split.csv` (seed 20261022) dùng cho mọi bộ; S-004 làm công cụ |
| Kết luận O-3 chỉ có giá trị cho một giọng | Ghi thành rủi ro trong roadmap; D-1b thu thêm ít nhất 2 người trước khi phát hành, kiểm lại xếp hạng mô hình |
| Điều kiện lạ lấn át điểm chính | Mỗi điều kiện một bộ riêng; chọn mô hình theo `ds-clean`; điều kiện khó báo thành bảng "chịu lỗi" riêng, không gộp |
| Chữ chuẩn của câu đọc sai | Ngọng, sai âm tiết, cà lăm: chữ chuẩn là câu kịch bản (Enter). Đổi/bỏ/thêm từ: gõ đúng điều đã nói. Ngọng/cà lăm do cố ý nên gọi là "mô phỏng" |

**Bố cục dữ liệu** (trong `E:\LiveTranslateData\datasets\`): `ds-clean` (200 câu, đọc bình thường, rõ ràng, trôi chảy), `ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, `ds-disfluent` (vấp, cà lăm, ngập ngừng), `ds-mispron` (ngọng, sai âm tiết): mỗi bộ 40 câu (20 Việt + 20 Anh) **cùng một tập câu** từ `pick-stress`; `ds-terms` (dẫn xuất), `ds-silence`, `ds-calibration`. Tổng khoảng 400 câu, 3-4 giờ, chia nhiều buổi.

**Thứ tự:** chạy `level-check` khi nói (đỉnh ≥ -30 dBFS) → S-004 xong và audit → mới thu thật (thu trước thì phải gán lại `split`). Chủ dự án tự ký phiếu đồng ý cho `spk01` (một dòng trong sổ phiếu).
