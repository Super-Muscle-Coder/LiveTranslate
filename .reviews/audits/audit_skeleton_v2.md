# Khung sườn v2 — Biên bản audit (có hỗ trợ chạy song song)

> Vị trí: `.reviews/audits/<layer>/audit_<layer>_session<NNN>.md`. Bản 2 (23/10/2026). Một đợt song song có **một biên bản mỗi làn** và **một biên bản tích hợp** (`audit_<layer>_integration_<mã>_<mã>.md`).

## Biên bản làn
1. **Kết luận** (Đạt / Đạt có điều kiện / Không đạt) và điều kiện.
2. **Phạm vi:** `check_scope.py check` dán nguyên văn; tệp của làn (`paths --lane`) khớp danh sách trong báo cáo của agent? Tệp lạ?
3. **Bằng chứng tự chạy:** test của làn × 3, số liệu agent báo so với số thật (lời khai ≠ bằng chứng).
4. **Phép cắn (mutation):** các chỗ cố ý làm sai và test có bắt không; chỗ không bắt = việc cho phiên sau.
5. **Đối chiếu hợp đồng:** hình dạng vào/ra, mã lỗi, không trường thừa.
6. **Điểm dễ sai của plan** có tránh không.
7. **Mục "Cần từ làn khác"** của agent: chấp nhận, giao cho ai.
8. **Việc chuyển phiên sau** (F1, F2, ...).

## Biên bản tích hợp (sau khi cả hai làn có kết luận)
1. Cây gộp: `check_scope.py check` sạch; `lint` sạch.
2. **Cả bộ test × 3** trên cây gộp (không chỉ test từng làn); so với tổng hai làn + E-001.
3. Main ráp đúng (không thiếu, không thừa); lệnh dòng lệnh thật chạy được (ví dụ `engine import-pack`).
4. `requirements.txt` đủ cho cả hai làn, không có thư viện cấm (torch, whisper); `check_contract.py` 0 lỗi.
5. Giả định chéo: hai làn có cùng giả định về tệp/giao diện chung không (đọc `ownership.md` mục 3).
6. Quyết định commit: mỗi làn một `CAC:`, lệnh `git add` theo `paths --lane`; một `OAC:`.
