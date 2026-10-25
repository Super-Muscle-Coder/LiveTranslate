"""translate_live.CalibrationClips (K4): thư mục tạm thật, tệp WAV tạo bằng wave của thư viện chuẩn từ im lặng chỉ để thử định dạng
(không phải đoạn hiệu chuẩn; không đi vào số đo nào)."""
from __future__ import annotations

import wave

import pytest

from workflows.translate_live.adapters import CalibrationClips
from workflows.translate_live.entities import ClipInvalid, ClipMissing

RATE = 16000
CHANNELS = 1


def write_wav(path, *, rate=RATE, channels=CHANNELS, width=2, frames=RATE // 2):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(width)
        out.setframerate(rate)
        out.writeframes(b"\x00" * (frames * channels * width))


@pytest.fixture
def clips(tmp_path):
    return CalibrationClips(str(tmp_path), RATE, CHANNELS)


def test_a_missing_file_is_clip_missing(clips):
    with pytest.raises(ClipMissing):
        clips.path_of("cal_vi.wav")


def test_a_directory_in_place_of_the_file_is_clip_missing(tmp_path, clips):
    (tmp_path / "cal_vi.wav").mkdir()
    with pytest.raises(ClipMissing):
        clips.path_of("cal_vi.wav")


def test_an_existing_file_resolves_to_its_path(tmp_path, clips):
    write_wav(tmp_path / "cal_vi.wav")
    assert clips.path_of("cal_vi.wav") == str(tmp_path / "cal_vi.wav")


def test_a_file_that_is_not_a_wav_is_clip_invalid(tmp_path, clips):
    (tmp_path / "bad.wav").write_bytes(b"this is not a wav file at all")
    with pytest.raises(ClipInvalid):
        clips.duration_ms(clips.path_of("bad.wav"))


def test_an_empty_file_is_clip_invalid(tmp_path, clips):
    (tmp_path / "empty.wav").write_bytes(b"")
    with pytest.raises(ClipInvalid):
        clips.duration_ms(clips.path_of("empty.wav"))


def test_a_valid_wav_reports_its_duration(tmp_path, clips):
    write_wav(tmp_path / "ok.wav", frames=RATE * 3 // 2)
    assert clips.duration_ms(clips.path_of("ok.wav")) == 1500


@pytest.mark.parametrize("kwargs", [{"rate": 44100}, {"rate": 8000}, {"channels": 2}, {"width": 1}, {"width": 4}])
def test_a_wav_that_is_not_16k_mono_16bit_is_clip_invalid(tmp_path, clips, kwargs):
    write_wav(tmp_path / "wrong.wav", **kwargs)
    with pytest.raises(ClipInvalid):
        clips.duration_ms(clips.path_of("wrong.wav"))
