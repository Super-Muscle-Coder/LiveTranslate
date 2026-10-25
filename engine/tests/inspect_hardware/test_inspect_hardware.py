"""inspect_hardware (E-008): probe giả cho mọi tình huống; một test Windows thật; không rò trường lạ."""
from __future__ import annotations

import subprocess
import sys

import pytest

from workflows.inspect_hardware import adapters
from workflows.inspect_hardware.adapters import WindowsHardwareProbe, count_cores, parse_stick_lines, read_workflow_configs
from workflows.inspect_hardware.entities import HARDWARE_REPORT_KEYS, InspectHardwareConfig, validate_report_dict
from workflows.inspect_hardware.routers import InspectHardwareRouter


class FakeProbe:
    def __init__(self, **values):
        self.values = {
            "os_version": (10, 26100), "cpu_name": "Test CPU", "core_counts": (6, 12), "has_avx2": True, "ram_total_mb": 16000,
            "ram_stick_count": 2, "disk_free_mb": 100000, "webview2_version": "120.0.1", "ac_line_status": 1,
        }
        self.values.update(values)
        self.disk_paths = []

    def _get(self, name):
        value = self.values[name]
        if isinstance(value, Exception):
            raise value
        return value

    def os_version(self):
        return self._get("os_version")

    def cpu_name(self):
        return self._get("cpu_name")

    def core_counts(self):
        return self._get("core_counts")

    def has_avx2(self):
        return self._get("has_avx2")

    def ram_total_mb(self):
        return self._get("ram_total_mb")

    def ram_stick_count(self):
        return self._get("ram_stick_count")

    def disk_free_mb(self, path):
        self.disk_paths.append(path)
        return self._get("disk_free_mb")

    def webview2_version(self):
        return self._get("webview2_version")

    def ac_line_status(self):
        return self._get("ac_line_status")


class Log:
    def __init__(self, fail=False):
        self.events, self.fail = [], fail

    def emit(self, stage, event, **fields):
        if self.fail:
            raise RuntimeError("log down")
        self.events.append({"stage": stage, "event": event, **fields})


def make(probe=None, log=None, data_root="C:\\data"):
    config = InspectHardwareConfig.from_values(data_root, read_workflow_configs())
    log = log or Log()
    return InspectHardwareRouter(config, log, probe=probe or FakeProbe()), log


def report(**values):
    label, body = make(FakeProbe(**values))[0].get_report_http()
    assert label == 200, body
    return body


def test_normal_report_has_exactly_the_twelve_keys_and_expected_values():
    body = report()
    assert list(body) == list(HARDWARE_REPORT_KEYS) and len(body) == 12
    assert body == {
        "os_name": "Windows 11", "os_build": "26100", "cpu_name": "Test CPU", "cpu_physical_cores": 6, "cpu_logical_threads": 12,
        "cpu_has_avx2": True, "ram_total_mb": 16000, "ram_stick_count": 2, "ram_channel_mode": "dual_or_more", "disk_free_mb": 100000,
        "webview2_version": "120.0.1", "power_source": "ac",
    }


@pytest.mark.parametrize("build,expected", [(19045, "Windows 10"), (21999, "Windows 10"), (22000, "Windows 11"), (26100, "Windows 11")])
def test_windows_10_and_11_boundary_at_build_22000(build, expected):
    assert report(os_version=(10, build))["os_name"] == expected


@pytest.mark.parametrize("sticks,mode", [(1, "single"), (2, "dual_or_more"), (4, "dual_or_more"), (None, "unknown")])
def test_ram_stick_count_decides_channel_mode(sticks, mode):
    body = report(ram_stick_count=sticks)
    assert body["ram_stick_count"] == sticks and body["ram_channel_mode"] == mode


def test_unreadable_stick_count_is_unknown_not_an_error():
    body = report(ram_stick_count=RuntimeError("wmi"))
    assert body["ram_stick_count"] is None and body["ram_channel_mode"] == "unknown"
    body = report(ram_stick_count=0)
    assert body["ram_stick_count"] is None and body["ram_channel_mode"] == "unknown"


def test_missing_avx2_and_unreadable_avx2_both_report_false():
    assert report(has_avx2=False)["cpu_has_avx2"] is False
    assert report(has_avx2=OSError("x"))["cpu_has_avx2"] is False


@pytest.mark.parametrize("status,expected", [(1, "ac"), (0, "battery"), (255, "unknown"), (None, "unknown")])
def test_power_source_from_ac_line_status(status, expected):
    assert report(ac_line_status=status)["power_source"] == expected


def test_no_webview2_is_null_and_unreadable_optional_texts_degrade():
    assert report(webview2_version=None)["webview2_version"] is None
    body = report(webview2_version=OSError("x"), cpu_name=OSError("x"), os_version=OSError("x"))
    assert body["webview2_version"] is None and body["cpu_name"] == "unknown"
    assert body["os_name"] == "unknown" and body["os_build"] == "unknown"


@pytest.mark.parametrize("override", [
    {"core_counts": OSError("x")}, {"ram_total_mb": OSError("x")}, {"disk_free_mb": OSError("x")},
    {"core_counts": (0, 0)}, {"core_counts": (8, 4)}, {"ram_total_mb": 0},
])
def test_unreadable_required_numbers_are_internal_errors(override):
    label, body = make(FakeProbe(**override))[0].get_report_http()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    assert set(body) == {"code", "message", "details"}


