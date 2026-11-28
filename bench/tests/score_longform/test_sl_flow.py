"""score_longform (B-015). Dữ liệu là TEST synthetic dựng trong test, không phải số đo và không phải bộ dữ liệu thật."""
from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from workflows.score_longform.adapters import AnswerKeyFiles, DatasetFiles, RunLogFiles, RunSource, ScoreFiles
from workflows.score_longform.entities import LONGFORM_SCORE_KEYS, LongformConfig
from workflows.score_longform.routers import ScoreLongformRouter
from workflows.score_longform.services import ScoreLongformService, match_boundaries, punctuation_counts, tokenize

BENCH_DIR = Path(__file__).resolve().parents[2]
CLIP_START = 1000                       # lead silence: clip bắt đầu ở stream_ms 1000
TEXTS = ["Hello there, my friend.", "How are you today?", "I am fine!"]
UTTERANCES = [(0, 10000), (10600, 18000), (18900, 25000)]       # clip-relative
BOUNDARIES = [(10000, 600), (18000, 900)]


def load_config() -> tuple[LongformConfig, dict]:
    with open(BENCH_DIR / "workflows" / "score_longform" / "configs.toml", "rb") as handle:
        raw = tomllib.load(handle)
    return LongformConfig.from_toml(raw), raw


def answer_key(dataset_id: str = "v5dev-test-longform", texts: list[str] | None = None) -> dict:
    texts = TEXTS if texts is None else texts
    utterances = [{"index": i, "source_id": str(i), "source_key": f"{i}.wav", "start_ms": s, "end_ms": e,
                   "gap_before_ms": 0 if i == 0 else BOUNDARIES[i - 1][1], "noise_source": None, "reference_text": texts[i]}
                  for i, (s, e) in enumerate(UTTERANCES)]
    boundaries = [{"after_utterance": i, "position_ms": p, "gap_ms": g, "next_start_ms": UTTERANCES[i + 1][0],
                   "from_source_id": str(i), "to_source_id": str(i + 1)} for i, (p, g) in enumerate(BOUNDARIES)]
    clip = {"clip_id": "c1", "speaker_id": "s", "gender": None, "utterances": utterances, "boundaries": boundaries}
    return {"dataset_id": dataset_id, "label": "TEST", "answer_key_note": "n", "seed": 1, "source": "t",
            "speaker_overlap": "t", "clips": [clip]}


def event(name: str, stream_ms: int | None, segment_id: int | None = None, value_ms: float | None = None,
          text: str | None = None) -> dict:
    return {"v": 1, "wall_ms": 1, "mono_ms": 1, "session_id": "s", "segment_id": segment_id, "stage": "asr", "event": name,
            "stream_ms": stream_ms, "value_ms": value_ms, "count": None, "text": text, "detail": None,
            "peer_wall_ms": None, "clock_offset_ms": None, "client_id": None}


def segment_events(segment_id: int, start_rel: int, end_rel: int, text: str | None, finalize_ms: float = 700.0) -> list[dict]:
    start, end = CLIP_START + start_rel, CLIP_START + end_rel
    return [event("speech_start", start), event("speech_end", end, value_ms=float(end - start)),
            event("final_emitted", end, segment_id, finalize_ms, text)]


class Env:
    def __init__(self, tmp: Path, key: dict, events: list[dict], run_dataset_id: str | None = None) -> None:
        self.tmp = tmp
        dataset = tmp / "dataset"
        dataset.mkdir()
        (dataset / "dataset_manifest.json").write_text(json.dumps({"dataset_id": key["dataset_id"]}), encoding="utf-8")
        (tmp / "answer_key.json").write_text(json.dumps(key), encoding="utf-8")
        run = tmp / "run"
        run.mkdir()
        (run / "log_events.jsonl").write_text("\n".join(json.dumps(e) for e in events), encoding="utf-8")
        self.manifest = {"run_id": "r1", "label": "t", "dataset_id": run_dataset_id or key["dataset_id"],
                         "clip_offsets": [{"clip_id": "c1", "start_stream_ms": CLIP_START, "end_stream_ms": CLIP_START + 25000}],
                         "log_events_path": "log_events.jsonl", "extra_field": 1}
        config, raw = load_config()
        self.router = ScoreLongformRouter(ScoreLongformService(
            config, RunSource(lambda query: (200, self.manifest)), DatasetFiles(config), RunLogFiles(config),
            AnswerKeyFiles(raw["shapes"]), ScoreFiles(config)))

    def order(self, **changes) -> dict:
        order = {"run_dirs": [str(self.tmp / "run")], "dataset_dir": str(self.tmp / "dataset"),
                 "answer_key_path": str(self.tmp / "answer_key.json"), "boundary_tolerance_ms": 500,
                 "long_segment_seconds": 15, "long_segment_words": 30, "short_segment_ms": 1500,
                 "output_dir": str(self.tmp / "out")}
        order.update(changes)
        return order

    def score(self, **changes) -> dict:
        label, body = self.router.score_cli(self.order(**changes))
        assert label == 200, body
        assert len(body) == 1
        return body[0]


