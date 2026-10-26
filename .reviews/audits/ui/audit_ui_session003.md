# Audit phiên U-003 — ui (gói ngôn ngữ, giấy phép, cài đặt, thuật ngữ)

Orchestrator · 26/10/2026 · Bản cuối · **Kết luận: Đạt.**
- Mã đúng plan P1-P12, D1-D3.
- 22/22 phép cắn của Orchestrator bị bắt, cộng 2/3 biến thể qua mặt `tsc`/`eslint`. Phép sống duy nhất là lỗ test nhỏ (F2), giao U-004.
- Chạy thật trong Chromium thật đúng ở mọi bước kiểm được, kể cả tải gói lên **qua hộp chọn tệp thật** (agent không làm được, phải dùng proxy).
- Phát hiện nặng nhất (F1) nằm ở **engine**: gỡ được gói đang dùng. Không phải lỗi của U-003; đã đưa vào hợp đồng 1.2.0 (mục 20) và E-009b (A11).

Nguyên tắc: lời báo cáo của agent là lời khai. Orchestrator lấy đúng 90 tệp có mtime 26/10 (89 trong `ui/src`, cộng `ui/docs/i1_decomposition.md`), đè lên cây đã audit ở đợt 6 (cỡ 8 tệp không đổi khớp máy của chủ dự án), rồi tự chạy trên Linux, Node 22.22.

## 1. Số tự chạy lại

| Phép đo | Kết quả |
|---|---|
| `npm run check` ×3 (tsc → eslint → `check_deps` → stylelint → vitest) | **exit 0 cả 3 lần; 36 tệp, 785 test** (khớp lời khai; trước phiên 507) |
| `npm run build` | 341 kB JS (102 kB gzip), 18 kB CSS |
| Phạm vi | 90 tệp, tất cả trong `ui/**`. Agent khai 89: lần `check_scope` của agent chạy trước lần sửa cuối của `i1_decomposition.md`. Chủ dự án chạy `check_scope ... check` để xác nhận |
| Khối checkpoint | 6 tệp có `last_updated_by: coding-agent@2026-10-26#U003` |

## 2. Đọc mã theo quyết định của plan

| # | Kết quả |
|---|---|
| P1 | Tải lên bằng `XMLHttpRequest` trong Adapters của `scaffold_ui`. Token **chỉ** ở header; lỗi chỉ báo loại lỗi, không báo chi tiết (chi tiết lỗi mạng có thể chứa URL). Hạn chờ 600 s; hai pha "Đang tải lên x%" rồi "Đang kiểm và cài gói…" |
| P2-P3 | Hộp xác nhận `role="alertdialog"`, tiêu điểm ở "Giữ lại", Escape đóng, Tab quay vòng. Nút "Gỡ" mỗi dòng có nhãn đọc màn hình riêng ("Gỡ gói <tên> <bản>"). Kiểm toàn vẹn hạn chờ 300 s, đọc lại danh sách sau đó |
| P4 | Tín hiệu "gói đã đổi" qua tài nguyên chung; `choose_session` dựng lại chiều. Agent tự khai: trong một thẻ chưa có tác dụng thấy được vì hai trang không bao giờ cùng mở. **Chấp nhận** |
| P5 | Địa chỉ nguồn của giấy phép là chữ thường, không phải liên kết |
| P6-P7 | Mỗi thay đổi là đọc → sửa một khóa → `PUT` đủ 9 khóa; `glossary_enabled` không bao giờ bị đổi; bước nhân 1,1; không có dải nào trong giao diện (`no_engine_ranges.test.ts` khóa) |
| P8 | Bật chế độ đo phải xác nhận; tắt không hỏi |
| P9 | Phát cài đặt mới cho người nghe cùng thẻ; thẻ khác đọc lại khi `visibilitychange` |
| P10 | Chiều từ gói `mt` không hỏng; kiểm tại chỗ ô rỗng (sau khi cắt khoảng trắng) và trùng thuật ngữ gốc; gửi đã cắt khoảng trắng; hỏi lại trước khi bỏ thay đổi chưa lưu |
| D1-D3 | `reloadWhenFragmentArrives` tách ra test được; thân `POST /machine/assess` khi khởi động khóa đúng `{"force_recalibration": false}`; phép bảo vệ ack hai lần có test và được chứng minh là cần (agent khai, Orchestrator xác nhận bằng X15, X16 dưới) |

