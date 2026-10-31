# ===WCA-CHECKPOINT-START===
# workflow: translate_text
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-31#015
# last_updated_at: 2026-10-31T12:00:00+07:00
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
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys
import threading
from collections import OrderedDict
from dataclasses import dataclass

from .adapters import ROLE_CT2_OPTIONS, missing_files, read_json_in_pack, role_file
from .entities import (
    ENGINE_CT2_SEQ2SEQ,
    KIND_MT,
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
    count_broken_placeholders,
    expand_template,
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
    source_prefix: str
    strip_prefixes: tuple


@dataclass
class _Run:
    session_id: str
    hops: tuple
    log_text: bool
    terms: tuple


class TranslateTextService:
    def __init__(self, config: TranslateTextConfig, event_log, glossary_lookup, settings_lookup, model_factory, clock):
        self._config = config
        self._event_log = event_log
        self._glossary_lookup = glossary_lookup
        self._settings_lookup = settings_lookup
        self._model_factory = model_factory
        self._clock = clock
        self._placeholder_re = placeholder_regex(config.placeholder_template)
        self._lock = threading.Lock()
        self._run: _Run | None = None
        self._models: OrderedDict = OrderedDict()
        self._warned: set[str] = set()

    # ---- ba điểm giao tiếp ----

    def begin(self, request: TranslationBegin) -> None:
        with self._lock:
            if self._run is not None:
                raise TranslationConflict("a translation is already active")
            hops = tuple(self._prepare_hop(request, hop) for hop in request.hops)
            terms = self._applicable_terms(request.hops) if self._glossary_enabled() else ()
            self._run = _Run(request.session_id, hops, request.log_text, terms)

    def translate(self, request: TranslationRequest) -> dict:
        with self._lock:
            run = self._run
            if run is None or run.session_id != request.session_id:
                raise TranslationConflict("no such active translation")
            target_lang = run.hops[-1].direction.target_lang
            text = request.text.strip()
            if not text:
                return make_translated_segment(run.session_id, request.segment_id, target_lang, "")
            started = self._clock.now()
            masked = mask_terms(text, run.terms, self._config.placeholder_template)
            output = self._translate_hops(run, masked.text)
            if masked.targets:
                broken = count_broken_placeholders(output, len(masked.targets), self._placeholder_re)
                if broken:
                    self._log(run, STAGE_MT, "placeholder_broken", segment_id=request.segment_id, count=broken)
                    output = self._translate_hops(run, text)
                else:
                    output = restore_terms(output, masked.targets, self._placeholder_re)
            self._log(
                run, STAGE_MT, "translate_done", segment_id=request.segment_id,
                value_ms=(self._clock.now() - started) * MS_PER_SECOND, count=len(run.hops),
                text=output if run.log_text else None,
            )
            return make_translated_segment(run.session_id, request.segment_id, target_lang, output)

    def end(self, session_id: str) -> None:
        with self._lock:
            if self._run is None or self._run.session_id != session_id:
                raise TranslationNotFound("no such active translation")
            self._run = None

    # ---- chuẩn bị chặng (T1, T2) ----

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
        model = self._load_model(request, pack, required)
        source, target = hop.hop_direction.source_lang, hop.hop_direction.target_lang
        return _Hop(
            direction=hop.hop_direction,
            model=model,
            source_prefix=expand_template(options.source_prefix_template, source, target),
            strip_prefixes=tuple(expand_template(t, source, target) for t in options.strip_output_prefix_templates),
        )

    def _read_options(self, pack: PackRuntimeInfo, required: list[str]) -> Ct2Options:
        return parse_ct2_options(read_json_in_pack(pack.files_dir, role_file(required, ROLE_CT2_OPTIONS)))

    def _load_model(self, request: TranslationBegin, pack: PackRuntimeInfo, required: list[str]):
        threads = max(1, request.tuning.mt_threads)
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        if key in self._models:
            self._models.move_to_end(key)
            return self._models[key]
        started = self._clock.now()
        try:
            model = self._model_factory(pack, required, threads, self._config)
        except PackInvalid:
            raise
        except Exception as exc:
            raise PackInvalid(f"cannot load model: {type(exc).__name__}") from exc
        self._models[key] = model
        while len(self._models) > self._config.model_cache_max:
            self._models.popitem(last=False)
        self._event(
            request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
            value_ms=(self._clock.now() - started) * MS_PER_SECOND,
        )
        return model

    # ---- thuật ngữ (T5) ----

    def _glossary_enabled(self) -> bool:
        """user_settings.glossary_enabled, đọc đúng một lần mỗi phiên (begin). Lỗi/nhãn khác 200/giá trị lạ -> true (mặc định)."""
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

    def _translate_hops(self, run: _Run, text: str) -> str:
        for hop in run.hops:
            text = self._translate_hop(hop, text)
        return text

    def _translate_hop(self, hop: _Hop, text: str) -> str:
        parts = split_long(text, lambda piece: len(hop.model.encode(piece)), self._config.max_input_tokens)
        return " ".join(self._translate_piece(hop, part) for part in parts)

    def _translate_piece(self, hop: _Hop, text: str) -> str:
        tokens = hop.model.encode(hop.source_prefix + text) + [self._config.end_of_sequence]
        output = hop.model.decode(hop.model.translate_tokens(tokens))
        return strip_output_prefix(output, hop.strip_prefixes, self._config.max_prefix_strips)

    # ---- nhật ký ----

    def _log(self, run: _Run, stage: str, event: str, **fields) -> None:
        self._event(run.session_id, stage, event, **fields)

    def _event(self, session_id: str, stage: str, event: str, **fields) -> None:
        try:
            self._event_log.emit(stage, event, session_id=session_id, **fields)
        except Exception as exc:
            self._warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def _warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)
