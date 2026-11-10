"""Adapters của score_text_eval: sacrebleu (tính tay), giao thức tiến trình con COMET (tiến trình giả), nhãn mô hình, ghi tệp."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
from ts_support import LABEL_NOT_FOUND, LABEL_OK, load_config, make_run

from workflows.score_text_eval.adapters import ChrfScorer, CometScorer, ManifestSource, ScoreFiles
from workflows.score_text_eval.entities import InputInvalid, NotFound

BENCH_DIR = Path(__file__).resolve().parents[2]
FAKE_CHILD = BENCH_DIR / "tests" / "score_run" / "fakes" / "fake_comet_child.py"
ITEMS = [{"src": "a", "mt": "x" * 10, "ref": "r"}, {"src": "b", "mt": "y" * 25, "ref": "r"}]


def test_chrf_plus_plus_hand_cases_and_scale():
    scorer = ChrfScorer(load_config().chrf_word_order)
    assert scorer.sentence("abd", "abc") == pytest.approx(100 * 7 / 24)
    assert scorer.sentence("abc", "ab") == pytest.approx(100 * 7 / 12)
    assert scorer.sentence("Peace is our goal", "Peace is our goal") == pytest.approx(100.0)
    assert scorer.sentence("", "Peace is our goal") == 0.0


def comet(tmp_path, **kw) -> CometScorer:
    comet_dir = tmp_path / "comet"
    comet_dir.mkdir(exist_ok=True)
    return CometScorer(load_config(**kw), sys.executable, str(FAKE_CHILD), str(comet_dir))


def test_comet_child_gets_the_whole_batch_once_and_scores_come_back_in_order(tmp_path):
    assert comet(tmp_path).scores(ITEMS) == [0.1, 0.25]


def test_comet_child_receives_batch_threads_and_model_directory_from_the_config(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_COMET_MODE", "echo_job")
    scorer = comet(tmp_path)
    scores = scorer.scores(ITEMS + [{"src": "c", "mt": "z", "ref": "r"}])
    config = load_config()
    assert scores[:2] == [float(config.comet_batch_size), float(config.comet_threads)]
    assert scores[2] == float(len(str(tmp_path / "comet")))


def test_no_items_means_no_child_and_no_model_needed(tmp_path):
    scorer = CometScorer(load_config(), "does-not-exist", "nope", str(tmp_path / "missing"))
    assert scorer.scores([]) == []


def test_missing_model_directory_is_404(tmp_path):
    scorer = CometScorer(load_config(), sys.executable, str(FAKE_CHILD), str(tmp_path / "missing"))
    with pytest.raises(NotFound) as raised:
        scorer.scores(ITEMS)
    assert raised.value.code == "ERR_NOT_FOUND" and raised.value.details == "comet_model_dir"


def test_child_failure_is_a_runtime_error_with_the_stderr_tail(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_COMET_MODE", "fail")
    with pytest.raises(RuntimeError, match="exit 3.*fake comet failure"):
        comet(tmp_path).scores(ITEMS)


def test_child_returning_the_wrong_number_of_scores_is_a_runtime_error(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_COMET_MODE", "short")
    with pytest.raises(RuntimeError, match="different number"):
        comet(tmp_path).scores(ITEMS)


def test_temporary_comet_job_files_are_removed(tmp_path):
    import tempfile

    before = {p.name for p in Path(tempfile.gettempdir()).glob("lt-bench-comet-*")}
    comet(tmp_path).scores(ITEMS)
    assert {p.name for p in Path(tempfile.gettempdir()).glob("lt-bench-comet-*")} == before


# ---------------------------------------------------------------- nhãn mô hình
def test_model_label_is_the_name_alone_when_no_revision_file_exists(tmp_path):
    assert comet(tmp_path).model_label() == "Unbabel/wmt22-comet-da"


def test_model_label_adds_the_commit_read_from_the_download_metadata(tmp_path):
    config = load_config()
    path = tmp_path / "comet" / config.comet_model_dir_name
    for part in config.comet_revision_file_parts[:-1]:
        path = path / part
    path.mkdir(parents=True)
    commit = "2760a223ac957f30acfb18c8aa649b01cf1d75f2"
    (path / config.comet_revision_file_parts[-1]).write_text(commit + "\n1700000000.0\n", encoding="utf-8")
    assert comet(tmp_path).model_label() == f"Unbabel/wmt22-comet-da@{commit}"
    (path / config.comet_revision_file_parts[-1]).write_text("not-a-commit\n", encoding="utf-8")
    assert comet(tmp_path).model_label() == "Unbabel/wmt22-comet-da"


# ---------------------------------------------------------------- manifest qua callable do Main trao
def source(read):
    return ManifestSource(load_config(), read)


def test_manifest_source_maps_404_to_not_found_and_valueerror_to_422():
    with pytest.raises(NotFound):
        source(lambda q: (LABEL_NOT_FOUND, {"code": "ERR_NOT_FOUND"})).read("E:\\x")

    def bad(query):
        raise ValueError("shape")

    with pytest.raises(InputInvalid) as raised:
        source(bad).read("E:\\x")
    assert raised.value.details == "E_MANIFEST_SHAPE"
    with pytest.raises(InputInvalid):
        source(lambda q: (500, {})).read("E:\\x")


def test_manifest_source_passes_the_run_dir_in_a_text_eval_query_and_keeps_only_what_scoring_needs(tmp_path):
    seen = []

    def read(query):
        seen.append(query)
        return LABEL_OK, json.loads((Path(query["run_dir"]) / "text_eval_manifest.json").read_text(encoding="utf-8"))

    run = make_run(tmp_path)
    info = source(read).read(str(run))
    assert seen == [{"run_dir": str(run)}]
    assert info.source_lang == "vi" and info.target_lang == "en" and info.sentence_ids == ("t1-1", "t1-3", "t1-4", "t1-5")


# ---------------------------------------------------------------- ghi tệp
def test_write_json_replacing_overwrites_and_leaves_no_temp_file(tmp_path):
    target = tmp_path / "out.json"
    target.write_text("old", encoding="utf-8")
    ScoreFiles().write_json_replacing(str(target), {"a": "Hòa bình", "b": None})
    assert json.loads(target.read_text(encoding="utf-8")) == {"a": "Hòa bình", "b": None}
    assert "Hòa bình" in target.read_text(encoding="utf-8")                  # không escape ASCII
    assert os.listdir(tmp_path) == ["out.json"]


def test_a_failed_write_keeps_the_old_file_and_removes_the_temp_file(tmp_path):
    target = tmp_path / "out.json"
    target.write_text("old", encoding="utf-8")
    with pytest.raises(TypeError):
        ScoreFiles().write_json_replacing(str(target), {"a": object()})
    assert target.read_text(encoding="utf-8") == "old" and os.listdir(tmp_path) == ["out.json"]
