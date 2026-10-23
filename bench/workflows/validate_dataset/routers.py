from __future__ import annotations

from .entities import ERR_INTERNAL, ERR_NOT_FOUND, ERR_VALIDATION, DatasetError, DatasetReport
from .services import ValidateDatasetService

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_NOT_FOUND = 404
LABEL_INTERNAL = 500
LABELS_BY_CODE = {ERR_VALIDATION: LABEL_VALIDATION, ERR_NOT_FOUND: LABEL_NOT_FOUND, ERR_INTERNAL: LABEL_INTERNAL}

ORDER_KEYS = ("dataset_dir",)
REPORT_KEYS = ("dataset_id", "ok", "clip_count", "speaker_count", "issues")
ISSUE_KEYS = ("clip_id", "code", "message")

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def report_dict(report: DatasetReport) -> dict:
    data = {
        "dataset_id": report.dataset_id, "ok": report.ok, "clip_count": report.clip_count,
        "speaker_count": report.speaker_count,
        "issues": [{"clip_id": i.clip_id, "code": i.code, "message": i.message} for i in report.issues],
    }
    assert tuple(data) == REPORT_KEYS
    return data


class ValidateDatasetRouter:
    """Điểm giao tiếp validate_cli (form cli, `bench validate-dataset`). Chỉ kiểm hình dạng và đổi định dạng."""

    def __init__(self, service: ValidateDatasetService) -> None:
        self._service = service

    def validate_cli(self, order: object) -> Result:
        try:
            if not isinstance(order, dict) or set(order) != set(ORDER_KEYS):
                return LABEL_VALIDATION, error_body(ERR_VALIDATION, "order keys are wrong", f"expected={list(ORDER_KEYS)}")
            dataset_dir = order["dataset_dir"]
            if not isinstance(dataset_dir, str) or not dataset_dir:
                return LABEL_VALIDATION, error_body(ERR_VALIDATION, "dataset_dir must be a non-empty string", "dataset_dir")
            return LABEL_OK, report_dict(self._service.validate(dataset_dir))
        except DatasetError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
        except Exception as exc:  # noqa: BLE001 - lỗi không lường trước
            return LABEL_INTERNAL, error_body(ERR_INTERNAL, f"{type(exc).__name__}: {exc}")
