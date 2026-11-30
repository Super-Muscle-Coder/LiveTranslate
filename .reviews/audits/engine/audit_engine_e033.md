# Audit E-033 (wave 97): rà sâu engine và đo D19

> Orchestrator, 28/11/2026. Plan: `.plans/engine/session043_plan.md`.

## 1. Kiểm lại

- **Mtime.**
  - Phần A: tệp mã và tài liệu sửa cuối là `README_dev.md` lúc 06:42:44 UTC; `recognize_speech/services.py` sửa lúc 06:34 UTC, chỉ sửa checkpoint. Ba lần chạy cuối bắt đầu 06:43 UTC (13:43 giờ Việt Nam), kết thúc 07:23, 08:03 và 08:43 UTC. Đều sau lần sửa cuối, hợp lệ.
  - Phần B: tệp test D19 được thêm lúc 08:43:41 UTC, sau lần chạy thứ ba. Plan cho phép như vậy, vì test chỉ chạy khi đặt `LT_D19_MEASURE=1`. Số 2772 chưa tính tệp này; khi không đặt biến, tệp chỉ thêm 1 skip. P-014 và các lần chạy lại sau sẽ xác nhận con số **2772 passed + 4 skipped**.
- **Đuôi log.** Cả ba lần đều ra `2772 passed, 3 skipped`, `rc=0`, mỗi lần khoảng 40 phút. Lâu hơn mốc 33 phút; lý do chưa rõ (nhiệt độ máy hoặc chạy nền), nhưng không ảnh hưởng kết quả.
- **Diff.** 25 tệp, +89/−58. Lọc bỏ các dòng chú thích và docstring thì chỉ còn thay đổi trong README. Không đổi mã chạy, không đổi assert, không đổi tên test.

## 2. Phần A: đạt

| Mục | Kết quả |
|---|---|
| D16 | Sửa docstring ở 15 tệp. Con số "67 tệp" trong plan bị đếm thừa; regex khớp khoảng 37 tệp, trong đó 15 tệp có câu khẳng định sai. Câu lịch sử giữ nguyên |
| D17a | Sửa 9/13 khối checkpoint: đường dẫn test bị hỏng ký tự `\t`/`\r`, số khóa `user_settings`, mô tả lỗi nạp punct, các câu lỗi thời |
| D17b–d | Không có mã bị chú thích bỏ, không có test trùng, không có khóa `configs.toml` thừa |
| D17e (K8) | 25 route HTTP và 1 WebSocket đều đi qua cùng một cổng kiểm, đều có test. Route tĩnh (trang giao diện) chỉ kiểm Host, theo thiết kế từ E-007a, có test riêng. **Chấp nhận**: trang tĩnh không chứa dữ liệu, mọi điểm giao tiếp có dữ liệu đều đòi token. Không phải lý do dừng K8 |
| D17f | Đi theo README trong venv tạm thì phát hiện thiếu bước cài `requirements-nodeps.txt` với `--no-deps`. Đã sửa README; có log `e033_readme_*` |

## 3. Phần B: D19, mất phần đầu câu khi mở cổng làn muộn

Mẫu đo: 3 câu vi, 5 câu en, máy phát triển chạy yên, chỉ dùng CPU. Δ tính từ mẫu đầu tiên của tệp wav. Các tệp wav tiếng Anh có thể có một quãng lặng ngắn ở đầu, nên số đo en đang lạc quan hơn thực tế.

| Δ (ms) | en: từ mất (trung vị / tối đa), tỉ lệ trung vị | vi: từ mất (trung vị / tối đa), tỉ lệ trung vị |
|---|---|---|
| 300 | 0 / 0, 0 % | 1 / 2, 15 % |
| 500 | 0 / 3, 0 % | 3 / 3, **38 %** |
| 800 | 2 / 4, 9 % | 2 / 4, **31 %** |
| 1200 | 4 / 6, 17 % | (tối đa 100 %) |

- Quy tắc dừng (mất từ một nửa câu trở lên ở Δ = 300 ms với cả hai ngôn ngữ) **không bị chạm**.
- **Đánh giá:** ở chế độ hội thoại, người dùng thường bấm chuyển làn sau khi người kia đã mở lời khoảng 0,3–1 s. Với tiếng Việt, mức đó làm mất khoảng 15–38 % đầu câu. Đây là giới hạn chất lượng có thật, không chỉ là chuyện lý thuyết.
- **F1 (bộ đệm trước), theo đánh giá của agent:**
  - Không đổi kiểu dữ liệu hay điểm giao tiếp nào.
  - Câu chữ về cổng làn trong `api_contract` cần một ghi chú làm rõ, không phá vỡ hợp đồng.
  - RAM khoảng 10–26 KB mỗi làn với bộ đệm 300–800 ms. Đây là ước tính, chưa đo.
- **Điều agent chưa nêu:** khi chuyển từ làn A sang làn B giữa câu, làn A đã nhận phần đầu câu đó (cổng của A còn mở) và sẽ chốt nó vào A dưới dạng chữ sai ngôn ngữ. Có F1 thì B nhận lại được phần này, nhưng phần rác ở A vẫn còn. Như vậy F1 sửa được lỗi "mất", chưa sửa được lỗi "trùng hoặc rác ở làn cũ". Phải đo cả hai.

## 4. Kết luận

- **E-033 đạt.**
- D19 cần chủ dự án quyết: làm F1 trong 5.0.0, hay ghi là giới hạn đã biết.
