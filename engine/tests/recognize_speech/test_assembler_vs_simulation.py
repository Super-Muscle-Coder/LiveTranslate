r"""E-027: đối chiếu sổ từ của engine (SentenceAssembler + OnnxPunctuator thật) với mô phỏng S-024b (scripts/punct_survey/s024b_sim.py) trên MỘT clip dev.

Cùng dữ liệu đầu vào: dòng thời gian của nhật ký B-015 -v3 (s024_data.load_set; chỉ bộ v5dev-*, không đọc v5test-*), nguồn chữ S, K = 2, theta = 0,7, Y_max = 3000, N = 60, W = 64.
Cùng một hàm mô hình cho cả hai bên (mô hình dấu câu của engine, có nhớ kết quả) nên chỗ lệch chỉ có thể do logic quy tắc. Ngoài ra kiểm chính bộ chạy mô hình của engine
(OnnxPunctuator.predict) khớp bộ chạy của mô phỏng (HorizonProbRunner) trên vài cửa sổ.

Bật: $env:LT_MODELS_DIR="E:\LiveTranslate_models"; engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech\test_assembler_vs_simulation.py -m models -s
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
        import s024_data
        import s024b_model
        import s024b_sim

        return s024_data, s024b_model, s024b_sim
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


def _drive(segs, predict):
    """Dòng sự kiện của simulate_b, nhưng đi qua SentenceAssembler của engine. Trả [(chỉ số từ cuối toàn cục, số từ, lý do, thời điểm)]."""
    from workflows.recognize_speech.entities import AssemblyParams, SentenceAssembler

    asm = SentenceAssembler(AssemblyParams(K, THETA, YMAX, N, W), predict)
    commits, t_last = [], 0.0

    def take(items):
        for c in items:
            last = c.entries[-1]
            seg = last.ref
            n = len(seg["words"])
            gidx = seg["g_start"] + min(last.local, n - 1) if n else seg["g_start"] - 1
            commits.append((gidx, len(c.entries), "pause" if c.reason == "pause" else c.reason, c.t))

    for seg in segs:
        for p in seg["partials"]:
            t_last = max(t_last, p["t"])
            take(asm.add_partial(p["t"], seg["idx"], p["words_stable"], ref=seg))
        t_last = max(t_last, seg["t_final"])
        check = None
        if seg["closed_by_vad"]:
            ev = seg["speech_end_event_t"]
            check = ev if ev is not None else seg["speech_end_stream"]
        take(asm.add_final(seg["t_final"], seg["idx"], seg["words"], ref=seg, closed_by_vad=bool(seg["closed_by_vad"]),
                           silence_start_t=seg["speech_end_stream"], check_t=check))
    take(asm.advance(float("inf")))
    take(asm.flush(t_last))
    return commits


@pytest.mark.parametrize("lang,clip_index", [("vi", 0), ("en", 0)])
def test_engine_ledger_commits_the_same_boundaries_as_the_s024b_simulation(survey, engine_model, lang, clip_index, capsys):
    s024_data, s024b_model, s024b_sim = survey
    data = s024_data.load_set(lang)
    segs = [s for s in data["segs"] if s["clip"] == clip_index]
    assert segs and sum(len(s["words"]) for s in segs) > 100
    cache: dict = {}

    def predict(words):
        if words not in cache:
            cache[words] = engine_model.predict(words)
        return cache[words]

    def model_fn(words):
        result = predict(tuple(words))
        return result.marks, result.p_end

    sim = s024b_sim.simulate_b(segs, s024b_sim.CfgB(K=K, theta=THETA, Ymax=YMAX, N=N, src="S", W=W), model_fn)
    simulated = [(g, n, "pause" if reason in ("vadconf", "ymax") else reason, t) for g, t, reason, n in sim["commits"]]
    driven = _drive(segs, predict)
    deviation = {"sim_commits": len(simulated), "engine_commits": len(driven),
                 "differences": [(a, b) for a, b in zip(simulated, driven) if a != b][:5]}
    with capsys.disabled():
        print(f"\nE-027 cross-check {lang} clip {clip_index}: {deviation}")
    assert [c[:3] for c in driven] == [c[:3] for c in simulated]               # ranh giới (từ cuối, số từ, lý do) trùng từng cái
    assert [c[3] for c in driven] == pytest.approx([c[3] for c in simulated])  # cùng thời điểm chốt (cùng dữ liệu đầu vào, không quy đổi lại)
    assert any(c[2] == "model" for c in driven) and len(driven) >= 5


def test_engine_model_runner_matches_the_simulation_runner(survey, engine_model):
    s024_data, s024b_model, _ = survey
    sim_runner = s024b_model.HorizonProbRunner("horizon_small")
    data = s024_data.load_set("vi")
    words = [w for s in data["segs"][:12] for w in s["words"]]
    for start, size in ((0, 5), (3, 20), (10, 64), (40, 33)):
        window = tuple(words[start:start + size])
        marks, p_end = sim_runner.predict_marks_p(list(window))
        result = engine_model.predict(window)
        assert list(result.marks) == marks
        assert list(result.p_end) == pytest.approx(p_end, abs=1e-6)