Test cũ agent đã sửa: bỏ test kẹp cỡ chữ 0,5-4 của U-002 (P7 cấm dải trong giao diện); thêm trường mới vào dữ liệu giả. Đúng đặc tả mới, không nới ngưỡng. **Chấp nhận.**

## 3. Phép cắn (22 + 3 biến thể, Orchestrator tự viết)

**22/22 bị bắt**; 19 bị vitest bắt ngay:
- hạn chờ tải lên 600 → 60 s;
- ép `glossary_enabled = true` khi đổi cỡ chữ;
- bước cỡ chữ 1,1 → 1,25;
- bỏ đọc lại khi thẻ hiện lại;
- lưu xong không phát cho người nghe;
- tắt kiểm trùng thuật ngữ;
- bỏ cắt khoảng trắng khi kiểm, và khi gửi;
- đổi chiều không hỏi;
- gỡ 404 và kiểm toàn vẹn không báo "gói đã đổi";
- `choose_session` bỏ tín hiệu;
- D1 (không tải lại), D2 (`force_recalibration: true`);
- bật chế độ đo không hỏi;
- giấy phép thành liên kết `<a href>`;
- 400 khi lưu vẫn phát giá trị mới;
- không báo tiến trình tải lên;
- đổi tên phần `content` của multipart.

Ba phép chỉ bị bắt ở `tsc`/`eslint`, nên được chạy lại với biến thể qua mặt hai công cụ đó:

| Mã | Phép cắn | Biến thể |
|---|---|---|
| X02 | Bỏ pha "Đang kiểm và cài gói" (không gọi `onSent`) | **Bị vitest bắt** |
| X11 | Cho gói `integrity = failed` vào danh sách chiều của trang Thuật ngữ | **Bị vitest bắt** |
| X19 | Ghi thuật ngữ người dùng nhập ra console | **Sống.** Bản gốc bị luật lint `no-restricted-globals` bắt; biến thể lấy `console` vòng qua `Function('return this')()` thì không test nào đỏ. Test console hiện có chỉ tìm **token** → F2 |

## 4. Chạy thật: engine thật, gói thật, Chromium thật (Linux)

Engine web của đợt 6 (`--mode web`, thư mục dữ liệu rỗng), `ui/dist` vừa build. Gói đi vào **qua hộp chọn tệp thật** của trang (Playwright bắt `filechooser` khi bấm "Thêm gói"), không qua `POST /packs/import`.

