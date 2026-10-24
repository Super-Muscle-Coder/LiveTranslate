# ===WCA-CHECKPOINT-START===
# workflow: inspect_hardware
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-24#009
# last_updated_at: 2026-10-24T20:30:00+07:00
#
# EXPERIENCES:
#   - id: inspect_hardware-EXP-001
#     content: >
#       Mọi lệnh gọi hệ thống nằm sau giao diện probe (adapters.WindowsHardwareProbe) để test chạy trên mọi hệ điều hành bằng
#       probe giả. Mục nào hợp đồng cho phép 'không biết' (ram_stick_count, webview2_version, power_source, và os_name/os_build/
#       cpu_name là chuỗi 'unknown') thì lỗi đọc được nuốt; các trường số bắt buộc (nhân, luồng logic, RAM, ổ đĩa) đọc không
#       được thì HardwareUnreadable -> 500 ERR_INTERNAL. Thiếu AVX2 không đọc được -> False (an toàn: assess_machine không hiệu chuẩn).
#   - id: inspect_hardware-EXP-002
#     content: >
#       Số luồng logic lấy từ GetLogicalProcessorInformationEx (mọi nhóm bộ xử lý), không dùng os.cpu_count() vì nó theo nhóm
#       và theo affinity của tiến trình. Hai thanh RAM chỉ cho biết 'dual_or_more' theo SỐ thanh; cắm sai khe vẫn có thể chạy một kênh.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Đọc phần cứng thật trên Windows không quyền admin cho báo cáo hợp lý, đúng 12 khóa, không dữ liệu định danh.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\inspect_hardware -q ; và GET /machine/hardware qua tiến trình engine thật (tests/e2e/test_e2e_web.py)
#     result: >
#       hardware_report thật: {"os_name":"Windows 11","os_build":"26300","cpu_name":"12th Gen Intel(R) Core(TM) i5-12450HX","cpu_physical_cores":8,
#       "cpu_logical_threads":12,"cpu_has_avx2":true,"ram_total_mb":32475,"ram_stick_count":2,"ram_channel_mode":"dual_or_more","disk_free_mb":62324,
#       "webview2_version":"155.0.4283.62","power_source":"ac"}. Một lần đọc ~1 s (phần lớn là PowerShell đọc số thanh RAM).
#     recorded_at: 2026-10-24T20:00:00+07:00
#
# NOTES:
#   - content: >
#       H3: hardware_inspected ghi detail gồm các cờ ngắn không định danh (avx2, sticks, channel, power, webview2), không có tên CPU/OS.
#     written_at: 2026-10-24
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys

from .entities import (
    HardwareReport,
    HardwareUnreadable,
    InspectHardwareConfig,
    channel_mode,
    os_name_for,
    power_source,
)

STAGE_MACHINE = "machine"
EVENT_INSPECTED = "hardware_inspected"
DETAIL_SEPARATOR = ";"


def _warn(message: str) -> None:
    print(f"inspect_hardware: {message}", file=sys.stderr)


class InspectHardwareService:
    def __init__(self, config: InspectHardwareConfig, probe, event_log) -> None:
        self._config = config
        self._probe = probe
        self._events = event_log
        self._warned = False

    def inspect(self) -> HardwareReport:
        probe, config = self._probe, self._config
        major, build = self._optional(probe.os_version, (None, None))
        cores, threads = self._required("core_counts", probe.core_counts)
        if cores < 1 or threads < cores:
            raise HardwareUnreadable("core counts are not plausible")
        ram_mb = self._required("ram_total_mb", probe.ram_total_mb)
        if ram_mb <= 0:
            raise HardwareUnreadable("ram_total_mb is not positive")
        sticks = self._optional(probe.ram_stick_count, None)
        sticks = sticks if isinstance(sticks, int) and not isinstance(sticks, bool) and sticks >= 1 else None
        report = HardwareReport(
            os_name=os_name_for(major, build, config),
            os_build=config.unknown_text if build is None else str(build),
            cpu_name=self._optional(probe.cpu_name, config.unknown_text) or config.unknown_text,
            cpu_physical_cores=cores,
            cpu_logical_threads=threads,
            cpu_has_avx2=bool(self._optional(probe.has_avx2, False)),
            ram_total_mb=ram_mb,
            ram_stick_count=sticks,
            ram_channel_mode=channel_mode(sticks),
            disk_free_mb=self._required("disk_free_mb", lambda: probe.disk_free_mb(config.data_root)),
            webview2_version=self._optional(probe.webview2_version, None),
            power_source=power_source(self._optional(probe.ac_line_status, None), config),
        )
        self._log(report)
        return report

    @staticmethod
    def _required(what: str, action):
        try:
            return action()
        except Exception as exc:
            raise HardwareUnreadable(f"{what}: {type(exc).__name__}") from exc

    @staticmethod
    def _optional(action, default):
        try:
            return action()
        except Exception:
            return default

    def _log(self, report: HardwareReport) -> None:
        parts = [
            f"avx2={int(report.cpu_has_avx2)}",
            f"sticks={'null' if report.ram_stick_count is None else report.ram_stick_count}",
            f"channel={report.ram_channel_mode}",
            f"power={report.power_source}",
            f"webview2={int(report.webview2_version is not None)}",
        ]
        try:
            self._events.emit(STAGE_MACHINE, EVENT_INSPECTED, detail=DETAIL_SEPARATOR.join(parts))
        except Exception as exc:
            if not self._warned:
                self._warned = True
                _warn(f"event log failed ({type(exc).__name__}); further failures are silent")
