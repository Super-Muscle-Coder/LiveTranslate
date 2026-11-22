# ===WCA-CHECKPOINT-START===
# workflow: recognize_speech
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-22#E026
# last_updated_at: 2026-11-22T12:00:00+07:00
#
# EXPERIENCES:
#   - id: recognize_speech-EXP-001
#     content: >
#       Luôn truyền model_type="" khi gọi OfflineRecognizer.from_transducer (hằng AUTO_MODEL_TYPE ở adapters):
#       mặc định 'transducer' của thư viện làm mô hình NeMo hủy cả tiến trình ở C++, không bắt được. Có hai test
#       khóa đối số (adapter gọi trực tiếp và đường mặc định qua Router với sherpa-onnx giả).
#   - id: recognize_speech-EXP-002
#     content: >
#       Vị trí là mẫu tuyệt đối = stream_ms * 16. Luồng nền đặt khối theo stream_ms: khoảng trống (khối rơi ở
#       capture_audio) được chèn số 0 cho cả bộ đệm riêng lẫn VAD; khối có vị trí lùi hoặc lặp bị bỏ. Mẫu đưa vào
#       mô hình luôn lấy từ SampleBuffer theo ranh giới, VAD chỉ cho ranh giới (front.start, front.start+len).
#   - id: recognize_speech-EXP-003
#     content: >
#       Với VAD thật, is_speech_detected() thành False cùng bước với lúc front xuất hiện, nên mỗi bước xử lý
#       lấy các đoạn hoàn tất trước rồi mới xét is_speech. VAD thật báo đang nói khoảng 0,3 s sau điểm bắt đầu
#       và current_segment.start là điểm bắt đầu thật; max_speech_duration không cắt cứng nên cắt cưỡng bức là của workflow.
#   - id: recognize_speech-EXP-004
#     content: >
#       Khoảng chữ tạm tính theo thời gian âm thanh (mẫu đã nhận), không theo đồng hồ tường: next_due = mẫu hiện tại +
#       kẹp(2 x thời gian giải mã, min, max). Test dùng đồng hồ giả chỉ chạy khi mô hình giả "giải mã" nên mọi khoảng
#       cách đều xác định (300, 420, 810 ms với khối 30 ms).
#
#   - id: recognize_speech-EXP-005
#     content: >
#       Mọi vị trí bên trong một lần chạy (SampleBuffer, VAD, _Open) là mẫu CỤC BỘ tính từ khối đầu tiên của lần chạy; _origin là vị trí trong dòng của phiên
#       ứng với mẫu cục bộ 0 và mọi đầu ra đổi về stream_ms của phiên qua _stream_ms. Khối đầu tiên đặt gốc, nên bắt đầu giữa dòng không đệm số 0 quãng đã trôi qua
#       (E-013: 0,14 s ở 30 s ... 2,3 s ở 10 phút). Khoảng trống GIỮA CHỪNG (khối rơi ở capture_audio) vẫn được lấp số 0 như EXP-002.
#   - id: recognize_speech-EXP-006
#     content: >
#       Cổng làn đi qua CHÍNH hàng đợi khối của từng lần chạy dưới dạng mục điều khiển (_Gate, vượt trần hàng đợi), và accept đưa khối cho MỌI lần chạy của phiên:
#       làn đóng cổng bỏ khối khi xử lý. Nhờ vậy khối vào hàng trước lệnh đổi cổng được làn cũ xử lý hết, khối sau đó làn cũ bỏ, không cần khóa lúc xử lý
#       và không rơi chunk (không audio_dropped). Làn bị đóng cổng chốt nốt đoạn dở bằng im lặng nội bộ (pause_settle_silence_ms, rồi xả nếu VAD chưa dứt), sau đó
#       dựng VAD và bộ đệm mới và đặt lại gốc ở khối đầu sau khi mở cổng lại (quãng tạm dừng không bị đệm số 0).
#   - id: recognize_speech-EXP-007
#     content: >
#       Nạp mô hình chạy dưới _load_lock, KHÔNG dưới _lock của bảng lần chạy: nếu không, nạp làn hai (vài giây) chặn accept của làn một và capture_audio rơi chunk.
#       Bộ nhớ đệm không bỏ bản mô hình đang có lần chạy giữ (bỏ rồi nạp lại sẽ thành hai bản sao). VAD giữ trạng thái luồng nên mỗi lần chạy có bộ riêng;
#       phần dùng chung là mô hình nhận dạng. Mỗi mô hình bọc _GuardedModel (khóa giải mã theo mô hình).
#   - id: recognize_speech-EXP-E016
#     content: >
#       E-016: giả thuyết 'đóng cổng sát cuối tiếng nói làm mất câu' SAI. Quét d = 0..300 ms bằng VAD và nhận dạng thật: câu luôn được chốt đúng một lần. Cái 'mất' ở G1 là câu chốt có end_stream_ms
#       nằm sau âm thanh thật tới ~0,75 s (im lặng nội bộ của _settle nằm trong end), nên harness gán nhầm sang lượt kế. Sửa: trong _settle, _commit giải mã đúng đoạn VAD như cũ nhưng kẹp end BÁO RA vào _real_end (mẫu cuối của âm thanh thật).
#   - id: recognize_speech-EXP-E014b
#     content: >
#       E-014b: bỏ segment_id_source: bộ đếm segment_id MỘT cho cả phiên, mọi làn, do chính workflow giữ (_own_ids, dọn khi lần chạy cuối của phiên end). C4/R1-03: lần chạy đã end mà luồng nền còn sống sau end_join_timeout_ms được xếp vào _lingering; _evict coi mô hình của nó là đang dùng tới khi luồng thật sự dừng. Phiên sau có thể dùng chung mô hình đó vì mọi mô hình trong bộ nhớ đệm là _GuardedModel (khóa giải mã riêng).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test không cần mô hình của recognize_speech xanh, ổn định qua ba lần chạy liên tiếp (gồm test hợp đồng và
#       test_contract_config sau khi cập nhật shared_values.toml 1.1.0).
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech engine\tests\contract\test_recognize_speech_contract.py
#       engine\tests\contract\test_contract_config.py -q
#     result: >
#       96 passed, 5 skipped (5 test mô hình thật bị bỏ qua khi thiếu LT_MODELS_DIR), 3 lần liên tiếp, 23/10/2026.
#     recorded_at: 2026-10-23T15:20:00+07:00
#   - claim: >
#       Với mô hình thật (Silero VAD + gói nhận dạng tiếng Việt + gói tiếng Anh kiểu NeMo qua sherpa-onnx 1.13.8, numpy 1.26.4, Windows 11, CPU):
#       ghép ba tệp test_wavs của gói tiếng Việt cách nhau 1 s lặng cho đúng 3 câu chốt đúng chữ; gói NeMo nạp được xen kẽ
#       gói Việt -> gói NeMo -> gói Việt trong một tiến trình mà không bị hủy.
#     how: >
#       $env:LT_MODELS_DIR="E:\LiveTranslate_models"; engine\.venv\Scripts\python -m pytest
#       engine\tests\recognize_speech\test_real_models.py -m models -s -q
#     result: >
#       5 passed trong 35 s. Gói Việt: (1, 70-3678 ms, "Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia."),
#       (2, 5030-6942, "Những nơi đã khống chế được căn bệnh."), (3, 8294-9822, "Âm lượng tivi giảm."). Gói NeMo: hai câu,
#       câu đầu "Well, I don't wish to see it any more, observed Phoebe, turning away her eyes." (518-4478 ms).
#       Chữ tạm 12 lần trên câu dài nhất, chữ tạm cuối khớp câu chốt.
#     recorded_at: 2026-10-23T15:25:00+07:00
#   - claim: >
#       Mười phép cắn (8 của plan + 2 thêm) đều bị test bắt.
#     how: >
#       Sửa tạm một dòng trong workflow, chạy engine\tests\recognize_speech và test hợp đồng với -x, khôi phục tệp, chạy lại xanh.
#     result: >
#       M1 bỏ model_type="" đỏ; M2 start lấy lúc VAD báo đỏ; M3 không chèn số 0 đỏ; M4a bỏ kẹp đỏ; M4b "<=" thay "<" ở
#       lịch chữ tạm đỏ; M5 giải mã trong accept_audio đỏ; M6 ghi text khi log_text=false đỏ; M7 cắt ở cuối cửa sổ đỏ;
#       X1 end lấy lúc VAD báo đỏ; X2 không bỏ khối lặp đỏ. Sau khôi phục: 96 passed, 5 skipped.
#     recorded_at: 2026-10-23T15:28:00+07:00
#
#   - claim: >
#       E-014a-code (cloud, Linux, Python 3.13.18, ctranslate2 4.8.3, sherpa-onnx 1.13.8, numpy 1.26.4, pytest 9.1.1): pytest toàn bộ ba lần liên tiếp cho cùng kết quả;
#       phần đỏ chỉ gồm test đối chiếu hợp đồng của phần E-014b. KHÔNG phải số đo hiệu năng (không đo gì).
#     how: >
#       cd engine && .venv/bin/python -m pytest -q   (x3)
#     result: >
#       Mốc đầu (trước khi sửa): 24 failed, 2163 passed, 48 skipped. Sau: 17 failed, 2224 passed, 48 skipped, ba lần như nhau. 17 đỏ = test hợp đồng của
#       translate_live (6), publish_subtitles (3), manage_packs (3), manage_settings (2), export_diagnostics (1), contract_config (1), web/contract_coverage (1).
#     recorded_at: 2026-11-04T18:00:00+07:00
#   - claim: >
#       Mười hai phép cắn (a)-(k) của plan 021c, tất cả bị test bắt.
#     how: >
#       Sửa tạm một dòng, chạy tests/recognize_speech tests/translate_text test_translate_live_lane và hai test hợp đồng, khôi phục tệp.
#     result: >
#       (a) đệm số 0 quãng trước: 8 đỏ; (b) stream_ms theo gốc cục bộ: 6 đỏ; (c) làn tạm dừng không chốt nốt: 6 đỏ; (d) làn tạm dừng vẫn mở đoạn: 5 đỏ;
#       (e) bản sao thừa mô hình: 4 đỏ, (e2) bỏ bản mô hình đang được giữ: 1 đỏ; (f) end làn này kết thúc làn kia: 2 đỏ; (g) khóa toàn dịch vụ: 3 đỏ;
#       (h) trung gian dịch hai lần: 1 đỏ; (i) bỏ đích: 3 đỏ; (j) bộ đếm segment_id ở recognize_speech: 1 đỏ; (k) translate_model_lock mặc định none: 2 đỏ.
#     recorded_at: 2026-11-04T18:00:00+07:00
#
#   - claim: >
#       E-026: recognition_begin.punct_pack được kiểm hình dạng, nạp bằng OnnxPunctuator (onnxruntime + tokenizers, bộ nhớ đệm punct_model_cache_max,
#       intra_op_num_threads = recommended_threads), ghi pack_loaded; đầu ra nhận dạng không đổi; lỗi nạp không do gói hỏng -> 500 + pack_load_failed.
#     how: >
#       tests ecognize_speech est_punct_pack.py (15 test, mô hình giả) và test_real_punct_pack.py (3 test, gói và onnxruntime thật); phép cắn: bọc lỗi
#       nạp thành PackInvalid làm test đỏ.
#     result: >
#       sáu thư mục (manage_packs, translate_text, recognize_speech, translate_live, contract, main) với LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5
#       và LT_MODELS_DIR=E:\LiveTranslate_models: 1174 passed, 8 skipped, 0 failed, ba lần liên tiếp (47:25, 16:57, 17:45), 22/11/2026; log
#       results/engine/e026_pytest_20261122_090424.log
#     recorded_at: 2026-11-22T12:00:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định R1-R15 của plan đã hiện thực nguyên văn. Điểm chọn thêm: R7 "common prefix" của partial_revised.count
#       tính theo tiền tố chung thô (len(trước) - tiền tố chung), không theo tiền tố đã lùi về khoảng trắng; R9 điểm cắt là
#       ĐẦU khung 30 ms năng lượng thấp nhất (khung đầu tiên nếu bằng nhau), cửa sổ không nhỏ hơn đầu đoạn; R5 chỉ số mẫu
#       tính theo stream_ms (không theo seq) nên khối có seq nhảy nhưng stream_ms nhất quán vẫn khớp.
#     written_at: 2026-10-23
#   - content: >
#       Quyết định ngoài R1-R15: (a) RecognizeSpeechRouter nhận thêm đối số từ khóa vad_factory (cạnh model_factory và
#       clock) để test thay VAD giả; chữ ký factory: model_factory(pack, required_files, num_threads, config),
#       vad_factory(pack, required_files, config). (b) Hằng có tên mới ở configs.toml: queue_poll_ms, vad_threshold,
#       vad_window_size, vad_buffer_seconds, partial_interval_factor (2.0), min_decode_ms (100, đoạn ngắn hơn không đưa vào
#       mô hình), forced_cut_frame_ms, sentence_final_marks, decoding_method, session_id_pattern. (c) Nếu VAD báo hết nói
#       mà không có đoạn hoàn tất (đoạn bị VAD bỏ), đoạn mở được chốt tại cuối âm thanh đã nhận. (d) Lỗi ghi nhật ký hoặc
#       ngoại lệ từ đầu nhận được bắt, cảnh báo stderr một lần mỗi loại, không làm chết luồng. (e) Chữ tạm trùng hệt
#       chữ tạm trước vẫn được phát (update_index tăng); bên nhận tự gộp nếu cần. (f) Phạm vi lỗi ValueError của Routers
#       gồm cả enum sai của pack_runtime_info; 422 chỉ cho nghĩa (kind/engine_type/commit_mode/ngôn ngữ/tệp/nạp mô hình).
#       (g) tests/recognize_speech/conftest.py đăng ký marker "models"; test hợp đồng chèn tests/recognize_speech vào
#       sys.path để dùng rs_support (không sửa pytest.ini).
#     written_at: 2026-10-23
#   - content: >
#       Số tham khảo (KHÔNG phải số đo chính thức: không giới hạn nhân, không tải nền, 2 luồng, máy phát triển): thời gian
#       giải mã trung vị mỗi câu chốt trên máy này, gói Việt 78 ms (3 câu 1,5-3,7 s), gói NeMo 500 ms (2 câu 2-4 s).
#       Nạp gói Việt ~3,8 s lần đầu (thăm dò). sherpa-onnx 1.13.8 + sherpa-onnx-core 1.13.8 + numpy 1.26.4 cùng sounddevice
#       0.5.6 và soxr 1.1.0 import được trên Windows 11 / Python 3.11; hành vi VAD trên Windows khớp Sự thật 6 của plan.
#     written_at: 2026-10-23
#   - content: >
#       Cần từ làn khác (E-006, Main): ráp recognize_speech trong engine/main.py: trao event_log, ba đầu nhận
#       (TranslateLiveRouter.on_partial_segment, on_final_segment, on_recognition_failure), config dựng bằng
#       RecognizeSpeechConfig.from_values(audio_pcm_format, pack_file_layouts, read_workflow_configs()) từ
#       shared_values.toml; capture_audio.chunk_sink = RecognizeSpeechRouter.accept_audio (bọc để gỡ nhãn); mã 409 từ
#       accept_audio là "khối rơi" ở phía capture. Chặn: việc ráp end-to-end (E-006). Giới hạn: một lần nhận dạng một lúc;
#       sherpa_streaming chưa có adapter (422); tệp WAV thật chỉ kiểm bằng test_wavs của nhà phát hành (một giọng).
#     written_at: 2026-10-23
#   - content: >
#       E-014a-code. Điểm chọn thêm: (a) làn đầu tiên của phiên là làn mở cổng mặc định (một làn chạy được không cần set_lane_gate; làn begin sau khi đã có cổng bắt đầu đóng);
#       (b) một phiên tại một thời điểm: begin của phiên khác khi còn lần chạy là 409 như trước, begin trùng (session, lane) là 409; (c) set_lane_gate: phiên/làn lạ 404,
#       làn đang lỗi hoặc đang end 409; (d) RecognizeSpeechRouter nhận segment_id_source(session_id, lane_id) làm đối số có tên (Main trao translate_live.allocate_segment_id);
#       không trao thì dùng một bộ đếm riêng cho mỗi phiên; (e) detail của final_emitted là 'decode_ms=<x.y>;lane=<lane_id>' đúng hợp đồng 2.0.0; (f) hằng mới
#       pause_settle_silence_ms = 700 (> vad_min_silence_ms); (g) số luồng OS: mỗi lần chạy một luồng nền, hai làn = hai luồng (test_two_lanes_use_two_background_threads);
#       asr_threads do tuning của phiên quyết định, không đổi ở đây (chưa đo luồng OS với mô hình thật).
#     written_at: 2026-11-04
#   - content: >
#       Chưa kiểm: gói/mô hình thật (VAD Silero thật có chốt đoạn bằng im lặng đệm như FakeVad không), micro thật, Windows thật, an toàn luồng sherpa-onnx khi hai
#       lần chạy dùng chung CÙNG một mô hình (v2 không xảy ra; đã tuần tự hóa bằng _GuardedModel), số luồng OS với mô hình thật, bench: decode_ms_pattern của bench
#       (khớp chặt '^decode_ms=(\d+\.\d)$') sẽ từ chối detail có ';lane=' nên bench cần cập nhật cùng hợp đồng 2.0.0 (ngoài làn này).
#     written_at: 2026-11-04
#   - content: >
#       E-014b (cloud, Linux, Python 3.13.18): mọi thay đổi theo plan session022; test mới nằm cạnh test của workflow. Chưa kiểm trên Windows, chưa kiểm với gói và mô hình thật.
#     written_at: 2026-11-05
#   - content: >
#       E-026: CHƯA ghép câu (E-027). _load_punct nạp dưới _load_lock, khóa bộ nhớ đệm = (pack_id, version, files_dir, threads), tối đa
#       punct_model_cache_max (configs.toml, 2) bản, một bản dùng chung mọi làn. PackInvalid đi thẳng (422); lỗi khác ghi pack_load_failed detail
#       "<pack_id>@<version>;<tên lỗi>" rồi ném tiếp (router trả 500). Thiếu tệp bắt buộc của layout onnx_token_classifier -> 422 trước khi nạp.
#       Router nhận punct_factory (mặc định OnnxPunctuator.load). Chưa kiểm: RAM và thời gian nạp trong một phiên thật với ba làn; hai onnxruntime.dll
#       (sherpa-onnx-core và wheel onnxruntime) trong gói PyInstaller (việc của đóng gói).
#     written_at: 2026-11-22
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import queue
import sys
import threading
import traceback
from collections import OrderedDict
from dataclasses import dataclass, field

