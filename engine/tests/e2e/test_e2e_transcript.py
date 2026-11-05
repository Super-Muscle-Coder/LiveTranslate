"""E-012 đầu-cuối thật: phiên tệp >= 5 phút (các tệp test_wavs thật của nhà phát hành lặp lại, không âm thanh mô phỏng) rồi
GET /subtitles/transcript: số câu chốt = số final_emitted trong nhật ký = final_segment_count của tóm tắt phiên; số bản dịch = translated_segment_count.

    $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
    engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e\\test_e2e_transcript.py -m e2e -s -q
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))
sys.path.insert(0, str(ENGINE_DIR))

from test_e2e_subtitles_ws import ws_env  # noqa: E402,F401  (fixture)
from test_e2e_web import VI_EN, http_json, splice, vi_wavs  # noqa: E402

pytestmark = pytest.mark.e2e

TOKEN = "tok-e2e-transcript"
MIN_AUDIO_S = 300
REALTIME_FACTOR = 4.0
SESSION_TIMEOUT_S = 600
EVENT_FINAL = '"final_emitted"'


def _logged(log_dir: str, marker: str, session_id: str) -> list:
    found = []
    for path in Path(log_dir).glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if marker in line:
                event = json.loads(line)
                if event.get("session_id") == session_id:
                    found.append(event)
    return found


def test_transcript_after_a_five_minute_session_matches_the_log(ws_env, tmp_path):  # noqa: F811
    from web_support import make_config, running_server

    routers, models, log_dir = ws_env
    sources = vi_wavs(str(models))
    repeats = 25
    wav = splice(sources * repeats, tmp_path / "long.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": REALTIME_FACTOR},
               "lanes": [{"source_lang": "vi", "target_langs": ["en"]}], "log_text": False}
    with running_server(routers, make_config(), token=TOKEN) as (server, _):
        status, started = http_json(server, "POST", "/session/start", request, token=TOKEN)
        assert status == 200, started
        deadline = time.monotonic() + SESSION_TIMEOUT_S
        while True:
            assert time.monotonic() < deadline, "session never ended"
            time.sleep(1.0)
            if not http_json(server, "GET", "/session/current", token=TOKEN)[1]["active"]:
                break
        summary = http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]}, token=TOKEN)[1]
        status, transcript = http_json(server, "GET", "/subtitles/transcript", token=TOKEN, timeout=60)
    wav.unlink(missing_ok=True)

    assert status == 200 and list(transcript) == ["session_id", "last_seq", "truncated", "messages"]
    assert transcript["session_id"] == started["session_id"] and transcript["truncated"] is False
    kinds = [m["subtitle"]["kind"] for m in transcript["messages"]]
    finals, translations = kinds.count("source_final"), kinds.count("translation")
    logged_finals = _logged(log_dir, EVENT_FINAL, started["session_id"])
    seqs = [m["seq"] for m in transcript["messages"]]
    print(f"\nE012_E2E finals={finals} translations={translations} final_emitted_in_log={len(logged_finals)} "
          f"summary_finals={summary['final_segment_count']} summary_translated={summary['translated_segment_count']} "
          f"messages={len(seqs)} last_seq={transcript['last_seq']} audio_ms={summary['audio_duration_ms']}")
    assert summary["audio_duration_ms"] >= MIN_AUDIO_S * 1000
    assert finals == len(logged_finals) == summary["final_segment_count"] > 0
    assert translations == summary["translated_segment_count"]
    assert set(kinds) <= {"source_final", "translation"}
    assert seqs == sorted(set(seqs)) and seqs[-1] <= transcript["last_seq"]
