# ===WCA-CHECKPOINT-START===
# workflow: translate_text
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: translate_text-EXP-001
#     content: >
#       Tiền tố nguồn ghép theo ngôn ngữ của CHẶNG (hop_direction), không theo phiên: chặng hai của đường trung gian có tiền tố
#       khác chặng một. Chuỗi token đưa vào mô hình luôn kết thúc bằng end_of_sequence (configs.toml); Services ghép, adapter chỉ
#       mã hóa/dịch/giải mã nên test thấy được token cuối. Bản dịch bị cắt tối đa max_prefix_strips tiền tố đầu khớp mẫu của gói.
#   - id: translate_text-EXP-002
#     content: >
#       Mẫu ký hiệu giữ chỗ chọn bằng thực nghiệm (Việc 4): TERM{n} giữ nguyên 30/30 câu ở cả hai chiều; mẫu có ký tự riêng như
#       #{n}# bị mô hình chèn khoảng trắng (0/30); [{n}] mất 25/30 một chiều vì mô hình hiểu là chữ số. Kiểm "đúng một lần" bằng
#       regex lấy số thứ tự của mọi ký hiệu tìm thấy (nhân đôi, thiếu, số lạ, đổi hoa/thường, tách rời đều là hỏng); hỏng thì
#       dịch lại câu gốc không che và ghi placeholder_broken.
#   - id: translate_text-EXP-003
#     content: >
#       Khớp thuật ngữ không dùng str.replace: gấp casefold từng ký tự kèm bản đồ chỉ số ký tự gốc (casefold đổi độ dài, ví dụ
#       eszett thành hai chữ s), chỉ nhận khớp bắt đầu và kết thúc đúng biên ký tự gốc, ký tự liền trước/sau không được là chữ/số
#       Unicode, thuật ngữ dài trước, không chồng lấn; câu được chuẩn hóa NFC trước khi khớp (chỉ khi có khớp thì câu mới bị đổi).
#   - id: translate_text-EXP-004
#     content: >
#       Bộ thuật ngữ được chụp một lần ở begin_translation (glossary_lookup gọi đúng một lần cho mỗi bộ cần): lưu bộ mới giữa phiên
#       không ảnh hưởng phiên đang chạy. Đường trung gian chỉ dùng bộ người dùng của chiều tổng; bộ mặc định của hai gói không dùng.
#       glossary_lookup là hàm do Main trao (workflow không import manage_glossary); nhãn khác 200 hoặc ngoại lệ coi như rỗng.
#   - id: translate_text-EXP-005
#     content: >
#       sentencepiece 0.2.2 trên Windows không mở được đường dẫn không ASCII: Ct2Translator.load đọc tệp .model bằng Python
#       (open rb) rồi SentencePieceProcessor(model_proto=bytes); lỗi đọc hoặc nội dung hỏng là PackInvalid không kèm đường dẫn.
#       CTranslate2 và sherpa-onnx nạp được thư mục có dấu (kiểm e2e E-009f). Không chép mô hình sang thư mục tạm ASCII.
#
#   - id: translate_text-EXP-006
#     content: >
#       Một câu của một làn dịch sang mọi đích (translation_target). Kết quả từng chặng dùng chung trong MỘT lần translate_sentence theo khóa (mô hình, chiều, chuỗi vào chặng):
#       đích đi qua tiếng Anh dịch ra tiếng Anh đúng một lần nếu chuỗi vào giống nhau; nếu một đích che thuật ngữ còn đích kia không thì chuỗi vào khác nhau và KHÔNG dùng chung
#       (đúng hơn là nhanh hơn). Không giữ bộ nhớ giữa các câu.
#   - id: translate_text-EXP-007
#     content: >
#       _lock chỉ bảo vệ bảng lần chạy và không bao giờ được giữ khi nạp mô hình hay khi dịch (nạp làn hai ở nền không được chặn làn một đang dịch). Khóa dịch theo MÔ HÌNH
#       (translate_model_lock = "per_model", mặc định an toàn vì G0 chưa đo an toàn luồng CTranslate2): hai làn khác mô hình dịch song song, cùng mô hình thì tuần tự.
#       "none" chỉ bật sau G0 đạt. Bộ nhớ đệm không bỏ bản mô hình đang có lần chạy giữ (kẻo hai bản sao, hai khóa).
#
#   - id: translate_text-EXP-008
#     content: >
#       E-020 hậu xử lý. Thứ tự trong _render: dịch (mỗi chặng: dịch -> cắt tiền tố) -> khôi phục thuật ngữ -> detokenise theo luật của
#       MÃ NGÔN NGỮ ĐÍCH (configs.toml [[detokenise_rules.<mã>]], dữ liệu, không có tên ngôn ngữ trong code; mã lạ = không luật) -> viết hoa
#       chữ đầu nếu nguồn mở đầu hoa mà bản dịch mở đầu thường -> kiểm "chưa dịch" (chuẩn hóa casefold/khoảng trắng/dấu câu hai đầu bằng nguồn
#       và nguồn >= retry_min_words từ) -> thử lại ĐÚNG MỘT lần với retry_beam_size qua cùng _render; giữ kết quả thử lại nếu khác, nếu không
#       giữ bản đầu. translate_ms bao cả hai lần. beam_size chỉ truyền cho mô hình ở lần thử lại (đường thường gọi translate_tokens(tokens)).
#       Giới hạn đã biết của luật tiếng Anh của bảng: "(\w) - (\w)" cũng nối cả dấu gạch ngăn ý ("wait - what" -> "wait-what"); "(\d): (\d{2})" cũng đổi
#       "Note 2: 30 items". Chấp nhận theo plan 030; chưa có số đo tác động trên bộ thật (chưa kiểm).
#
#   - id: translate_text-EXP-009
#     content: >
#       E-023 (hợp đồng 2.3.0). Đường hai chặng (_render_chain/_run_chain): bộ người dùng (chiều tổng) che trước chặng đầu, đánh số 1..U, trả sau chặng cuối;
#       bộ mặc định của gói từng chặng (theo hop_direction của chặng đó, _Target.hop_terms) đánh số tiếp từ U+1, che trước chặng đó và trả NGAY sau chặng đó
#       (chặng sau thấy thuật ngữ đã trả như chữ thường). Ký hiệu người dùng đi nguyên qua cả hai chặng. Hỏng ký hiệu bộ mặc định của một chặng: chỉ chặng đó
#       dịch lại không che bộ mặc định (giữ ký hiệu người dùng), ghi placeholder_broken. Hỏng ký hiệu người dùng sau chặng cuối: chạy lại cả chuỗi không che bộ
#       người dùng (bộ mặc định từng chặng vẫn áp). Người dùng thắng bộ mặc định chặng đầu: bộ người dùng che trước nên khớp nguồn trùng không bao giờ lọt tới bộ
#       mặc định; _chain_defaults còn lọc nguồn trùng cho rõ ràng (phép cắn "bộ mặc định thắng" phải đảo thứ tự che mới đỏ). Đường một chặng không đổi.
#       glossary_enabled false: hop_terms rỗng cho từng chặng (phải là ((),)*số chặng, không phải () vì zip sẽ bỏ qua mọi chặng).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test không cần mô hình của translate_text và test hợp đồng xanh, ổn định qua ba lần chạy liên tiếp.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\translate_text engine\tests\manage_glossary
#       engine\tests\contract\test_translate_text_contract.py engine\tests\contract\test_manage_glossary_contract.py -q
#     result: >
#       Xem báo cáo cuối phiên E-005 (186 passed, 6 skipped x3; 6 test mô hình thật bị bỏ qua khi thiếu LT_PACKS_DIR), 23/10/2026.
#     recorded_at: 2026-10-23T15:25:00+07:00
#   - claim: >
#       Với gói dịch thật (kiểu ct2_seq2seq, CTranslate2 4.8.3 int8, sentencepiece 0.2.2, numpy 1.26.4, Windows 11, CPU): dịch 5 câu mỗi chiều
#       không rỗng, không còn tiền tố, hai lần chạy cho cùng kết quả; thuật ngữ người dùng xuất hiện đúng; hai chặng cùng một gói
#       chỉ nạp mô hình một lần.
#     how: >
#       $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; engine\.venv\Scripts\python -m pytest
#       engine\tests\translate_text\test_translate_text_real_models.py -m models -q -s
#     result: >
#       6 passed trong 8,08 s (bản dịch 5 câu mỗi chiều trong báo cáo cuối phiên). Trung vị 142 ms mỗi câu (một chặng, 10 câu,
#       2 luồng, không giới hạn nhân, máy phát triển; số tham khảo).
#     recorded_at: 2026-10-23T15:25:00+07:00
#   - claim: >
#       Bảng Việc 4 (số câu giữ nguyên mọi ký hiệu đúng một lần / 30, hai chiều vi->en và en->vi): TERM{n} 30/30 và 30/30;
#       <T{n}> 29/30 và 29/30; [{n}] 29/30 và 25/30; #{n}# 0/30 và 0/30.
#     how: >
#       engine\.venv\Scripts\python engine\tests\translate_text\placeholder_experiment.py <thư mục gói dịch đã giải nén>
#       (câu do agent viết: engine\tests\translate_text\placeholder_sentences.json, không lấy từ D-1).
#     result: >
#       Như bảng trên; mẫu chọn TERM{n} (configs.toml placeholder_template). Đây là số để chọn thiết kế, không phải chất lượng dịch.
#     recorded_at: 2026-10-23T15:12:00+07:00
#   - claim: >
#       Bảy phép cắn của plan đều bị test bắt.
#     how: >
#       Sửa tạm một đoạn trong workflow, chạy các test của làn, khôi phục tệp (kịch bản trong thư mục scratchpad của phiên).
#     result: >
#       M1 tiền tố theo chặng đầu thay vì từng chặng: đỏ; M2 bỏ end_of_sequence: đỏ; M3 khớp không xét trọn từ: đỏ; M4 kiểm "có mặt"
#       thay vì "đúng một lần": đỏ; M5 ghi tệp thuật ngữ không nguyên tử: đỏ (3 test); M6 bộ mặc định thắng bộ người dùng: đỏ;
#       M7 ghi text khi log_text=false: đỏ. Sau khôi phục xanh.
#     recorded_at: 2026-10-23T15:22:00+07:00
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
#   - claim: >
#       E-023: hai chặng áp bộ mặc định theo chặng, ba làn theo max_lanes 3; mô hình giả, chưa chạy gói thật ba làn.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\translate_text engine\tests\translate_live engine\tests\contract -q (x3)
#     result: >
#       639 passed, 8 skipped, ba lần như nhau. Phép cắn: bỏ áp theo chặng 7 đỏ; max_lanes 2 là 6 đỏ; bộ mặc định thắng người dùng (đảo thứ tự) 3 đỏ.
#     recorded_at: 2026-11-17T12:00:00+07:00
#
#   - claim: >
#       E-026: lỗi nạp mô hình (không phải PackInvalid) ghi pack.pack_load_failed, không còn pack_rejected.
#     how: >
#       tests\translate_text\test_translate_text_load_errors.py (sửa theo tên sự kiện mới); phép cắn: đổi lại tên pack_rejected làm test đỏ.
#     result: >
#       sáu thư mục (manage_packs, translate_text, recognize_speech, translate_live, contract, main) với LT_PACKS_DIR=E:\LiveTranslate_models\packs_v5
#       và LT_MODELS_DIR=E:\LiveTranslate_models: 1174 passed, 8 skipped, 0 failed, ba lần liên tiếp (47:25, 16:57, 17:45), 22/11/2026; log
#       results/engine/e026_pytest_20261122_090424.log
#     recorded_at: 2026-11-22T12:00:00+07:00
#
# NOTES:
#   - content: >
#       T1-T8 của plan hiện thực nguyên văn. Điểm chọn thêm: (a) hops dài hơn 2 hoặc rỗng hoặc không nối nhau là ValueError ở
#       Routers (hình dạng đầu vào); (b) ct2_options.json, tệp thiếu, chiều không thuộc gói, bộ thuật ngữ mặc định sai hình dạng
#       hoặc đường dẫn thoát khỏi thư mục gói đều là 422 ở begin; (c) TranslateTextRouter nhận glossary_lookup làm đối số thứ ba và
#       model_factory, clock làm đối số từ khóa; chữ ký factory: model_factory(pack, required_files, threads, config); (d) lỗi ghi
#       nhật ký bị bắt, cảnh báo stderr một lần; (e) câu rỗng sau bỏ khoảng trắng trả text rỗng, không ghi nhật ký; (f) kiểm ký hiệu
#       chỉ chạy khi có ít nhất một thuật ngữ khớp; (g) bên trong end_of_sequence và đặt tên vai trò tệp (source, target,
#       ct2_options) nhận biết theo phần tên tệp trong pack_file_layouts, không ghi cứng tên tệp.
#     written_at: 2026-10-23
#   - content: >
#       Cần từ làn khác (E-006, Main): ráp TranslateTextRouter(TranslateTextConfig.from_values(pack_file_layouts, read_workflow_configs()),
#       event_log, ManageGlossaryRouter.get_glossary_local); translate_live gọi begin_translation/translate_sentence/end_translation
#       đồng bộ, chuyển 500 thành notice translation_failed; session_id của hai Router phải trùng phiên của event_log.
#     written_at: 2026-10-23
#   - content: >
#       Cần từ Orchestrator: (1) mô tả hợp đồng của translate_text nói "tự chuyển sang gói dự phòng khi quá chậm" nhưng
#       translation_begin không mang gói dự phòng; chưa làm, xử lý cùng E-008 nếu cần mở rộng hợp đồng; (2) user_settings.glossary_enabled
#       không tới được translate_text theo hợp đồng hiện tại: phiên này luôn áp dụng bộ thuật ngữ; (3) CTranslate2 cần
#       shared_vocabulary.json (hoặc cặp source/target vocabulary) trong thư mục gói, nhưng pack_file_layouts.ct2_seq2seq.required_files
#       không liệt kê: đã thử nạp gói bỏ shared_vocabulary.json thì lỗi "Cannot load the target vocabulary from the model directory";
#       workflow trả 422 an toàn, nhưng manage_packs sẽ không bắt thiếu tệp này lúc nhập gói.
#     written_at: 2026-10-23
#   - content: >
#       E-009b A4: TranslateTextService/Router nhận settings_lookup (ManageSettingsRouter.get_settings_local do Main trao), gọi MỘT
#       lần ở begin: glossary_enabled false -> terms rỗng (không gọi glossary_lookup, không đọc bộ mặc định của gói); nhãn khác 200,
#       ngoại lệ, giá trị không phải bool -> coi như true, một dòng stderr không chữ. Thay ghi chú cũ (2) 'glossary_enabled không tới
#       được translate_text'. Hiệu chuẩn cũng theo cờ vì đi qua begin_translation. Harness test có glossary_enabled/settings_lookup.
#     written_at: 2026-10-27
#   - content: >
#       E-014a-code. Cách bật không khóa: sửa engine/workflows/translate_text/configs.toml thành translate_model_lock = "none" SAU KHI Cổng G0 (plan 021g) đạt; giá trị khác hai
#       giá trị hợp lệ là ValueError lúc dựng cấu hình. begin_translation: targets rỗng, đích trùng target_lang, nguồn khác nhau giữa các đích, chặng cuối không tới target_lang,
#       lane_id < 1 đều là ValueError ở Routers. glossary_enabled vẫn đọc đúng một lần mỗi begin_translation (mỗi làn một lần). Log translate_done: mỗi đích một sự kiện.
#     written_at: 2026-11-04
#   - content: >
#       E-026 (hợp đồng 2.6.0): _create_model ghi pack_load_failed với detail "<pack_id>@<version>;<tên lỗi>" lúc E-026 (SAU ĐÓ làm rõ 22/11: '<pack_id>@<version>;attempt=<n>/<m>;<Loại lỗi>: <thông điệp>' cắt ở load_detail_max_chars, đúng mã hiện tại ở _create_model; câu trong ngoặc kế tiếp là bản nháp cũ;
#       hợp đồng không nêu định dạng, lấy theo bản nháp results/engine/e025_design.md). Test cũ kiểm "attempt=1/2" và chuỗi lỗi đã đổi theo thay đổi
#       tên sự kiện của hợp đồng. PACK_KINDS và ENGINE_TYPES của entities thêm punct và onnx_token_classifier để khớp test hợp đồng enum.
#     written_at: 2026-11-22
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): hai đường dẫn test trong EVIDENCE sửa (mất ký tự dấu tab); detail của pack_load_failed khớp mã hiện tại.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import contextlib
import sys
import threading
from collections import OrderedDict
from dataclasses import dataclass

