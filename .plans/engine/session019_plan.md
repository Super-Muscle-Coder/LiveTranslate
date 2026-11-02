# Plan phiên 019 — engine (E-012: giữ toàn bộ nội dung phiên, đo máy lại một lần)

Mã trong roadmap: E-012 · Soạn: Orchestrator, 02/11/2026 · Bản 1.0 · Trạng thái: chính thức
**Hợp đồng 1.3.0** (chủ dự án duyệt 02/11). Chạy **song song** với U-006e (đợt 22, `.plans/lanes/wave22.toml`, làn E-012). Ước 3-5 giờ, một phiên.

## Nguồn và quyết định

| # | Quyết định | Nguồn |
|---|---|---|
| Q1 | Người dùng phải đọc lại **mọi câu chốt và bản dịch từ lúc bắt đầu phiên** (hội thoại nửa giờ, hàng trăm câu). Engine giữ chúng **chỉ trong RAM** và mở `GET /subtitles/transcript` | chủ dự án 02/11 11:31 |
| Q2 | Đo máy chạy ngầm, giao diện không hiện kết quả. Vì vậy engine phải tự tránh **đo sai xuống `below_minimum`** (tắt chữ tạm, lặng lẽ): đo lại **một lần** ở lần kiểm tra máy kế tiếp, giữ mức cao hơn (phương án A) | chủ dự án 02/11 11:39 |
| Q3 | Cửa sổ chỉ phụ đề bị gỡ ở ui; engine **giữ nguyên** hỗ trợ nhiều giao diện cùng mở. Không đổi `subscribe_request`, `last_seq = 0` vẫn là "chỉ bản tin mới" | chủ dự án 02/11 11:15 |

Phần hợp đồng đổi (đọc nguyên văn, đừng tin bản tóm tắt này): `data_schema` 1.3.0 — kiểu `session_transcript`, output `publish_subtitles.session_transcript`, mô tả `publish_subtitles` và `assess_machine`, luật fragment; `api_contract` 1.3.0 — `publish_subtitles.get_transcript` (`GET /subtitles/transcript`, input none, 200 `session_transcript`).

## Hiện trạng (Orchestrator đã đọc mã, kiểm lại)

- `publish_subtitles/services.py`: `_history = deque(maxlen=history_max=2000)` gồm **cả chữ tạm**, chung mọi phiên. `_resume_messages` với `last_seq` quá cũ chỉ trả câu chốt/bản dịch **còn trong 2000 bản tin đó** — một phiên 15-20 phút đã vượt.
- `assess_machine/services.py`: `assess()` dùng lại hồ sơ hợp lệ (EXP-001), giao diện gọi `POST /machine/assess` mỗi lần mở; `_busy` cho 409; hiệu chuẩn qua `translate_live.run_calibration` (409 khi có phiên). Mức `below_minimum` → `partials_enabled = false` (`configs.toml`). Nguyên nhân đo sai lớn nhất đã biết (EcoQoS khi cửa sổ bị che, 30/10) đã sửa ở E-009e (`cross_cutting/process_qos.py`); đo lại là lưới an toàn cho tải tạm thời khác (diệt virus quét ngay sau khi cài, cập nhật Windows). **Không đụng** `process_qos`.

## Việc 0 — Đọc và đo mốc

`CLAUDE.md` (2, 4, 5, 6); plan này; hợp đồng 1.3.0 (changelog 1.3.0 và các mục trên); skill WCA (`04`, `06`, `07`); mã `publish_subtitles/`, `cross_cutting/web_server/` (route HTTP và WS), `assess_machine/`, `translate_live/` (phần hiệu chuẩn), `export_diagnostics/` (để chắc chắn không gom nội dung). Chạy **toàn bộ pytest trước khi sửa**, dán dòng tổng kết. Test đối chiếu hợp đồng sẽ **đỏ có chủ đích** ở phần 1.3.0 cho tới khi xong.

## Việc 1 — Kho nội dung phiên (Q1)

1. Trong `publish_subtitles`, một kho riêng với `_history`: chỉ `stream_message` channel `subtitle`, kind `source_final` hoặc `translation`, của **một** `session_id`. Bản tin (subtitle **hoặc notice**) của một `session_id` khác → kho xóa và thuộc phiên mới. Kho cập nhật **trong cùng khóa** với `_seq` để chụp nhất quán.
2. Giới hạn an toàn có tên trong `configs.toml` (`transcript_max_messages`, đề xuất 20000 ≈ 10000 câu kèm bản dịch, nhiều giờ nói liên tục); vượt thì bỏ bản cũ nhất, `truncated = true`. Ghi trong báo cáo **RAM đo thật** với 10000 bản tin (tracemalloc hoặc tương đương).
3. `get_transcript()` trả đúng `session_transcript`: `session_id` (null khi chưa có phiên nào từ lúc engine khởi động), `last_seq` = `_seq` tại lúc chụp, `truncated`, `messages` theo seq tăng. Dừng phiên **không** xóa kho; kho chỉ xóa khi phiên mới phát bản tin đầu.
4. Route `GET /subtitles/transcript` ở web server: cùng kiểm token, Host, Origin như mọi route (quy ước 13); input none (query lạ → bỏ qua theo cách các route GET khác đang làm, ghi rõ cách đó); thân đúng các trường, không trường thừa (quy ước 4).
5. **Quy ước 6:** nội dung kho không ghi đĩa, không vào nhật ký (kể cả lúc lỗi), không vào `export_diagnostics`. Route không ghi sự kiện có `text`. Có test quét nhật ký sau một phiên thử.
6. Không đổi `_history`, `_resume_messages`, `subscribe`, hàng đợi, mã đóng.

