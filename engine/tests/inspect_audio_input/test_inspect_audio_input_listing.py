"""E-009b A8: danh sách micro chỉ giữ thiết bị dùng được (>= 1 kênh vào, host API MME hoặc Windows WASAPI, tên không bắt đầu bằng '@')."""
from __future__ import annotations

import pytest
from iai_support import FakeBackend, constant, make_device, make_router, probe

GOOD_MME = make_device(0, "Microphone (Realtek)", "MME", 44100, channels=2, is_default=True)
GOOD_WASAPI = make_device(1, "Microphone (Realtek)", "Windows WASAPI", 48000, channels=2)


def names(router):
    label, body = router.list_devices()
    assert label == 200
    return [(d["name"], d["host_api"]) for d in body]


def test_wdm_ks_and_directsound_devices_are_not_listed():
    backend = FakeBackend([
        GOOD_MME, GOOD_WASAPI,
        make_device(2, "Microphone (Realtek)", "Windows WDM-KS", 48000),
        make_device(3, "Microphone (Realtek)", "Windows DirectSound", 48000),
        make_device(4, "Mic", "WDM-KS", 48000),
    ])
    assert names(make_router(backend)) == [("Microphone (Realtek)", "MME"), ("Microphone (Realtek)", "Windows WASAPI")]


def test_devices_without_input_channels_are_not_listed():
    backend = FakeBackend([GOOD_MME, make_device(5, "Speakers", "MME", 48000, channels=0)])
    assert names(make_router(backend)) == [("Microphone (Realtek)", "MME")]


@pytest.mark.parametrize("name", ["@bthhfenum.sys,#2;%1 Hands-Free%0", "@"])
def test_raw_device_paths_starting_with_at_are_not_listed(name):
    backend = FakeBackend([GOOD_MME, make_device(6, name, "MME", 16000)])
    assert names(make_router(backend)) == [("Microphone (Realtek)", "MME")]


def test_other_names_are_never_filtered_by_content():
    """Tên đổi theo ngôn ngữ Windows: không lọc theo 'Microsoft Sound Mapper', 'Stereo Mix'... hay tên Việt."""
    odd = [make_device(i, n, "MME", 16000) for i, n in enumerate(["Microsoft Sound Mapper - Input", "Stereo Mix", "Micrô (USB)", "@x"], start=10)]
    assert [n for n, _ in names(make_router(FakeBackend(odd)))] == ["Microsoft Sound Mapper - Input", "Stereo Mix", "Micrô (USB)"]


def test_listed_host_apis_come_from_configuration():
    backend = FakeBackend([GOOD_MME, GOOD_WASAPI])
    assert names(make_router(backend, listed_host_apis=["MME"])) == [("Microphone (Realtek)", "MME")]
    assert names(make_router(backend, listed_host_apis=[])) == []


def test_probing_a_device_outside_the_list_is_424_and_never_records():
    backend = FakeBackend([GOOD_MME, make_device(2, "Mic", "Windows WDM-KS", 48000)], signal=constant(5000))
    router = make_router(backend)
    label, body = probe(router, "Mic", "Windows WDM-KS")
    assert label == 424 and body["code"] == "ERR_DEVICE_UNAVAILABLE"
    label, _ = probe(router, "Mic", None)
    assert label == 424 and backend.calls == []


def test_probing_a_listed_device_still_works():
    backend = FakeBackend([GOOD_MME, make_device(2, "Microphone (Realtek)", "Windows WDM-KS", 48000)], signal=constant(5000))
    label, body = probe(make_router(backend), "Microphone (Realtek)", None)
    assert label == 200 and body["status"] == "ok" and backend.calls[0][0] == 0


def test_default_device_that_is_filtered_out_cannot_be_probed_by_default():
    backend = FakeBackend([make_device(0, "@x", "MME", 16000, is_default=True), GOOD_WASAPI])
    label, body = probe(make_router(backend))
    assert label == 424
