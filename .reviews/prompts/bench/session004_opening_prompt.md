# Prompt mở đầu — phiên 004, bench (B-004: `bench run-ui`, độ trễ tới lúc giao diện vẽ)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 8**, chạy **song song** với E-009b (engine) và U-004 (ui) theo `.plans\lanes\wave8.toml`.
> - Mở sau khi hợp đồng 1.2.0 đã nằm ở `.contracts/` và commit `OAC:` của nó đã xong. Có thể mở muộn hơn hai làn kia.
> - Dự kiến 5-7 giờ.
>
> Cần: Edge cài sẵn (Playwright dùng `channel="msedge"`), gói thật ở `E:\LiveTranslate_models\packs`, bộ `ds-clean` ở `E:\LiveTranslateData\datasets\ds-clean`.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **bench** của Live Translate (WCA; hợp đồng **1.2.0** đã duyệt). B-003 tính độ trễ theo mốc trong engine. Hợp đồng 1.2.0 thêm `engine replay-web`: engine phát một phiên tệp và có máy chủ cục bộ để một trình duyệt mở giao diện chỉ phụ đề. Phiên **B-004** thêm:
- `bench run-ui`: gọi `engine replay-web`, mở giao diện bằng Edge tự động, ghi `ui_client_id`, `ui_browser`;
- độ trễ theo mốc `ui_rendered` của đúng giao diện đó;
- `finalize_decode_ms`, `unassigned_segments`.

E-009b đang làm phía engine **cùng lúc** với bạn.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-4 của `.plans/bench/session004_plan.md`. **Chỉ ghi** trong `bench/**`. Bạn là chủ `bench/main.py`, `bench/requirements*.txt` và môi trường ảo của bench.

Thư viện mới duy nhất: `playwright` từ PyPI. Ghim chính xác bản mới nhất phát hành ít nhất 14 ngày trước hôm nay; cài theo quy ước 16:

```
py -3.11 -m pip --python bench\.venv\Scripts\python.exe install -r bench\requirements.txt
```

**Không** chạy `playwright install`.

Snapshot chỉ chụp **một lần cho cả ba làn**. Nếu người vận hành chưa chụp:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave8.toml snapshot
```

## 3. Đọc trước khi viết

Theo thứ tự:
1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan B-004 (toàn bộ, nhất là mục "Giao diện với `engine replay-web`" và bảng U).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2g.
4. Skill WCA (`SKILL.md`, `04`, `06`, `07`).
5. Hợp đồng 1.2.0: changelog v1.2.0 rồi các mục ở "Căn cứ"; `.plans/contract_1_2/decisions.md` mục 2.1.
6. Plan B-003 bảng M; khối checkpoint của `run_replay`, `score_run`, `summarize_runs`.

**Không đọc** `.reviews/audits/`, `engine/workflows/**`, `ui/`. Engine chỉ được biết qua hợp đồng và plan B-004 (và `engine/README_dev.md` khi E-009b đã xong).

## 4. Không hỏi — mọi thứ đã chốt trong plan

Bảng Q1-Q12 và bảng U là chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán hợp đồng, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Tệp sẵn sàng chứa token.** Đặt nó trong một thư mục tạm riêng (không trong thư mục lần chạy), đọc xong xóa ngay. Thay mọi `token=…` trong stderr của engine bằng `token=<redacted>` trước khi dùng ở bất cứ đâu.
2. **Mở trang bằng `&view=subtitles_only`**, không bấm gì trên trang. Số đo chỉ lấy từ nhật ký engine.
3. **`render_ack` là xác nhận dồn:** một `ui_rendered` với `count = N` phủ mọi bản tin có `seq ≤ N`.
4. **Dấu của `clock_offset_ms`:** giao diện trừ engine. Đổi về đồng hồ engine bằng `peer_wall_ms − clock_offset_ms`.
5. **Đúng một `client_id`** trong nhật ký của lần chạy; không có hoặc hơn một là lần chạy hỏng (502).
6. **Đóng trình duyệt sau khi engine đã thoát**, trong `finally`, cả khi lỗi.
7. **Có giới hạn nhân thì ghim cả cây tiến trình trình duyệt;** không ghim được thì ghi `unpinned`, không làm hỏng lần chạy.
8. Thư mục lần chạy trong test là dụng cụ do mã dựng (cấm 4); không ghi vào `results/`.
9. **Việc 4 (chạy thật) chỉ làm khi người vận hành báo E-009b đã xong;** chỉ dùng đoạn thuộc phần `selection`. Đây là kiểm chức năng, không phải số đo chính thức.

## 6. Điều không làm

- Không sửa: `engine/`, `ui/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không tải trình duyệt hay mô hình nào (cấm 8).
- Không `pip install` ngoài `bench\.venv`.
- Không `git add/commit/push/stash/checkout/reset/clean`; không tự đẩy mã lên nhánh khác hay mở phiên đám mây.
- Không giết tiến trình theo mẫu tên (L10): chỉ cây tiến trình do chính bench khởi động.
- Không sửa test hay ngưỡng cũ cho qua; test B-003 đổi vì 1.2.0 thì ghi từng test vào NOTES.

## 7. Ghi chú bàn giao

Khối checkpoint của ba workflow, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#004`. `bench/README_dev.md`: mục `bench run-ui` (yêu cầu Edge, tệp sẵn sàng, ghim nhân, giới hạn của trình duyệt không cửa sổ).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave8.toml check
```

Hai làn kia có thể chưa xong: chỉ cần **không** tệp nào ngoài `bench/**` thuộc phần của bạn. Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