## Việc 2 — Đo lại một lần khi kết quả xấu (Q2)

1. Khi `assess()` gặp hồ sơ hợp lệ có `tier = below_minimum`, `tier_source = calibration`, và **chưa từng đo lại** với `pack_fingerprint` này: hiệu chuẩn lại (cùng đường `_build_by_calibration`), giữ hồ sơ có mức **cao hơn** (bằng nhau → giữ hồ sơ mới), đánh dấu đã đo lại, ghi, áp dụng, trả. Mọi trường hợp khác giữ hành vi cũ.
2. Dấu "đã đo lại" là **dữ liệu nội bộ** (không thêm trường vào `machine_profile`, không đổi hình dạng tệp hồ sơ mà `_load_valid` kiểm). Gợi ý: một tệp đánh dấu cạnh `profile_file`, ghi nguyên tử như EXP-003; tệp hỏng/thiếu = chưa đo lại. Đường dẫn suy từ `profile_file` (giá trị environment_config), tên tệp là Config có tên.
3. Đo lại thất bại (404/422/409) → **giữ hồ sơ cũ**, áp dụng nó, trả nó (không biến lần mở app thành lỗi); ghi sự kiện `calibration_run` như hiện có; không đánh dấu, để lần sau thử lại. Ghi rõ lựa chọn trong checkpoint.
4. `set_tier` (chọn tay) không bị ảnh hưởng; hồ sơ `manual` không đo lại.
5. Sự kiện `tier_chosen` ghi mức cuối; không thêm tên sự kiện mới (hợp đồng có `log_event_names`).

## Việc 3 — Test, phép cắn, checkpoint

1. Test đối chiếu hợp đồng cho `session_transcript` và `get_transcript` (hình dạng, nhãn, không trường thừa); bump tham chiếu phiên bản 1.3.0 ở nơi engine kiểm phiên bản hợp đồng.
2. Test Việc 1: 3000 câu chốt + bản dịch xen chữ tạm → kho đủ 3000+ bản tin đúng thứ tự, không chữ tạm, không notice; đổi phiên → xóa; dừng → còn; vượt giới hạn (Config nhỏ trong test) → `truncated`; **chụp rồi subscribe với `last_seq` trả về → không hụt, không trùng** khi có luồng phát đồng thời (test luồng); route: thiếu/sai token 401, Host/Origin lạ bị chặn.
3. Test Việc 2: below → đo lại → recommended (giữ mới); below → đo lại → below (đánh dấu, lần sau không đo); đo lại lỗi → giữ cũ, không đánh dấu; minimum/recommended không đo lại; manual không đo lại; đổi fingerprint → dấu cũ không áp dụng.
4. **Phép cắn** (mỗi phép đỏ ≥ một test): (a) kho giữ cả chữ tạm; (b) không xóa kho khi đổi phiên; (c) xóa kho khi dừng; (d) `last_seq` chụp ngoài khóa; (e) bỏ kiểm token ở route; (f) ghi `text` của kho vào nhật ký; (g) luôn đo lại (không xét dấu); (h) giữ hồ sơ thấp hơn; (i) đo lại lỗi mà vẫn đánh dấu.
5. e2e có gói thật nếu máy có (`LT_PACKS_DIR`, `LT_MODELS_DIR`): một phiên tệp ≥ 5 phút qua `engine replay-web` hoặc web, rồi `GET /subtitles/transcript` → số câu chốt bằng số câu `final_emitted` trong nhật ký. Không có gói thì ghi "chưa kiểm".
6. Khối checkpoint `last_updated_by: coding-agent@<ngày>#E012` ở mỗi tệp sửa.
7. pytest toàn bộ **xanh 3 lần liên tiếp**; `check_deps`/kiểm cấm PyTorch như các phiên trước.

## Điểm dễ sai

1. Kho phình không giới hạn hoặc chụp không nhất quán với `_seq`.
2. Lộ chữ ra đĩa/nhật ký/chẩn đoán (quy ước 6, tiêu chí 8).
3. Đổi hình dạng `machine_profile` hoặc tệp hồ sơ để chứa dấu đo lại.
4. Đo lại làm lần mở app thất bại hay làm `start_session` 409 (đo lại nằm trong lời gọi `assess` mà ui đã chờ; không chạy nền).
5. Đụng `subscribe`/`_resume_messages` "cho tiện".

## Ràng buộc nối tiếp

Không tiến trình nền ngoài repo; máy chủ thử dừng **đúng PID**; cấm `taskkill /IM`; không tệp tạm ngoài repo. Kết quả thật ghi vào `results/engine/e012_*` (tệp **mới**).

## Dừng và báo khi

Cần thêm trường, mã lỗi, tên sự kiện hay điểm giao tiếp ngoài hợp đồng 1.3.0; hợp đồng 1.3.0 mâu thuẫn với mã theo cách không làm được; đo lại không thể nằm gọn trong `assess`.

## Tiêu chí hoàn tất

- pytest ×3 xanh (mốc đầu và số cuối); test hợp đồng 1.3.0 xanh.
- Bảng phép cắn (a)-(i); RAM đo thật cho 10000 bản tin; kết quả e2e hoặc "chưa kiểm".
- `check_scope --lanes-file .plans\lanes\wave22.toml check`: làn E-012 chỉ `engine/**` và `results/engine/e012_*`.
- **Chưa kiểm, ghi thẳng:** bản đóng gói; máy yếu thật.
