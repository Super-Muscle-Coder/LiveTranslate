# Prompt mở đầu — phiên U-002, ui (màn hình phụ đề, chuẩn bị phiên, hồ sơ máy khi khởi động)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy **song song** với E-009 theo `.plans\lanes\wave6.toml`, sau khi đợt 5 đã commit. Dự kiến 5-7 giờ. Cần Node ≥ 20, npm, Edge hoặc Chrome, gói thật ở `E:\LiveTranslate_models\packs`, một micro.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **ui** của Live Translate (iWCA; hợp đồng 1.1.0 đã duyệt). U-001 đã dựng khung `ui/` và workflow `connect_engine`. Engine web đã chạy được phiên dịch thật (E-008). Phiên **U-002** làm phần người dùng thật sự dùng: xem phụ đề, chuẩn bị và bắt đầu/dừng phiên, cửa sổ chỉ phụ đề, và bảo đảm có hồ sơ máy trước khi bắt đầu.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-4 của `.plans/ui/session002_plan.md`. **Chỉ ghi** trong `ui/**`. Snapshot chỉ chụp một lần cho cả hai làn (nếu người vận hành chưa chụp):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave6.toml snapshot
```

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → plan U-002 → `.plans/lanes.md` mục 2 → skill **iWCA** đầy đủ (`SKILL.md`, `iwca_theory.md`, `i1`-`i6`) và skill WCA phần liên quan (`04`, `07`) → hợp đồng 1.1.0 (các mục ở "Căn cứ" của plan) → `ui/docs/i1_decomposition.md` và các khối checkpoint trong `ui/src` → `engine/README_dev.md` mục "Chế độ web", "WebSocket phụ đề", "Máy và hiệu chuẩn". **Không đọc** `.reviews/audits/` và không đọc `engine/workflows/**`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán hợp đồng và iWCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" (đặc biệt: Node thiếu, hợp đồng thiếu điều giao diện cần, muốn nới cổng kiểm engine).

## 5. Điểm dễ sai

1. `render_ack` chỉ sau khi trình duyệt đã **vẽ**, không phải khi nhận khung. Bench sẽ đo độ trễ tới màn hình bằng nó.
2. Cửa sổ chỉ phụ đề phải có `client_id` **riêng**. Trình duyệt có thể chép `sessionStorage` sang cửa sổ mới, và trùng `client_id` thì engine đóng kết nối cũ (1000).
3. Chữ phụ đề chỉ ở DOM và bộ nhớ (tối đa N dòng): không `sessionStorage`, không console.
4. `POST /machine/assess` mất 20-60 s: hạn chờ 180 s, hiện tiến trình, không chặn giao diện.
5. Không `localStorage`, kể cả trong `scaffold_ui/adapters.ts` (thêm vào luật lint và cắn thử).
6. Không màn hình/nhánh theo tình huống (cấm 13). "Chỉ phụ đề" là cách hiển thị chung.
7. Engine do E-009 sửa song song: lỗi engine thì đợi rồi chạy lại, không sửa `engine/`.

## 6. Điều không làm

Không sửa `engine/`, `bench/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không `git add/commit/push/stash/checkout/reset/clean`; chỉ dừng tiến trình theo PID do chính bạn khởi động (L10), không lọc theo dòng lệnh hay tên. Không đưa `node_modules/`, `dist/` vào git.

## 7. Ghi chú bàn giao và báo cáo

Khối checkpoint theo iWCA §8; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U002`. Báo cáo theo plan. Trước khi báo cáo:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave6.toml check
```

Dán kết quả thật; phần chưa kiểm ghi "chưa kiểm" kèm lý do.
