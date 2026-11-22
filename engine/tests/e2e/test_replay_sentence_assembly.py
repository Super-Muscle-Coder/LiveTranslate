r"""E-027: `engine replay` thật (gói thật, onnxruntime thật) trên MỘT clip dev `v5dev-vi-longform-v3` (vi-dev-001, 88 s), cờ sentence_assembly tắt rồi bật (LT_SENTENCE_ASSEMBLY=0/1).
Không đọc v5test-*. Tệp dữ liệu chỉ đọc; data_root là thư mục tạm.

Bật:  $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs_v5"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
      (gói vad, asr-vi, mt-envit5 lấy ở LT_PACKS_V4_DIR, mặc định E:\LiveTranslate_models\packs_release_v4)
      engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_replay_sentence_assembly.py -m e2e -s -q
"""
from __future__ import annotations

import json
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

ENGINE_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = ENGINE_DIR / "main.py"
CLIP = Path(r"E:\LiveTranslateData\datasets\v5dev-vi-longform-v3\audio\vi-dev-001.wav")
TUNING = {"asr_threads": 2, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
V4_PACKS = ("vad-silero-1.0.0.zip", "asr-vi-zipformer-1.0.0.zip", "mt-envit5-1.1.0.zip")
PUNCT_PACK = "punct-horizon-small-1.0.0.zip"


def run_engine(data_root: Path, flag: str | None, *args: str, timeout: float = 1200) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("LT_SENTENCE_ASSEMBLY", None)
    if flag is not None:
        env["LT_SENTENCE_ASSEMBLY"] = flag
    return subprocess.run([sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(data_root), *args],
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=timeout)


@pytest.fixture(scope="module")
def data_root(e2e_dirs, tmp_path_factory) -> Path:
    packs_v5, _ = e2e_dirs
    v4 = Path(os.environ.get("LT_PACKS_V4_DIR", r"E:\LiveTranslate_models\packs_release_v4"))
    if not CLIP.is_file() or not (Path(packs_v5) / PUNCT_PACK).is_file() or not all((v4 / name).is_file() for name in V4_PACKS):
        pytest.skip("needs the dev clip, the punct pack in LT_PACKS_DIR and the v4 release packs")
    root = tmp_path_factory.mktemp("e2e_sa") / "data_root"
    for archive in [v4 / name for name in V4_PACKS] + [Path(packs_v5) / PUNCT_PACK]:
        result = run_engine(root, None, "import-pack", "--archive_path", str(archive))
        assert result.returncode == 0, result.stdout + result.stderr[-2000:]
    return root


def replay(data_root: Path, flag: str, tmp_path: Path):
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(CLIP), "realtime_factor": 1.0},
               "direction": {"source_lang": "vi", "target_lang": "en"}, "log_text": True, "tuning": TUNING}
    path = tmp_path / f"request_{flag}.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    result = run_engine(data_root, flag, "replay", "--input", str(path))
    assert result.returncode == 0, result.stdout + result.stderr[-3000:]
    summary = json.loads(result.stdout.splitlines()[-1])
    events = [json.loads(line) for line in Path(summary["log_path"]).read_text(encoding="utf-8").splitlines()]
    return summary, events


def of(events, name):
    return [e for e in events if e["event"] == name]


@pytest.fixture(scope="module")
def runs(data_root, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("req")
    return {flag: replay(data_root, flag, tmp) for flag in ("0", "1")}


def test_flag_off_is_the_4_0_x_path(runs):
    summary, events = runs["0"]
    assert (summary["ended_reason"], summary["error_code"], summary["chunks_dropped"]) == ("source_ended", None, 0)
    assert of(events, "sentence_committed") == [] and of(events, "punct_applied") == []
    assert [e["detail"] for e in of(events, "pack_loaded") if e["stage"] == "pack" and "punct" in (e["detail"] or "")] == []
    finals = of(events, "final_emitted")
    assert finals and all(re.fullmatch(r"decode_ms=\d+\.\d;lane=1", e["detail"]) for e in finals)
    assert summary["final_segment_count"] == len(finals) == summary["translated_segment_count"]


def test_flag_on_commits_sentences_with_the_punctuation_model(runs, capsys):
    summary, events = runs["1"]
    assert (summary["ended_reason"], summary["error_code"], summary["chunks_dropped"]) == ("source_ended", None, 0)
    assert any(e["detail"].startswith("punct-horizon-small@") for e in of(events, "pack_loaded"))
    committed, applied, finals = of(events, "sentence_committed"), of(events, "punct_applied"), of(events, "final_emitted")
    assert committed and applied and len(finals) == len(committed) == summary["final_segment_count"] == summary["translated_segment_count"]
    assert [e["segment_id"] for e in committed] == [e["segment_id"] for e in finals]
    assert all(re.fullmatch(r"reason=(model|pause|cap|flush);words=\d+;segments=\d+;lookahead=\d+;mark=(\.|\?|!|,|none)", e["detail"]) for e in committed)
    reasons = {}
    for e in committed:
        reasons[e["detail"].split(";")[0]] = reasons.get(e["detail"].split(";")[0], 0) + 1
    words = [int(e["detail"].split(";")[1].split("=")[1]) for e in committed]
    run_ms = sorted(e["value_ms"] for e in applied)
    # Câu có dấu và chữ hoa của mô hình (log_text bật trong phiên đo này)
    assert all(e["text"] and e["text"][0].isupper() for e in finals)
    off_finals = len(of(runs["0"][1], "final_emitted"))
    with capsys.disabled():
        print(f"\nE-027 replay vi-dev-001 (88 s): flag off {off_finals} finals; flag on {len(finals)} sentences, reasons {reasons}, "
              f"words/sentence median {statistics.median(words)} (min {min(words)}, max {max(words)}), "
              f"punct_applied n={len(applied)} p50 {run_ms[len(run_ms) // 2]:.0f} ms p95 {run_ms[int(len(run_ms) * 0.95) - 1]:.0f} ms")
        for e in finals[:4]:
            print("   ", ascii(e["text"]))
    assert statistics.median(words) > 3
