# Hợp đồng 1.2.0 — quyết định cho từng mục backlog (O-7)

Orchestrator · 26/10/2026 · **Chủ dự án đã duyệt 26/10/2026 13:06.** Bản có hiệu lực nằm ở `.contracts/` (`approved`); hai YAML trong thư mục này là bản nháp lịch sử, không dùng để viết code. Căn cứ: `.plans/contract_1_2_backlog.md` (mục 1-21; 20 và 21 thêm 26/10 sau audit U-003), audit E-009, U-002, tích hợp đợt 6; mã engine/ui/bench đã audit (đọc để chép đúng hành vi đang có, không để đổi).

Tệp trong thư mục này:

| Tệp | Là gì |
|---|---|
| `data_schema.yaml`, `api_contract.yaml` | Bản đầy đủ của 1.2.0 (`contract_state: draft`). `check_contract.py` 0 lỗi: 18 workflow, **57** điểm giao tiếp (+4), **102** kiểu (+5) |
| `check_contract.py` | Bộ kiểm có thêm một luật (mục 3). Sạch với cả 1.1.0 và 1.2.0 |
| `decisions.md` | Tệp này |

## 1. Vì sao là 1.2.0 (mở rộng), không phải 2.0.0

Mọi thay đổi là **thêm**: kiểu mới, điểm giao tiếp mới, nhãn mới ở một điểm, giá trị mới ở một danh sách giá trị, trường mới ở bốn kiểu **output** (bên tiêu thụ output bỏ qua trường thừa), và mô tả rõ hơn cho hành vi đã có. Không bỏ trường, không đổi tên, không đổi nghĩa. Điều khoản vẫn `locked` (hợp đồng cho phép thay đổi mở rộng trên Điều khoản đã khóa). Kiểm bằng máy:

- Kiểu thêm: `subscriber_info`, `subscriber_wait`, `web_ready_info`, `web_replay_order`, `packs_in_use`. Không kiểu nào bị bỏ.
- Kiểu đổi (chỉ thêm): `notice_code` (+`session_stopped`), `session_started` (+`log_text`), `run_manifest` (+`ui_client_id`, +`ui_browser`), `run_score` (+`unassigned_segments`), `latency_stats` (+`finalize_decode_ms`).
- `shared_values` thêm: `subtitle_font_scale_range`, `subtitle_stream_close_codes`. `log_event_names.machine` thêm `diagnostics_exported`.

**Hệ quả cho cả ba layer:** test đối chiếu hợp đồng của engine, ui và bench đều đọc `.contracts/` và so **đúng tập** khóa/giá trị (ví dụ ui so đúng 11 `notice_code`, bench so đúng khóa của `run_manifest`). Vì vậy 1.2.0 chỉ được chép vào `.contracts/` **ở đầu đợt 8**, và đợt 8 phải cập nhật cả ba layer cùng lúc (mục 5).

## 2. Quyết định từng mục

