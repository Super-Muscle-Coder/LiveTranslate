# CLAUDE.md — Live Translate

> Tệp này do Orchestrator sở hữu. Coding agent chỉ đọc, không sửa. Gốc dự án: `E:\LiveTranslate`. Phiên bản 2.0 (chính thức), 04/11/2026 (rút gọn mục 7; thêm nhiều làn); 09/11/2026 sửa mục 1, 4, 7, 8 cho v3.

## 1. Dự án là gì

Live Translate là công cụ phụ đề và dịch lời nói trực tiếp, chạy hoàn toàn trên máy: nghe qua micro, chuyển thành chữ, dịch sang ngôn ngữ người dùng chọn (hoặc giữ nguyên ngôn ngữ ở chế độ chỉ phụ đề), hiện phụ đề ngay khi người nói đang nói. Từ bản 2.0: một phiên có **N làn** (mỗi làn một ngôn ngữ nghe và các đích dịch), chế độ một chiều hoặc hội thoại nhiều ngôn ngữ; bản 2.0 kiểm thật N = 2. Không gửi âm thanh hay chữ ra ngoài.

- **Tổng quát, không gắn tình huống:** dùng được cho học tập, thuyết trình, hội thảo, họp, gọi video, trò chuyện, phát trực tiếp, phụ đề hỗ trợ tiếp cận. **Không viết code, trường dữ liệu hay nhánh xử lý dành riêng cho một tình huống nào** (luật chung cuối cùng của hợp đồng).
- **Mục đích (chủ dự án chốt 11/11/2026):** dự án **tự nghiên cứu, học tập và báo cáo thực tập** (TUI Blue), **không thương mại hóa**, không cloud/server/API trả phí, chạy hoàn toàn cục bộ. ITM dùng thử chỉ để đánh giá thực tập. Giấy phép phi thương mại (vd. CC-BY-NC) **được phép**; mỗi mô hình vẫn ghi giấy phép và nguồn vào tài liệu cho minh bạch.
- **Máy mục tiêu (từ v3):** máy của chủ dự án (Windows, i5-12450HX 8 nhân vật lý / 12 luồng, 32 GB RAM), chạy CPU, không cần mạng. Máy phổ thông 4-6 nhân / 8-16 GB **không còn là ràng buộc**; ngưỡng tốc độ chỉ giữ vì trải nghiệm phụ đề trực tiếp (`.plans/v3/thresholds.md`).
- **Thứ tự làm:** chuỗi xử lý chạy không giao diện → **ứng dụng web** (engine là dịch vụ cục bộ, giao diện mở trong trình duyệt) → độ bền → **đóng gói thành ứng dụng Windows sau cùng**.
- **Công nghệ chốt:** Python 3.11; sherpa-onnx (VAD Silero + nhận dạng); CTranslate2 (dịch, envit5 int8); sounddevice + soxr; FastAPI cục bộ + WebSocket; pywebview/WebView2; React + TypeScript (Vite); PyInstaller onedir + Inno Setup cài theo người dùng.
- **Ngoài phạm vi bản đầu:** điện thoại/macOS/Linux, GPU, thu âm thanh hệ thống, nhiều micro, phân biệt người nói, tự nhận ngôn ngữ, kiểm thật N ≥ 3 làn (chờ gói mới, v4), phát phụ đề qua mạng cho máy khác, tải gói qua mạng.
- **Ngôn ngữ làm việc:** trao đổi và tài liệu bằng tiếng Việt; thuật ngữ kỹ thuật, tên biến, tên hàm, thông điệp commit bằng tiếng Anh.

## 2. Kiến trúc và layer

Dự án theo WCA (Workflow-Centric Architecture); giao diện theo iWCA. Skill nằm ở `.claude/skills/` — **đọc skill tương ứng trước khi viết code** (xem điều cấm 1).

| Layer | Thư mục | Ngôn ngữ | Vai trò | Trong bộ cài |
|---|---|---|---|---|
| engine | `engine/` | Python 3.11 | Thu âm, VAD, nhận dạng, dịch, gói ngôn ngữ, kiểm tra máy, nhật ký, phục vụ giao diện | Có |
| ui | `ui/` | React + TypeScript | Phụ đề và hội thoại, mở phiên (một chiều / hội thoại), cài đặt, ngôn ngữ giao diện, giấy phép; chạy trong trình duyệt (chế độ web), sau cùng trong cửa sổ pywebview | Có (trang đã biên dịch) |
| bench | `bench/` | Python 3.11 | Phát lại dữ liệu thử, chấm điểm, tạo gói mô hình | **Không** |
| (ngoài layer) | `scripts/` | Python | Script khảo sát mô hình, chạy riêng, venv riêng | Không |

