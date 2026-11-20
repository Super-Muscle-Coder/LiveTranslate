# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting
# clause: clause_b_engine
# component: process_qos
# last_updated_by: coding-agent@2026-11-20#C001
# last_updated_at: 2026-11-20T11:29:28+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS:
#   - id: cross_cutting-PROB-001
#     status: resolved
#     description: >
#       Chưa kiểm trên máy thật: việc tự áp ProcessPowerThrottling lên chính tiến trình có làm đo máy với cmd bị che ra cùng mức với
#       hai cửa sổ cạnh nhau hay không (Việc 3 của plan 014, do chủ dự án làm tay). Chưa biết có cần apply_to_parent (bộ chuyển tiếp của venv).
#     attempts:
#       - attempt: 1
#         agent: coding-agent@2026-10-30#014
#         tried: Fake-kernel32 unit tests; the real-machine comparison was left to the owner by hand (plan 014 Việc 3).
#         result: >
#           Real-machine comparison not recorded in this block.
#       - attempt: 2
#         agent: coding-agent@2026-11-20#C001
#         tried: Closed by ruling, no code change.
#         result: >
#           Orchestrator ruling 20/11/2026 (wave 59, C-001 Phase 2): component shipped in 4.0.0/4.0.1 and its tests pass, so the entry is closed as resolved; kept here, not deleted. Tests: engine/tests/process_qos/test_process_qos.py, engine/tests/process_qos/test_main_process_qos.py (fake kernel32). Never verified on a real machine by this block.
#     next_suggested: None; resolved.
#
# EVIDENCE:
#   - claim: >
#       Gọi đúng SetProcessInformation(ProcessPowerThrottling=4) với Version=1, ControlMask=1, StateMask=0; lỗi API -> đúng một dòng stderr, không ném;
#       nền khác Windows không chạm ctypes; cha chỉ bị áp khi apply_to_parent và cùng ảnh sys.executable.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\process_qos -q  (kernel32 giả ghi lại đối số; không gọi API thật)
#     result: >
#       xem báo cáo phiên 014
#     recorded_at: 2026-10-30T21:00:00+07:00
#
# NOTES:
#   - content: >
#       Nguồn mã ctypes: chép ý từ tests/assess_machine/occlusion_launcher.py (PowerThrottlingState, SetProcessInformation) và
#       calibration_experiment.py; mã sản phẩm không import từ tests/. StateMask = 0 với ControlMask = EXECUTION_SPEED nghĩa là TẮT điều tiết
#       thực thi (Windows không được hạ tốc độ tiến trình); StateMask = 1 mới là bật. Bằng chứng: audit E-009d mục "Cập nhật 30/10" và plan 014.
#     written_at: 2026-10-30
#   - content: >
#       Main gọi apply_process_qos đúng một lần, ở mọi chế độ, trước khi dựng Router. Hàm không đọc tệp cấu hình (Main đọc [process_qos] của
#       engine.toml rồi truyền xuống). Cha chỉ bị áp khi ảnh của cha (QueryFullProcessImageNameW) bằng sys.executable: đúng bộ chuyển tiếp venv;
#       không bao giờ chạm cmd.exe, wt.exe, explorer.exe.
#     written_at: 2026-10-30
# ===WCA-CHECKPOINT-END===
"""Tắt điều tiết thực thi (EcoQoS) của chính tiến trình engine trên Windows (E-009e).

Windows hạ tốc độ tiến trình khi cửa sổ console chạy nó bị che; hàm này đặt ProcessPowerThrottling với StateMask = 0 để Windows không làm vậy.
Mọi lỗi chỉ thành một dòng stderr (tên API và mã lỗi Win32); không bao giờ làm sập engine, không cần quyền admin.
"""
from __future__ import annotations

import ctypes
import os
import sys
from ctypes import wintypes
from dataclasses import dataclass

PROCESS_POWER_THROTTLING = 4  # PROCESS_INFORMATION_CLASS::ProcessPowerThrottling
PROCESS_POWER_THROTTLING_CURRENT_VERSION = 1
PROCESS_POWER_THROTTLING_EXECUTION_SPEED = 0x1
THROTTLING_OFF_STATE_MASK = 0  # 0 = tắt điều tiết; 1 = bật. Không đổi.
PROCESS_SET_INFORMATION = 0x0200
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
IMAGE_PATH_CAPACITY = 32768
WINDOWS_PLATFORM = "win32"


@dataclass(frozen=True)
class ProcessQosConfig:
    enabled: bool
    apply_to_parent: bool

    @staticmethod
    def from_values(values: dict) -> "ProcessQosConfig":
        """Đọc mục [process_qos] của engine.toml. Thiếu mục, thiếu khóa, khóa lạ hay sai kiểu: ValueError rõ ràng."""
        if not isinstance(values, dict):
            raise ValueError("engine.toml: section [process_qos] is missing or not a table")
        expected = {"enabled", "apply_to_parent"}
        missing = sorted(expected - set(values))
        if missing:
            raise ValueError("engine.toml [process_qos]: missing key " + ", ".join(missing))
        unknown = sorted(set(values) - expected)
        if unknown:
            raise ValueError("engine.toml [process_qos]: unknown key " + ", ".join(unknown))
        for key in sorted(expected):
            if type(values[key]) is not bool:
                raise ValueError(f"engine.toml [process_qos]: {key} must be true or false")
        return ProcessQosConfig(enabled=values["enabled"], apply_to_parent=values["apply_to_parent"])


