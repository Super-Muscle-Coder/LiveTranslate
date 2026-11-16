# Bộ kiểm tra t7 — L2-ARCTIC (người nói tiếng Việt): nguồn gốc

Ghi: Orchestrator, 16/11/2026. Dùng cho Khóa A-v4 (`.plans/v4/lock_a_v4.md`). **Chưa ai nghe hay mở chữ** (Orchestrator chỉ đọc tên tệp và đếm tệp bằng script).

- **Nguồn:** L2-ARCTIC v5.0, nhóm tác giả Texas A&M / Iowa State. Chủ dự án đăng ký qua biểu mẫu chính thức `https://psi.engr.tamu.edu/l2-arctic-corpus/` ngày 16/11/2026, nhận link Google Drive từ nhóm tác giả qua email. Tệp lẻ từng người nói bị chặn tải; tải bản đóng gói đầy đủ.
- **Giấy phép:** CC BY-NC 4.0 (`LICENSE` đi kèm). Dự án phi thương mại; dữ liệu không vào git, không vào bộ cài. Trích dẫn: Zhao et al., "L2-ARCTIC: A Non-native English Speech Corpus", Interspeech 2018, doi 10.21437/Interspeech.2018-1110.
- **Tệp tải:** `E:\LiveTranslateData\downloads\l2arctic\l2arctic_release_v5.0.zip`, 7 515 454 814 B (SHA-256 toàn tệp chưa tính: quá chậm qua cầu nối; đã ghi SHA-256 từng zip con bên dưới).
- **Đã giải nén** vào `E:\LiveTranslateData\datasets\v4test-l2arctic-vi\` (1,5 GB): `LICENSE`; bốn người nói, mỗi người `wav/` 1132 tệp, `transcript/` 1132 tệp, `annotation/`, `textgrid/`; `suitcase_corpus/` chỉ phần của 4 người này (wav, transcript, annotation: 4 tệp mỗi loại). Không giải nén `PROMPTS`, README, 20 người nói khác.

| Phần | SHA-256 zip con | Tệp giải nén |
|---|---|---|
| HQTV (nam) | `0ee16e0f024f4cf321bde2f526646b030704367c4dbb11514ac57f74a899984a` | 3546 |
| PNV (nữ) | `71733b2e888c5a68227506d2eb6e078b057bd56e59d40a965bc9e1d9283ea28c` | 3546 |
| TLV (nam) | `86a0bfee50347f6c0cd506deb7d88fad7922155172699f921e20b66395a21461` | 3546 |
| THV (nữ) | `0446325ef61938834a9f8eb0086f19051317408ef469bd9ce0a44e7f8b7a6a38` | 3546 |
| suitcase_corpus (lọc 4 người) | `cd25543e31a1156319bc66a9c808bf44c966786689b7bb309c9b374adff0f3a5` | 12 |

Âm thanh gốc WAV 44,1 kHz. Việc còn lại trước S5-A: dựng `dataset_manifest` (chọn 100 câu mỗi người, hạt `20261116`; 4 bản suitcase), đổi tần số nếu bench yêu cầu — giao cho một phiên `scripts/dataset_tools`, agent không in nội dung chữ.