def exact_events(shift: int = 0) -> list[dict]:
    events: list[dict] = []
    ends = [10000 + shift, 18000, 25000]
    starts = [0, 10600, 18900]
    for i in range(3):
        events += segment_events(i + 1, starts[i], ends[i], TEXTS[i])
    return events


def test_perfect_segmentation_gives_f1_one_and_the_contract_keys(tmp_path):
    result = Env(tmp_path, answer_key(), exact_events()).score()
    assert tuple(result) == LONGFORM_SCORE_KEYS
    assert result["segments_scored"] == 3 and result["fragmented_ratio"] == 0.0
    overall = result["boundary"]["overall"]
    assert (overall["true_positive"], overall["false_positive"], overall["false_negative"], overall["f1"]) == (2, 0, 0, 1.0)
    assert [g["gap_ms"] for g in result["boundary"]["by_gap_ms"]] == [600, 900]
    assert all(g["score"]["f1"] == 1.0 for g in result["boundary"]["by_gap_ms"])
    assert (tmp_path / "out" / "r1" / "longform_score.json").is_file()


def test_the_tolerance_is_inclusive_at_500_and_exclusive_at_501(tmp_path):
    inside = Env(tmp_path / "a", answer_key(), exact_events(shift=500)) if (tmp_path / "a").mkdir() is None else None
    assert inside.score()["boundary"]["overall"]["true_positive"] == 2
    (tmp_path / "b").mkdir()
    outside = Env(tmp_path / "b", answer_key(), exact_events(shift=501)).score()["boundary"]["overall"]
    assert (outside["true_positive"], outside["false_positive"], outside["false_negative"]) == (1, 1, 1)


def test_match_boundaries_is_one_to_one_and_prefers_the_nearest():
    assert match_boundaries([100, 400], [300], 500) == [(1, 0)]
    assert match_boundaries([100], [300, 120], 500) == [(0, 1)]
    assert match_boundaries([], [1], 500) == []


def test_an_extra_cut_inside_an_utterance_is_a_false_positive_charged_to_the_nearest_gap_level(tmp_path):
    events = segment_events(1, 0, 5000, TEXTS[0]) + segment_events(2, 5200, 10000, "x") \
        + segment_events(3, 10600, 18000, TEXTS[1]) + segment_events(4, 18900, 25000, TEXTS[2])
    result = Env(tmp_path, answer_key(), events).score()
    overall = result["boundary"]["overall"]
    assert (overall["true_positive"], overall["false_positive"], overall["false_negative"]) == (2, 1, 0)
    by_gap = {g["gap_ms"]: g["score"] for g in result["boundary"]["by_gap_ms"]}
    assert by_gap[600]["false_positive"] == 1 and by_gap[900]["false_positive"] == 0


def test_a_missed_boundary_is_a_false_negative_at_its_gap_level(tmp_path):
    events = segment_events(1, 0, 18000, TEXTS[0] + " " + TEXTS[1]) + segment_events(2, 18900, 25000, TEXTS[2])
    result = Env(tmp_path, answer_key(), events).score()
    by_gap = {g["gap_ms"]: g["score"] for g in result["boundary"]["by_gap_ms"]}
    assert by_gap[600]["false_negative"] == 1 and by_gap[600]["recall"] == 0.0
    assert by_gap[900]["true_positive"] == 1 and by_gap[900]["f1"] == 1.0


def test_segment_length_distribution_and_the_over_long_ratios(tmp_path):
    result = Env(tmp_path, answer_key(), exact_events()).score(long_segment_seconds=8, long_segment_words=3)
    length = result["segment_length"]
    assert length["seconds"]["sample_count"] == 3 and length["seconds"]["max"] == 10.0
    assert length["seconds"]["median"] == 7.4 and length["seconds"]["p90"] == 10.0
    assert length["words"]["median"] == 4.0 and length["words"]["max"] == 4.0
    assert length["over_long_seconds_ratio"] == pytest.approx(1 / 3)        # chỉ câu 10 s > 8 s
    assert length["over_long_words_ratio"] == pytest.approx(2 / 3)          # 4 từ > 3 hai câu; "I am fine!" có 3 từ
    # ngưỡng là "dài hơn" (strict): đặt đúng bằng thì không tính
    equal = Env(tmp_path / "x", answer_key(), exact_events()) if (tmp_path / "x").mkdir() is None else None
    assert equal.score(long_segment_seconds=10)["segment_length"]["over_long_seconds_ratio"] == 0.0


