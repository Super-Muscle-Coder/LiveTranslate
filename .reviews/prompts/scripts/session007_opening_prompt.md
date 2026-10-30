# Prompt mở đầu — phiên 007, scripts/survey (S-002: chất lượng mô hình trên dữ liệu thật)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ, không phải đám mây** — dữ liệu thử nằm trên máy và không được rời máy). Không cần máy yên.
>
> **Cập nhật 30/10 (thay mọi ghi chú cũ về wave7/wave8):** D-1a đã thu xong; đọc mục **"Bổ sung 30/10"** cuối plan (bảng dữ liệu, quy tắc từ đệm, `ds-silence`, dùng lại COMET, đối chiếu chuẩn hóa bắt buộc). Phiên thuộc **đợt 9**, ba làn theo `.plans\lanes\wave9.toml` (E-009c ∥ S-002 ∥ P-000): ở mọi lệnh bên dưới dùng `wave9.toml`. **Chỉ mở sau khi phiên E-009c in `CỔNG YÊN LẶNG: XONG`**; snapshot đợt 9 đã chụp trước khi mở E-009c, **không** chụp lại.

## 1. Vai trò và bối cảnh

Bạn là coding agent khảo sát của Live Translate (phụ đề và dịch lời nói chạy hoàn toàn trên máy bằng CPU). S-001/S-001b đã đo tốc độ các mô hình bằng âm thanh mẫu. Phiên **S-002** đo **chất lượng** trên dữ liệu thật D-1a (một người nói, chỉ phần `selection`): nhận dạng tiếng Việt (Zipformer-vi vs PhoWhisper-small), tiếng Anh (Parakeet vs Moonshine tiny/base), dịch (envit5 vs OPUS-MT), và ảnh hưởng của dấu câu lên dịch. Kết quả là căn cứ để chốt mô hình mặc định (O-3).

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-5 của `.plans/scripts/session007_plan.md`. **Chỉ ghi trong:** `scripts/survey/s002_*.py`, `scripts/survey/tests/test_s002_*.py`, `scripts/survey/README_s002.md`, `scripts/survey/requirements-survey.txt` (thêm, không gỡ), tệp **mới** `results/survey/s002_*`; ngoài kho: mô hình COMET về `E:\LiveTranslate_models\comet\` nếu chưa có. `E:\LiveTranslateData\` chỉ đọc.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 4, 5, 6, 9) → `.plans/scripts/session007_plan.md` (toàn bộ) → `scripts/survey/README_survey.md`, `README_s001b.md`, `results/survey/s001_report.md`, `s001b_report.md` → `.docs/LiveTranslate_03_QuyTrinh.md` Phần 4, 5.3-5.4, 5.7, 7.1, 9 → `.plans/owner/d001_data_collection.md` mục 11 → `.plans/bench/session003_plan.md` S3 và Việc 4 (quy tắc chuẩn hóa dùng chung) → `.plans/engine/session004_plan.md` R10.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. **Không bao giờ nạp đoạn `split == 'test'`** (dùng một lần ở cuối dự án); có test khóa.
2. `model_type=""` khi nạp transducer bằng sherpa-onnx (mặc định của thư viện làm Parakeet hủy tiến trình).
3. Chuẩn hóa chữ giống hệt quy tắc S3 của B-003; WER = tổng lỗi / tổng từ, tiếng Việt mỗi tiếng một đơn vị.
4. Bootstrap ghép cặp, `seed` cố định; khoảng tin cậy 95%.
5. Báo cáo ghi: một người nói, chỉ `selection`, bộ thử khó là "chịu lỗi" báo riêng, ngọng/cà lăm là mô phỏng.
6. COMET chỉ CPU; dữ liệu không rời máy.

## 6. Điều không làm

Không sửa tệp S-001/S-001b, `engine/`, `bench/`, `scripts/dataset_tools/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`. Không sửa hay xóa số đo cũ trong `results/`. Không chép âm thanh ra ngoài thư mục tạm. Không tải mô hình nào ngoài COMET plan nêu. Không `git add/commit/push`; không đẩy lên nhánh khác hay mở phiên đám mây.

Trước khi báo cáo, chạy rồi dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave9.toml check
```

## 7. Ghi chú bàn giao

Khối checkpoint ở đầu `scripts/survey/s002_main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#007`. Thời gian dự kiến 4-6 giờ (phần lớn là máy chạy; PhoWhisper và COMET chậm trên CPU).

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan: bảng chính có khoảng tin cậy, bảng dấu câu, đề xuất bước 3-5, lệnh và đầu ra thật, danh sách tệp, phép cắn, điều chưa kiểm. Báo cáo là lời khai; Orchestrator tự chạy lại một phần.
