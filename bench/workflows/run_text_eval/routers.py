from __future__ import annotations

import os

from .entities import (
    ERR_DATASET_INVALID,
    ERR_ENGINE_FAILED,
    ERR_INTERNAL,
    ERR_NOT_FOUND,
    ERR_VALIDATION,
    DIRECTION_KEYS,
    ORDER_KEYS,
    QUERY_KEYS,
    Direction,
    EvalError,
    OrderInvalid,
    TextEvalConfig,
    TextEvalOrder,
    is_int,
)
from .services import RunTextEvalService, is_absolute, manifest_dict

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_NOT_FOUND = 404
LABEL_DATASET_INVALID = 422
LABEL_ENGINE_FAILED = 502
LABEL_INTERNAL = 500
LABELS_BY_CODE = {
    ERR_VALIDATION: LABEL_VALIDATION, ERR_NOT_FOUND: LABEL_NOT_FOUND, ERR_DATASET_INVALID: LABEL_DATASET_INVALID,
    ERR_ENGINE_FAILED: LABEL_ENGINE_FAILED, ERR_INTERNAL: LABEL_INTERNAL,
}

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


class RunTextEvalRouter:
    """Điểm giao tiếp run_cli (form cli, `bench text-eval`). Kiểm hình dạng và đổi định dạng; không logic nghiệp vụ."""

    def __init__(self, service: RunTextEvalService, config: TextEvalConfig) -> None:
        self._service = service
        self._c = config
        self._id_re = config.id_regex()
        self._language_re = config.language_regex()

    def run_cli(self, order: object) -> Result:
        try:
            parsed = self._parse_order(order)
            return LABEL_OK, manifest_dict(self._service.run(parsed))
        except EvalError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
        except Exception as exc:  # noqa: BLE001 - lỗi không lường trước
            return LABEL_INTERNAL, error_body(ERR_INTERNAL, f"{type(exc).__name__}: {exc}")

    def read_manifest(self, query: object) -> Result:
        """Điểm giao tiếp read_manifest (in_process, `read_text_eval_manifest`). Không có mã 400: input sai hình dạng và tệp
        sai hình dạng là ValueError (như read_run của run_replay)."""
        if not isinstance(query, dict) or set(query) != set(QUERY_KEYS) or not isinstance(query["run_dir"], str) \
                or not query["run_dir"]:
            raise ValueError("text_eval_query must be {run_dir: non-empty string}")
        try:
            return LABEL_OK, manifest_dict(self._service.read_manifest(query["run_dir"]))
        except EvalError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)

    # ------------------------------------------------------------------ Việc 1: kiểm đơn (400)
    def _parse_order(self, raw: object) -> TextEvalOrder:
        if not isinstance(raw, dict):
            raise OrderInvalid("order is not a JSON object")
        if set(raw) != set(ORDER_KEYS):
            raise OrderInvalid("order keys are wrong",
                               f"missing={sorted(set(ORDER_KEYS) - set(raw))} extra={sorted(set(raw) - set(ORDER_KEYS))}")
        label = raw["label"]
        if not isinstance(label, str) or not self._id_re.match(label):
            raise OrderInvalid("label has wrong format", "label")
        if len(label) > self._c.max_label_chars():
            raise OrderInvalid("label is too long for a run_id", "label")
        direction = self._direction(raw["direction"])
        threads = raw["mt_threads"]
        if not is_int(threads) or threads < self._c.min_mt_threads:
            raise OrderInvalid("mt_threads must be an integer >= 1", "mt_threads")
        for key in ("sentences_path", "engine_data_root", "out_dir"):
            self._absolute(raw[key], key)
        archives = raw["pack_archives"]
        if not isinstance(archives, list):
            raise OrderInvalid("pack_archives must be a list of strings", "pack_archives")
        for archive in archives:
            self._absolute(archive, "pack_archives")
        for key in ("engine_data_root", "out_dir"):
            parent = os.path.dirname(os.path.normpath(raw[key]))
            if not os.path.isdir(parent):
                raise OrderInvalid(f"parent directory of {key} does not exist", key)
        return TextEvalOrder(
            label=label, sentences_path=raw["sentences_path"], direction=direction, mt_threads=threads,
            engine_data_root=raw["engine_data_root"], pack_archives=tuple(archives), out_dir=raw["out_dir"],
        )

    @staticmethod
    def _absolute(value: object, key: str) -> None:
        if not isinstance(value, str) or not value or not is_absolute(value):
            raise OrderInvalid(f"{key} must be an absolute path", key)

    def _direction(self, value: object) -> Direction:
        if not isinstance(value, dict) or set(value) != set(DIRECTION_KEYS) \
                or not all(isinstance(value[k], str) for k in DIRECTION_KEYS):
            raise OrderInvalid("direction must be {source_lang, target_lang} strings", "direction")
        source, target = value["source_lang"], value["target_lang"]
        if not (self._language_re.match(source) and self._language_re.match(target)):
            raise OrderInvalid("direction language has wrong format", "direction")
        if source == target:
            raise OrderInvalid("direction needs two different languages", "direction")
        return Direction(source, target)
