from __future__ import annotations

import re
from dataclasses import asdict

from .entities import (
    ERR_DATASET_INVALID,
    ERR_ENGINE_FAILED,
    ERR_INTERNAL,
    ERR_NOT_FOUND,
    ERR_VALIDATION,
    RUN_MANIFEST_KEYS,
    Direction,
    OrderInvalid,
    ReplayOrder,
    RunError,
    RunManifest,
    RunReplayConfig,
    Tuning,
)
from .services import RunReplayService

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

ORDER_KEYS = (
    "dataset_dir", "clip_ids", "direction", "tuning", "engine_data_root", "pack_archives", "cpu_core_limit",
    "repeat_count", "out_dir", "label",
)
QUERY_KEYS = ("run_dir",)

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def manifest_dict(manifest: RunManifest) -> dict:
    data = asdict(manifest)
    data["clip_offsets"] = list(data["clip_offsets"])
    assert tuple(data) == RUN_MANIFEST_KEYS
    return data


class RunReplayRouter:
    """Điểm giao tiếp run_cli (form cli, `bench run`), run_ui_cli (form cli, `bench run-ui`) và read_run (in_process,
    `read_run_manifest`).

    Chỉ kiểm hình dạng và đổi định dạng. read_run không có mã 400: input sai hình dạng và tệp sai hình dạng là ValueError.
    """

    def __init__(self, service: RunReplayService, config: RunReplayConfig) -> None:
        self._service = service
        self._c = config
        self._id_re = re.compile(config.id_pattern)
        self._language_re = re.compile(config.language_pattern)

    def run_cli(self, order: object) -> Result:
        return self._run(order, ui=False)

    def run_ui_cli(self, order: object) -> Result:
        return self._run(order, ui=True)

    def _run(self, order: object, ui: bool) -> Result:
        try:
            parsed = self._parse_order(order)
            return LABEL_OK, [manifest_dict(m) for m in self._service.run(parsed, ui)]
        except RunError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
        except Exception as exc:  # noqa: BLE001 - lỗi không lường trước
            return LABEL_INTERNAL, error_body(ERR_INTERNAL, f"{type(exc).__name__}: {exc}")

    def read_run(self, query: object) -> Result:
        if not isinstance(query, dict) or set(query) != set(QUERY_KEYS) or not isinstance(query["run_dir"], str) \
                or not query["run_dir"]:
            raise ValueError("run_query must be {run_dir: non-empty string}")
        try:
            return LABEL_OK, manifest_dict(self._service.read_run_manifest(query["run_dir"]))
        except RunError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)

    # ------------------------------------------------------------------ kiểm hình dạng replay_order
    def _parse_order(self, raw: object) -> ReplayOrder:
        if not isinstance(raw, dict):
            raise OrderInvalid("order is not a JSON object")
        if set(raw) != set(ORDER_KEYS):
            raise OrderInvalid("order keys are wrong",
                               f"missing={sorted(set(ORDER_KEYS) - set(raw))} extra={sorted(set(raw) - set(ORDER_KEYS))}")
        for key in ("dataset_dir", "engine_data_root", "out_dir"):
            if not isinstance(raw[key], str) or not raw[key]:
                raise OrderInvalid(f"{key} must be a non-empty string", key)
        repeat_count = raw["repeat_count"]
        if not _is_int(repeat_count) or repeat_count < 1:
            raise OrderInvalid("repeat_count must be an integer >= 1", "repeat_count")
        label = raw["label"]
        if not isinstance(label, str) or not self._id_re.match(label):
            raise OrderInvalid("label has wrong format", "label")
        if len(label) > self._c.max_label_chars(repeat_count):
            raise OrderInvalid("label is too long for a run_id", "label")
        limit = raw["cpu_core_limit"]
        if limit is not None and (not _is_int(limit) or limit < 1):
            raise OrderInvalid("cpu_core_limit must be an integer >= 1 or null", "cpu_core_limit")
        return ReplayOrder(
            dataset_dir=raw["dataset_dir"], clip_ids=self._clip_ids(raw["clip_ids"]),
            direction=self._direction(raw["direction"]), tuning=self._tuning(raw["tuning"]),
            engine_data_root=raw["engine_data_root"], pack_archives=self._archives(raw["pack_archives"]),
            cpu_core_limit=limit, repeat_count=repeat_count, out_dir=raw["out_dir"], label=label,
        )

    @staticmethod
    def _clip_ids(value: object) -> tuple[str, ...]:
        if not isinstance(value, list) or not all(isinstance(x, str) and x for x in value):
            raise OrderInvalid("clip_ids must be a list of strings", "clip_ids")
        if len(set(value)) != len(value):
            raise OrderInvalid("clip_ids has duplicates", "clip_ids")
        return tuple(value)

    @staticmethod
    def _archives(value: object) -> tuple[str, ...]:
        if not isinstance(value, list) or not all(isinstance(x, str) and x for x in value):
            raise OrderInvalid("pack_archives must be a list of strings", "pack_archives")
        return tuple(value)

    def _direction(self, value: object) -> Direction:
        try:
            direction = Direction.from_dict(value)
        except ValueError as exc:
            raise OrderInvalid(str(exc), "direction") from None
        if not all(self._language_re.match(x) for x in (direction.source_lang, direction.target_lang)):
            raise OrderInvalid("direction language has wrong format", "direction")
        return direction

    @staticmethod
    def _tuning(value: object) -> Tuning:
        try:
            tuning = Tuning.from_dict(value)
        except ValueError as exc:
            raise OrderInvalid(str(exc), "tuning") from None
        if tuning.asr_threads < 1 or tuning.mt_threads < 1:
            raise OrderInvalid("thread counts must be >= 1", "tuning")
        if tuning.partial_interval_min_ms < 0 or tuning.partial_interval_max_ms < tuning.partial_interval_min_ms:
            raise OrderInvalid("partial intervals must satisfy 0 <= min <= max", "tuning")
        return tuning
