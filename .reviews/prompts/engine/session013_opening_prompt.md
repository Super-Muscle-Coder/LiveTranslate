# Prompt mở đầu — phiên 013, engine (E-009d: engine không bị hạ tốc độ khi cửa sổ bị che)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 10, một làn**: `.plans\lanes\wave10.toml`. Chạy **một mình**; chủ dự án không dùng máy trong các khối đo.
> - Dự kiến 6-8 giờ, trong đó khoảng 2,5 giờ máy phải yên và **màn hình bị phủ** (hai khối: ~90 và ~50 phút).
> - Chủ dự án không mở phiên khác cùng lúc. Trước khi dán, kiểm `git status --short` trống và chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng **1.2.0**, không đổi trong phiên).

Chủ dự án vừa phát hiện bằng tay: khi cửa sổ cmd chạy engine **bị cửa sổ khác che**, nhận dạng tiếng Anh chậm 4-5 lần (phép đo máy ra `below_minimum` dù máy rất mạnh); khi cửa sổ hiện, mọi thứ bình thường (`recommended`, chốt câu ~850 ms). Đây là lỗi thật của sản phẩm: lúc dùng thật phần mềm luôn ở nền, nên phụ đề tiếng Anh sẽ trễ 3-4 giây.

Phiên E-009c trước đó **không thấy lỗi** vì công cụ của nó chạy engine như tiến trình con dùng chung console của agent, không phải trong cửa sổ cmd riêng bị che. Phiên này làm đúng điều kiện đó: tái hiện, thử biện pháp theo thứ tự chốt sẵn, sửa engine, xác nhận bằng phiên thật. Chủ dự án muốn **khắc phục triệt để**.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-5 của `.plans/engine/session013_plan.md`.

**Chỉ ghi** trong:
- `engine/**`, trừ `engine/engine.py`, `engine/engine.pyproj`;
- tệp **mới** `results/engine/e009d_*`.

Bạn là chủ mọi tệp dùng chung của engine trong đợt. Không thêm thư viện.

Snapshot chụp một lần trước khi mở phiên này. Nếu người vận hành chưa chụp:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave10.toml snapshot
```

## 3. Đọc trước khi viết

Theo thứ tự:
1. `CLAUDE.md` (mục 2, 4b, 5, 6).
2. Plan 013 (toàn bộ, đặc biệt "Bằng chứng", "Ràng buộc", bảng chọn Việc 2 và tiêu chí Việc 4).
3. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2i.
4. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
5. `engine/README_dev.md` mục "Máy và hiệu chuẩn", "`engine replay`", "`engine replay-web`".
6. `engine/tests/assess_machine/calibration_experiment.py` và `calibration_analysis.py`.
7. Khối checkpoint của `main.py`, `translate_live/services.py`, `assess_machine/services.py`.

**Không đọc** `.reviews/audits/`, `ui/`, `bench/`, `scripts/`. Mọi điều cần từ audit đã chép vào plan.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Chỉ có **hai** câu hỏi được phép, mỗi câu một dòng rồi chờ người vận hành trả lời "ok":
- trước khối đo thứ nhất: `CẦN MÁY YÊN VÀ MÀN HÌNH BỊ PHỦ ~90 PHÚT`;
- trước khối đo thứ hai: `CẦN MÁY YÊN VÀ MÀN HÌNH BỊ PHỦ ~50 PHÚT`.

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Dựng đúng điều kiện lỗi.** Engine phải chạy trong **cửa sổ của nó** (Windows Terminal chạy cmd; console cổ điển; và không cửa sổ để đối chứng), không phải dùng chung console của bạn. Công cụ E-009c chính vì dựng sai chỗ này nên bỏ lọt lỗi.
2. **Không chọn theo cảm nhận.** Bảng chọn Việc 2 và tiêu chí Việc 4, P1-P4 áp đúng số, đúng thứ tự. Không qua thì dừng và báo, không tự đặt quy tắc mới.
3. **Ngưỡng Bảng 7.2 giữ nguyên** (cấm 11). Không đổi hợp đồng, không thêm tên sự kiện.
4. **Token** chỉ ở bộ nhớ, trừ ngoại lệ 1 của plan (tệp tạm xóa ngay sau khi đọc). Không vào `results/`, màn hình hay nhật ký.
5. **Dọn sạch.** Cửa sổ phủ toàn màn hình **không bao giờ** được sống sau khi công cụ thoát (kể cả lỗi, Esc, hết hạn). Dừng engine con theo PID tìm bằng chuỗi duy nhất của lần chạy (ngoại lệ 2), không theo tên.
6. **Chỉ phủ màn hình chính** và đặt cửa sổ chủ lên đó trước khi đo. Chủ dự án có thể dùng hai màn hình.
7. **Không bỏ qua dấu hiệu H-D.** Nếu sau khi sửa mà điều kiện cửa sổ hiện (V) vẫn có lần chậm, đó là nguyên nhân thứ hai: dừng và báo, đừng giải thích bằng nhiễu.
8. **Giao diện đóng băng:** không đụng `ui/`.
9. API Windows qua `ctypes`; lỗi không được làm sập engine. Biện pháp M4 chỉ để điều tra, không triển khai ở chế độ web.
10. Phép gộp: nguyên nhân đã bỏ thì thử đơn giản hơn trước (P2-P3 của Việc 4). Mục tiêu thời gian đo máy trong "20-60 giây".

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, tệp `results/` cũ.
- Không `pip install`.
- Không `git add/commit/push/stash/checkout/reset/clean`; không mở phiên đám mây.
- Không giết tiến trình theo mẫu tên.
- Không sửa test hay ngưỡng cho qua.
- Không dùng máy của chủ dự án cho việc khác trong lúc đo (cửa sổ phủ che cả màn hình).

## 7. Ghi chú bàn giao

- Khối checkpoint các tệp đã sửa, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#013`.
- README theo Việc 3 (S4, S5).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave10.toml check
```

và lệnh kiểm dọn sạch (không còn cửa sổ phủ, tiến trình mồ côi, thư mục tạm). Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
