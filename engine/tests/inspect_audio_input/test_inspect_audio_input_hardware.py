"""Kiểm trên thiết bị thu thật. Bỏ qua mặc định; bật bằng biến môi trường LT_HARDWARE_TESTS=1 (không sửa pytest.ini)."""
from __future__ import annotations

import os

import pytest

from iai_support import make_router, probe
from workflows.inspect_audio_input.adapters import SoundDeviceBackend

pytestmark = pytest.mark.skipif(os.environ.get("LT_HARDWARE_TESTS") != "1", reason="needs a real microphone (LT_HARDWARE_TESTS=1)")


def test_real_devices_and_probe(capsys):
    router = make_router(SoundDeviceBackend())
    code, devices = router.list_devices()
    result = probe(router, duration_ms=1500)
    with capsys.disabled():
        print("\nHW devices:")
        for d in devices:
            print("  ", d)
        print("HW probe:", result)
    assert code == 200 and devices
    assert result[0] == 200
    assert result[1]["status"] in {"ok", "digital_silence", "too_quiet", "open_failed"}
