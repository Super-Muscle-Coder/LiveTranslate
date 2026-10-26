# Prompt mở đầu — phiên U-004, ui (kiểm tra máy, chẩn đoán, thông báo lỗi, quyền micro; ui lên 1.2.0)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 8**, chạy **song song** với E-009b (engine) và B-004 (bench) theo `.plans\lanes\wave8.toml`.
> - Mở sau khi hợp đồng 1.2.0 đã nằm ở `.contracts/` và commit `OAC:` của nó đã xong.
> - Dự kiến 5-7 giờ.
>
> Cần: Node ≥ 20, npm, Edge hoặc Chrome, gói thật ở `E:\LiveTranslate_models\packs`.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **ui** của Live Translate (iWCA; hợp đồng **1.2.0** đã duyệt). Đã có từ U-001..U-003: kết nối engine, phụ đề, chuẩn bị phiên, cửa sổ chỉ phụ đề, gói, giấy phép, cài đặt, thuật ngữ. Phiên **U-004**:
- đưa ui lên 1.2.0;
- làm trang kiểm tra máy đầy đủ và trang chẩn đoán;
- làm một bộ thông báo lỗi dễ hiểu dùng chung;
- làm hướng dẫn khi micro bị Windows tắt quyền.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/ui/session004_plan.md`. **Chỉ ghi** trong `ui/**`.

Snapshot chỉ chụp **một lần cho cả ba làn**. Nếu người vận hành chưa chụp:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave8.toml snapshot
```

## 3. Đọc trước khi viết

Theo thứ tự:
1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan U-004 (toàn bộ).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2g.
4. Skill **iWCA** đầy đủ; skill WCA phần liên quan (`04`, `07`).
5. Hợp đồng 1.2.0: changelog v1.2.0 rồi các mục ở "Căn cứ"; `.plans/contract_1_2/decisions.md` mục 2.
6. `ui/docs/i1_decomposition.md` và các khối checkpoint trong `ui/src`.
7. `engine/README_dev.md`: "Chế độ web", "Máy và hiệu chuẩn", "Chẩn đoán".

**Không đọc** `.reviews/audits/`, `engine/workflows/**`, `bench/`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán với hợp đồng và iWCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. **Làm nhóm H và W trước.** Ngay khi 1.2.0 vào `.contracts/`, test đối chiếu YAML của ui đỏ (`notice_code` có thêm `session_stopped`, nhãn mới của `POST /machine/assess`). `npm run check` phải xanh trở lại trước khi sang trang mới.
2. **Engine trên đĩa đang được E-009b sửa.** Phần dùng hành vi 1.2.0 (`session_stopped`, 422, mã đóng) test bằng adapter giả; chạy với engine thật chỉ theo Việc 6.
3. **Không chép ngưỡng** của Bảng 7.2 hay ngưỡng nội bộ của engine vào giao diện. Dải cỡ chữ và bốn mã đóng **có** trong hợp đồng: chép vào Configs, kèm test đối chiếu YAML.
4. **Đường khởi động vẫn gửi `force_recalibration: false`**; chỉ nút "Đo lại máy" gửi `true`.
5. **Tải chẩn đoán** bằng `fetch` → `Blob` trong Adapters, không bằng `<a href>` thẳng tới engine. URL có token không được lưu vào state, DOM hay console.
6. **Không gọi `getUserMedia`:** engine thu âm, quyền cần bật là quyền micro của Windows cho ứng dụng máy tính.
7. **`replaced` (1000):** tạo `client_id` mới rồi nối lại một lần; đóng của socket cũ đã bỏ thì bỏ qua.
8. Không `localStorage`/`indexedDB`; không chữ nào ra console.
9. **Chỉ ghi "đã có test"** khi bạn đã tự làm hỏng mã và thấy test đó đỏ.

## 6. Điều không làm

- Không sửa: `engine/`, `bench/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`.
- Không `git add/commit/push/stash/checkout/reset/clean`; không tự đẩy mã lên nhánh khác hay mở phiên đám mây.
- Chỉ dừng tiến trình theo PID do chính bạn khởi động (L10).
- Không đưa `node_modules/`, `dist/` vào git.

## 7. Ghi chú bàn giao

Khối checkpoint theo iWCA §8, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U004`. Cập nhật `ui/docs/i1_decomposition.md` (trạng thái hai trang mới). Báo cáo theo khuôn của plan.

## 8. Báo cáo cuối phiên

Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave8.toml check
```

Hai làn kia có thể chưa xong: chỉ cần **không** tệp nào ngoài `ui/**` thuộc phần của bạn. Phần chưa kiểm ghi "chưa kiểm" kèm lý do (bước 4, 6, 7 của Việc 6 cần E-009b xong trước).
