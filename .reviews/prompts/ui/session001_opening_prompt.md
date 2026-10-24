# Prompt mở đầu — phiên U-001, ui (iWCA I1-I2 + `connect_engine`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy **song song** với E-008 theo `.plans\lanes\wave5.toml`, sau khi E-007b đã commit. Dự kiến 4-6 giờ. Cần Node ≥ 20 + npm.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **ui** của Live Translate (iWCA; hợp đồng 1.1.0 đã duyệt). Giao diện là bên gọi `external` của engine: địa chỉ và token đến qua fragment URL `#api=…&token=…`. Đây là phiên **đầu tiên** của layer: dựng khung và một workflow kết nối thật.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-5 của `.plans/ui/session001_plan.md`. **Chỉ ghi** trong `ui/**`. Snapshot chỉ chụp một lần cho cả hai làn (nếu người vận hành chưa chụp):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave5.toml snapshot
```

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → plan U-001 → `.plans/lanes.md` mục 2 → skill **iWCA** đầy đủ (`SKILL.md`, `iwca_theory.md`, `i1`-`i6`) và skill WCA phần liên quan (`04`, `07`) → hợp đồng 1.1.0 (Điều khoản `publish_subtitles`, `translate_live`, `manage_settings`; `shared_values`). **Không đọc** `.reviews/audits/` và không đọc `engine/workflows/**`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán hợp đồng và iWCA, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" (đặc biệt: Node thiếu, hợp đồng thiếu điều giao diện cần, muốn nới cổng kiểm engine).

## 5. Điểm dễ sai

1. Xóa fragment bằng `history.replaceState` **trước** mọi cuộc gọi mạng; token chỉ ở `sessionStorage` và tiêu đề `X-LT-Token` / query `token` của WS.
2. Không `localStorage`; không in token ra console; không ghi chữ phụ đề ra đâu cả.
3. Hình dạng dữ liệu chặt hai chiều; kiểu TS khớp hợp đồng và có test đối chiếu với YAML.
4. Đóng WS mã 1000 (bị thay thế) không được nối lại tự động.
5. Luật phụ thuộc phân khu phải được máy kiểm và đã cắn thử.
6. Không màn hình/nhánh dành cho một tình huống ứng dụng (cấm 13).

## 6. Điều không làm

Không sửa `engine/`, `bench/`, `scripts/`, `results/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không `git add/commit/push/stash/checkout/reset/clean`; không giết tiến trình theo mẫu tên (L10). Không đưa `node_modules/`, `dist/` vào git.

## 7. Ghi chú bàn giao và báo cáo

Khối checkpoint theo iWCA §8; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#U001`. Báo cáo theo plan. Trước khi báo cáo:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave5.toml check
```

Dán kết quả thật; phần chưa kiểm ghi "chưa kiểm" kèm lý do.