| # | Vấn đề (tóm tắt) | Quyết định | Thay đổi hợp đồng | Ai làm |
|---|---|---|---|---|
| 1 | Mô tả `translate_text` hứa "tự chuyển gói dự phòng" mà không có dữ liệu | **Bỏ lời hứa**, giữ chỗ hai tên `mt_fallback_active`, `fallback_model_switched` cho chặng độ bền | Mô tả `translate_text`, chú thích `notice_code` | — (không mã) |
| 2 | `glossary_enabled` không tới được bộ dịch | `translate_text` đọc `user_settings` qua `get_settings_local` (đã có) **một lần lúc bắt đầu dịch** của phiên. `false` thì không che thuật ngữ nào (cả bộ của gói lẫn của người dùng). Không đổi `translation_begin` (đổi sẽ là thay đổi phá vỡ) | Input mới của `translate_text`; `get_settings_local.called_by` thêm `translate_text` | E-009b; U-004 hiện công tắc |
| 3 | Từ vựng gói `ct2_seq2seq` | Đã xử lý ở B-003 không cần hợp đồng | — | đóng |
| 4 | Câu chốt ngoài mọi đoạn không có chỗ báo | `run_score.unassigned_segments` | Trường mới | B-004 |
| 5 | chrF++ mức bộ | Chấp nhận trung bình điểm câu ở bench (S-002 có chrF++ mức bộ thật). Ghi rõ trong chú thích | Chú thích `clip_score` | — |
| 6 | Định dạng `session_start.detail` chỉ nằm trong mã | Ghi định dạng **đúng như mã E-006 đang ghi** vào chú thích `log_event_names`, cùng ý nghĩa `value_ms`/`count`/`detail` của `final_emitted`, `message_sent`, `ui_rendered`, `clock_offset_estimated`. Thêm luật chung: bên đọc chỉ dựa vào khóa đã ghi, bên ghi chỉ được thêm khóa ở cuối | Luật mới + chú thích | E-009b khóa bằng test |
| 7 | Không có cách thoát engine ở chế độ web | **Hoãn tới E-010** (chế độ ứng dụng: đóng cửa sổ là thoát). Chế độ web chỉ còn là đường dự phòng khi thiếu WebView2 | — | E-010 |
| 8 | Tải gói lên nạp cả tệp vào bộ nhớ | **Đóng**: audit E-007a đo đỉnh 2,0×, dưới ngưỡng 2,5× | — | đóng |
| 9 | Token đi trong fragment, hợp đồng ghi "tham số URL" | Ghi đúng `#api=…&token=…`, cộng khóa `view=subtitles_only` mà ui đã có (giao diện chỉ phụ đề, chỉ nghe, không đo máy). Bench cần khóa này (mục 18) | Luật Clause A | — (hành vi đã có) |
| 10 | Đoạn hiệu chuẩn thiếu/hỏng không có mã riêng | **Không thêm mã mới** (đổi mã của một nhãn đã có là phá vỡ). Mở rộng nghĩa `ERR_PACK_MISSING`/`ERR_PACK_INVALID`: "hoặc tài nguyên đi kèm bộ cài"; `details` nêu đoạn nào | Nghĩa mã lỗi, mô tả `assess_machine` | E-009b; U-004 hiện câu riêng |
| 11 | `run_assessment` không có 422, lỗi đoạn mẫu thành 500 | Thêm nhãn `422 ERR_PACK_INVALID` | Nhãn mới | E-009b; U-004 |
| 12 | Hồ sơ mới khi đang có phiên | Ghi rõ "áp dụng từ phiên bắt đầu sau đó" (không thêm 409; `set_tier` đã có 409) | Mô tả `assess_machine` | E-009b khóa bằng test |
| 13 | Mã đóng WebSocket chỉ có trong README | `shared_values.subtitle_stream_close_codes` = 1000 thay kết nối, 1001 engine tắt, 1009 tin quá lớn, 1013 gửi chậm/đủ kết nối (đúng hằng số trong `subtitles_ws.py`). Ghi luôn hành vi đã có: sai token/Host/Origin lúc mở WebSocket là HTTP **403** (máy chủ không trả được 401 trước bắt tay) | `shared_values` + khuôn `websocket` | E-009b đọc từ `shared_values`; U-004 xử lý từng mã |
| 14 | `asr_rtf` chưa có định nghĩa chung | **Hoãn**. Ở audit tích hợp đợt 8, Orchestrator tự tính cả hai cách (CPU cả tiến trình chia giây âm thanh, từ `resource_samples`; tổng `decode_ms` chia độ dài câu, từ nhật ký) trên cùng một lần chạy thật, rồi quyết ở O-3 / 1.3.0. Không thêm trường vào `run_score` lúc chưa biết cần cách nào | — | Orchestrator |
| 15 | Không có sự kiện cho xuất chẩn đoán | `machine.diagnostics_exported`: `count` = số tệp, `detail` = `bytes=<n>`, không tên tệp. `export_diagnostics` nhận `event_log` | Tên sự kiện + input | E-009b |
| 16 | Dải cỡ chữ chỉ có trong Configs engine | `shared_values.subtitle_font_scale_range = {min 0.5, max 3.0}` (đúng giá trị engine đang kiểm) | `shared_values` | E-009b đọc từ `shared_values`; U-004 kẹp nút theo dải |
| 17 | Bấm Dừng không có thông báo | `notice_code` thêm `session_stopped` (mức `info`), phát trước khi `stop_session` trả kết quả | Giá trị mới | E-009b; U-004 |
| 18 | Bench không đo được độ trễ tới lúc vẽ | Xem mục 2.1 | 2 điểm mới ở engine, 1 ở bench, 4 kiểu, 4 trường | E-009b, B-004 |
| 19 | Danh sách micro có loa, Stereo Mix, tên thô | `inspect_audio_input` chỉ liệt kê MME và Windows WASAPI, thiết bị có kênh vào, bỏ tên bắt đầu bằng `@`. Không lọc theo tên (tên đổi theo ngôn ngữ Windows) | Mô tả | E-009b |
| 20 | Gỡ được gói **đang dùng** (audit U-003: trong lúc phiên vi→en chạy, `POST /packs/remove` gỡ được cả `mt-envit5`, `asr-vi-zipformer`, `vad-silero`, mỗi lần 200). `remove_pack` đã khai 409 "gói đang được dùng", nhưng `manage_packs` không có cách biết gói nào đang dùng (mục chuyển từ E-006) | Kiểu `packs_in_use`; điểm `translate_live.get_packs_in_use` (trong tiến trình, bên gọi `manage_packs`). Gỡ hay nhập đè gói đang dùng (phiên, phiên giữ chỗ của `replay-web`, hiệu chuẩn) → 409, không đổi gì. Thêm nhãn 409 cho `import_pack_http` và `import_pack_upload` (lệnh cli không cần: bench nhập vào thư mục mới) | Kiểu + điểm + 2 nhãn | E-009b; U-004 có câu cho 409 khi tải lên |
| 21 | Nhãn "Đang ghi chữ để đo" chỉ là ước đoán sau khi tải lại trang; cửa sổ chỉ phụ đề không có nhãn (audit U-003) | `session_started.log_text` (trường output, mở rộng) | Trường mới | E-009b; U-004 dùng thay cho ước đoán |