import numpy as np

from .adapters import missing_files
from .entities import (
    ENGINE_ONNX_TOKEN_CLASSIFIER,
    ENGINE_SILERO_VAD,
    KIND_ASR,
    KIND_PUNCT,
    KIND_VAD,
    MODE_FINAL_ONLY,
    MODE_SEGMENT_REDECODE,
    SUPPORTED_ASR_ENGINES,
    LaneGate,
    PackInvalid,
    PackRuntimeInfo,
    RecognitionBegin,
    RecognitionConflict,
    RecognitionNotFound,
    RecognizeSpeechConfig,
    SampleBuffer,
    clamp,
    common_prefix_length,
    find_cut_point,
    make_failure,
    make_final,
    make_partial,
    normalize_text,
    stable_prefix_length,
)

STAGE_PACK = "pack"
STAGE_VAD = "vad"
STAGE_ASR = "asr"
STAGE_COMMIT = "commit"
PCM_DTYPE = "<i2"
PCM_FULL_SCALE = 32768.0
MS_PER_SECOND = 1000.0


def _warn(message: str) -> None:
    print(f"recognize_speech: {message}", file=sys.stderr)


@dataclass(frozen=True)
class _Gate:
    """Mục điều khiển trong hàng đợi của một lần chạy: đúng thứ tự so với các khối âm thanh đã vào hàng."""

    open: bool