| Bước | Kết quả |
|---|---|
| Trang Gói trống | Đúng câu "Chưa có gói ngôn ngữ nào…" |
| Tải lên bốn gói | Cả bốn "Đã cài gói …"; thấy đủ hai pha ở ba gói lớn (gói VAD 0,6 MB xong trước khi kịp thấy pha hai). Lần đầu đĩa nguội: 0,2 / 5,3 / 20,4 / 44,9 s (VAD / Zipformer / envit5 / Parakeet 661 MB); các lần sau đĩa đã đệm: 0,2 / 0,6 / 2,0 / 5,1 s. Trang không treo |
| Tệp văn bản đổi đuôi `.zip` | "Tệp này không phải gói ngôn ngữ hợp lệ hoặc gói bị hỏng… not a readable zip: BadZipFile" |
| Chiều ở trang Chuẩn bị phiên | 4 chiều không cần tải lại trang |
| Kiểm tra gói | 1,4-1,6 s, "Mọi gói đều toàn vẹn." |
| Gỡ `mt-envit5` | Tiêu điểm "Giữ lại"; Escape đóng, gói còn; xác nhận thì gỡ, chỉ còn 2 chiều "Chỉ phụ đề"; tải lại gói thì 4 chiều trở lại |
| Gỡ gói **đang dùng** | **Engine trả 200 và gỡ gói** → F1. Câu 409 của giao diện không có dịp hiện |
| Giấy phép | 0 liên kết trên trang |
| Cài đặt | `glossary_enabled` đặt `false` qua API trước; ba lần "Lớn hơn" → 1,33, `glossary_enabled` **vẫn `false`**, đủ 9 khóa; chủ đề tối, ẩn dòng nguồn lưu đúng |
| Chế độ đo | Hỏi trước, tiêu điểm "Không bật"; Escape không lưu; xác nhận thì bật; tắt không hỏi |
| Cỡ chữ quá lớn | Sau 9 lần "Lớn hơn" nữa, engine trả 400 ở 3,16: "Engine không nhận cỡ chữ này…", giá trị giữ 2,87 |
| Thuật ngữ vi→en | Ba dòng gõ bằng bàn phím (tiêu điểm vào ô gốc của dòng mới); thêm dòng `"  hội nghị  "` trùng: bị chặn, **0** yêu cầu `PUT`; đổi chiều khi chưa lưu: hỏi lại, tiêu điểm "Ở lại bảng này"; lưu đúng 3 dòng đã cắt khoảng trắng; tải lại trang: fragment đã xóa, chỉ `sessionStorage`, ba dòng còn |
| Console | 4 dòng, không token, không thuật ngữ; `localStorage` rỗng |

Tái hiện F1 bằng API, bỏ giao diện ra khỏi phép thử: trong lúc phiên vi→en đang chạy (`active: true`), `POST /packs/remove` cho `mt-envit5`, `asr-vi-zipformer`, `vad-silero` đều trả 200. Phiên vẫn chạy tiếp, vì mô hình đã nạp. `GET /packs` chỉ còn Parakeet.

## 5. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| F1 | **Nặng, phía engine** | Gỡ được gói đang dùng (mục chuyển từ E-006, chưa phiên nào làm). Hợp đồng khai 409 cho `remove_pack` nhưng không có đường để `manage_packs` biết gói nào đang dùng | Hợp đồng 1.2.0 mục 20: kiểu `packs_in_use`, điểm `translate_live.get_packs_in_use`, 409 cho nhập đè. E-009b A11. U-004 H7 |
| F2 | Nhẹ | X19b sống: test console chỉ tìm token, không tìm chữ người dùng nhập | U-004 D1 |
| N1 | Ghi chú | `no_engine_ranges.test.ts` đúng với 1.1.0 nhưng trái với H3 của U-004 (1.2.0 đưa dải cỡ chữ vào hợp đồng) | U-004 D2: đổi đặc tả có chủ đích, chỉ Configs được giữ dải |
| N2 | Ghi chú | Đọc lại khi thẻ hiện lại có test, nhưng không kiểm được trong Chromium không cửa sổ | U-004 D3 (Edge thật) |
| N3 | Ghi chú | Nhãn "Đang ghi chữ để đo" là ước đoán sau khi tải lại trang; cửa sổ chỉ phụ đề không có nhãn (agent tự khai) | Hợp đồng 1.2.0 mục 21 (`session_started.log_text`); U-004 H6 |
| N4 | Ghi chú | Tín hiệu "gói đã đổi" chưa có tác dụng thấy được trong một thẻ (agent tự khai) | Chấp nhận |

## 6. Chưa kiểm

- Edge/Chrome thật trên Windows với hộp chọn tệp gốc (Orchestrator đã chạy hộp chọn tệp thật trong Chromium trên Linux).
- Phiên micro vi→en có thuật ngữ vừa thêm: chưa có đoạn hiệu chuẩn thật của chủ dự án.
- 409 khi gỡ gói đang dùng: engine chưa trả 409 (F1).
- `visibilitychange` giữa hai thẻ thật (N2).
