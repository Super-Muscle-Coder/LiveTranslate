from __future__ import annotations

import sys
import traceback

from .adapters import WindowsHardwareProbe
from .entities import HardwareUnreadable, InspectHardwareConfig
from .services import InspectHardwareService

ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


class InspectHardwareRouter:
    """Mỗi điểm giao tiếp là một phương thức, tên = khóa endpoint trong api_contract; trả (nhãn, thân)."""

    def __init__(self, config: InspectHardwareConfig, event_log, *, probe=None) -> None:
        self._service = InspectHardwareService(config, probe or WindowsHardwareProbe(config), event_log)

    # address: "GET /machine/hardware"
    def get_report_http(self) -> tuple[int, dict]:
        return self._report()

    # address: "get_hardware_report"
    def get_report_local(self) -> tuple[int, dict]:
        return self._report()

    def _report(self) -> tuple[int, dict]:
        try:
            return 200, self._service.inspect().as_dict()
        except HardwareUnreadable as exc:
            print(f"inspect_hardware: {exc}", file=sys.stderr)
            return _error(500, ERR_INTERNAL, "internal error", "hardware_unreadable")
        except Exception as exc:
            traceback.print_exc(file=sys.stderr)
            return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)