from .adapters import ROLE_CT2_OPTIONS, missing_files, read_json_in_pack, role_file
from .entities import (
    ENGINE_CT2_SEQ2SEQ,
    KIND_MT,
    MODEL_LOCK_NONE,
    Ct2Options,
    Direction,
    PackInvalid,
    PackRuntimeInfo,
    RouteHop,
    TranslateTextConfig,
    TranslationBegin,
    TranslationConflict,
    TranslationNotFound,
    TranslationRequest,
    TranslationTarget,
    capitalise_like_source,
    compile_detokenise_rules,
    count_broken_in_range,
    count_broken_placeholders,
    detokenise,
    expand_template,
    is_untranslated,
    make_translated_segment,
    mask_terms,
    merge_terms,
    parse_ct2_options,
    parse_glossary_entries,
    parse_pack_glossary,
    placeholder_regex,
    restore_terms,
    split_long,
    strip_output_prefix,
)

STAGE_PACK = "pack"
STAGE_MT = "mt"
MS_PER_SECOND = 1000.0
LABEL_OK = 200


def _warn(message: str) -> None:
    print(f"translate_text: {message}", file=sys.stderr)


@dataclass(frozen=True)
class _Hop:
    direction: Direction
    model: object
    model_key: tuple
    source_prefix: str
    strip_prefixes: tuple