- Mỗi layer có một Main (composition root): đọc cấu hình, tạo và ráp các workflow, quản lý vòng đời. Main không chứa logic nghiệp vụ và không gọi workflow lúc chạy.
- Bên trong workflow có năm lớp: Configs, Entities, Adapters, Services, Routers. Quy tắc từng lớp ở skill.
- Layer chỉ nói chuyện với nhau qua điểm giao tiếp đã khai báo trong `.contracts/api_contract.yaml`. ui là bên gọi `external` của engine (127.0.0.1, cổng ngẫu nhiên, token phiên, kiểm Host/Origin); bench gọi engine bằng tiến trình con (`engine replay`, `engine replay-web`, `engine import-pack`).
- Engine có ba chế độ do Main chọn: `cli` (không giao diện, cho bench), `web` (mặc định: máy chủ cục bộ + mở trình duyệt), `desktop` (cửa sổ pywebview + `native_dialogs`, chỉ từ chặng đóng gói). **Workflow giống hệt nhau ở cả ba chế độ**; chế độ chỉ ảnh hưởng Main và hạ tầng cắt ngang.
- **Engine không bao giờ cần PyTorch.** PyTorch và thư viện chấm điểm chỉ có ở bench và script khảo sát.

**Bố cục engine (chốt 22/10 trước phiên code đầu tiên, giữ nhất quán về sau):**

```
engine/
  main.py                    # Main: tham số dòng lệnh, đọc cấu hình, kiểm cấm PyTorch, ráp nối, chọn chế độ
  configs/                   # cấu hình cấp layer, định dạng TOML (đọc bằng tomllib của Python 3.11)
    engine.toml              #   giá trị environment_config mặc định, phiên bản, mã thoát cli
    shared_values.toml       #   bản sao đúng nguyên văn shared_values của hợp đồng (test đối chiếu)
  workflows/<tên_workflow>/  # theo workflow trước, theo lớp sau
    configs.toml  entities.py  adapters.py  services.py  routers.py   # khối checkpoint ở đầu services.py
  cross_cutting/             # native_dialogs (chặng 4)
  tests/                     # pytest; tests/contract/ đối chiếu hình dạng với hợp đồng
  requirements.txt           # thư viện chạy, ghim chính xác (vào bộ cài)
  requirements-dev.txt       # pytest, pyyaml... (không vào bộ cài)
  .venv/                     # môi trường ảo của engine (không vào git)
```

Chạy: `engine\.venv\Scripts\python engine\main.py [--mode cli|web|desktop] [--data-root DIR] <lệnh_con> ...`. `engine/engine.pyproj` là khung Visual Studio (`StartupFile` rỗng; `engine/engine.py` đã xóa ở commit `f1770d4`), không động tới. Workflow nền tảng không có `routers.py`.

## 3. Nguồn sự thật và thứ bậc

Khi hai nguồn mâu thuẫn, nguồn đứng trên thắng:

1. `.contracts/data_schema.yaml` và `.contracts/api_contract.yaml` — bản **2.0.0** (duyệt 04/11, thay đổi phá vỡ: nhiều làn trong một phiên), `approved`, mọi Điều khoản `locked`. Thay đổi phá vỡ chỉ được làm sau khi Orchestrator mở lại Điều khoản và chủ dự án đồng ý.
2. Plan của phiên (`.plans/<layer>/session<NNN>_plan.md`) — trong phạm vi hợp đồng cho phép.
3. `CLAUDE.md` (tệp này) và các skill ở `.claude/skills/`.
4. `.docs/` — **bản thiết kế nháp**, giải thích ý đồ; không phải nguồn sự thật. Nếu `.docs` mâu thuẫn hợp đồng, hợp đồng đúng; báo Orchestrator.
5. Lời báo cáo của agent là lời khai, không phải bằng chứng: Orchestrator tự chạy lại mọi số đo.

Không bao giờ tự suy diễn một giá trị, một điểm giao tiếp hay một trường mà hợp đồng không có. Cần thì dừng và báo (mục "Dừng và báo" trong plan).

## 4. Bố cục thư mục

