"""Main của bench cho B-009: lệnh con `text-score`, ráp nối với run_text_eval thật (engine giả), mã thoát. Không COMET thật."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
sys.path.insert(0, str(BENCH_DIR / "tests" / "run_text_eval"))
sys.path.insert(0, str(BENCH_DIR / "tests" / "score_text_eval"))

from te_support import DIRECTION, FAKE_ENGINE, write_sentences  # noqa: E402
from ts_support import write_meta  # noqa: E402


def run_main(*args: str, env: dict | None = None):
    return subprocess.run([sys.executable, str(MAIN_PY), *args], capture_output=True, text=True, encoding="utf-8",
                          timeout=300, env=env)


def one_line(result) -> object:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    return json.loads(lines[0])


def test_text_score_is_a_registered_command():
    import main

    assert main.CLI_COMMANDS["text-score"] is main.text_score_command


def test_text_score_without_input_is_400_exit_2():
    result = run_main("text-score")
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_text_score_with_an_unreadable_input_is_400_exit_2(tmp_path):
    result = run_main("text-score", "--input", str(tmp_path / "missing.json"))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_text_score_with_a_relative_path_is_400_exit_2(tmp_path):
    path = tmp_path / "order.json"
    path.write_text(json.dumps({"run_dir": "relative", "meta_path": str(tmp_path / "m.jsonl")}), encoding="utf-8")
    result = run_main("text-score", "--input", str(path))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_text_score_with_a_run_dir_that_has_no_manifest_is_404_exit_3(tmp_path):
    (tmp_path / "run").mkdir()
    path = tmp_path / "order.json"
    path.write_text(json.dumps({"run_dir": str(tmp_path / "run"), "meta_path": str(tmp_path / "m.jsonl")}), encoding="utf-8")
    result = run_main("text-score", "--input", str(path))
    assert result.returncode == 3 and one_line(result)["code"] == "ERR_NOT_FOUND"


def test_the_router_wiring_reads_the_manifest_through_the_real_run_text_eval_endpoint(tmp_path):
    """Ráp nối Main: dựng một lần chạy bằng run_text_eval thật (engine giả) rồi chấm qua `read_text_eval_manifest` thật."""
    import main
    from te_support import make_stack

    stack = make_stack(tmp_path)
    label, manifest = stack.router.run_cli(stack.order())
    assert label == 200, manifest
    run_dir = tmp_path / "out" / manifest["run_id"]
    meta = write_meta(tmp_path / "meta.jsonl", {r: (False, []) for r in ("s-001", "s-002", "s-003", "s-004", "s-005")})
    context = main.BenchContext(bench_dir=BENCH_DIR, comet_python="bench/comet/.venv/Scripts/python.exe",
                                comet_model_dir=str(tmp_path / "no-comet"))
    router = main.score_text_eval_router(context)
    # ba câu vi có tham chiếu -> COMET cần mô hình, thư mục không có -> 404 đúng nhánh (không chạy COMET thật)
    label, body = router.score_cli({"run_dir": str(run_dir), "meta_path": str(meta)})
    assert label == 404 and body["details"] == "comet_model_dir"
    assert FAKE_ENGINE.is_file() and DIRECTION["source_lang"] == "vi" and not (run_dir / "text_score.json").exists()


def test_the_router_wiring_scores_and_writes_text_score_json_with_the_real_manifest_endpoint(tmp_path, monkeypatch):
    import main
    from te_support import make_stack
    from workflows.score_text_eval.adapters import CometScorer

    monkeypatch.setattr(CometScorer, "scores", lambda self, items: [0.5] * len(items))       # COMET giả: chỉ kiểm ráp nối
    stack = make_stack(tmp_path)
    label, manifest = stack.router.run_cli(stack.order())
    assert label == 200, manifest
    run_dir = tmp_path / "out" / manifest["run_id"]
    meta = write_meta(tmp_path / "meta.jsonl", {r: (r == "s-003", []) for r in ("s-001", "s-002", "s-003", "s-004", "s-005")})
    context = main.BenchContext(bench_dir=BENCH_DIR, comet_python="bench/comet/.venv/Scripts/python.exe",
                                comet_model_dir=str(tmp_path / "no-comet"))
    label, body = main.score_text_eval_router(context).score_cli({"run_dir": str(run_dir), "meta_path": str(meta)})
    assert label == 200, body
    assert [s["sentence_id"] for s in body["sentence_scores"]] == manifest["sentence_ids"]
    assert body["owner_rewritten"]["sentences"] == 1 and body["comet_model"].startswith("Unbabel/wmt22-comet-da")
    assert json.loads((run_dir / "text_score.json").read_text(encoding="utf-8")) == body
