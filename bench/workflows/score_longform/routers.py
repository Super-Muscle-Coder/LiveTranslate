from __future__ import annotations

import os
from pathlib import PureWindowsPath

from .entities import (
    ERR_DATASET_INVALID, ERR_NOT_FOUND, ERR_VALIDATION, LONGFORM_SCORE_KEYS, ORDER_KEYS, Order, OrderInvalid, ScoreError,
    is_int,
)
from .services import ScoreLongformService

LABEL_OK = 200
LABELS_BY_CODE = {ERR_VALIDATION: 400, ERR_NOT_FOUND: 404, ERR_DATASET_INVALID: 422}

Result = tuple[int, object]
PATH_KEYS = ("dataset_dir", "answer_key_path", "output_dir")
INT_KEYS = ("boundary_tolerance_ms", "long_segment_seconds", "long_segment_words", "short_segment_ms")


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def is_absolute(path: str) -> bool:
    return PureWindowsPath(path).is_absolute()


class ScoreLongformRouter:
    """Điểm giao tiếp score_cli (form cli, `bench longform-score`). Kiểm hình dạng và đổi định dạng; không logic nghiệp vụ."""

    def __init__(self, service: ScoreLongformService) -> None:
        self._service = service

    def score_cli(self, order: object) -> Result:
        try:
            parsed = self._parse_order(order)
            scores = self._service.score(parsed)
            for s in scores:
                assert tuple(s) == LONGFORM_SCORE_KEYS
            return LABEL_OK, scores
        except ScoreError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)

    @staticmethod
    def _parse_order(raw: object) -> Order:
        if not isinstance(raw, dict):
            raise OrderInvalid("order is not a JSON object")
        if set(raw) != set(ORDER_KEYS):
            raise OrderInvalid("order keys are wrong",
                               f"missing={sorted(set(ORDER_KEYS) - set(raw))} extra={sorted(set(raw) - set(ORDER_KEYS))}")
        runs = raw["run_dirs"]
        if not isinstance(runs, list) or not runs or not all(isinstance(r, str) and r and is_absolute(os.fspath(r)) for r in runs):
            raise OrderInvalid("run_dirs must be a non-empty list of absolute paths", "run_dirs")
        for key in PATH_KEYS:
            if not isinstance(raw[key], str) or not raw[key] or not is_absolute(os.fspath(raw[key])):
                raise OrderInvalid(f"{key} must be an absolute path", key)
        for key in INT_KEYS:
            if not is_int(raw[key]) or raw[key] <= 0:
                raise OrderInvalid(f"{key} must be a positive integer", key)
        return Order(tuple(runs), raw["dataset_dir"], raw["answer_key_path"], raw["boundary_tolerance_ms"],
                     raw["long_segment_seconds"], raw["long_segment_words"], raw["short_segment_ms"], raw["output_dir"])