Đường dẫn tính từ gốc `E:\LiveTranslate`. **Đọc** = được đọc; **Ghi** = được tạo, sửa, xóa tệp. Mọi thư mục không nằm trong plan của phiên là chỉ đọc.

| Đường dẫn | Nội dung | Ai ghi | Quyền của coding agent |
|---|---|---|---|
| `CLAUDE.md` | Tệp này | Orchestrator | Đọc |
| `README.md` | Giới thiệu repo | Chủ dự án | Đọc |
| `.claude/` | Skill WCA/iWCA, cấu hình agent | Chủ dự án (Orchestrator chỉ đề xuất, chủ dự án duyệt) | Đọc. **Không bao giờ sửa** |
| `.docs/` | Tài liệu thiết kế bản 1.1: 01 Tổng quan, 02 Kỹ thuật, 03 Quy trình; 04 Phân rã workflow bản 1.0 | Orchestrator | Đọc |
| `.contracts/` | `data_schema.yaml`, `api_contract.yaml`, `tools/check_contract.py` | Orchestrator | Đọc. **Không sửa, kể cả khi thấy lỗi** — báo cáo |
| `.plans/` | `roadmap.md`; `.plans/<layer>/session<NNN>_plan.md`; khung `plan_skeleton.md` và `plan_skeleton_v2.md`; `lanes.md`, `lanes.toml`, `lanes/wave<N>.toml`, `ownership.md` (vận hành song song) | Orchestrator | Đọc plan của phiên mình |
| `.reviews/prompts/<layer>/` | Prompt mở đầu từng phiên | Orchestrator | Đọc |
| `.reviews/audits/<layer>/` | Biên bản audit từng phiên | Orchestrator | Không đọc trước khi phiên kết thúc (tránh viết cho qua audit) |
| `.reviews/orchestrator_reports/` | Báo cáo của Orchestrator cho chủ dự án | Orchestrator | Không đọc |
| `engine/` | Code layer engine (đã đổi tên từ `Backend/` ngày 20/10) | Coding agent engine | **Ghi**, chỉ khi plan của phiên giao layer engine |
| `ui/` | Code layer giao diện (Vite, React, TypeScript; `node_modules/` không vào git) | Coding agent ui | **Ghi**, chỉ khi plan giao layer ui |
| `bench/` | Code layer bench | Coding agent bench | **Ghi**, chỉ khi plan giao layer bench |
| `scripts/` | Script khảo sát mô hình (`scripts/survey/`) và công cụ thu dữ liệu thử (`scripts/dataset_tools/`), mỗi thư mục một venv riêng | Coding agent khảo sát | **Ghi**, chỉ trong thư mục con mà plan của phiên giao. |
| `packaging/` | Script dựng bản chạy di động/bộ cài (PyInstaller spec, kiểm khói, `portable_kit/`, `requirements-build.txt`); đầu ra dựng nằm ngoài kho (`E:\LiveTranslate_build\`) | Coding agent đóng gói | **Ghi**, chỉ khi plan giao (P-001a trở đi) |
| `results/` | Số đo thô (`*.jsonl`, báo cáo) — đầu ra của khảo sát và bench | Agent chạy phép đo; không sửa tay | Ghi thêm tệp mới theo plan; **không sửa hay xóa số đo cũ** |
| `LiveTranslate.slnx`, `engine/engine.pyproj` | Khung Visual Studio | — | Không động tới |
| `.gitignore` | Cấu hình git (mẫu loại trừ) | Orchestrator (commit `OAC:`, quy ước 15) | Đọc |
| `.gitattributes` | Cấu hình git (kết thúc dòng) | Chủ dự án | Đọc |

Hai quy tắc đi kèm:

- **Một phiên, một layer.** Agent chỉ ghi trong thư mục của layer được giao. Cần sửa ngoài phạm vi (đặc biệt `.contracts/`) thì dừng và báo.
- **Dữ liệu thử và mô hình không vào git.** Âm thanh thử, phiếu đồng ý, trọng số mô hình, venv, `build/`, `dist/` nằm ngoài kho (xem `.gitignore` bản 1.0 ngày 20/10). Nếu thấy chúng sắp bị `git add`, dừng và báo.

## 4b. Vận hành song song (từ E-002)

Hai phiên coding có thể chạy cùng lúc, mỗi phiên là một **làn** với tập đường dẫn ghi riêng, không giao nhau. Quy tắc đầy đủ: `.plans/lanes.md`; phân quyền tệp: `.plans/ownership.md`; cấu hình máy đọc: `.plans/lanes.toml`.

- Đang ở trong một làn: chỉ ghi trong `allow` của plan; tệp dùng chung (Main, `requirements*.txt`, `engine/configs/`) chỉ làn chủ được sửa; làn khác ghi "Cần từ làn khác" vào NOTES thay vì tự sửa.
- Chỉ chạy pytest trên thư mục test của làn mình; không `pip install` nếu không phải chủ `requirements`; không dọn dẹp, định dạng lại cả kho hay `git stash/checkout/reset/clean`.
- Không đọc hay sửa thư mục workflow của làn kia khi nó đang chạy.
- Người vận hành chụp `check_scope.py snapshot` trước khi mở hai phiên và chạy `check_scope.py check` sau khi cả hai xong; Orchestrator audit từng làn rồi audit tích hợp.
- Phiên coding mặc định chạy **cục bộ** (Windows Terminal trong `E:\LiveTranslate`). Đám mây chỉ khi chủ dự án báo trước (quy ước 17); `check_scope.py` chỉ dùng được với cây cục bộ.

## 5. Quy ước bắt buộc

| # | Quy ước | Lý do |
|---|---|---|
| 1 | Dựa hợp đồng viết code, không ngược lại; giá trị ranh giới lấy từ `shared_values` | Hợp đồng là nguồn sự thật duy nhất (WCA) |
| 2 | Cấu hình đọc ở Main, chuyển xuống workflow qua Configs; mọi con số có tên | WCA, lớp Configs |
| 3 | Workflow không import code nội bộ của workflow khác; gọi nhau qua Routers đã khai báo | Cô lập workflow |
| 4 | Dữ liệu ra khỏi ranh giới đúng `type` đã khai báo: không gửi trường thừa; nhận input thì từ chối trường thừa; nhận output thì bỏ qua trường thừa | Hợp đồng không có trường tùy chọn |
| 5 | Ngôn ngữ, chiều dịch, mô hình là dữ liệu của gói (`manifest.json`), không ghi cứng trong code | Yêu cầu "lego ngôn ngữ" |
| 6 | Chế độ bình thường: không ghi âm thanh, không ghi chữ nhận dạng/bản dịch ra đĩa hay nhật ký | Tiêu chí 8, Bảng 7.1 tài liệu 02 |
| 7 | Đo thời gian bằng đồng hồ đơn điệu; mốc so với giao diện dùng đồng hồ hệ thống | Đổi giờ máy không làm sai số đo |
| 8 | Mọi phép đo hiệu năng chạy chỉ bằng CPU, ghi phiên bản thư viện, CPU, RAM vào nhật ký; số đo giả lập (giới hạn nhân) phải ghi rõ là giả lập | Truy vết số đo (từ 11/11/2026 máy đo chuẩn là máy chủ dự án) |
| 9 | Engine dùng venv sạch chỉ chứa thư viện đã ghim; bench và khảo sát dùng venv riêng | PyInstaller gom mọi thứ import được; PyTorch lọt vào làm bộ cài phình hàng trăm MB |
| 10 | Mỗi phiên kết thúc bằng khối checkpoint (giao thức 07) và báo cáo đúng khuôn của plan | Bàn giao giữa các phiên |
| 11 | Chỉ báo "xong" khi đã tự chạy lệnh kiểm trong plan và dán kết quả thật; không có bằng chứng thì ghi "chưa kiểm" | Lời báo cáo là lời khai |
| 12 | Giao diện không lưu cấu hình bằng localStorage; dùng `manage_settings` của engine. Token giữ trong sessionStorage | Cổng cục bộ đổi mỗi lần chạy nên origin đổi, localStorage mất |
| 13 | Mọi điểm giao tiếp HTTP/WebSocket kiểm token, Host và Origin ở Routers; chỉ bind 127.0.0.1 | Ở chế độ web, trang web lạ trong cùng trình duyệt có thể gọi vào máy chủ cục bộ |
| 14 | Code chạy được ở chế độ `web` không được phụ thuộc pywebview hay `native_dialogs`; tệp đi qua tải lên/tải về | Web làm trước, đóng gói sau cùng; chế độ ứng dụng chỉ thêm vỏ |
| 15 | **Commit do chủ dự án làm, sau khi phiên coding xong và Orchestrator audit xong.** Mỗi phiên tối đa hai commit: `CAC: <tóm tắt>` (thư mục agent ghi: `engine/`, `ui/`, `bench/`, `scripts/`, `results/`) rồi `OAC: <tóm tắt>` (thư mục Orchestrator ghi: `.contracts/`, `.plans/`, `.reviews/`, `.docs/`, `CLAUDE.md`, `.gitignore`). Tiền tố: CAC = Coding Agent Commit, OAC = Orchestrator Agent Commit. Agent không `git add`/`commit`/`push` | Mốc git sạch sau mỗi lần audit; lịch sử tách rõ ai viết gì; phục vụ truy vết |
| 16 | Cài thư viện vào venv bằng pip của Python hệ thống, đích là venv: `py -3.11 -m pip --python <venv>\Scripts\python.exe install -r <requirements>`. Không dùng `--trusted-host`, không tắt kiểm chứng chỉ | Diệt virus trên máy phát triển chặn HTTPS bằng chứng chỉ riêng; pip cũ trong venv báo `CERTIFICATE_VERIFY_FAILED` (E-001, S-003) |
| 17 | Phiên coding mặc định chạy **cục bộ** trên máy Windows của chủ dự án (Windows Terminal trong `E:\LiveTranslate`), kết quả nằm trong cây làm việc. Chạy trên đám mây chỉ khi **chủ dự án báo trước** để Orchestrator chuẩn bị: prompt ghi rõ môi trường, agent push nhánh phụ `claude/...` (không đụng `master`), Orchestrator audit trên nhánh rồi ghi mã đã audit vào cây cục bộ, chủ dự án chạy lại test trên Windows trước khi commit `CAC:` | S-004: agent chạy trên Linux/Python 3.13 trong container ngoài kế hoạch, mã không có trên máy; chủ dự án chốt 23/10 cách phối hợp khi dùng cloud |

## 6. Điều cấm

| # | Điều cấm | Nguồn gốc |
|---|---|---|
| 1 | Viết code sản phẩm khi hợp đồng không ở `approved`, hoặc ngoài phạm vi plan; viết code mà chưa đọc skill WCA/iWCA tương ứng | Quy trình 2.1; skill |
| 2 | Sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md` | Phân quyền mục 4 |
| 3 | Tự bịa giá trị, điểm giao tiếp, mã lỗi chưa có trong hợp đồng | WCA, quay lui về Giai đoạn 2 |
| 4 | Fabricate dữ liệu thử, số đo, kết quả chạy, hay đoạn âm thanh "mô phỏng" thay cho dữ liệu thật | Quy trình Phần 4; audit bước "tự chạy lại" |
| 5 | ~~Dùng thành phần có giấy phép không cho doanh nghiệp dùng làm mặc định~~ **Bỏ 11/11/2026** (chủ dự án: dự án không thương mại). Thay bằng: dùng mô hình mà không ghi giấy phép và nguồn vào tài liệu của phiên | Quyết định chủ dự án 11/11/2026 |
| 6 | Dùng GPU, CUDA, `torch`, `faster-whisper`/Whisper làm lõi engine; PyInstaller `--onefile` hay UPX; bind địa chỉ khác 127.0.0.1 | Tài liệu 02, mục 4.3, 4.8 và 4.12 |
| 13 | Thêm trường, mã lỗi, điểm giao tiếp hay nhánh xử lý dành riêng cho một tình huống ứng dụng (ví dụ "chế độ họp") | Luật chung của hợp đồng; tài liệu 01 mục 3.5 |
| 7 | Cài thư viện vào Python toàn cục; chạy `pip install` ngoài venv của chính layer | Quy ước 9; tài liệu 02 mục 5.2 |
| 8 | Tải mô hình hay dữ liệu từ nguồn không được plan nêu. (Từ 11/11/2026: bản chuyển đổi của bên thứ ba **được dùng** nếu plan nêu rõ kho, commit và băm tệp) | Tài liệu 02, mục 4.6; nới 11/11/2026 |
| 9 | `git commit`, `git push`, `git add` thay chủ dự án | Chủ dự án commit |
| 10 | Xóa hoặc sửa số đo cũ trong `results/` | Tính truy vết |
| 11 | Sửa test hoặc ngưỡng để làm test qua; nới ngưỡng ở Bảng 7.2 | Tính trung thực của audit |
| 12 | Gửi âm thanh, chữ, nhật ký ra ngoài máy (dịch vụ đám mây) trừ khi plan ghi tường minh | Mục tiêu cốt lõi của dự án |

## 7. Hiện trạng

> Mục duy nhất cập nhật mỗi phiên. Ngắn: chỉ trạng thái hiện hành và số tự chạy lại. Lịch sử v1 ở `.plans/history/claude_md_status_log_v1.md` và `.plans/roadmap.md`; v2 ở `.plans/roadmap_v2.md` và `.reviews/orchestrator_reports/orchestrator_report_v2.md`.

- **Ngày:** 10/11/2026.
- **Bản đã giao:** **2.0.0** (P-004, commit `1373a82`): `E:\LiveTranslate_build\p002\LiveTranslate-Setup-1373a82-20261109.exe`, 1 069 641 810 B, SHA-256 `22891de1d9996d5e9a6ab20231039c6c3ad0ad3d4da078bfd37ff2a5eb5b7c06`; cài/gỡ tiếng Anh; smoke app PASSED, smoke cài 4/5 PASSED (lần 1 FAIL chưa giải thích, tiền lệ P-003; theo dõi), cài đè từ 1.0.0 PASSED; chủ dự án kiểm bằng mắt, ITM cài và dùng được trên ThinkPad. Bản trước: 1.0.0 (`9e9f46e`, 02/11).
- **Hợp đồng:** `data_schema` và `api_contract` **2.2.0** (10/11: thêm `score_text_eval`/`bench text-score`, chấm chrF++/COMET trên chữ đúng, code B-009 xong và audit Đạt đợt 38; trước đó 2.1.0 09/11, mở rộng không phá vỡ trên 2.0.0 là N làn mỗi phiên, `max_lanes = 2`): thêm `engine translate-text` (`translate_live.run_text_translation`) và workflow bench `run_text_eval` (`bench text-eval`) cho v3 S1. 20 workflow, 65 điểm giao tiếp, 124 kiểu; `check_contract.py`: 0 lỗi. Code theo 2.1.0: **engine `translate-text` (E-018) và ghim phiên bản ui (U-011) xong, audit Đạt 09/11** (đợt 36). Bench `text-eval` (B-008) và test engine bổ sung (E-019) xong, **audit Đạt 10/11** (đợt 37).
- **Số kiểm thử gần nhất (Windows, gói thật):** engine **2505 passed + 3 skipped** (E-019 chỉ thêm test: nhóm `translate-text` 73 passed x3 ngày 10/11; toàn bộ một lần, 35 phút, 09/11, hợp đồng 2.1.0; nhóm `translate_live`+`main`+`contract`+e2e `translate-text` 566 passed x3; `test_e2e_calibration` đỏ một lần khi máy bận, xanh ba lần khi yên: nhạy tải máy, theo dõi); ui **1508 passed** (93 tệp, x3, 10/11, hợp đồng 2.2.0; `main_u007b` đỏ 1 lần khi bench chạy song song, xanh khi yên), build xanh; bench + log_tools **856 passed + 10 skipped** (toàn bộ một lần, 10/11, hợp đồng 2.2.0, `LT_COMET_DIR` đặt; trước đó 708 + 10 ở 2.1.0, `LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs`; nhóm `text-eval` 133 passed x3); packaging **131** (09/11).
- **Cổng:** G0 đạt (06/11), G1 đạt (07/11: 173/173 câu đúng làn, 0 mất; chuyển làn p95 32-47 ms; đỉnh commit ~3,7 GB), G2 đạt (P-004 + D-2). Chỉ kiểm một giọng.
- **v2 xong (09/11).** v3 đã chốt phạm vi (09/11): **chất lượng dịch** (`.plans/v3_scope.md`, lộ trình `.plans/roadmap_v3.md`, đầu vào ITM ở `.plans/v3_inputs.md`); cấu hình: giữ tầng nền, thêm tầng nâng cao chỉ CPU, GPU ngoài phạm vi; mỗi mô hình mới qua kiểm giấy phép riêng, chủ dự án duyệt từng cái. Thêm ngôn ngữ để v4. Mốc giao v3 mục tiêu 31/12/2026 (không phải hạn cứng). Chặng 0 (U-010 ui: bảng hội thoại sau khi nạp lại trang + nhãn "Hiện câu gốc (một chiều)"; S-011 scripts: ghi chú `convert_ct2.py`) **audit Đạt 09/11** (ui 1508 passed x3 trên Windows, build xanh, phép cắn đỏ/xanh đúng, nhìn bằng mắt đúng; scope sạch). S1: kịch bản bộ phát triển (4 chủ đề, `.plans/owner/v3_dev/`) đang chờ chủ dự án sửa và thu âm (~15/11); đợt 36 (E-018 engine `translate-text` ∥ U-011 ui ghim phiên bản) **audit Đạt 09/11** (F1: test chưa phân biệt luật `output_path` tuyệt đối, sửa ở phiên engine kế tiếp); đợt 37 (B-008 ∥ E-019) **audit Đạt 10/11** (phép cắn bỏ lọc ngôn ngữ làm 27 test đỏ; F2: sửa một dấu cách ở `bench/main.py` trong B-009); đợt 38 (B-009 bench `text-score` ∥ U-012 ghim ui 2.2.0) **audit Đạt 10/11**; số đo đầu tiên chữ đúng một giọng (**số tạm, đo trên bản nháp kịch bản**, không phải số nền): vi→en chrF++ 54,4, COMET 0,845, thuật ngữ 13/26; en→vi 52,2, 0,874, 17/35. đợt 39 (S-012 scripts `baseline`, mốc NLLB-200-distilled-600M CT2 int8, CC-BY-NC chỉ để so, chủ dự án duyệt 10/11) **audit Đạt 10/11** (16 test x3 xanh trên Windows; phép cắn bỏ khởi động nguội làm đúng test `warm_up` đỏ; chạy lại vi→en beam 1: 170/170 câu trùng; bench `text-score` đọc cả bốn thư mục); sơ bộ (số tạm, bản nháp kịch bản) trên chữ đúng NLLB không vượt envit5 (vi→en beam 4 chrF++ 53,7/COMET 0,824; en→vi beam 4 50,6/0,869), thời gian NLLB 2 luồng chỉ để ghi. 10/11: rà soát độc lập kế hoạch v3 (`.reviews/orchestrator_reports/review_v3_plan_20261110.md`, phản hồi `response_…`), chủ dự án quyết: `||*` là **câu nguồn** do chủ dự án viết (36 câu vi; mọi tham chiếu bộ phát triển do AI; hợp đồng làm rõ chú thích, không đổi số); khóa ngưỡng hai lần (Khóa A văn bản sau K-text, Khóa B cả chuỗi sau K-audio); cổng chỉ Nghĩa + Tự nhiên; hai người chấm (điểm chủ dự án tính cổng); H2 chỉ thiết kế, xây khi đủ bốn cổng; thêm H4 (beam envit5). Nguồn thứ tự duy nhất: `.plans/v3/implementation_plan.md` bản 1.1. Kịch bản bộ phát triển đã chốt và băm (`SHA256SUMS.txt`). Kế tiếp: thu âm 11-14/11 (`recording_checklist.md`); M1-text (T1-T4) sau khi gói sửa tài liệu commit; bộ kiểm tra viết xong 29/11, thu 30/11-01/12.
- **Tồn đọng:** O-4 (dời về lần đo cuối của v3, phần kiểm tra dùng một lần); ngưỡng Bảng 7.2 trên máy tối thiểu thật **chưa kiểm**; câu "giảm" ở im 1500 ms chưa rõ; câu ngắn dịch giống nguồn; WER tiếng Anh 14,2% > 12% (một giọng); giấy phép Zipformer-vi, envit5 theo thẻ model card; gói không tự cập nhật; bộ cài ~1,07 GB chưa ký số; chưa so notices với 1.0.0; tài liệu 03 chưa cập nhật cho v2. Việc nhỏ ui: nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên không bao giờ hiện; test Space `u007b_listen` từng đỏ 1 lần trên Windows; chủ dự án chưa rà bản English (`results/ui/u007b_report.md`).
- **Quy trình:** phiên cloud bỏ qua test cần gói thật, luôn chạy lại trên Windows với `LT_PACKS_DIR`/`LT_MODELS_DIR`; `check_scope.py --lanes-file .plans\lanes\<đợt>.toml snapshot` khi cây sạch trước mọi phiên.
- **Git:** quy ước commit ở mục 5 số 15; mốc sạch kiểm bằng `git status --short` trống.
- **Orchestrator:** phiên v1 đóng 04/11, phiên v2 đóng 09/11 (báo cáo ở `.reviews/orchestrator_reports/`). Orchestrator v3 nhận việc 09/11.

## 8. Bản đồ tài liệu

| Tệp | Nội dung | Khi nào đọc |
|---|---|---|
| `.docs/LiveTranslate_01_TongQuan.md` | Vấn đề, mục tiêu, phạm vi, máy mục tiêu | Lần đầu vào dự án |
| `.docs/LiveTranslate_02_KyThuat.md` | Công nghệ từng khâu, ngưỡng (Bảng 7.2), giấy phép | Khi plan nhắc mục cụ thể |
| `.docs/LiveTranslate_03_QuyTrinh.md` | Lịch, máy thử, dữ liệu thử, cách đo, quy tắc chọn | Khi làm bench, khảo sát, đo |
| `.docs/LiveTranslate_04_PhanRaWorkflow.md` | Phân rã workflow, phân loại, ba chế độ chạy, quyết định đã chốt | Trước khi nhận phiên đầu tiên của một layer |
| `.contracts/*.yaml` | Hợp đồng tối cao | Mỗi phiên, **việc 0** |
| `.plans/roadmap_v3.md`, `.plans/v3_scope.md` | Lộ trình và phạm vi v3 (đang dùng) | Biết phiên mình nằm đâu |
| `.plans/roadmap_v2.md` | Lộ trình v2 (đã đóng, lưu truy vết) | Khi cần lịch sử v2 |
| `.plans/roadmap.md` | Lộ trình v1 (lưu để truy vết, không viết tiếp) | Khi cần lịch sử |
| `.reviews/orchestrator_reports/` | Báo cáo tổng kết của Orchestrator | Orchestrator mới vào dự án |
| `.plans/<layer>/session<NNN>_plan.md` | Việc của phiên | Mỗi phiên |
| `.reviews/prompts/<layer>/session<NNN>_opening_prompt.md` | Lời mở đầu phiên | Đầu phiên |
| `.claude/skills/wca-implementation/` (`SKILL.md`, `00`-`08`) | Quy trình WCA, checkpoint (07), vận hành (08) | Trước khi viết code |
| `.claude/skills/iwca-implementation/` | Quy trình giao diện | Khi làm layer ui |

## 9. Bài học cấp dự án

- **Số đo trên máy phát triển mạnh không đại diện** máy tính phổ thông. Bản trước (Whisper large-v3, GPU) cho độ trễ đẹp nhưng không dùng được trên máy mục tiêu; đó là lý do chuyển sang mô hình chuyên ngôn ngữ chạy CPU. Luôn ghi máy đo và số nhân.
- **Cổng cục bộ ngẫu nhiên làm mất localStorage** → cấu hình giao diện lưu phía engine (quy ước 12).
- **Phạm vi bị bó vào một tình huống làm thiết kế hẹp đi** (bản nháp đầu gắn với cuộc họp) → sản phẩm tổng quát, mọi tình huống chỉ là ví dụ ứng dụng (điều cấm 13).
- **PyInstaller gom mọi thư viện import được**: chỉ một import gián tiếp là PyTorch vào bộ cài → venv sạch cho bản phát hành (quy ước 9).
- **Audit trên cây lấy thẳng từ máy không thấy tệp bị `.gitignore` bỏ qua**: mẫu chung `packs/`, `models/` đã giữ mã của U-003 và B-001 ngoài git suốt nhiều ngày → từ đợt 8, audit dựng cây từ commit (`git archive`) rồi phủ tệp của làn, và so tổng số test với số agent khai.
- **Thiết kế phải đi từ kịch bản sử dụng và đếm số thao tác**: v1 ghi "đổi chiều theo lượt nói" ở tình huống trò chuyện nhưng không ai đếm thao tác (ba thao tác mỗi lượt), người dùng thật phát hiện; cửa sổ phụ đề riêng và trang kiểm tra máy cũng làm xong rồi mới bỏ (tài liệu 01 mục 5.4).
- **Tính năng mới lộ lỗi ngủ sẵn**: lỗi đệm số 0 của `stream_ms` chỉ lộ khi nhận dạng bắt đầu giữa dòng; mỗi thay đổi cách dùng phải có test ở tình huống "bắt đầu giữa chừng" và "chồng nhau".
- **Người vừa phát triển vừa đánh giá dễ chấm cao hơn thực tế** → phần chọn lựa (60%) và phần kiểm tra (40%) tách theo người nói; phần kiểm tra chỉ dùng một lần.

## Cập nhật mỗi phiên

> Sau khi audit có kết luận: chỉ ghi đè mục 7; sửa mục khác khi hợp đồng đổi, có quy ước hoặc điều cấm mới, hoặc đổi cấu trúc dự án. Chỉ ghi số tự chạy lại. Đọc lại tệp sau khi ghi.