Mục chuyển từ các audit trước: "gói đang dùng bị gỡ" vào 1.2.0 (mục 20); "chọn tuyến theo tầng máy", "`stream_ms` sau khi mất micro" giữ ở backlog, không vào 1.2.0.

### 2.1. Mục 18: phát lại có giao diện thật

Mục tiêu (Cổng chặng 2): ba độ trễ `first_text_ms`, `finalize_ms`, `translation_ms` tính **tới lúc giao diện vẽ**, trên một phiên phát lại có tuning và giới hạn nhân biết trước.

Luồng:

1. `bench run-ui` (mới, cùng input `replay_order` như `bench run`) dựng thư mục dữ liệu, nhập gói như cũ, rồi gọi **`engine replay-web --ready-file <tệp> --input <web_replay_order>`**.
2. Engine chạy máy chủ cục bộ như chế độ web (cổng ngẫu nhiên, token mới, mọi cổng kiểm giữ nguyên) nhưng **không mở trình duyệt**. `translate_live` giữ chỗ phiên ngay từ đầu (`POST /session/start` và kiểm tra máy trả 409). Khi máy chủ nhận kết nối, Main ghi `web_ready_info { ui_url }` vào `--ready-file` (ghi nguyên tử).
3. Bench đọc tệp, **xóa ngay** (có token), mở `ui_url` thêm `&view=subtitles_only` bằng trình duyệt tự động (Playwright, mặc định Edge của máy). Giao diện chỉ phụ đề không đo máy, chỉ nghe.
4. `translate_live` hỏi `publish_subtitles.wait_for_subscriber`: chờ tối đa `ui_wait_ms` tới khi có một giao diện **đã mở luồng và đã hỏi giờ**. Hết hạn → 503 `ERR_NOT_READY`.
5. Phát phiên tệp đúng như `engine replay` (tuning tường minh, không cần hồ sơ máy), giữ máy chủ thêm `ui_linger_ms` để các xác nhận cuối kịp tới, tắt máy chủ, in `session_summary`.
6. Bench lấy `client_id` duy nhất trong nhật ký (`clock_offset_estimated`/`ui_rendered`), ghi vào `run_manifest.ui_client_id` cùng `ui_browser`. Hai `client_id` trở lên → lần chạy hỏng (502).
7. `score_run` ghép `ui_rendered.count` (= `seq`, xác nhận **dồn**) với `message_sent.count`, đổi `peer_wall_ms` sang đồng hồ engine bằng `clock_offset_ms`, rồi tính ba độ trễ theo mốc giao diện. Không có `ui_client_id` thì vẫn tính theo mốc engine như B-003, báo cáo ghi rõ nguồn mốc.

Vì sao chọn cách này:

