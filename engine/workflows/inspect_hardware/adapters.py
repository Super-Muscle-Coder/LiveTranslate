from __future__ import annotations

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from .entities import BYTES_PER_MB, InspectHardwareConfig

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
POWERSHELL_STICK_COMMAND = (
    "Get-CimInstance Win32_PhysicalMemory | Select-Object -ExpandProperty Capacity"
)
CREATE_NO_WINDOW = 0x08000000
# RelationProcessorCore của GetLogicalProcessorInformationEx; ERROR_INSUFFICIENT_BUFFER.
RELATION_PROCESSOR_CORE = 0
ERROR_INSUFFICIENT_BUFFER = 122
# Bố cục SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX / PROCESSOR_RELATIONSHIP (x64).
RECORD_SIZE_OFFSET = 4
GROUP_COUNT_OFFSET = 30
GROUP_MASK_OFFSET = 32
GROUP_AFFINITY_SIZE = 16
MASK_BYTES = 8


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class WindowsHardwareProbe:
    """Mọi lệnh gọi hệ thống của inspect_hardware nằm ở đây (H1, H2). Mỗi hàm một mục; không quyền admin, không mạng.

    Không đọc dữ liệu định danh (số seri, tên người dùng, tên máy, địa chỉ MAC). Hàm ném lỗi khi không đọc được;
    Services quyết định mục nào chấp nhận 'không biết'.
    """

    def __init__(self, config: InspectHardwareConfig) -> None:
        self._config = config

    def os_version(self) -> tuple[int, int]:
        """(phiên bản chính, số bản dựng)."""
        info = sys.getwindowsversion()
        return info.major, info.build

    def cpu_name(self) -> str:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, self._config.cpu_registry_key) as key:
            value, _ = winreg.QueryValueEx(key, self._config.cpu_registry_value)
        return " ".join(str(value).split())

    def core_counts(self) -> tuple[int, int]:
        """(nhân vật lý, luồng logic) từ GetLogicalProcessorInformationEx, mọi nhóm bộ xử lý."""
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        fn = kernel32.GetLogicalProcessorInformationEx
        fn.argtypes = [wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
        fn.restype = wintypes.BOOL
        length = wintypes.DWORD(0)
        fn(RELATION_PROCESSOR_CORE, None, ctypes.byref(length))
        if ctypes.get_last_error() != ERROR_INSUFFICIENT_BUFFER or length.value == 0:
            raise OSError("GetLogicalProcessorInformationEx sizing failed")
        buffer = ctypes.create_string_buffer(length.value)
        if not fn(RELATION_PROCESSOR_CORE, buffer, ctypes.byref(length)):
            raise OSError("GetLogicalProcessorInformationEx failed")
        return count_cores(buffer.raw[: length.value])

    def has_avx2(self) -> bool:
        import ctypes

        return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(self._config.processor_feature_avx2))

    def ram_total_mb(self) -> int:
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise OSError("GlobalMemoryStatusEx failed")
        return status.ullTotalPhys // BYTES_PER_MB

    def ram_stick_count(self) -> int | None:
        """Số dòng nguyên của PowerShell; hết hạn, lỗi hay đầu ra lạ -> None (không ném, không treo)."""
        try:
            done = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", POWERSHELL_STICK_COMMAND],
                capture_output=True, text=True, timeout=self._config.wmi_timeout_s, creationflags=CREATE_NO_WINDOW,
                stdin=subprocess.DEVNULL,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if done.returncode != 0:
            return None
        return parse_stick_lines(done.stdout)

    def disk_free_mb(self, path: str) -> int:
        target = Path(path)
        while not target.exists() and target != target.parent:
            target = target.parent
        return shutil.disk_usage(target).free // BYTES_PER_MB

    def webview2_version(self) -> str | None:
        import winreg

        for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(hive, self._config.webview2_registry_key) as key:
                    value, _ = winreg.QueryValueEx(key, self._config.webview2_registry_value)
            except OSError:
                continue
            text = str(value).strip()
            if text and text != self._config.webview2_absent_version:
                return text
        return None

    def ac_line_status(self) -> int | None:
        import ctypes

        class PowerStatus(ctypes.Structure):
            _fields_ = [
                ("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte), ("BatteryLifePercent", ctypes.c_ubyte),
                ("SystemStatusFlag", ctypes.c_ubyte), ("BatteryLifeTime", ctypes.c_ulong),
                ("BatteryFullLifeTime", ctypes.c_ulong),
            ]

        status = PowerStatus()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            return None
        return int(status.ACLineStatus)


def count_cores(raw: bytes) -> tuple[int, int]:
    """Duyệt các bản ghi biến độ dài: mỗi bản ghi một nhân vật lý; luồng logic = số bit trong các mặt nạ nhóm."""
    cores = threads = 0
    offset = 0
    while offset + GROUP_MASK_OFFSET <= len(raw):
        size = int.from_bytes(raw[offset + RECORD_SIZE_OFFSET: offset + RECORD_SIZE_OFFSET + 4], "little")
        if size <= 0:
            break
        groups = int.from_bytes(raw[offset + GROUP_COUNT_OFFSET: offset + GROUP_COUNT_OFFSET + 2], "little")
        cores += 1
        for index in range(groups):
            start = offset + GROUP_MASK_OFFSET + index * GROUP_AFFINITY_SIZE
            threads += bin(int.from_bytes(raw[start: start + MASK_BYTES], "little")).count("1")
        offset += size
    return cores, threads


def parse_stick_lines(output: str) -> int | None:
    """Mỗi dòng không rỗng phải là một số nguyên dương (dung lượng); có dòng lạ hoặc không có dòng -> None."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines:
        return None
    for line in lines:
        if not line.isdigit() or int(line) <= 0:
            return None
    return len(lines)