def test_fragmented_counts_short_segments_off_the_reference_boundaries(tmp_path):
    events = segment_events(1, 0, 10000, TEXTS[0]) + segment_events(2, 10600, 11200, "How") \
        + segment_events(3, 11300, 18000, "are you today?") + segment_events(4, 18900, 25000, TEXTS[2])
    result = Env(tmp_path, answer_key(), events).score()
    assert result["segments_scored"] == 4 and result["fragmented_ratio"] == 0.25
    # đoạn 0,6 s nằm đúng ranh giới gốc thì không phải cắt vụn
    near = segment_events(1, 0, 10000, TEXTS[0]) + segment_events(2, 10600, 18000, TEXTS[1]) + segment_events(3, 24500, 25000, "x")
    (tmp_path / "n").mkdir()
    assert Env(tmp_path / "n", answer_key(), near).score()["fragmented_ratio"] == 0.0


def test_finalize_latency_percentiles_come_from_final_value_ms(tmp_path):
    events = []
    for i, (start, end) in enumerate(UTTERANCES):
        events += segment_events(i + 1, start, end, TEXTS[i], finalize_ms=[300.0, 900.0, 600.0][i])
    finalize = Env(tmp_path, answer_key(), events).score()["finalize_ms"]
    assert finalize == {"median": 600.0, "p95": 900.0, "sample_count": 3}


def test_punctuation_is_aligned_by_word_and_counted_per_mark(tmp_path):
    texts = ["hello there my friend.", "how are you today", "I am fine."]       # thiếu ',' '?' '!'; thừa '.' ở câu 3
    events = []
    for i, (start, end) in enumerate(UTTERANCES):
        events += segment_events(i + 1, start, end, texts[i])
    marks = {m["mark"]: m["score"] for m in Env(tmp_path, answer_key(), events).score()["punctuation"]}
    assert [marks[m]["true_positive"] for m in ".,?!"] == [1, 0, 0, 0]
    assert [marks[m]["false_negative"] for m in ".,?!"] == [0, 1, 1, 1]
    assert [marks[m]["false_positive"] for m in ".,?!"] == [1, 0, 0, 0]


def test_punctuation_is_null_when_the_asr_text_has_no_marks(tmp_path):
    events = []
    for i, (start, end) in enumerate(UTTERANCES):
        events += segment_events(i + 1, start, end, TEXTS[i].replace(",", "").replace("?", "").replace(".", "").replace("!", ""))
    assert Env(tmp_path, answer_key(), events).score()["punctuation"] is None


def _strip_marks(text: str) -> str:
    return text.replace(",", "").replace("?", "").replace(".", "").replace("!", "")


def test_punctuation_is_a_list_when_both_reference_and_asr_have_marks(tmp_path):
    events = []
    for i, (start, end) in enumerate(UTTERANCES):
        events += segment_events(i + 1, start, end, TEXTS[i])
    result = Env(tmp_path, answer_key(), events).score()["punctuation"]
    assert [m["mark"] for m in result] == [".", ",", "?", "!"]
    assert [m["score"]["f1"] for m in result] == [1.0, 1.0, 1.0, 1.0]


def test_punctuation_is_null_when_reference_has_marks_but_asr_has_none(tmp_path):
    events = []
    for i, (start, end) in enumerate(UTTERANCES):
        events += segment_events(i + 1, start, end, _strip_marks(TEXTS[i]))
    assert Env(tmp_path, answer_key(), events).score()["punctuation"] is None


def test_punctuation_is_null_when_reference_has_no_marks_even_if_asr_has_them(tmp_path):
    events = []
    for i, (start, end) in enumerate(UTTERANCES):
        events += segment_events(i + 1, start, end, TEXTS[i])               # ASR có dấu
    bare = [_strip_marks(t) for t in TEXTS]                                 # đáp án không dấu (như en-l2vi)
    assert Env(tmp_path, answer_key(texts=bare), events).score()["punctuation"] is None