- **Không đổi kiểu đang có** (`file_session_request`, `replay_order`, `session_request` giữ nguyên): mọi thứ là điểm và kiểu mới.
- **Không đổi ui**: dùng đúng giao diện chỉ phụ đề đã audit ở đợt 6 (23/23 `ui_rendered`, ack sau khi vẽ 22-51 ms).
- **Không cần hồ sơ máy** trong thư mục dữ liệu riêng của bench: tuning tường minh như `engine replay`, và giao diện chỉ phụ đề không gọi `POST /machine/assess`.
- Phương án đã loại:
  - Thêm cờ vào `replay_order` hay `file_session_request`: phá vỡ, phải 2.0.0.
  - Cho bench truyền token cho engine: lộ token trên dòng lệnh.
  - Bench tự giả làm giao diện: không đo được "đã vẽ".

Giới hạn đã biết (B-004 ghi trong báo cáo):
- Trình duyệt tự động chạy không cửa sổ có thể vẽ nhanh hơn trình duyệt người dùng. B-004 đo cả hai chế độ một lần để so.
- Khi giới hạn nhân, trình duyệt cũng phải bị ghim vào cùng nhân. Nếu không ghim được thì lần chạy ghi là "giả lập một phần".

## 3. Bộ kiểm hợp đồng: một luật mới

Cắn thử 5 lần trên bản nháp: 4 bị bắt, **1 sống**. Bỏ hẳn output `web_replay_order` của `run_replay` mà bộ kiểm vẫn sạch, vì luật cũ chỉ đòi "có **một** output nào đó của `run_replay` tiêu thụ bởi `translate_live`", và `file_session_request` đã thỏa.

Luật mới: input `from X` phải có một output của X **cùng kiểu gốc** (bỏ `list[...]`) tiêu thụ bởi workflow đó; input kiểu `resource` được miễn.
- Sạch với 1.1.0 và 1.2.0.
- Bắt được phép cắn trên, và một phép đổi kiểu input mà bộ cũ cũng bỏ lọt.

Bản mới nằm ở `.plans/contract_1_2/check_contract.py`, chép sang `.contracts/tools/` cùng lúc kích hoạt.

## 4. Kích hoạt (sau khi chủ dự án duyệt **và** U-003 đã commit)

1. Orchestrator đổi `contract_state: draft` thành `approved` ở hai tệp, xóa khối "BẢN NHÁP" ba dòng ở đầu.
2. Chép `data_schema.yaml`, `api_contract.yaml` vào `.contracts/`; `check_contract.py` vào `.contracts/tools/`.
3. Chạy `check_contract.py`: 0 lỗi.
4. Cập nhật `CLAUDE.md` mục 3 và 7 (bản 1.2.0).
5. Chủ dự án commit `OAC: contract 1.2.0 …` **trước** khi chụp snapshot đợt 8.

Từ lúc chép tới lúc đợt 8 xong, test hợp đồng của engine, ui, bench **đỏ có chủ đích** ở các phần 1.2.0 thêm. Mỗi làn của đợt 8 làm xanh phần của mình.

## 5. Ảnh hưởng tới lịch

Roadmap 1.3 ghi đợt 8 là B-004 ∥ phiên engine dọn đợt 6. Bản này đổi thành **ba làn**: **E-009b ∥ U-004 ∥ B-004**. Lý do: 1.2.0 đổi đối chiếu hợp đồng của cả ba layer. Nếu ui hay bench chờ tới đợt 9, test của chúng đỏ suốt đợt 8 và audit tích hợp không có cây xanh.

- B-004 kiểm `engine replay-web` bằng engine giả trong `bench/tests/` (như B-002).
- Chuỗi thật (engine thật + giao diện thật + trình duyệt thật) Orchestrator chạy ở audit tích hợp đợt 8, rồi chủ dự án chạy trên Windows.

## 6. Cần chủ dự án quyết

- [x] Duyệt 1.2.0 như trên (26/10 13:06).
- [x] Đồng ý đợt 8 chạy ba làn; chủ dự án giữ máy ở trạng thái tốt nhất trong lúc ba làn chạy.
- [x] Đồng ý B-004 thêm `playwright` (PyPI) vào môi trường ảo của bench, dùng Edge có sẵn trên máy (`channel="msedge"`), không tải trình duyệt khác.
