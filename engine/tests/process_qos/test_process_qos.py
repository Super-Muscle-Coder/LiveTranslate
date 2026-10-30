"""E-009e Việc 2: process_qos. kernel32 giả ghi lại đối số; không gọi API Windows thật."""
from __future__ import annotations

import ctypes
import io
import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
from cross_cutting import process_qos as qos  # noqa: E402

CURRENT = 111
PARENT_PID = 222
PARENT_HANDLE = 333
EXE = r"C:\repo\engine\.venv\Scripts\python.exe"


class FakeKernel32:
    """Ghi lại từng lệnh gọi; Get trả lại đúng điều Set đã đặt cho tay cầm đó (như Windows)."""

    def __init__(self, set_ok=True, get_ok=True, open_ok=True, parent_image=EXE):
        self.calls = []
        self.state = {}
        self.set_ok, self.get_ok, self.open_ok, self.parent_image = set_ok, get_ok, open_ok, parent_image

    def GetCurrentProcess(self):
        return CURRENT

    def OpenProcess(self, access, inherit, pid):
        self.calls.append(("OpenProcess", pid))
        return PARENT_HANDLE if self.open_ok else 0

    def CloseHandle(self, handle):
        self.calls.append(("CloseHandle", handle))
        return 1

    def SetProcessInformation(self, handle, klass, ref, size):
        struct = ref._obj
        self.calls.append(("Set", handle, klass, struct.Version, struct.ControlMask, struct.StateMask, size))
        if not self.set_ok:
            return 0
        self.state[handle] = (struct.ControlMask, struct.StateMask)
        return 1

    def GetProcessInformation(self, handle, klass, ref, size):
        self.calls.append(("Get", handle))
        if not self.get_ok:
            return 0
        control, mask = self.state.get(handle, (0, 0))
        ref._obj.ControlMask, ref._obj.StateMask = control, mask
        return 1

    def QueryFullProcessImageNameW(self, handle, flags, buffer, size_ref):
        self.calls.append(("Image", handle))
        buffer.value = self.parent_image
        return 1


class FakeApi(qos.WindowsApi):
    def __init__(self, kernel32, error=5):
        super().__init__(kernel32, lambda: error)

    def parent_pid(self):
        return PARENT_PID


def config(enabled=True, parent=False):
    return qos.ProcessQosConfig(enabled=enabled, apply_to_parent=parent)


def run(kernel32, cfg=None, platform="win32", executable=EXE):
    err = io.StringIO()
    result = qos.apply_process_qos(cfg or config(), api=FakeApi(kernel32), platform=platform, executable=executable, stderr=err)
    return result, err.getvalue()


def sets(kernel32):
    return [c for c in kernel32.calls if c[0] == "Set"]


def test_calls_set_process_information_with_throttling_class_and_off_mask():
    k = FakeKernel32()
    result, err = run(k)
    assert sets(k) == [("Set", CURRENT, 4, 1, 1, 0, ctypes.sizeof(qos.PowerThrottlingState))]
    assert result == {"self": True, "parent": None} and err == ""


def test_api_failure_is_one_stderr_line_with_only_api_name_and_code_and_does_not_raise():
    k = FakeKernel32(set_ok=False)
    result, err = run(k)
    assert result["self"] is False
    assert err == "process_qos: SetProcessInformation failed, win32 error 5\n"
    assert len(err.splitlines()) == 1


def test_read_back_failure_is_one_line_naming_get_process_information():
    result, err = run(FakeKernel32(get_ok=False))
    assert err == "process_qos: GetProcessInformation failed, win32 error 5\n" and result["self"] is False


def test_unexpected_exception_never_escapes():
    class Boom(FakeKernel32):
        def GetCurrentProcess(self):
            raise OSError("secret path C:\\Users\\x")

    result, err = run(Boom())
    assert err == "process_qos: unexpected OSError\n" and "secret" not in err


def test_non_windows_never_touches_ctypes_api(monkeypatch):
    def forbidden(*_a, **_k):
        raise AssertionError("ctypes API used on a non-Windows platform")

    monkeypatch.setattr(qos, "load_kernel32", forbidden)
    for name in ("linux", "darwin"):
        err = io.StringIO()
        assert qos.apply_process_qos(config(parent=True), platform=name, stderr=err) == {"self": None, "parent": None}
        assert err.getvalue() == ""


def test_disabled_does_nothing():
    k = FakeKernel32()
    assert run(k, config(enabled=False))[0] == {"self": None, "parent": None} and k.calls == []


def test_parent_not_opened_when_apply_to_parent_is_false():
    k = FakeKernel32()
    run(k, config(parent=False))
    assert not [c for c in k.calls if c[0] in ("OpenProcess", "Image")]


def test_parent_with_different_image_is_not_touched():
    for foreign in (r"C:\Windows\System32\cmd.exe", r"C:\Program Files\WindowsApps\wt.exe", r"C:\Windows\explorer.exe"):
        k = FakeKernel32(parent_image=foreign)
        result, err = run(k, config(parent=True))
        assert result == {"self": True, "parent": False} and err == ""
        assert [c[1] for c in sets(k)] == [CURRENT], foreign
        assert ("CloseHandle", PARENT_HANDLE) in k.calls


@pytest.mark.skipif(sys.platform != "win32", reason="so khớp đường dẫn không phân biệt hoa thường là hành vi của Windows (os.path.normcase)")
def test_parent_with_same_image_gets_both_applied_case_insensitively():
    k = FakeKernel32(parent_image=EXE.upper())
    result, err = run(k, config(parent=True))
    assert result == {"self": True, "parent": True} and err == ""
    assert [c[1] for c in sets(k)] == [CURRENT, PARENT_HANDLE]
    assert all(c[2:6] == (4, 1, 1, 0) for c in sets(k))


def test_parent_open_failure_is_one_line_and_self_still_applied():
    result, err = run(FakeKernel32(open_ok=False), config(parent=True))
    assert result == {"self": True, "parent": False}
    assert err == "process_qos: OpenProcess failed, win32 error 5\n"


@pytest.mark.parametrize("values", [None, {}, {"enabled": True}, {"apply_to_parent": False},
                                    {"enabled": "yes", "apply_to_parent": False}, {"enabled": 1, "apply_to_parent": False},
                                    {"enabled": True, "apply_to_parent": "no"}, {"enabled": True, "apply_to_parent": False, "extra": 1}])
def test_bad_config_section_is_a_clear_value_error(values):
    with pytest.raises(ValueError, match=r"\[process_qos\]"):
        qos.ProcessQosConfig.from_values(values)


def test_good_config_section():
    assert qos.ProcessQosConfig.from_values({"enabled": True, "apply_to_parent": False}) == config()


def test_engine_toml_ships_enabled_and_parent_off():
    import tomllib

    values = tomllib.loads((ENGINE_DIR / "configs" / "engine.toml").read_text(encoding="utf-8"))["process_qos"]
    assert values == {"enabled": True, "apply_to_parent": False}