def test_punctuation_counts_ignore_unaligned_words_case_and_quotes():
    marks = (".", ",", "?", "!")
    counts = punctuation_counts("Он сказал: «Да, конечно.»", "он сказал да, конечно", marks)
    assert (counts["."].fn, counts[","].tp, counts["."].tp) == (1, 1, 0)
    assert tokenize("«Да,", marks) == [("да", frozenset({","}))]
    assert tokenize("— ...", marks) == []


def test_the_one_time_test_set_is_refused_and_never_read(tmp_path):
    env = Env(tmp_path, answer_key("v5test-en-longform"), exact_events())
    label, body = env.router.score_cli(env.order())
    assert label == 400 and body["code"] == "ERR_VALIDATION" and body["details"] == "dataset_id"
    assert not (tmp_path / "out").exists()


def test_final_without_text_means_log_text_was_off(tmp_path):
    events = segment_events(1, 0, 10000, None)
    env = Env(tmp_path, answer_key(), events)
    label, body = env.router.score_cli(env.order())
    assert label == 422 and body["code"] == "ERR_DATASET_INVALID" and body["details"] == "log_text"


def test_an_answer_key_with_an_extra_field_is_rejected(tmp_path):
    key = answer_key()
    key["surprise"] = 1
    env = Env(tmp_path, key, exact_events())
    label, body = env.router.score_cli(env.order())
    assert label == 422 and body["details"] == "answer_key"


def test_run_and_answer_key_must_describe_the_same_dataset(tmp_path):
    env = Env(tmp_path, answer_key(), exact_events(), run_dataset_id="v5dev-other-longform")
    label, body = env.router.score_cli(env.order())
    assert label == 422 and body["details"] == "dataset_id"


def test_missing_files_are_404(tmp_path):
    env = Env(tmp_path, answer_key(), exact_events())
    label, body = env.router.score_cli(env.order(answer_key_path=str(tmp_path / "nope.json")))
    assert label == 404 and body["code"] == "ERR_NOT_FOUND"


@pytest.mark.parametrize("change", [
    {"extra": 1}, {"run_dirs": []}, {"run_dirs": ["rel"]}, {"dataset_dir": "rel"}, {"boundary_tolerance_ms": 0},
    {"short_segment_ms": True}, {"long_segment_words": "30"},
])
def test_bad_orders_are_400(tmp_path, change):
    env = Env(tmp_path, answer_key(), exact_events())
    label, body = env.router.score_cli(env.order(**change))
    assert label == 400 and body["code"] == "ERR_VALIDATION"


def test_missing_key_in_the_order_is_400(tmp_path):
    env = Env(tmp_path, answer_key(), exact_events())
    order = env.order()
    del order["output_dir"]
    assert env.router.score_cli(order)[0] == 400
    assert env.router.score_cli([])[0] == 400


def test_marks_on_misrecognised_words_are_not_counted_and_do_not_shift_the_alignment():
    marks = (".", ",", "?", "!")
    counts = punctuation_counts("one two, three. four", "one zzz, three. four", marks)
    assert (counts[","].tp, counts[","].fp, counts[","].fn) == (0, 0, 0)          # từ "two" không gióng được
    assert (counts["."].tp, counts["."].fp, counts["."].fn) == (1, 0, 0)
    inserted = punctuation_counts("alpha beta. gamma", "alpha extra beta. gamma", marks)
    assert (inserted["."].tp, inserted["."].fp, inserted["."].fn) == (1, 0, 0)


def test_a_segment_after_a_forced_cut_starts_at_the_cut_not_at_the_old_speech_start(tmp_path):
    """Hai câu chốt bằng forced_cut liên tiếp (8 s mỗi câu): câu thứ hai không được tính từ speech_start cũ (lỗi suýt mắc ở B-015)."""
    events = [event("speech_start", CLIP_START), event("forced_cut", CLIP_START + 8000),
              event("final_emitted", CLIP_START + 8000, 1, 700.0, "one two three"),
              event("forced_cut", CLIP_START + 16000), event("final_emitted", CLIP_START + 16000, 2, 700.0, "four five six"),
              event("speech_end", CLIP_START + 17000, value_ms=1000.0), event("final_emitted", CLIP_START + 17000, 3, 700.0, "seven")]
    result = Env(tmp_path, answer_key(), events).score()
    seconds = result["segment_length"]["seconds"]
    assert seconds["sample_count"] == 3 and seconds["max"] == 8.0 and seconds["median"] == 8.0
    assert result["segment_length"]["over_long_seconds_ratio"] == 0.0     # nếu tính sai: câu 2 dài 16 s > 15 s