@dataclass(frozen=True)
class _Target:
    target_lang: str
    hops: tuple
    terms: tuple
    hop_terms: tuple = ()  # chỉ ở đường hai chặng: bộ mặc định của gói từng chặng (một tuple thuật ngữ mỗi chặng); đường một chặng để rỗng


@dataclass
class _Run:
    session_id: str
    lane_id: int
    targets: tuple
    log_text: bool


class TranslateTextService:
    def __init__(self, config: TranslateTextConfig, event_log, glossary_lookup, settings_lookup, model_factory, clock):
        self._config = config
        self._event_log = event_log
        self._glossary_lookup = glossary_lookup
        self._settings_lookup = settings_lookup
        self._model_factory = model_factory
        self._clock = clock
        self._placeholder_re = placeholder_regex(config.placeholder_template)
        self._detokenise_rules = compile_detokenise_rules(config.detokenise_rules, config.language_code_pattern)
        # _lock chỉ bảo vệ bảng lần chạy và được giữ rất ngắn: KHÔNG giữ khi nạp mô hình hay khi dịch, nên làn này dịch/nạp không chặn làn kia.
        self._lock = threading.Lock()
        self._load_lock = threading.Lock()
        self._runs: dict[tuple[str, int], _Run] = {}
        self._pending: set[tuple[str, int]] = set()
        self._models: OrderedDict = OrderedDict()
        self._model_locks: dict[tuple, threading.Lock] = {}
        self._warned: set[str] = set()

    # ---- ba điểm giao tiếp ----

    def begin(self, request: TranslationBegin) -> None:
        key = (request.session_id, request.lane_id)
        self._reserve(request, key)
        try:
            glossary_enabled = self._glossary_enabled()
            targets = tuple(self._prepare_target(request, target, glossary_enabled) for target in request.targets)
            with self._lock:
                self._runs[key] = _Run(request.session_id, request.lane_id, targets, request.log_text)
                self._pending.discard(key)
        except BaseException:
            with self._lock:
                self._pending.discard(key)
            raise

    def translate(self, request: TranslationRequest) -> list[dict]:
        with self._lock:
            run = self._runs.get((request.session_id, request.lane_id))
        if run is None:
            raise TranslationConflict("no such active translation")
        text = request.text.strip()
        if not text:
            return [make_translated_segment(run.session_id, run.lane_id, request.segment_id, t.target_lang, "") for t in run.targets]
        # Kết quả của từng chặng dùng chung giữa các đích của CÙNG MỘT câu: khóa là (mô hình, chiều, chuỗi vào chặng).
        # Đường qua tiếng Anh (vi -> en -> xx) nhờ vậy dịch ra tiếng Anh đúng một lần cho mọi đích có cùng chuỗi vào.
        shared: dict = {}
        return [self._translate_target(run, target, request, text, shared) for target in run.targets]

    def end(self, session_id: str, lane_id: int) -> None:
        with self._lock:
            if (session_id, lane_id) not in self._runs:
                raise TranslationNotFound("no such active translation")
            del self._runs[(session_id, lane_id)]

    # ---- dịch một đích ----

    def _translate_target(self, run: _Run, target: _Target, request: TranslationRequest, text: str, shared: dict) -> dict:
        started = self._clock.now()
        output = self._render(run, target, request, text, shared, None)
        if is_untranslated(text, output, self._config.retry_min_words):
            retried = self._render(run, target, request, text, shared, self._config.retry_beam_size)
            if retried != output:
                output = retried
        self._event(
            run.session_id, STAGE_MT, "translate_done", segment_id=request.segment_id,
            value_ms=(self._clock.now() - started) * MS_PER_SECOND, count=len(target.hops),
            text=output if run.log_text else None,
        )
        return make_translated_segment(run.session_id, run.lane_id, request.segment_id, target.target_lang, output)

    def _render(self, run: _Run, target: _Target, request: TranslationRequest, text: str, shared: dict, beam_size) -> str:
        """Dịch -> (cắt tiền tố, trong từng chặng) -> khôi phục thuật ngữ -> ghép lại theo luật ngôn ngữ đích -> viết hoa đầu câu."""
        if len(target.hops) > 1:
            return self._render_chain(run, target, request, text, shared, beam_size)
        masked = mask_terms(text, target.terms, self._config.placeholder_template)
        output = self._translate_hops(target.hops, masked.text, shared, beam_size)
        if masked.targets:
            broken = count_broken_placeholders(output, len(masked.targets), self._placeholder_re)
            if broken:
                self._event(run.session_id, STAGE_MT, "placeholder_broken", segment_id=request.segment_id, count=broken)
                output = self._translate_hops(target.hops, text, shared, beam_size)
            else:
                output = restore_terms(output, masked.targets, self._placeholder_re)
        output = detokenise(output, self._detokenise_rules.get(target.target_lang, ()))
        return capitalise_like_source(text, output)

    def _render_chain(self, run: _Run, target: _Target, request: TranslationRequest, text: str, shared: dict, beam_size) -> str:
        """Đường hai chặng (2.3.0): bộ người dùng che trước chặng đầu và trả sau chặng cuối; bộ mặc định của gói che và trả ngay trong từng chặng."""
        output = self._run_chain(run, target, request, text, shared, beam_size, target.terms)
        if output is None:  # ký hiệu của bộ người dùng hỏng: dịch lại không che bộ người dùng (bộ mặc định từng chặng vẫn áp)
            output = self._run_chain(run, target, request, text, shared, beam_size, ())
        output = detokenise(output, self._detokenise_rules.get(target.target_lang, ()))
        return capitalise_like_source(text, output)

    def _run_chain(self, run: _Run, target: _Target, request: TranslationRequest, text: str, shared: dict, beam_size, user_terms: tuple):
        regex = self._placeholder_re
        template = self._config.placeholder_template
        user = mask_terms(text, user_terms, template)
        user_count = len(user.targets)
        current = user.text
        start = user_count + 1
        for hop, defaults in zip(target.hops, target.hop_terms):
            masked = mask_terms(current, defaults, template, start)
            output = self._translate_hops((hop,), masked.text, shared, beam_size)
            if masked.targets:
                numbers = range(start, start + len(masked.targets))
                if count_broken_in_range(output, numbers, regex):
                    self._event(run.session_id, STAGE_MT, "placeholder_broken", segment_id=request.segment_id,
                                count=count_broken_in_range(output, numbers, regex))
                    output = self._translate_hops((hop,), current, shared, beam_size)
                else:
                    output = restore_terms(output, masked.targets, regex, start)
            current = output
        if user.targets:
            broken = count_broken_in_range(current, range(1, user_count + 1), regex, known=range(1, user_count + 1))
            if broken:
                self._event(run.session_id, STAGE_MT, "placeholder_broken", segment_id=request.segment_id, count=broken)
                return None
            current = restore_terms(current, user.targets, regex)
        return current

    # ---- chuẩn bị đích và chặng (T1, T2) ----

    def _reserve(self, request: TranslationBegin, key: tuple[str, int]) -> None:
        with self._lock:
            others = {sid for sid, _ in self._runs if sid != request.session_id}
            others |= {sid for sid, _ in self._pending if sid != request.session_id}
            if others:
                raise TranslationConflict("a translation of another session is already active")
            if key in self._runs or key in self._pending:
                raise TranslationConflict("this lane already has a translation")
            self._pending.add(key)

    def _prepare_target(self, request: TranslationBegin, target: TranslationTarget, glossary_enabled: bool) -> _Target:
        hops = tuple(self._prepare_hop(request, hop) for hop in target.hops)
        terms = self._applicable_terms(target.hops) if glossary_enabled else ()
        hop_terms = ((),) * len(target.hops)
        if glossary_enabled and len(target.hops) > 1:
            hop_terms = self._chain_defaults(target.hops, terms)
        return _Target(target.target_lang, hops, terms, hop_terms)

    def _prepare_hop(self, request: TranslationBegin, hop: RouteHop) -> _Hop:
        pack = hop.pack
        if pack.kind != KIND_MT or pack.engine_type != ENGINE_CT2_SEQ2SEQ:
            raise PackInvalid("pack is not a ct2_seq2seq translation pack")
        if hop.hop_direction not in pack.directions:
            raise PackInvalid("pack does not translate this direction")
        required = self._config.pack_file_layouts[ENGINE_CT2_SEQ2SEQ]["required_files"]
        lacking = missing_files(pack.files_dir, required)
        if lacking:
            raise PackInvalid(f"pack is missing files: {', '.join(lacking)}")
        options = self._read_options(pack, required)
        model_key, model = self._load_model(request, pack, required)
        source, target = hop.hop_direction.source_lang, hop.hop_direction.target_lang
        return _Hop(
            direction=hop.hop_direction,
            model=model,
            model_key=model_key,
            source_prefix=expand_template(options.source_prefix_template, source, target),
            strip_prefixes=tuple(expand_template(t, source, target) for t in options.strip_output_prefix_templates),
        )

    def _read_options(self, pack: PackRuntimeInfo, required: list[str]) -> Ct2Options:
        return parse_ct2_options(read_json_in_pack(pack.files_dir, role_file(required, ROLE_CT2_OPTIONS)))

    def _load_model(self, request: TranslationBegin, pack: PackRuntimeInfo, required: list[str]):
        threads = max(1, request.tuning.mt_threads)
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        with self._load_lock:
            if key in self._models:
                self._models.move_to_end(key)
                return key, self._models[key]
            started = self._clock.now()
            model = self._create_model(request, pack, required, threads)
            self._models[key] = model
            self._model_locks.setdefault(key, threading.Lock())
            self._evict(key)
        self._event(
            request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
            value_ms=(self._clock.now() - started) * MS_PER_SECOND,
        )
        return key, model

    def _create_model(self, request: TranslationBegin, pack: PackRuntimeInfo, required: list[str], threads: int):
        """Chỉ PackInvalid (lỗi toàn vẹn gói đã biết) là 422. Lỗi khác: thử lại có giới hạn, hết lượt thì đi thẳng ra (500 ERR_INTERNAL)."""
        attempts = self._config.model_load_retries + 1
        for attempt in range(1, attempts + 1):
            try:
                return self._model_factory(pack, required, threads, self._config)
            except PackInvalid:
                raise
            except Exception as exc:
                # 2.6.0 (làm rõ 22/11): detail = '<pack_id>@<version>;attempt=<n>/<m>;<Loại lỗi>: <thông điệp>', cắt ở load_detail_max_chars.
                detail = f"{pack.pack_id}@{pack.version};attempt={attempt}/{attempts};{type(exc).__name__}: {exc}"
                self._event(request.session_id, STAGE_PACK, "pack_load_failed", detail=detail[: self._config.load_detail_max_chars])
                if attempt == attempts:
                    raise

    def _evict(self, keep: tuple) -> None:
        """Vượt trần thì bỏ bản cũ nhất KHÔNG có lần chạy nào đang giữ (bỏ bản đang dùng rồi nạp lại sẽ thành hai bản sao, hai khóa)."""
        with self._lock:
            in_use = {hop.model_key for run in self._runs.values() for target in run.targets for hop in target.hops}
        for key in list(self._models):
            if len(self._models) <= self._config.model_cache_max:
                break
            if key not in in_use and key != keep:
                del self._models[key]
                self._model_locks.pop(key, None)

    # ---- thuật ngữ (T5) ----

    def _glossary_enabled(self) -> bool:
        """user_settings.glossary_enabled, đọc đúng một lần mỗi begin_translation. Lỗi/nhãn khác 200/giá trị lạ -> true (mặc định)."""
        try:
            label, settings = self._settings_lookup()
        except Exception as exc:
            self._warn_once("settings", f"settings lookup raised {type(exc).__name__}; glossary stays enabled")
            return True
        enabled = settings.get("glossary_enabled") if label == LABEL_OK and isinstance(settings, dict) else None
        if not isinstance(enabled, bool):
            self._warn_once("settings", f"settings lookup returned {label} without glossary_enabled; glossary stays enabled")
            return True
        return enabled

    def _applicable_terms(self, hops: tuple) -> tuple:
        if len(hops) == 1:
            direction = hops[0].hop_direction
            defaults = self._pack_defaults(hops[0])
            return merge_terms(defaults, self._user_terms(direction))
        total = Direction(hops[0].hop_direction.source_lang, hops[-1].hop_direction.target_lang)
        return merge_terms((), self._user_terms(total))

    def _chain_defaults(self, hops: tuple, user_terms: tuple) -> tuple:
        """Bộ mặc định của gói từng chặng theo hop_direction của chặng. Chặng đầu bỏ thuật ngữ trùng nguồn với bộ người dùng (người dùng thắng)."""
        user_sources = {source.casefold() for source, _ in user_terms}
        per_hop = [self._pack_defaults(hop) for hop in hops]
        per_hop[0] = tuple(pair for pair in per_hop[0] if pair[0].casefold() not in user_sources)
        return tuple(per_hop)

    def _pack_defaults(self, hop: RouteHop) -> tuple:
        if hop.pack.glossary_file is None:
            return ()
        return parse_pack_glossary(read_json_in_pack(hop.pack.files_dir, hop.pack.glossary_file), hop.hop_direction)

    def _user_terms(self, direction: Direction) -> tuple:
        query = {"source_lang": direction.source_lang, "target_lang": direction.target_lang}
        try:
            label, table = self._glossary_lookup(query)
        except Exception as exc:
            self._warn_once("glossary", f"glossary lookup raised {type(exc).__name__}; user glossary ignored")
            return ()
        if label != LABEL_OK:
            self._warn_once("glossary", f"glossary lookup returned {label}; user glossary ignored")
            return ()
        return parse_glossary_entries(table)

    # ---- dịch (T3) ----

    def _translate_hops(self, hops: tuple, text: str, shared: dict, beam_size=None) -> str:
        for hop in hops:
            memo_key = (hop.model_key, hop.direction, text, beam_size)
            if memo_key not in shared:
                shared[memo_key] = self._translate_hop(hop, text, beam_size)
            text = shared[memo_key]
        return text

    def _translate_hop(self, hop: _Hop, text: str, beam_size=None) -> str:
        parts = split_long(text, lambda piece: len(hop.model.encode(piece)), self._config.max_input_tokens)
        return " ".join(self._translate_piece(hop, part, beam_size) for part in parts)

    def _model_guard(self, hop: _Hop):
        """Khóa theo mô hình (mặc định) hoặc không khóa. Hai đích/làn khác mô hình không chặn nhau; cùng mô hình thì tuần tự."""
        if self._config.translate_model_lock == MODEL_LOCK_NONE:
            return contextlib.nullcontext()
        return self._model_locks.setdefault(hop.model_key, threading.Lock())

    def _translate_piece(self, hop: _Hop, text: str, beam_size=None) -> str:
        tokens = hop.model.encode(hop.source_prefix + text) + [self._config.end_of_sequence]
        # Đường thường không truyền beam_size (mô hình dùng beam_size cấu hình); chỉ lần thử lại truyền retry_beam_size.
        extra = {} if beam_size is None else {"beam_size": beam_size}
        with self._model_guard(hop):
            output = hop.model.decode(hop.model.translate_tokens(tokens, **extra))
        return strip_output_prefix(output, hop.strip_prefixes, self._config.max_prefix_strips)

    # ---- nhật ký ----

    def _event(self, session_id: str, stage: str, event: str, **fields) -> None:
        try:
            self._event_log.emit(stage, event, session_id=session_id, **fields)
        except Exception as exc:
            self._warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def _warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)
