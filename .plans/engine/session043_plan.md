# Plan phiên 043: engine, TRÊN MÁY (E-033: rà sâu nốt phần E-032 để lại)

Mã: E-033 (v5, đợt 97) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn E-033 (`.plans/lanes/wave97.toml`, **một làn**).

**Máy yên suốt phiên, khoảng 3,5 giờ (phần A khoảng 2,5 giờ, phần B đo D19 khoảng 1 giờ).** Không có phiên nào khác chạy song song, không có bộ test khác, không mở app Live Translate đã cài, kể cả tab web. Lý do: wave 94 từng hết RAM và từng ghi vào thư mục dữ liệu thật. Áp dụng toàn bộ `.plans/v5/cleanup_policy_v5.md`. Phiên xử lý D16 và D17 trong `.plans/v5/debt_5_0_final.md`.

## Đọc trước

- `CLAUDE.md`
- `.plans/v5/cleanup_policy_v5.md`
- `.plans/v5/debt_5_0_final.md`
- skill `wca-implementation`, nhất là `07` (checkpoint)
- `results/engine/e032_report.md` (mục 2 và 7)
- `results/engine/e031_report.md`
- `results/integration/i001_report.md`
- `.contracts/*.yaml` bản 2.8.0, kèm changelog 2.7.0 và 2.8.0

## Mốc

**Không chạy baseline.** Mốc là lần chạy của chủ dự án lúc 13:57 ngày 27/11: 2772 passed + 3 skipped. Engine chưa đổi kể từ commit `db9cd0a`; kiểm lại bằng `git log -1 --format=%h -- engine`. Nếu engine đã đổi sau `db9cd0a` thì dừng và báo.

Lệnh test, giống E-032: `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all`, `LT_MODELS_DIR=E:\LiveTranslate_models`, `engine\.venv\Scripts\python -m pytest engine\tests -q -rs -p no:cacheprovider`.

## Việc

Theo thứ tự. Làm hết phần đọc và rà trước, rồi sửa một lượt, cuối cùng chạy test ×3. Không chạy test giữa chừng; nếu cần thì chỉ chạy đúng tệp test bị đụng.

1. **D16: docstring nhắc phiên bản cũ.** Có 67 tệp trong `engine/tests` khớp `hợp đồng [0-9]\.[0-9]\.[0-9]`.
   - **Sửa câu khẳng định sai về hiện tại.** Ví dụ `"Đối chiếu X với hợp đồng 1.1.0 …"` đổi thành `"Đối chiếu X với hợp đồng hiện hành (test viết từ 1.1.0) …"`.
   - **Giữ nguyên câu lịch sử,** tức câu nói phiên bản nào đã đưa vào một điều. Ví dụ `"E-012 (hợp đồng 1.3.0): …"` và chú thích cuối dòng `# 1.2.0` ghi nguồn gốc một khóa.
   - Không đổi tên hàm test, không đổi assert.
   - Báo cáo một bảng: tệp, dòng, trước, sau, loại (khẳng định hay lịch sử).
2. **D17a (K3): checkpoint 13 workflow.**
   - Đọc từng khối, đối chiếu với hợp đồng 2.8.0 và với code hiện tại. Điểm cần soát: `sentence_assembly` mặc định true; punct nạp hỏng thì quay về `punct_pack = null` (E-031); `ui_theme` và 13 khóa `user_settings`; `max_lanes`; `pack_load_failed`.
   - Câu sai sự thật thì sửa. Mục `EVIDENCE` trỏ tới tệp không tồn tại thì sửa đường dẫn, hoặc ghi "tệp không còn".
   - Không viết lại lịch sử. Không xóa mục `UNSOLVED_PROBLEMS` nếu chưa có bằng chứng đã giải.
3. **D17b: mã bị chú thích bỏ.** Quét mã sản phẩm (không tính tests) tìm khối dòng `#` trông như code Python. Dấu hiệu: `def `, `return `, `import `, `=` đầu dòng, `if `, `for `. Mã chết thật thì xóa; ví dụ có chủ đích trong docstring hoặc checkpoint thì giữ. Liệt kê cả hai loại.
4. **D17c: test trùng.** Tìm hàm test có cùng tên trong các tệp khác nhau, hoặc thân giống hệt nhau, bằng so sánh AST. **Chỉ báo cáo,** không xóa.
5. **D17d (K5): `configs.toml` từng workflow.** Với mỗi khóa, tìm chỗ code đọc nó. Ngược lại, với mỗi trường trong `Configs` của workflow, tìm khóa nguồn. Khóa không ai đọc thì xóa, nếu chắc chắn và có test phủ việc nạp cấu hình. Không chắc thì chỉ báo.
6. **D17e (K8): bảng route.** Liệt kê mọi route HTTP và WebSocket của `web_server`: đường dẫn, phương thức, nơi kiểm token, nơi kiểm Host và Origin, test phủ nó. Route nào thiếu kiểm hoặc thiếu test thì **dừng ngay và báo** (luật K8).
7. **D17f (K11): làm theo `engine/README_dev.md` từ đầu.** Đi theo README như người mới: tạo venv tạm **ngoài kho** bằng pip của Python hệ thống (quy ước 16), cài `requirements.txt`, chạy một tệp test nhanh. Bước nào sai hoặc thiếu trong README thì sửa README. Venv tạm đặt ở `E:\LiveTranslate_work\e033_venv`; giữ lại sau phiên, không xóa.
8. **Kiểm cuối ×3.** Chạy toàn bộ `engine\tests` ba lần **nối tiếp**, bắt đầu sau lần sửa cuối. Log ở `results/engine/e033_final_run{1,2,3}_*.log`. Kỳ vọng 2772 passed + 3 skipped; số test không được giảm.