class _RunQueue(queue.Queue):
    """Hàng đợi khối âm thanh có trần; mục điều khiển (cổng) vượt qua trần để không bao giờ bị kẹt sau khối."""

    def put_control(self, item) -> None:
        with self.mutex:
            self._put(item)
            self.unfinished_tasks += 1
            self.not_empty.notify()


class _GuardedModel:
    """Mô hình nhận dạng dùng chung: giải mã của các lần chạy dùng chung một bản được tuần tự hóa trên bản đó (không giữa các mô hình)."""

    def __init__(self, model):
        self._model = model
        self._lock = threading.Lock()

    def decode(self, samples: np.ndarray) -> str:
        with self._lock:
            return self._model.decode(samples)


@dataclass
class _SessionRuns:
    """Các lần chạy của một phiên (mỗi làn một lần) và làn đang mở cổng."""

    session_id: str
    active_lane_id: int | None
    runs: dict = field(default_factory=dict)
    # Giữ khi đưa khối vào hàng của mọi lần chạy và khi đổi cổng: khối và mục cổng vào hàng theo cùng một thứ tự ở mọi làn.
    order_lock: threading.Lock = field(default_factory=threading.Lock)


class RecognizeSpeechService:
    def __init__(self, config: RecognizeSpeechConfig, event_log, partial_sink, final_sink, failure_sink,
                 model_factory, vad_factory, clock, punct_factory=None):
        self._config = config
        self._event_log = event_log
        self._partial_sink = partial_sink
        self._final_sink = final_sink
        self._failure_sink = failure_sink
        self._model_factory = model_factory
        self._vad_factory = vad_factory
        self._punct_factory = punct_factory
        self._clock = clock
        # _lock chỉ giữ rất ngắn (bảng lần chạy); nạp mô hình chạy dưới _load_lock để không chặn accept của làn khác.
        self._lock = threading.Lock()
        self._load_lock = threading.Lock()
        self._sessions: dict[str, _SessionRuns] = {}
        self._pending: set[tuple[str, int]] = set()
        self._models: OrderedDict = OrderedDict()
        self._punct_models: OrderedDict = OrderedDict()
        self._own_ids: dict[str, int] = {}
        # E-014b (C4, R1-03): lần chạy đã end nhưng luồng nền chưa dừng sau end_join_timeout_ms. Mô hình của nó vẫn "đang dùng" tới khi luồng thực sự dừng.
        self._lingering: list = []
        self._warned: set[str] = set()

    # ---- bốn điểm giao tiếp ----

    def begin(self, request: RecognitionBegin) -> None:
        key = (request.session_id, request.lane_id)
        self._reserve(request, key)
        try:
            self._check_packs(request)
            asr_files = self._config.pack_file_layouts[request.asr_pack.engine_type]["required_files"]
            model_key, model = self._load_model(request, asr_files)
            if request.punct_pack is not None:
                # E-026: chỉ nạp và báo pack_loaded; chưa dùng để ghép câu (E-027). Lỗi nạp không do gói hỏng -> 500 (không bọc PackInvalid).
                self._load_punct(request)
            vad_files = self._config.pack_file_layouts[ENGINE_SILERO_VAD]["required_files"]
            vad = self._new_vad(request.vad_pack, vad_files)
            run = _Run(self, request, model, model_key, vad,
                       lambda: self._new_vad(request.vad_pack, vad_files))
            with self._lock:
                state = self._sessions.get(request.session_id)
                if state is None:
                    # Phiên chưa có cổng nào được đặt: làn đầu tiên của phiên là làn mở cổng (một làn chạy được không cần set_lane_gate).
                    state = _SessionRuns(request.session_id, request.lane_id)
                    self._sessions[request.session_id] = state
                run.init_gate(state.active_lane_id == request.lane_id)
                state.runs[request.lane_id] = run
                self._pending.discard(key)
            run.start()
        except BaseException:
            with self._lock:
                self._pending.discard(key)
            raise

    def accept(self, session_id: str, seq: int, stream_ms: int, pcm: bytes) -> None:
        arrival = self._clock.now()
        with self._lock:
            state = self._sessions.get(session_id)
            runs = list(state.runs.values()) if state is not None else []
        if state is None or not runs:
            raise RecognitionConflict("no active recognition for this session")
        if any(run.failed for run in runs):
            raise RecognitionConflict("recognition has failed")
        live = [run for run in runs if not run.closing]
        if not live:
            raise RecognitionConflict("recognition is ending")
        timeout = self._config.accept_block_timeout_ms / MS_PER_SECOND
        full = False
        with state.order_lock:
            # Mọi lần chạy đều nhận khối; lần chạy của làn đóng cổng bỏ khối khi xử lý (đúng thứ tự so với mục cổng), nên không rơi chunk.
            for run in live:
                try:
                    run.queue.put((seq, stream_ms, pcm, arrival), timeout=timeout)
                except queue.Full:
                    full = True
        if full:
            raise RecognitionConflict("recognition backlog full")

    def end(self, session_id: str, lane_id: int) -> None:
        with self._lock:
            state = self._sessions.get(session_id)
            run = state.runs.get(lane_id) if state is not None else None
            if run is None or run.closing:
                raise RecognitionNotFound("no such recognition")
            run.closing = True
        run.join(self._config.end_join_timeout_ms / MS_PER_SECOND)
        with self._lock:
            if run.is_alive():
                self._lingering.append(run)
            state = self._sessions.get(session_id)
            if state is not None and state.runs.get(lane_id) is run:
                del state.runs[lane_id]
                if not state.runs:
                    del self._sessions[session_id]
                    self._own_ids.pop(session_id, None)

    def set_gate(self, gate: LaneGate) -> None:
        with self._lock:
            state = self._sessions.get(gate.session_id)
            if state is None:
                raise RecognitionNotFound("no such session")
            if gate.active_lane_id is not None:
                target = state.runs.get(gate.active_lane_id)
                if target is None:
                    raise RecognitionNotFound("no such lane")
                if target.failed or target.closing:
                    raise RecognitionConflict("lane is failed or ending")
            runs = list(state.runs.values())
        with state.order_lock:
            state.active_lane_id = gate.active_lane_id
            for run in runs:
                run.set_gate_open(run.lane_id == gate.active_lane_id)

    # ---- nội bộ ----

    def _reserve(self, request: RecognitionBegin, key: tuple[str, int]) -> None:
        with self._lock:
            others = [sid for sid in self._sessions if sid != request.session_id]
            others += [sid for sid, _ in self._pending if sid != request.session_id]
            if others:
                raise RecognitionConflict("a recognition of another session is already active")
            state = self._sessions.get(request.session_id)
            if key in self._pending or (state is not None and request.lane_id in state.runs):
                raise RecognitionConflict("this lane already has a recognition")
            self._pending.add(key)

    def _check_packs(self, request: RecognitionBegin) -> None:
        vad, asr = request.vad_pack, request.asr_pack
        if vad.kind != KIND_VAD or vad.engine_type != ENGINE_SILERO_VAD:
            raise PackInvalid("vad_pack must be a vad pack of a supported engine_type")
        if asr.kind != KIND_ASR:
            raise PackInvalid("asr_pack must be an asr pack")
        if asr.engine_type not in SUPPORTED_ASR_ENGINES:
            raise PackInvalid("engine_type not supported by this engine")
        if asr.commit_mode not in (MODE_SEGMENT_REDECODE, MODE_FINAL_ONLY):
            raise PackInvalid("commit_mode not supported by this engine")
        if request.language not in asr.languages:
            raise PackInvalid("language is not offered by the asr pack")
        punct = request.punct_pack
        if punct is not None:
            if punct.kind != KIND_PUNCT or punct.engine_type != ENGINE_ONNX_TOKEN_CLASSIFIER:
                raise PackInvalid("punct_pack must be a punct pack of a supported engine_type")
            if request.language not in punct.languages:
                raise PackInvalid("language is not offered by the punct pack")
            layout = self._config.pack_file_layouts.get(punct.engine_type)
            if layout is None:
                raise PackInvalid("no file layout for engine_type")
            missing = missing_files(punct.files_dir, layout["required_files"])
            if missing:
                raise PackInvalid(f"missing file: {missing[0]}")
        for pack, engine_type in ((vad, vad.engine_type), (asr, asr.engine_type)):
            layout = self._config.pack_file_layouts.get(engine_type)
            if layout is None:
                raise PackInvalid("no file layout for engine_type")
            missing = missing_files(pack.files_dir, layout["required_files"])
            if missing:
                raise PackInvalid(f"missing file: {missing[0]}")

    def _new_vad(self, pack: PackRuntimeInfo, required_files: list[str]):
        """VAD giữ trạng thái luồng nên mỗi lần chạy có bộ riêng (trọng số Silero nhỏ); mô hình nhận dạng mới là phần dùng chung."""
        try:
            return self._vad_factory(pack, required_files, self._config)
        except PackInvalid:
            raise
        except Exception as exc:
            raise PackInvalid(f"cannot create vad: {type(exc).__name__}") from exc

    def _load_model(self, request: RecognitionBegin, required_files: list[str]):
        pack = request.asr_pack
        threads = request.tuning.asr_threads
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        with self._load_lock:
            if key in self._models:
                self._models.move_to_end(key)
                return key, self._models[key]
            started = self._clock.now()
            try:
                model = _GuardedModel(self._model_factory(pack, required_files, threads, self._config))
            except PackInvalid:
                raise
            except Exception as exc:
                raise PackInvalid(f"cannot load model: {type(exc).__name__}") from exc
            self._models[key] = model
            self._evict(key)
        self.log(request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
                 value_ms=(self._clock.now() - started) * MS_PER_SECOND)
        return key, model

    def _load_punct(self, request: RecognitionBegin):
        """Nạp (có bộ nhớ đệm) mô hình dấu câu: một bản dùng chung mọi làn, khóa theo gói và số luồng (recommended_threads của gói)."""
        pack = request.punct_pack
        threads = max(1, pack.recommended_threads)
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        with self._load_lock:
            if key in self._punct_models:
                self._punct_models.move_to_end(key)
                return self._punct_models[key]
            started = self._clock.now()
            required = self._config.pack_file_layouts[pack.engine_type]["required_files"]
            try:
                model = self._punct_factory(pack, required, threads, self._config)
            except PackInvalid:
                raise
            except Exception as exc:
                self.log(request.session_id, STAGE_PACK, "pack_load_failed", detail=f"{pack.pack_id}@{pack.version};{type(exc).__name__}")
                raise
            self._punct_models[key] = model
            while len(self._punct_models) > self._config.punct_model_cache_max:
                self._punct_models.popitem(last=False)
        self.log(request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
                 value_ms=(self._clock.now() - started) * MS_PER_SECOND)
        return model

    def _evict(self, keep) -> None:
        """Vượt trần thì bỏ bản cũ nhất KHÔNG có lần chạy nào đang giữ (bỏ bản đang dùng rồi nạp lại sẽ thành hai bản sao).
        "Đang giữ" gồm cả lần chạy đã end mà luồng nền còn sống (_lingering). Lựa chọn (E-014b): phiên sau CÓ THỂ dùng chung mô hình đó,
        vì mọi mô hình trong bộ nhớ đệm là _GuardedModel (giải mã tuần tự hóa bằng khóa riêng của mô hình), nên không có hai luồng giải mã đồng thời."""
        with self._lock:
            self._lingering = [run for run in self._lingering if run.is_alive()]
            in_use = {run.model_key for state in self._sessions.values() for run in state.runs.values()}
            in_use |= {run.model_key for run in self._lingering}
        for key in list(self._models):
            if len(self._models) <= self._config.model_cache_max:
                break
            if key not in in_use and key != keep:
                del self._models[key]

    def next_segment_id(self, session_id: str, lane_id: int) -> int:
        """Số thứ tự câu kế tiếp của phiên (từ 1): MỘT bộ đếm cho cả phiên, mọi làn (hợp đồng 2.0.0). Không có điểm giao tiếp nào để xin số từ ngoài."""
        with self._lock:
            value = self._own_ids.get(session_id, 0) + 1
            self._own_ids[session_id] = value
            return value

    def log(self, session_id: str, stage: str, event: str, **fields) -> None:
        try:
            self._event_log.emit(stage, event, session_id=session_id, **fields)
        except Exception as exc:
            self.warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def deliver(self, kind: str, sink, payload: dict) -> None:
        try:
            sink(payload)
        except Exception as exc:
            self.warn_once(kind, f"{kind} sink raised {type(exc).__name__}; further errors are silent")

    def warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)

    @property
    def config(self) -> RecognizeSpeechConfig:
        return self._config

    @property
    def clock(self):
        return self._clock

    @property
    def partial_sink(self):
        return self._partial_sink

    @property
    def final_sink(self):
        return self._final_sink

    @property
    def failure_sink(self):
        return self._failure_sink


