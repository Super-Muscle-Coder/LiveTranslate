# Plan phiên 021c — engine, CLOUD (E-014a-code: nền nhiều làn, không G0, không đo)

Mã: E-014a-code · Soạn: Orchestrator, 04/11/2026 · Bản 1.0 · Hợp đồng **2.0.0** · Quy tắc cloud: `.plans/cloud_run.md` · Ước 5-7 giờ.
Đây là **bản cắt** của `session021_plan.md` (đọc nguyên văn plan đó; chỗ nào hai bản khác nhau thì bản này thắng).

## Phần làm và phần không làm

| Việc của 021 | Ở phiên này |
|---|---|
| Việc 0 (đọc, mốc) | Làm, có chỉnh cho Linux (dưới) |
| Việc 1 (Cổng G0) | **KHÔNG làm** — cần gói thật và máy Windows; chuyển sang E-014a-G0 (`session021g_plan.md`) |
| Việc 2 (`stream_ms`), 3 (`recognize_speech` nhiều run), 4 (`translate_text` nhiều đích), 5 (`translate_live` một làn) | Làm đủ |
| Việc 6.1-6.2, 6.5 (test, phép cắn (a)-(j), checkpoint, pytest ×3) | Làm |
| Việc 6.3 (đo 50 lần đổi cổng, RAM, p95), 6.4 (e2e gói thật) | **KHÔNG làm** — ghi "chuyển sang E-014a-G0" |

## Việc 0 (chỉnh cho Linux)

1. Dựng venv theo `.plans/cloud_run.md`; ghi phiên bản Python và thư viện. Thư viện không cài được trên Linux: dừng ở thư viện đó, ghi lại, tiếp tục với phần còn lại.
2. Chạy **toàn bộ pytest trước khi sửa**; dán dòng tổng kết. Chia kết quả đỏ/skip thành ba nhóm: (i) hỏng do nền tảng Linux (đường dẫn Windows, `sounddevice`/PortAudio, `winreg`, `ctypes.windll`...), (ii) test cần gói thật (skip), (iii) hỏng thật. Nhóm (iii) khác 0 trên cây sạch thì dừng và báo. **Không sửa test cũ để chúng chạy trên Linux.**
3. Mọi test **mới** viết cho Việc 2-5 phải chạy được trên cả Windows lẫn Linux: dùng bộ giả (fake VAD/ASR/dịch) có sẵn, không âm thanh thiết bị, không đường dẫn cứng kiểu Windows.

## Việc 2-5

Như `session021_plan.md`, ngoại lệ duy nhất ở Việc 4.2 (vì G0 chưa chạy):

**Việc 4.2 (thay):** khóa dịch đặt ở Config có tên `translate_model_lock` với hai giá trị `"per_model"` và `"none"`, **mặc định `"per_model"`** (mỗi mô hình một khóa; hai làn khác mô hình chạy song song, hai làn dùng chung mô hình dịch tuần tự trên mô hình đó). `"none"` chỉ bật sau khi G0 đạt. Test cả hai giá trị bằng mô hình dịch giả: `per_model` không cho hai lệnh dịch cùng mô hình chồng nhau; `"none"` cho phép. Lý do: G0 (an toàn luồng CT2) chưa đo, mặc định phải an toàn.

## Việc 6 (phần làm)

1. Test mới cho Việc 2-4 (hình dạng theo hợp đồng 2.0.0), chạy portable.
2. **Phép cắn (a)-(j)** như `session021_plan.md` Việc 6.2, thêm (k): `translate_model_lock = "per_model"` bị đổi thành không khóa mà test vẫn xanh. Mỗi phép đỏ ≥ một test; ghi vào bảng.
3. Khối checkpoint `last_updated_by: coding-agent@<ngày>#E014a` ở mỗi tệp sửa.
4. pytest toàn bộ **×3** liên tiếp: kết quả giống nhau; phần đỏ chỉ gồm (i) nền tảng Linux đã khai từ Việc 0 và (iv) test đối chiếu hợp đồng đỏ có chủ đích ở phần của E-014b (khai danh sách). Không có đỏ nào khác.
5. Kiểm cấm PyTorch như các phiên trước.

## Giao

Báo cáo `results/engine/e014a_code_report.md`: kết luận một dòng; nhánh, hash; Việc 0 ba nhóm; pytest mốc đầu và ×3 cuối; bảng phép cắn (a)-(k); danh sách tệp sửa; lựa chọn khóa dịch và cách bật `"none"`; số luồng OS; `check_scope`/danh sách tệp đã đổi; **chưa kiểm** (G0, đo, e2e gói thật, Windows thật).

## Điểm dễ sai (thêm vào 021)

7. Viết test chỉ chạy được trên Windows (đường dẫn, `sounddevice`).
8. Sửa test cũ cho qua trên Linux, hoặc ghi số đo cloud như số đo.
9. Đặt `translate_model_lock` mặc định `"none"`.

## Dừng và báo khi

Như 021, và: nhóm (iii) ở Việc 0 khác 0; thư viện lõi (`ctranslate2`, `sherpa-onnx`) không cài được nên không thể chạy test của Việc 2-4.
