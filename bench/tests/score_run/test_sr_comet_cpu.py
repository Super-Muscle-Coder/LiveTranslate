"""score_comet.py chỉ chạy CPU (B-003b F2): thay `torch` và `comet` bằng đối tượng giả, không cần mô hình 2,2 GB."""
from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "comet" / "score_comet.py"


def run_script(tmp_path, monkeypatch) -> dict:
    captured: dict = {}

    class FakeOutput:
        scores = [0.5, 0.25]

    class FakeModel:
        def predict(self, items, **kwargs):
            captured.update(kwargs)
            return FakeOutput()

    torch = types.ModuleType("torch")
    torch.set_num_threads = lambda n: None
    comet = types.ModuleType("comet")
    comet.load_from_checkpoint = lambda path, **kwargs: FakeModel()
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "comet", comet)
    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "CUDA_VISIBLE_DEVICES"):
        monkeypatch.setenv(name, "")
    monkeypatch.chdir(tmp_path)
    comet_dir = tmp_path / "cdir"
    comet_dir.mkdir()
    job = tmp_path / "job.json"
    job.write_text(json.dumps({"comet_dir": str(comet_dir), "batch_size": 8, "threads": 2,
                               "items": [{"src": "a", "mt": "b", "ref": "c"}, {"src": "d", "mt": "e", "ref": "f"}]}),
                   encoding="utf-8")
    spec = importlib.util.spec_from_file_location("score_comet_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.main([str(job), str(tmp_path / "out.json")]) == 0
    assert json.loads((tmp_path / "out.json").read_text(encoding="utf-8")) == {"scores": [0.5, 0.25]}
    return captured


def test_comet_predict_runs_on_cpu_only(tmp_path, monkeypatch):
    kwargs = run_script(tmp_path, monkeypatch)
    assert kwargs["gpus"] == 0
    assert kwargs["batch_size"] == 8
