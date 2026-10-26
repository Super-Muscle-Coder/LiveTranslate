# Prompt mở đầu — phiên 011, engine (E-009b: engine lên hợp đồng 1.2.0, `engine replay-web`, dọn đợt 6)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 8**, chạy **song song** với U-004 (ui) và B-004 (bench) theo `.plans\lanes\wave8.toml`.
> - Mở sau khi hợp đồng 1.2.0 đã nằm ở `.contracts/` và commit `OAC:` của nó đã xong.
> - Dự kiến 7-9 giờ.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng **1.2.0** đã duyệt). Engine web đã chạy đủ: phiên dịch, hiệu chuẩn, chẩn đoán, lỗi micro qua WebSocket. Phiên **E-009b**:
- đưa engine lên 1.2.0: `glossary_enabled` có tác dụng, 422 khi kiểm tra máy, sự kiện `diagnostics_exported`, thông báo `session_stopped`, mã đóng WebSocket và dải cỡ chữ đọc từ `shared_values`, lọc danh sách micro, test khóa ý nghĩa `detail`, chặn gỡ hay nhập đè gói đang dùng (lỗi thật, audit U-003 tái hiện được), `session_started.log_text`;
- làm lệnh mới **`engine replay-web`**: bench (B-004, đang chạy song song) dùng nó để đo độ trễ tới lúc một giao diện thật vẽ;
- dọn bốn việc nhỏ từ audit E-009.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-5 của `.plans/engine/session011_plan.md`. **Chỉ ghi** trong `engine/**`, trừ `engine/engine.py`, `engine/engine.pyproj`. Bạn là chủ mọi tệp dùng chung của engine trong đợt này, kể cả `engine/configs/shared_values.toml`.

Snapshot chỉ chụp **một lần cho cả ba làn**. Nếu người vận hành chưa chụp:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave8.toml snapshot
```

Không dự kiến thêm thư viện (`soxr` đã có).

## 3. Đọc trước khi viết

Theo thứ tự:
1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan 011 (toàn bộ).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2g.
4. Skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`).
5. Hợp đồng 1.2.0: changelog v1.2.0 rồi các mục ở "Căn cứ"; `.plans/contract_1_2/decisions.md` mục 2 và 2.1.
6. Khối checkpoint của các tệp ở Việc 0 của plan.

**Không đọc** `.reviews/audits/`, `ui/`, `bench/`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Bảng A1-A12, R1-R7, C1-C4 là chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán hợp đồng, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **R1-R7 là giao diện với một làn khác.** B-004 đang viết bench theo đúng bản đó mà không đọc mã của bạn. Không đổi hành vi đã ghi; buộc phải đổi thì ghi "Cần Orchestrator biết".
2. **`replay-web` không in URL hay token** ra stderr hay stdout, kể cả khi chế độ web thường có in. Địa chỉ chỉ đi qua `--ready-file`, ghi nguyên tử, **sau** khi máy chủ đã nhận kết nối. Stdout chỉ có một dòng JSON, in sau khi máy chủ đã tắt.
3. **Giữ chỗ phiên ngay từ đầu** `replay-web`: trong lúc chờ giao diện, `POST /session/start` và kiểm tra máy phải trả 409.
4. **`wait_for_subscriber`:** giao diện phải vừa đang kết nối vừa đã hỏi giờ. Chờ bằng `Condition`, không vòng chờ bận.
5. **`session_stopped`** phát sau bản dịch cuối và trước khi `stop_session` trả; không phát khi `source_ended` hay lỗi.
6. **Test A9 đỏ** (mã đang ghi `detail` khác chú thích hợp đồng) thì **báo**, đừng sửa mã cho khớp.
7. **Không tạo âm thanh** (cấm 4): e2e dùng `test_wavs`; test F3 chỉ đổi tần số một bản ghi thật bằng mã.
8. **Test cần API Windows** đánh dấu `skipif(sys.platform != "win32")`; test logic chạy được mọi nơi.
9. **Test cũ khóa đặc tả mà 1.2.0 đã đổi** (ví dụ hằng số mã đóng, `font_scale_min` trong `configs.toml`): được sửa, ghi từng test vào NOTES.

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, `results/`.
- Không thêm Playwright hay trình duyệt vào môi trường ảo của engine.
- Không `pip install` ngoài `engine\.venv`.
- Không `git add/commit/push/stash/checkout/reset/clean`; không tự đẩy mã lên nhánh khác hay mở phiên đám mây.
- Không giết tiến trình theo mẫu tên (L10).
- Không sửa test hay ngưỡng cũ cho qua (ngoài mục 5 số 9).

## 7. Ghi chú bàn giao

Khối checkpoint theo Việc 5, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#011`. README và hai bảng bàn giao (cho U-004, cho B-004) theo Việc 5.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave8.toml check
```

Hai làn kia có thể chưa xong, nên bảng có thể có tệp của làn khác: chỉ cần **không** tệp nào ngoài `engine/**` thuộc phần của bạn. Phần chưa kiểm ghi "chưa kiểm" kèm lý do. Báo người vận hành khi xong, để U-004 và B-004 chạy được phần thật với engine mới.