## Giao

`results/engine/e033_report.md`, gồm:
- bảng D16;
- D17a–f, mỗi mục một bảng;
- K1–K12 cho phần đã đụng;
- 3 log cuối và mtime;
- mục **chưa kiểm**;
- khối checkpoint.

## Không làm

- Chỉ ghi `engine/**` và `results/engine/e033_*`; venv tạm ngoài kho ở `E:\LiveTranslate_work\e033_venv`.
- Không đổi hành vi, không đổi assert, không xóa test, không đổi tên test.
- Không sửa `requirements*.txt` (chỉ báo cáo).
- Không `pip install` vào `engine\.venv`.
- Không `git add/commit/push`, không ghi đè log, không kill tiến trình theo tên.

## Dừng và báo khi

- Phát hiện thuộc K7, hoặc thuộc K8 ở bước 6.
- Engine đã đổi sau commit `db9cd0a`.
- Có test đỏ trong ba lần chạy cuối.

## Phần B: đo D19, mất tiếng nói khi chuyển làn giữa câu (chỉ đo, không sửa sản phẩm)

**Căn cứ:** `results/survey/s031_lane_switch.md` và `.reviews/audits/audit_wave96.md` mục 3. Làn đang đóng cổng bỏ âm thanh ngay khi nhận (`recognize_speech/services.py` khoảng dòng 795). Vì vậy khi lệnh `set_lane_gate` đến sau lúc người nói đã bắt đầu, phần đầu câu bị mất. Chưa có phép đo nào cho trường hợp này: G1 chỉ đổi làn trong quãng nghỉ.

Làm **sau** ba lần chạy cuối của phần A, trong cùng lúc máy đang yên.

1. **Test đo mới**, `engine/tests/recognize_speech/test_d19_late_gate_real.py`:
   - `pytest.mark.models`, bỏ qua khi thiếu `LT_MODELS_DIR`, và chỉ chạy khi đặt `LT_D19_MEASURE=1`. Không đặt biến thì bị bỏ qua, nên bộ test thường không đổi số lượng chạy.
   - Dùng lại khung của `test_gate_close_real.py`: `RealRun`, `begin_payload_real`, `chunk_payload`, `set_lane_gate`, câu thật lấy từ `test_wavs` (vi: 3 câu zipformer, en: 5 câu parakeet/moonshine).
   - Mỗi câu chạy hai kiểu. Kiểu tham chiếu: cổng mở trước khi câu bắt đầu 600 ms. Kiểu thử: mở cổng **sau** khi câu bắt đầu Δ ms, với Δ ∈ {100, 200, 300, 500, 800, 1200}. Mốc "câu bắt đầu" là mẫu đầu tiên của tệp wav, sau đoạn im đệm.
   - Ghi cho mỗi câu và mỗi Δ: số từ của bản chốt, số từ bị mất so với tham chiếu (theo số từ, không in chữ), số câu chốt, và thời điểm tính bằng ms của `segment` đầu so với lúc mở cổng. Đọc từ event log hoặc đối tượng kết quả; không ghi chữ ra đĩa.
   - Kết quả vào `results/engine/e033_d19_measure.json` và một bảng tóm tắt theo Δ trong báo cáo: trung vị và tối đa số từ mất, theo từng ngôn ngữ.
2. **Đọc mã, không sửa.** Mô tả đường đi của âm thanh khi cổng đóng rồi mở: buffer nào bị bỏ, VAD có giữ trạng thái không. Đánh giá phương án F1: giữ bộ đệm trước khoảng 300–800 ms cho làn đang đóng, nạp vào khi mở cổng. Phương án này có đụng câu chữ nào của hợp đồng 2.8.0 về `set_lane_gate` và cổng làn không (trích dòng)? Có làm hai làn cùng nhận một đoạn âm thanh không? RAM và CPU tốn thêm ước bao nhiêu?
3. **Không sửa mã sản phẩm.** Test đo là tệp mới, chỉ chạy khi được bật.

Giao phần B trong `results/engine/e033_report.md`, mục "D19", gồm bảng số đo và đánh giá F1. Thêm khoảng 1 giờ.

**Dừng và báo** nếu ở Δ = 300 ms mất từ một nửa câu trở lên với cả hai ngôn ngữ. Kết quả đó đủ để Orchestrator đề xuất sửa trước khi phát hành, không cần chờ hết phần B.
