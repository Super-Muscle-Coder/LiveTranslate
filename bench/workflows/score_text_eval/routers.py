from __future__ import annotations

import os
from pathlib import PureWindowsPath

from .entities import ERR_DATASET_INVALID, ERR_NOT_FOUND, ERR_VALIDATION, ORDER_KEYS, OrderInvalid, ScoreError, text_score_dict
from .services import ScoreTextEvalService

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_NOT_FOUND = 404
LABEL_DATASET_INVALID = 422
LABELS_BY_CODE = {
    ERR_VALIDATION: LABEL_VALIDATION, ERR_NOT_FOUND: LABEL_NOT_FOUND, ERR_DATASET_INVALID: LABEL_DATASET_INVALID,
}

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def is_absolute(path: str) -> bool:
    """Đường dẫn tuyệt đối kiểu Windows (ổ đĩa và gốc); không phụ thuộc hệ điều hành đang chạy test."""
    return PureWindowsPath(path).is_absolute()


class ScoreTextEvalRouter:
    """Điểm giao tiếp score_cli (form cli, `bench text-score`). Kiểm hình dạng và đổi định dạng; không logic nghiệp vụ.

    Lỗi không có mã của hợp đồng (con COMET hỏng...) không bị bắt ở đây: đi lên Main như ở score_run (500).
    """

    def __init__(self, service: ScoreTextEvalService) -> None:
        self._service = service

    def score_cli(self, order: object) -> Result:
        try:
            run_dir, meta_path = self._parse_order(order)
            return LABEL_OK, text_score_dict(self._service.score(run_dir, meta_path))
        except ScoreError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)

    @staticmethod
    def _parse_order(raw: object) -> tuple[str, str]:
        if not isinstance(raw, dict):
            raise OrderInvalid("order is not a JSON object")
        if set(raw) != set(ORDER_KEYS):
            raise OrderInvalid("order keys are wrong",
                               f"missing={sorted(set(ORDER_KEYS) - set(raw))} extra={sorted(set(raw) - set(ORDER_KEYS))}")
        for key in ORDER_KEYS:
            value = raw[key]
            if not isinstance(value, str) or not value or not is_absolute(os.fspath(value)):
                raise OrderInvalid(f"{key} must be an absolute path", key)
        return raw["run_dir"], raw["meta_path"]