class _Open:
    """Đoạn nói đang mở: vị trí đầu (mẫu cục bộ của lần chạy) và trạng thái chữ tạm."""

    def __init__(self, start: int, next_due: int):
        self.start = start
        self.next_due = next_due
        self.segment_id: int | None = None
        self.update_index = 0
        self.last_text: str | None = None


class _Run:
    """Một lần nhận dạng của một làn: hàng đợi, luồng nền, bộ đệm mẫu, VAD, đoạn đang mở.

    Mọi vị trí bên trong (buffer, VAD, _Open) là mẫu CỤC BỘ tính từ mẫu đầu tiên của lần chạy (hoặc từ lúc mở cổng lại);
    `self._origin` là vị trí mẫu trong dòng của phiên ứng với mẫu cục bộ 0. Mọi đầu ra đổi về stream_ms của phiên qua `_stream_ms`.
    """

    def __init__(self, service: RecognizeSpeechService, request: RecognitionBegin, model, model_key, vad, new_vad):
        self._svc = service
        self._cfg = service.config
        self._clock = service.clock
        self.session_id = request.session_id
        self.lane_id = request.lane_id
        self.model_key = model_key
        self._language = request.language
        self._needs_punctuation = request.asr_pack.needs_punctuation
        self._log_text = request.log_text
        self._tuning = request.tuning
        self._partials = request.tuning.partials_enabled and request.asr_pack.commit_mode == MODE_SEGMENT_REDECODE
        self._model = model
        self._vad = vad
        self._new_vad = new_vad
        self.queue: _RunQueue = _RunQueue(maxsize=self._cfg.audio_queue_max_chunks)
        self.failed = False
        self.closing = False
        self.gate_open = True  # chỉ luồng nền đổi sau khi chạy; giá trị đầu do init_gate đặt
        self._gate_requested = True
        self._buffer = SampleBuffer(self._cfg.ms_to_samples(self._cfg.audio_buffer_ms))
        self._origin: int | None = None
        self._open: _Open | None = None
        self._last_end_ms: int | None = None
        self._real_end: int | None = None  # chỉ khác None trong _settle: mẫu cục bộ cuối cùng của âm thanh THẬT (trước im lặng nội bộ)
        self._thread = threading.Thread(target=self._work, name=f"recognize-speech-{self.session_id}-{self.lane_id}", daemon=True)

    def init_gate(self, value: bool) -> None:
        self.gate_open = self._gate_requested = value

    def start(self) -> None:
        self._thread.start()

    def join(self, timeout_s: float) -> None:
        self._thread.join(timeout_s)
        if self._thread.is_alive():
            _warn("recognition thread did not stop within end_join_timeout_ms")

    def is_alive(self) -> bool:
        return self._thread.is_alive()

    def set_gate_open(self, value: bool) -> None:
        """Gọi dưới order_lock của phiên: mục cổng vào hàng đúng sau các khối đã vào hàng, trước các khối sau đó."""
        if value == self._gate_requested:
            return
        self._gate_requested = value
        self.queue.put_control(_Gate(value))

    # ---- luồng nền ----

    def _work(self) -> None:
        poll = self._cfg.queue_poll_ms / MS_PER_SECOND
        try:
            while True:
                try:
                    item = self.queue.get(timeout=poll)
                except queue.Empty:
                    if self.closing:
                        break
                    continue
                if isinstance(item, _Gate):
                    self._on_gate(item.open)
                else:
                    self._process(*item)
            self._flush()
        except Exception as exc:
            self._fail(exc)

    def _fail(self, exc: Exception) -> None:
        self.failed = True
        traceback.print_exc(file=sys.stderr)
        self._svc.deliver("failure", self._svc.failure_sink,
                          make_failure(self.session_id, type(exc).__name__, self._last_end_ms))

    def _stream_ms(self, local_samples: int) -> int:
        """Vị trí trong dòng của phiên (ms) của một mẫu cục bộ."""
        return self._cfg.samples_to_ms((self._origin or 0) + local_samples)

    def _on_gate(self, value: bool) -> None:
        if value == self.gate_open:
            return
        self.gate_open = value
        if not value:
            self._settle()

    def _settle(self) -> None:
        """Làn bị tạm dừng: chốt nốt đoạn đang dở bằng im lặng nội bộ (không rơi khối, không mở đoạn mới), rồi bắt đầu lại từ đầu.

        Sau đó VAD và bộ đệm là bản mới và gốc dòng được đặt lại ở khối đầu tiên sau khi mở cổng lại, nên quãng đã tạm dừng
        không bị đệm số 0 (cùng cơ chế với lần chạy bắt đầu giữa dòng).
        """
        if self._origin is not None:
            cfg = self._cfg
            self._real_end = self._buffer.total  # E-016: câu chốt trong lúc chốt nốt kết thúc ở âm thanh thật, không ở cuối quãng im lặng nội bộ
            budget = cfg.ms_to_samples(cfg.pause_settle_silence_ms)
            step = cfg.samples_per_chunk
            now = self._clock.now()
            fed = 0
            while (self._open is not None or self._vad.is_speech()) and fed < budget:
                self._feed(np.zeros(step, dtype=np.float32), now)
                fed += step
                self._advance(settling=True)
            if self._open is not None or self._vad.is_speech():
                self._flush()
            self._real_end = None
        self._open = None
        self._vad = self._new_vad()
        self._buffer = SampleBuffer(self._cfg.ms_to_samples(self._cfg.audio_buffer_ms))
        self._origin = None

    def _process(self, seq: int, stream_ms: int, pcm: bytes, arrival: float) -> None:
        if not self.gate_open:
            return
        cfg = self._cfg
        position = stream_ms * cfg.samples_per_ms
        if self._origin is None:
            # Lần chạy bắt đầu (hoặc mở cổng lại) giữa dòng: gốc riêng, không đệm số 0 cho quãng đã trôi qua.
            self._origin = position
        local = position - self._origin
        fed = self._buffer.total
        if local < fed:
            self._svc.warn_once("backwards_chunk", "chunk with seq going backwards or repeated was dropped")
            return
        if local > fed:
            self._feed(np.zeros(local - fed, dtype=np.float32), arrival)
        samples = np.frombuffer(pcm, dtype=PCM_DTYPE).astype(np.float32) / PCM_FULL_SCALE
        self._feed(samples, arrival)
        self._last_end_ms = self._stream_ms(self._buffer.total)
        self._advance()

    def _feed(self, samples: np.ndarray, arrival: float) -> None:
        self._buffer.append(samples, arrival)
        self._vad.accept(samples)

    def _advance(self, settling: bool = False) -> None:
        for start, end in self._vad.pop_completed():
            self._on_vad_complete(start, end)
        speaking = self._vad.is_speech()
        if self._open is None and speaking and not settling:
            start = self._vad.current_start()
            if start is None:
                start = max(self._buffer.total - self._cfg.samples_per_chunk, 0)
            self._open_segment(start)
        elif self._open is not None and not speaking:
            self._close_open(self._buffer.total)
        if self._open is not None:
            self._maybe_force_cut()
            if not settling:
                self._maybe_partial()

    def _flush(self) -> None:
        self._vad.flush()
        for start, end in self._vad.pop_completed():
            self._on_vad_complete(start, end)
        if self._open is not None:
            self._close_open(self._buffer.total)

    # ---- đoạn nói ----

    def _first_due(self, start: int) -> int:
        return start + self._cfg.ms_to_samples(self._tuning.partial_interval_min_ms)

    def _open_segment(self, start: int) -> _Open:
        self._open = _Open(start, self._first_due(start))
        self._svc.log(self.session_id, STAGE_VAD, "speech_start", stream_ms=self._stream_ms(start))
        return self._open

    def _on_vad_complete(self, start: int, end: int) -> None:
        if self._open is None:
            self._open_segment(start)
        self._close_open(end)

    def _close_open(self, end: int) -> None:
        segment = self._open
        end = max(end, segment.start)
        cfg = self._cfg
        self._svc.log(self.session_id, STAGE_VAD, "speech_end", stream_ms=self._stream_ms(end),
                      value_ms=float(cfg.samples_to_ms(end - segment.start)))
        self._commit(segment, end, forced=False)
        self._open = None

    def _maybe_force_cut(self) -> None:
        cfg = self._cfg
        segment = self._open
        total = self._buffer.total
        if total - segment.start <= cfg.ms_to_samples(cfg.max_segment_ms):
            return
        window_start = max(segment.start, total - cfg.ms_to_samples(cfg.forced_cut_search_ms))
        cut = find_cut_point(self._buffer.get(window_start, total), window_start, cfg.ms_to_samples(cfg.forced_cut_frame_ms))
        if cut <= segment.start:
            return
        self._svc.log(self.session_id, STAGE_VAD, "forced_cut", stream_ms=self._stream_ms(cut))
        self._commit(segment, cut, forced=True)
        self._open = _Open(cut, self._first_due(cut))

    # ---- chữ tạm (R7) ----

    def _maybe_partial(self) -> None:
        cfg = self._cfg
        segment = self._open
        total = self._buffer.total
        if not self._partials or total < segment.next_due:
            return
        if total - segment.start < cfg.ms_to_samples(cfg.min_decode_ms):
            return
        started = self._clock.now()
        raw = self._model.decode(self._buffer.get(segment.start, total))
        decode_s = self._clock.now() - started
        interval_ms = clamp(cfg.partial_interval_factor * decode_s * MS_PER_SECOND,
                            self._tuning.partial_interval_min_ms, self._tuning.partial_interval_max_ms)
        segment.next_due = total + cfg.ms_to_samples(interval_ms)
        text = normalize_text(raw, self._needs_punctuation, cfg.sentence_final_marks, close_sentence=False)
        if not text:
            return
        if segment.segment_id is None:
            segment.segment_id = self._allocate_segment_id()
        segment.update_index += 1
        previous = segment.last_text
        stable = stable_prefix_length(previous, text)
        start_ms = self._stream_ms(segment.start)
        self._svc.deliver("partial", self._svc.partial_sink, make_partial(
            self.session_id, self.lane_id, segment.segment_id, self._language, text, stable, start_ms, segment.update_index))
        self._svc.log(self.session_id, STAGE_ASR, "partial_emitted", segment_id=segment.segment_id, stream_ms=start_ms,
                      count=segment.update_index, value_ms=self._latency_ms(segment.start),
                      text=text if self._log_text else None)
        if previous:
            lost = len(previous) - common_prefix_length(previous, text)
            if lost > 0:
                self._svc.log(self.session_id, STAGE_COMMIT, "partial_revised", segment_id=segment.segment_id,
                              stream_ms=start_ms, count=lost)
        segment.last_text = text

    # ---- câu chốt (R8) ----

    def _commit(self, segment: _Open, end: int, *, forced: bool) -> None:
        cfg = self._cfg
        raw = ""
        started = self._clock.now()
        if end - segment.start >= cfg.ms_to_samples(cfg.min_decode_ms):
            raw = self._model.decode(self._buffer.get(segment.start, end))  # giải mã đúng đoạn VAD (cả im lặng cuối) như đường tự nhiên
        if self._real_end is not None:
            end = max(min(end, self._real_end), segment.start)  # chỉ vị trí báo ra bị kẹp
        decode_ms = (self._clock.now() - started) * MS_PER_SECOND
        text = normalize_text(raw, self._needs_punctuation, cfg.sentence_final_marks, close_sentence=True)
        if segment.segment_id is None:
            if not text:
                return
            segment.segment_id = self._allocate_segment_id()
        start_ms, end_ms = self._stream_ms(segment.start), self._stream_ms(end)
        self._svc.deliver("final", self._svc.final_sink, make_final(
            self.session_id, self.lane_id, segment.segment_id, self._language, text, start_ms, end_ms, forced))
        self._svc.log(self.session_id, STAGE_ASR, "final_emitted", segment_id=segment.segment_id, stream_ms=end_ms,
                      value_ms=self._latency_ms(min(end, self._buffer.total - 1)),
                      detail=f"decode_ms={decode_ms:.1f};lane={self.lane_id}",
                      text=text if self._log_text else None)

    def _allocate_segment_id(self) -> int:
        return self._svc.next_segment_id(self.session_id, self.lane_id)

    def _latency_ms(self, position: int) -> float | None:
        arrival = self._buffer.arrival_of(position)
        if arrival is None:
            return None
        return max((self._clock.now() - arrival) * MS_PER_SECOND, 0.0)
