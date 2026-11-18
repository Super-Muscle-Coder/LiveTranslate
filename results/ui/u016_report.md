# U-016 — báo cáo (test `main_u007b` chậm)

**Kết luận:** test không chờ thật bằng thời gian; chậm là do CPU (dựng app đầy đủ trong jsdom, lần dựng đầu tệp còn nguội). Thêm một `beforeAll` dựng thử và gỡ app một lần để chi phí nguội rơi vào ngân sách hook (10 s) thay vì 5 s của test đầu; không đổi khẳng định nào, không tăng `timeout`. `npm run check` ×3 đạt.

## Thời gian (chạy riêng tệp, 10 lần, máy có làn D-3 đang chạy; tải hai đợt không đồng nhất)
| Nhóm test | Trước (min / max / tb, ms) | Sau (min / max / tb, ms) |
|---|---|---|
| Nút ngôn ngữ (3 test, gộp) | 207 / 1159 / ~590 (test đầu 400–1159, tb 937) | 154 / 670 / 230 (gộp) |
| Dòng thời gian + sao chép | ~204 / 469 / ~370 (test "late final") | 82 / 289 / 150 (gộp) |
| Cài đặt > Nâng cao (3 test) | 53 / 428 / 109–343 | 47 / 220 / 56–174 |
| Tổng thời gian test của tệp | 3,28–3,73 s | 1,20–2,66 s (chín trong mười lần 1,2–1,6 s) |

Đo đoạn trong test đầu khi chạy riêng: dựng app ~250 ms, các bước còn lại ~120 ms, không bước nào chờ thật. Dữ liệu thô: `u016_before_raw.txt`, `u016_after_raw.txt`. Hai đợt đo không cùng mức tải máy nên mức giảm không phải so sánh sạch.

## Thay đổi
Chỉ `ui/src/tests/main_u007b.test.tsx`: thêm import `beforeAll` và một khối `beforeAll` (dựng app, chờ tiêu đề "Mở phiên", gỡ, dọn stub và storage). Không đụng mã sản phẩm. Bản gốc lưu ở `u016_orig_backup.tsx.txt`.

## Khẳng định giữ nguyên
Số dòng có `expect(`: trước 40, sau 40. Số test: 8 trước và sau. Không bỏ, không sửa khẳng định.

## `npm run check` ×3 (cả ba exit 0)
- Lần 1: Test Files 97 passed (97); Tests 1573 passed (1573); 33,16 s
- Lần 2: Test Files 97 passed (97); Tests 1573 passed (1573); 34,63 s
- Lần 3: Test Files 97 passed (97); Tests 1573 passed (1573); 34,83 s

## Chưa kiểm
- Chưa tái hiện được lần quá hạn 5 s của U-015, nên chưa chứng minh `beforeAll` loại bỏ nó khi máy rất bận; chỉ chứng minh chi phí nguội đã tách khỏi test đầu.
- Hai đợt đo trước/sau không cùng tải máy.
- Nếu hook cũng quá 10 s dưới tải nặng thì vẫn thất bại; chưa thử tải nặng có chủ đích.
