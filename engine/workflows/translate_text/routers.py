from __future__ import annotations

import re
import sys
import traceback

from .adapters import Ct2Translator, SystemClock
from .entities import (
    COMMIT_MODES,
    DIRECTION_KEYS,
    ENGINE_TYPES,
    MAX_HOPS,
    PACK_KINDS,
    PACK_RUNTIME_INFO_KEYS,
    ROUTE_HOP_KEYS,
    SESSION_TUNING_KEYS,
    TRANSLATION_BEGIN_KEYS,
    TRANSLATION_END_KEYS,
    TRANSLATION_REQUEST_KEYS,
    TRANSLATION_TARGET_KEYS,
    Direction,
    PackInvalid,
    PackRuntimeInfo,
    RouteHop,
    SessionTuning,
    TranslateTextConfig,
    TranslationBegin,
    TranslationConflict,
    TranslationNotFound,
    TranslationRequest,
    TranslationTarget,
)
from .services import TranslateTextService

ERR_CONFLICT = "ERR_CONFLICT"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_PACK_INVALID = "ERR_PACK_INVALID"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _exact_keys(value, keys: tuple, what: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{what} must be an object with exactly the keys {', '.join(keys)}")


def _default_model_factory(pack, required_files, threads, config):
    return Ct2Translator.load(pack, required_files, threads, config.beam_size, config.max_decoding_length)


class TranslateTextRouter:
    """Khuôn Routers của plan E-005: mỗi điểm giao tiếp là một phương thức, nhận dict, trả (nhãn, thân).

    glossary_lookup(direction: dict) -> (nhãn, glossary_table) do bên ráp nối trao
    (ManageGlossaryRouter.get_glossary_local); workflow này không import workflow kia.
    settings_lookup() -> (nhãn, user_settings) cũng do bên ráp nối trao (ManageSettingsRouter.get_settings_local); chỉ đọc
    glossary_enabled, đúng một lần ở begin_translation (1.2.0).
    """

    def __init__(self, config: TranslateTextConfig, event_log, glossary_lookup, settings_lookup, *, model_factory=None, clock=None):
        self._config = config
        self._session_re = re.compile(config.session_id_pattern)
        self._language_re = re.compile(config.language_code_pattern)
        self._service = TranslateTextService(
            config, event_log, glossary_lookup, settings_lookup, model_factory or _default_model_factory, clock or SystemClock(),
        )

    # address: "begin_translation"
    def begin_translation(self, payload: dict) -> tuple[int, None | dict]:
        request = self._parse_begin(payload)
        try:
            self._service.begin(request)
        except TranslationConflict as exc:
            return _error(409, ERR_CONFLICT, "a translation is already active", str(exc))
        except PackInvalid as exc:
            return _error(422, ERR_PACK_INVALID, "pack cannot be used for translation", exc.details)
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    # address: "translate_sentence"
    def translate_sentence(self, payload: dict) -> tuple[int, list | dict]:
        request = self._parse_request(payload)
        try:
            return 200, self._service.translate(request)
        except TranslationConflict as exc:
            return _error(409, ERR_CONFLICT, "translation not accepted", str(exc))
        except Exception as exc:
            return self._internal(exc)

    # address: "end_translation"
    def end_translation(self, payload: dict) -> tuple[int, None | dict]:
        _exact_keys(payload, TRANSLATION_END_KEYS, "translation_end")
        session_id = self._session_id(payload["session_id"])
        lane_id = self._lane_id(payload["lane_id"])
        try:
            self._service.end(session_id, lane_id)
        except TranslationNotFound as exc:
            return _error(404, ERR_NOT_FOUND, "no such translation", str(exc))
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    @staticmethod
    def _internal(exc: Exception) -> tuple[int, dict]:
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)

    @staticmethod
    def _lane_id(value) -> int:
        if not _is_int(value) or value < 1:
            raise ValueError("lane_id must be an integer >= 1")
        return value

    def _session_id(self, value) -> str:
        if not isinstance(value, str) or not self._session_re.fullmatch(value):
            raise ValueError("session_id does not match formats.id")
        return value

    def _parse_request(self, payload: dict) -> TranslationRequest:
        _exact_keys(payload, TRANSLATION_REQUEST_KEYS, "translation_request")
        session_id = self._session_id(payload["session_id"])
        lane_id = self._lane_id(payload["lane_id"])
        segment_id, text = payload["segment_id"], payload["text"]
        if not _is_int(segment_id) or segment_id < 1:
            raise ValueError("segment_id must be an integer >= 1")
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        return TranslationRequest(session_id, lane_id, segment_id, text)

    def _parse_begin(self, payload: dict) -> TranslationBegin:
        _exact_keys(payload, TRANSLATION_BEGIN_KEYS, "translation_begin")
        session_id = self._session_id(payload["session_id"])
        if not isinstance(payload["log_text"], bool):
            raise ValueError("log_text must be a boolean")
        lane_id = self._lane_id(payload["lane_id"])
        raw_targets = payload["targets"]
        if not isinstance(raw_targets, list) or not raw_targets:
            raise ValueError("targets must be a non-empty list of translation_target items")
        targets = tuple(self._parse_target(item) for item in raw_targets)
        if len({t.target_lang for t in targets}) != len(targets):
            raise ValueError("targets must not repeat a target_lang")
        if len({t.hops[0].hop_direction.source_lang for t in targets}) != 1:
            raise ValueError("every target of a lane must start from the same source_lang")
        return TranslationBegin(session_id, lane_id, targets, self._parse_tuning(payload["tuning"]), payload["log_text"])

    def _parse_target(self, value) -> TranslationTarget:
        _exact_keys(value, TRANSLATION_TARGET_KEYS, "translation_target")
        target_lang = value["target_lang"]
        if not isinstance(target_lang, str) or not self._language_re.fullmatch(target_lang):
            raise ValueError("target_lang is not a language code")
        raw_hops = value["hops"]
        if not isinstance(raw_hops, list) or not 1 <= len(raw_hops) <= MAX_HOPS:
            raise ValueError(f"hops must be a list of 1 to {MAX_HOPS} route_hop items")
        hops = tuple(self._parse_hop(item) for item in raw_hops)
        if len(hops) == 2 and hops[0].hop_direction.target_lang != hops[1].hop_direction.source_lang:
            raise ValueError("hops are not chained: the first target_lang must equal the second source_lang")
        if hops[-1].hop_direction.target_lang != target_lang:
            raise ValueError("the last hop must end at the target_lang")
        return TranslationTarget(target_lang, hops)

    def _parse_direction(self, value, what: str) -> Direction:
        _exact_keys(value, DIRECTION_KEYS, what)
        for key in DIRECTION_KEYS:
            if not isinstance(value[key], str) or not self._language_re.fullmatch(value[key]):
                raise ValueError(f"{what}.{key} is not a language code")
        return Direction(value["source_lang"], value["target_lang"])

    def _parse_hop(self, value) -> RouteHop:
        _exact_keys(value, ROUTE_HOP_KEYS, "route_hop")
        return RouteHop(self._parse_direction(value["hop_direction"], "hop_direction"), self._parse_pack(value["pack"]))

    @staticmethod
    def _parse_tuning(value) -> SessionTuning:
        _exact_keys(value, SESSION_TUNING_KEYS, "tuning")
        for key in ("asr_threads", "mt_threads", "partial_interval_min_ms", "partial_interval_max_ms"):
            if not _is_int(value[key]):
                raise ValueError(f"tuning.{key} must be an integer")
        if not isinstance(value["partials_enabled"], bool):
            raise ValueError("tuning.partials_enabled must be a boolean")
        return SessionTuning(**value)

    def _parse_pack(self, value) -> PackRuntimeInfo:
        what = "pack"
        _exact_keys(value, PACK_RUNTIME_INFO_KEYS, what)
        for key in ("pack_id", "version", "files_dir"):
            if not isinstance(value[key], str):
                raise ValueError(f"{what}.{key} must be a string")
        if value["kind"] not in PACK_KINDS:
            raise ValueError(f"{what}.kind is not a pack_kind")
        if value["engine_type"] not in ENGINE_TYPES:
            raise ValueError(f"{what}.engine_type is not an engine_type")
        if value["commit_mode"] is not None and value["commit_mode"] not in COMMIT_MODES:
            raise ValueError(f"{what}.commit_mode is not a commit_mode")
        if not isinstance(value["needs_punctuation"], bool):
            raise ValueError(f"{what}.needs_punctuation must be a boolean")
        if not _is_int(value["recommended_threads"]):
            raise ValueError(f"{what}.recommended_threads must be an integer")
        if value["glossary_file"] is not None and not isinstance(value["glossary_file"], str):
            raise ValueError(f"{what}.glossary_file must be a string or null")
        if not _is_str_list(value["languages"]):
            raise ValueError(f"{what}.languages must be a list of strings")
        if not isinstance(value["directions"], list):
            raise ValueError(f"{what}.directions must be a list")
        directions = tuple(self._parse_direction(item, f"{what}.directions item") for item in value["directions"])
        return PackRuntimeInfo(
            pack_id=value["pack_id"], version=value["version"], kind=value["kind"], engine_type=value["engine_type"],
            directions=directions, languages=tuple(value["languages"]), commit_mode=value["commit_mode"],
            needs_punctuation=value["needs_punctuation"], recommended_threads=value["recommended_threads"],
            files_dir=value["files_dir"], glossary_file=value["glossary_file"],
        )
