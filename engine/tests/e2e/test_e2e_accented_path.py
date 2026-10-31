"""Đầu-cuối thật dưới data_root có dấu tiếng Việt và dấu cách (Bảng 6.1 số 2, mức engine). Chỉ Windows."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from test_replay_e2e import PACKS, replay, run_engine, splice, vi_wavs, EN_WAVS

pytestmark = [pytest.mark.e2e, pytest.mark.skipif(sys.platform != "win32", reason="accented-path failure is Windows-only")]


@pytest.fixture(scope="module")
def accented_root(e2e_dirs, tmp_path_factory) -> Path:
    packs_dir, _ = e2e_dirs
    root = tmp_path_factory.mktemp("Thư mục thử nghiệm có dấu") / "dữ liệu ứng dụng"
    for pack in PACKS:
        result = run_engine(root, "import-pack", "--archive_path", str(Path(packs_dir) / f"{pack}-1.0.0.zip"))
        assert result.returncode == 0, result.stdout + result.stderr[-2000:]
    return root


def test_vi_to_en_under_accented_path(e2e_dirs, accented_root, tmp_path):
    summary, _ = replay(accented_root, splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav"), tmp_path,
                        {"source_lang": "vi", "target_lang": "en"}, True, 2.0)
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] == 3 and summary["translated_segment_count"] == 3
    assert summary["chunks_dropped"] == 0


def test_en_to_vi_under_accented_path(e2e_dirs, accented_root, tmp_path):
    wav = splice([Path(e2e_dirs[1]) / EN_WAVS / "0.wav"], tmp_path / "in.wav")
    summary, _ = replay(accented_root, wav, tmp_path, {"source_lang": "en", "target_lang": "vi"}, True, 2.0)
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] >= 1
    assert summary["translated_segment_count"] == summary["final_segment_count"]
    assert summary["chunks_dropped"] == 0