def test_disk_is_measured_on_the_data_root():
    probe = FakeProbe()
    make(probe, data_root="D:\\my data")[0].get_report_local()
    assert probe.disk_paths == ["D:\\my data"]


def test_one_hardware_inspected_event_per_read_with_only_short_non_identifying_flags():
    router, log = make(FakeProbe(cpu_name="Secret CPU Name"))
    router.get_report_http()
    router.get_report_local()
    assert [e["event"] for e in log.events] == ["hardware_inspected", "hardware_inspected"]
    event = log.events[0]
    assert event["stage"] == "machine" and event["detail"] == "avx2=1;sticks=2;channel=dual_or_more;power=ac;webview2=1"
    assert "Secret" not in str(log.events) and "Windows" not in str(log.events)
    assert "text" not in event


def test_a_failing_event_log_does_not_break_the_report(capfd):
    router, _ = make(log=Log(fail=True))
    assert router.get_report_http()[0] == 200
    assert router.get_report_http()[0] == 200
    assert capfd.readouterr().err.count("event log failed") == 1


def test_http_and_local_endpoints_return_the_same_shape():
    router, _ = make()
    assert router.get_report_http() == router.get_report_local()


def test_report_never_gets_extra_or_identifying_keys():
    for key in ("serial", "user_name", "machine_name", "mac"):
        assert key not in report()
    data = dict(report())
    data["serial"] = "X"
    with pytest.raises(ValueError):
        validate_report_dict(data)
    data = dict(report())
    data["power_source"] = "solar"
    with pytest.raises(ValueError):
        validate_report_dict(data)


# ---- hàm thuần của adapter ----

def _record(mask: int, groups: int = 1) -> bytes:
    body = bytearray(32 + 16 * groups)
    body[4:8] = len(body).to_bytes(4, "little")
    body[30:32] = groups.to_bytes(2, "little")
    for i in range(groups):
        body[32 + 16 * i: 40 + 16 * i] = mask.to_bytes(8, "little")
    return bytes(body)


def test_count_cores_counts_records_and_mask_bits():
    raw = _record(0b11) * 2 + _record(0b1)
    assert count_cores(raw) == (3, 5)
    assert count_cores(_record(0b1111, groups=2)) == (1, 8)
    assert count_cores(b"") == (0, 0)


def test_count_cores_stops_on_a_zero_size_record():
    assert count_cores(_record(0b11) + bytes(64)) == (1, 2)


@pytest.mark.parametrize("text,expected", [
    ("8589934592\r\n8589934592\r\n", 2), ("8589934592\n", 1), ("", None), ("\n\n", None), ("abc\n", None),
    ("8589934592\nx\n", None), ("0\n", None), ("-5\n", None),
])
def test_parse_stick_lines(text, expected):
    assert parse_stick_lines(text) == expected


def test_wmi_timeout_and_errors_give_none_without_raising(monkeypatch):
    config = InspectHardwareConfig.from_values("C:\\data", read_workflow_configs())
    probe = WindowsHardwareProbe(config)
    seen = {}

    def hang(*args, **kwargs):
        seen.update(kwargs)
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(adapters.subprocess, "run", hang)
    assert probe.ram_stick_count() is None
    assert seen["timeout"] == config.wmi_timeout_s == 8 and seen["stdin"] == subprocess.DEVNULL

    def missing(*args, **kwargs):
        raise FileNotFoundError("no powershell")

    monkeypatch.setattr(adapters.subprocess, "run", missing)
    assert probe.ram_stick_count() is None

    class Done:
        returncode, stdout = 1, "8589934592\n"

    monkeypatch.setattr(adapters.subprocess, "run", lambda *a, **k: Done())
    assert probe.ram_stick_count() is None


@pytest.mark.skipif(sys.platform != "win32", reason="subprocess creationflags (CREATE_NO_WINDOW) exists only on Windows")
def test_a_hung_powershell_is_cut_at_the_timeout_not_waited_for(monkeypatch):
    """Thời gian thật: lệnh con ngủ lâu hơn hạn thì trả None sau hạn, không treo."""
    config = InspectHardwareConfig.from_values("C:\\data", {**read_workflow_configs(), "wmi_timeout_s": 0.5})
    real_run = subprocess.run

    def sleeper(args, **kwargs):
        return real_run([sys.executable, "-c", "import time; time.sleep(30)"], **kwargs)

    monkeypatch.setattr(adapters.subprocess, "run", sleeper)
    import time

    start = time.monotonic()
    assert WindowsHardwareProbe(config).ram_stick_count() is None
    assert time.monotonic() - start < 10


# ---- máy thật ----

@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_real_windows_probe_gives_a_plausible_report(tmp_path):
    config = InspectHardwareConfig.from_values(str(tmp_path / "not_yet_created"), read_workflow_configs())
    router = InspectHardwareRouter(config, Log())
    label, body = router.get_report_http()
    assert label == 200, body
    validate_report_dict(body)
    assert body["cpu_logical_threads"] >= body["cpu_physical_cores"] >= 1
    assert body["ram_total_mb"] > 0 and body["disk_free_mb"] > 0
    assert body["os_name"] in ("Windows 10", "Windows 11") and body["os_build"].isdigit()
    assert body["cpu_name"] not in ("", "unknown")
    assert body["ram_channel_mode"] in ("single", "dual_or_more", "unknown")
    assert (body["ram_stick_count"] is None) == (body["ram_channel_mode"] == "unknown")
