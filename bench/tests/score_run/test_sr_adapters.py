"""Adapters của score_run: jiwer, sacrebleu, giao thức tiến trình con COMET (bằng tiến trình con giả) và COMET thật (cờ comet)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from sr_support import load_config

from workflows.score_run.adapters import ChrfScorer, CometScorer, ErrorCounter
from workflows.score_run.entities import RunMissing

FAKE_CHILD = Path(__file__).resolve().parent / "fakes" / "fake_comet_child.py"
BENCH_DIR = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------- jiwer
def test_word_errors_are_substitutions_deletions_and_insertions():
    counter = ErrorCounter()
    assert counter.word_errors(["a", "b", "c", "d"], ["a", "x", "c"]) == 2          # thay b, xóa d
    assert counter.word_errors(["a", "b"], ["a", "b", "c", "d"]) == 2               # chèn 2
    assert counter.word_errors(["a", "b"], ["a", "b"]) == 0


def test_empty_reference_or_hypothesis_does_not_break_jiwer():
    counter = ErrorCounter()
    assert counter.word_errors([], ["a", "b"]) == 2
    assert counter.word_errors(["a", "b", "c"], []) == 3
    assert counter.word_errors([], []) == 0
    assert counter.char_errors("", "abc") == 3 and counter.char_errors("abc", "") == 3


def test_char_errors_count_characters():
    counter = ErrorCounter()
    assert counter.char_errors("chúngta", "chúngtôi") == 2
    assert counter.char_errors("abc", "abc") == 0


# ---------------------------------------------------------------- sacrebleu
def test_chrf_plus_plus_is_word_order_two_on_a_0_100_scale():
    config = load_config()
    scorer = ChrfScorer(config.chrf_word_order)
    assert scorer.sentence("Peace is our goal", "Peace is our goal") == pytest.approx(100.0)
    assert 0 < scorer.sentence("Peace is our aim", "Peace is our goal") < 100
    assert scorer.sentence("", "Peace is our goal") == 0.0
    from sacrebleu.metrics import CHRF

    expected = CHRF(word_order=2).sentence_score("Peace is our aim", ["Peace is our goal"]).score
    assert scorer.sentence("Peace is our aim", "Peace is our goal") == pytest.approx(expected)
    assert expected != pytest.approx(CHRF(word_order=0).sentence_score("Peace is our aim", ["Peace is our goal"]).score)


# ---------------------------------------------------------------- giao thức tiến trình con COMET
def child(tmp_path, **kw) -> CometScorer:
    comet_dir = tmp_path / "comet"
    comet_dir.mkdir(exist_ok=True)
    args = dict(python=sys.executable, script=str(FAKE_CHILD), comet_dir=str(comet_dir), batch_size=4, threads=2, timeout_s=60)
    args.update(kw)
    return CometScorer(args["python"], args["script"], args["comet_dir"], args["batch_size"], args["threads"], args["timeout_s"])


ITEMS = [{"src": "a", "mt": "x" * 10, "ref": "r"}, {"src": "b", "mt": "y" * 25, "ref": "r"}]


def test_comet_child_receives_the_items_and_returns_scores_in_order(tmp_path):
    assert child(tmp_path).scores(ITEMS) == [0.1, 0.25]


def test_comet_child_receives_batch_threads_and_model_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_COMET_MODE", "echo_job")
    scorer = child(tmp_path)
    scores = scorer.scores(ITEMS + [{"src": "c", "mt": "z", "ref": "r"}])
    assert scores[:2] == [4.0, 2.0] and scores[2] == float(len(str(tmp_path / "comet")))


def test_no_items_means_no_child_and_no_model_needed(tmp_path):
    scorer = CometScorer("does-not-exist", "nope", str(tmp_path / "missing"), 1, 0, 1)
    assert scorer.scores([]) == []


def test_missing_model_directory_is_404(tmp_path):
    scorer = CometScorer(sys.executable, str(FAKE_CHILD), str(tmp_path / "missing"), 1, 0, 60)
    with pytest.raises(RunMissing) as raised:
        scorer.scores(ITEMS)
    assert raised.value.code == "ERR_NOT_FOUND" and raised.value.details == "comet_model_dir"


def test_child_failure_is_an_error_with_the_stderr_tail(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_COMET_MODE", "fail")
    with pytest.raises(RuntimeError, match="exit 3.*fake comet failure"):
        child(tmp_path).scores(ITEMS)


def test_child_returning_the_wrong_number_of_scores_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_COMET_MODE", "short")
    with pytest.raises(RuntimeError, match="different number"):
        child(tmp_path).scores(ITEMS)


def test_temporary_job_files_are_removed(tmp_path):
    import tempfile

    before = {p.name for p in Path(tempfile.gettempdir()).glob("lt-bench-comet-*")}
    child(tmp_path).scores(ITEMS)
    assert {p.name for p in Path(tempfile.gettempdir()).glob("lt-bench-comet-*")} == before


# ---------------------------------------------------------------- COMET thật (bỏ qua mặc định)
@pytest.mark.comet
def test_real_comet_scores_three_sentences_on_cpu():
    """Ba câu do agent viết (không lấy từ D-1). Cần LT_COMET_DIR và bench/comet/.venv."""
    config = load_config()
    python = BENCH_DIR / "comet" / ".venv" / "Scripts" / "python.exe"
    if not python.is_file():
        pytest.skip("không có bench/comet/.venv")
    scorer = CometScorer(str(python), str(BENCH_DIR / config.comet_script), os.environ["LT_COMET_DIR"],
                         config.comet_batch_size, config.comet_threads, config.comet_timeout_s)
    items = [
        {"src": "Hôm nay trời đẹp và tôi muốn đi dạo.", "mt": "The weather is nice today and I want to take a walk.",
         "ref": "It is a beautiful day today and I would like to go for a walk."},
        {"src": "Hôm nay trời đẹp và tôi muốn đi dạo.", "mt": "The bank approved the loan yesterday.",
         "ref": "It is a beautiful day today and I would like to go for a walk."},
        {"src": "I am learning to cook Vietnamese food.", "mt": "Tôi đang học nấu món ăn Việt Nam.",
         "ref": "Tôi đang học nấu các món ăn Việt Nam."},
    ]
    scores = scorer.scores(items)
    print("COMET scores:", scores)
    assert len(scores) == 3 and all(0.0 <= s <= 1.0 for s in scores)
    assert scores[0] > scores[1] + 0.2                       # câu giống tham chiếu cao hơn câu sai nghĩa