class PowerThrottlingState(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]


def load_kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel32.SetProcessInformation.restype = wintypes.BOOL
    kernel32.GetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel32.GetProcessInformation.restype = wintypes.BOOL
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    return kernel32


class WindowsApi:
    """Lớp mỏng trên kernel32; mỗi phương thức trả mã lỗi Win32 (0 = thành công). kernel32 và get_last_error tiêm được cho test."""

    def __init__(self, kernel32=None, get_last_error=None) -> None:
        self._k = kernel32 if kernel32 is not None else load_kernel32()
        self._last_error = get_last_error if get_last_error is not None else ctypes.get_last_error

    def current_process(self):
        return self._k.GetCurrentProcess()

    def parent_pid(self) -> int:
        return os.getppid()

    def open_process(self, pid: int):
        """(tay cầm hoặc None, mã lỗi)."""
        handle = self._k.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return None, self._last_error()
        return handle, 0

    def close(self, handle) -> None:
        self._k.CloseHandle(handle)

    def disable_throttling(self, handle) -> int:
        state = PowerThrottlingState(
            PROCESS_POWER_THROTTLING_CURRENT_VERSION, PROCESS_POWER_THROTTLING_EXECUTION_SPEED, THROTTLING_OFF_STATE_MASK,
        )
        if self._k.SetProcessInformation(handle, PROCESS_POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)):
            return 0
        return self._last_error() or -1

    def read_throttling(self, handle):
        """(mã lỗi, ControlMask, StateMask)."""
        state = PowerThrottlingState(PROCESS_POWER_THROTTLING_CURRENT_VERSION, 0, 0)
        if self._k.GetProcessInformation(handle, PROCESS_POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)):
            return 0, state.ControlMask, state.StateMask
        return (self._last_error() or -1), 0, 0

    def image_path(self, handle):
        """(đường dẫn ảnh hoặc None, mã lỗi)."""
        buffer = ctypes.create_unicode_buffer(IMAGE_PATH_CAPACITY)
        size = wintypes.DWORD(IMAGE_PATH_CAPACITY)
        if self._k.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return buffer.value, 0
        return None, (self._last_error() or -1)


def _same_image(left: str, right: str) -> bool:
    return os.path.normcase(os.path.abspath(left)) == os.path.normcase(os.path.abspath(right))


def _warn(stderr, api_name: str, code: int) -> None:
    stderr.write(f"process_qos: {api_name} failed, win32 error {code}\n")


def _disable_and_verify(api, handle, stderr) -> bool:
    code = api.disable_throttling(handle)
    if code:
        _warn(stderr, "SetProcessInformation", code)
        return False
    code, control, state = api.read_throttling(handle)
    if code:
        _warn(stderr, "GetProcessInformation", code)
        return False
    if not control & PROCESS_POWER_THROTTLING_EXECUTION_SPEED or state & PROCESS_POWER_THROTTLING_EXECUTION_SPEED:
        stderr.write(f"process_qos: GetProcessInformation control={control} state={state}\n")
        return False
    return True


def _apply_to_parent(api, executable: str, stderr) -> bool:
    """Chỉ khi ảnh của cha bằng ảnh của chính mình (bộ chuyển tiếp của venv). Không bao giờ chạm tiến trình khác."""
    handle, code = api.open_process(api.parent_pid())
    if handle is None:
        _warn(stderr, "OpenProcess", code)
        return False
    try:
        path, code = api.image_path(handle)
        if path is None:
            _warn(stderr, "QueryFullProcessImageNameW", code)
            return False
        if not _same_image(path, executable):
            return False
        return _disable_and_verify(api, handle, stderr)
    finally:
        api.close(handle)


def apply_process_qos(config: ProcessQosConfig, *, api=None, platform: str | None = None, executable: str | None = None, stderr=None) -> dict:
    """Áp lên chính tiến trình (và cha cùng ảnh nếu config.apply_to_parent). Trả {'self': bool|None, 'parent': bool|None}; None = không thử."""
    result: dict = {"self": None, "parent": None}
    if not config.enabled or (platform if platform is not None else sys.platform) != WINDOWS_PLATFORM:
        return result
    stderr = stderr if stderr is not None else sys.stderr
    try:
        api = api if api is not None else WindowsApi()
        result["self"] = _disable_and_verify(api, api.current_process(), stderr)
        if config.apply_to_parent:
            result["parent"] = _apply_to_parent(api, executable if executable is not None else sys.executable, stderr)
    except Exception as exc:  # không bao giờ làm sập engine; không đưa nội dung lạ vào dòng báo
        stderr.write(f"process_qos: unexpected {type(exc).__name__}\n")
    return result
