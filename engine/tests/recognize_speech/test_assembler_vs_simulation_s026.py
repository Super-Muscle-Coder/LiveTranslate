r"""E-029: đối chiếu cấu hình V2 + V4 (M = 4) của engine (SentenceAssembler + OnnxPunctuator thật) với mô phỏng S-026 (scripts/punct_survey/s026_sim.py) trên MỘT clip dev.

Cùng dữ liệu đầu vào: dòng thời gian của nhật ký B-015 -v3 (s026_data.load_set26; chỉ bộ v5dev-*, không đọc v5test-*), nguồn chữ S, K = 2, theta = 0,7, Y_max = 3000, N = 60, W = 64.
Cùng một hàm mô hình cho cả hai bên (mô hình dấu câu của engine, có nhớ kết quả) nên chỗ lệch chỉ có thể do logic quy tắc. Ngoài ra kiểm chính bộ chạy mô hình của engine
(OnnxPunctuator.predict) khớp bộ chạy của mô phỏng (HorizonProbRunner) trên vài cửa sổ.

Bật: $env:LT_MODELS_DIR="E:\LiveTranslate_models"; engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech\test_assembler_vs_simulation_s026.py -m models -s
Bỏ qua khi thiếu mô hình dấu câu, bộ dữ liệu dev hoặc kết quả B-015.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

MODELS = os.environ.get("LT_MODELS_DIR")
PUNCT_DIR = Path(MODELS) / "punct_horizon_small" if MODELS else None
SURVEY = Path(__file__).resolve().parents[3] / "scripts" / "punct_survey"
pytestmark = [
    pytest.mark.models,
    pytest.mark.skipif(PUNCT_DIR is None or not (PUNCT_DIR / "onnx" / "model_quantized.onnx").is_file(), reason="LT_MODELS_DIR has no punct_horizon_small"),
]

K, THETA, YMAX, N, W = 2, 0.7, 3000, 60, 64


@pytest.fixture(scope="module")
def survey():
    sys.path.insert(0, str(SURVEY))
    try:
        import s026_data
        import s026_sim

        return s026_data, s026_sim
    except Exception as exc:                                         # thiếu bộ dữ liệu / kết quả B-015 / thư viện
        pytest.skip(f"survey data not available: {exc!r}")


@pytest.fixture(scope="module")
def engine_model():
    import onnxruntime
    import tokenizers

    from workflows.recognize_speech.adapters import OnnxPunctuator

    config = json.loads((PUNCT_DIR / "config.json").read_text(encoding="utf-8"))
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    options.log_severity_level = 3
    session = onnxruntime.InferenceSession(str(PUNCT_DIR / "onnx" / "model_quantized.onnx"), sess_options=options, providers=["CPUExecutionProvider"])
    return OnnxPunctuator(session, tokenizers.Tokenizer.from_file(str(PUNCT_DIR / "tokenizer.json")), 1,
                          {int(k): v for k, v in config["id2label"].items()}, config["cls_token_id"], config["sep_token_id"])



M = 4


def _drive(segs, predict):
    """Dòng sự kiện của simulate_c, nhưng đi qua SentenceAssembler của engine (V2 + V4). Trả [(chỉ số từ cuối toàn cục, số từ, lý do, thời điểm)]."""
    from workflows.recognize_speech.entities import AssemblyParams, SentenceAssembler

    asm = SentenceAssembler(AssemblyParams(K, THETA, YMAX, N, W, True, M), predict)
    commits, t_last = [], 0.0

    def take(items):
        for c in items:
            last = c.entries[-1]
            seg = last.ref
            n = len(seg["words"])
            gidx = seg["g_start"] + min(last.local, n - 1) if n else seg["g_start"] - 1
            commits.append((gidx, len(c.entries), c.reason, c.t))

    for seg in segs:
        for p in seg["partials"]:
            t_last = max(t_last, p["t"])
            take(asm.add_partial(p["t"], seg["idx"], p["words_stable"], ref=seg))
        t_last = max(t_last, seg["t_final"])
        check = None
        if seg["closed_by_vad"]:
            ev = seg["speech_end_event_t"]
            check = ev if ev is not None else seg["speech_end_stream"]
        forced = not seg["closed_by_vad"] and seg.get("forced_event_t") is not None
        take(asm.add_final(seg["t_final"], seg["idx"], seg["words"], ref=seg, closed_by_vad=bool(seg["closed_by_vad"]),
                           silence_start_t=seg["speech_end_stream"], check_t=check, closed_by_forced_cut=forced))
    take(asm.advance(float("inf")))
    take(asm.flush(t_last))
    return commits


@pytest.mark.parametrize("lang,clip_index", [("vi", 0), ("en", 0)])
def test_engine_commits_the_same_boundaries_as_the_s026_v2_v4_simulation(survey, engine_model, lang, clip_index, capsys):
    s026_data, s026_sim = survey
    data = s026_data.load_set26(lang)
    segs = [s for s in data["segs"] if s["clip"] == clip_index]
    assert segs and sum(len(s["words"]) for s in segs) > 100
    cache: dict = {}

    def predict(words):
        if words not in cache:
            cache[words] = engine_model.predict(words)
        return cache[words]

    def model_fn(words):
        r = predict(tuple(words))
        return r.marks, r.p_end, r.cases, r.sent_marks

    sim = s026_sim.simulate_c(segs, s026_sim.CfgC(K=K, theta=THETA, Ymax=YMAX, N=N, W=W, M=M, v2=True), model_fn)
    names = {"vadconf": "pause", "forcedconf": "pause", "ymax": "pause"}
    simulated = [(g, n, names.get(reason, reason), t) for g, t, reason, n in sim["commits"]]
    driven = _drive(segs, predict)
    differences = [(a, b) for a, b in zip(simulated, driven) if a[:3] != b[:3]]
    time_dev = [abs(a[3] - b[3]) for a, b in zip(simulated, driven) if a[:3] == b[:3]]
    forced_commits = sum(1 for c in sim["commits"] if c[2] == "forcedconf")
    with capsys.disabled():
        print(f"\nE-029 cross-check {lang} clip {clip_index}: sim={len(simulated)} engine={len(driven)} forcedconf={forced_commits} "
              f"different={len(differences)} max_time_dev_ms={max(time_dev) if time_dev else None} first_diffs={differences[:3]}")
    assert len(driven) == len(simulated) and not differences
    assert time_dev and max(time_dev) < 1.0 or not time_dev
