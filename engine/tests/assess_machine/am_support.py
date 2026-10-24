"""Cổng giả cho assess_machine: ghi lại lời gọi, không có âm thanh nào (điều cấm 4)."""
from __future__ import annotations

import threading

from workflows.assess_machine import adapters
from workflows.assess_machine.adapters import ProfileStore
from workflows.assess_machine.entities import AssessMachineConfig, PortFailure
from workflows.assess_machine.routers import AssessMachineRouter


def make_config(profile_file: str, **overrides) -> AssessMachineConfig:
    return AssessMachineConfig.from_values(profile_file, {**adapters.read_workflow_configs(), **overrides})


def hardware(**overrides) -> dict:
    report = {
        "os_name": "Windows 11", "os_build": "26100", "cpu_name": "Test CPU", "cpu_physical_cores": 6, "cpu_logical_threads": 12,
        "cpu_has_avx2": True, "ram_total_mb": 16000, "ram_stick_count": 2, "ram_channel_mode": "dual_or_more", "disk_free_mb": 1000,
        "webview2_version": "1.0", "power_source": "ac",
    }
    report.update(overrides)
    return report


def pack(pack_id="asr-vi", version="1.0.0", size=1000, integrity="ok") -> dict:
    return {
        "pack_id": pack_id, "version": version, "kind": "asr", "languages": ["vi"], "directions": [], "engine_type": "sherpa_streaming",
        "min_tier": "minimum", "size_bytes": size, "integrity": integrity, "license_name": "x", "bundled": False,
    }


def clip(language="vi", rtf=0.5, finalize=800, translate=200) -> dict:
    return {"language": language, "audio_ms": 10000, "asr_rtf": rtf, "finalize_ms": finalize, "translate_ms": translate}


class FakeClock:
    def __init__(self, now=1_700_000_000_000):
        self.now = now

    def wall_ms(self):
        self.now += 1
        return self.now


class Log:
    def __init__(self):
        self.events = []

    def emit(self, stage, event, **fields):
        self.events.append({"stage": stage, "event": event, **fields})


class FakeHardware:
    def __init__(self, ports):
        self._ports = ports

    def get_report_local(self):
        self._ports.calls.append("hardware")
        return self._ports.hardware_result()


class FakePacks:
    def __init__(self, ports):
        self._ports = ports

    def list_installed_local(self):
        self._ports.calls.append("packs")
        return self._ports.packs_result()


class FakeLive:
    def __init__(self, ports):
        self._ports = ports

    def run_calibration(self, request):
        self._ports.calls.append("calibrate")
        self._ports.calibration_requests.append(request)
        self._ports.calibration_entered.set()
        self._ports.calibration_release.wait(10)
        return self._ports.calibration_result()

    def apply_profile(self, profile):
        self._ports.calls.append("apply")
        self._ports.applied.append(profile)
        return self._ports.apply_result()


class FakePorts:
    def __init__(self):
        self.calls: list[str] = []
        self.applied: list[dict] = []
        self.calibration_requests: list[dict] = []
        self.hw = hardware()
        self.packs = [pack()]
        self.clips = [clip("vi"), clip("en")]
        self.hardware_result = lambda: (200, dict(self.hw))
        self.packs_result = lambda: (200, list(self.packs))
        self.calibration_result = lambda: (200, {"tuning": self.calibration_requests[-1]["tuning"], "clips": list(self.clips)})
        self.apply_result = lambda: (200, None)
        self.calibration_entered = threading.Event()
        self.calibration_release = threading.Event()
        self.calibration_release.set()

    def count(self, name: str) -> int:
        return self.calls.count(name)


class Rig:
    def __init__(self, tmp_path, **config_overrides):
        self.path = str(tmp_path / "data" / "machine_profile.json")
        self.ports = FakePorts()
        self.log = Log()
        self.clock = FakeClock()
        self.config = make_config(self.path, **config_overrides)
        self.router = AssessMachineRouter(
            self.config, self.log, FakeHardware(self.ports), FakePacks(self.ports), FakeLive(self.ports), clock=self.clock,
        )
        self.store = ProfileStore(self.path)

    def assess(self, force=False):
        return self.router.run_assessment({"force_recalibration": force})

    def assess_ok(self, force=False) -> dict:
        label, body = self.assess(force)
        assert label == 200, body
        return body

    def set_tier(self, tier):
        return self.router.set_tier({"tier": tier})


__all__ = ["PortFailure"]
