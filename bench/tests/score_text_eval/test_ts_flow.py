"""Luồng chính của score_text_eval trên lần chạy tổng hợp dựng tay; giá trị chrF++ tính tay (xem chú thích từng ca)."""
from __future__ import annotations

import json
import unicodedata

import pytest
from ts_support import DEFAULT_META, SENTENCES, TRANSLATE_MS, TRANSLATIONS, FakeComet, make_run, make_stack, write_meta

LABEL_OK = 200
# chrF++ (char 1..6 + word 1..2, beta 2, sacrebleu: trung bình precision/recall các bậc có n-gram rồi F-beta), tính tay:
# hyp "abd" ref "abc": char1 2/3, char2 1/2, char3 0, word1 0 -> p = r = 7/24 -> 100 * 7/24.
CHRF_ABD_ABC = 100 * 7 / 24
# hyp "abc" ref "ab": p = (2/3 + 1/2 + 0) / 3 = 7/18, r = (1 + 1 + 0) / 3 = 2/3 -> F2 = 5pr / (4p + r) = 7/12 -> 100 * 7/12.
CHRF_ABC_AB = 100 * 7 / 12


def scored(tmp_path, **kw):
    run = make_run(tmp_path, **{k: v for k, v in kw.items() if k in ("sentences", "translations", "translate_ms", "source",
                                                                 "target", "sentence_ids")})
    stack = make_stack(tmp_path)
    label, body = stack.router.score_cli(stack.order(run))
    assert label == LABEL_OK, body
    return stack, run, body


def test_the_result_has_exactly_the_text_score_fields_in_contract_order(tmp_path):
    _, _, body = scored(tmp_path)
    assert list(body) == ["run_id", "label", "direction", "comet_model", "sentence_scores", "overall", "owner_rewritten"]
    assert body["run_id"] == "run-1-r0-20261110t000000" and body["label"] == "run-1"
    assert body["direction"] == {"source_lang": "vi", "target_lang": "en"} and body["comet_model"] == "fake-comet@test"
    assert list(body["sentence_scores"][0]) == ["sentence_id", "owner_reference", "chrf_plus_plus", "comet", "translate_ms",
                                                "terms_total", "terms_correct"]


def test_only_the_sentences_of_the_run_are_scored_in_index_order(tmp_path):
    _, _, body = scored(tmp_path)
    assert [s["sentence_id"] for s in body["sentence_scores"]] == ["t1-1", "t1-3", "t1-4", "t1-5"]
    assert [s["translate_ms"] for s in body["sentence_scores"]] == TRANSLATE_MS


def test_chrf_plus_plus_has_the_hand_computed_values(tmp_path):
    _, _, body = scored(tmp_path)
    scores = {s["sentence_id"]: s["chrf_plus_plus"] for s in body["sentence_scores"]}
    assert scores["t1-1"] == pytest.approx(CHRF_ABD_ABC, abs=1e-6)          # 29.1666...
    assert scores["t1-3"] == pytest.approx(CHRF_ABC_AB, abs=1e-6)           # 58.3333...
    assert scores["t1-5"] == pytest.approx(100.0)


def test_a_sentence_without_a_reference_has_null_chrf_and_comet_and_is_not_sent_to_comet(tmp_path):
    stack, _, body = scored(tmp_path)
    row = next(s for s in body["sentence_scores"] if s["sentence_id"] == "t1-4")
    assert row["chrf_plus_plus"] is None and row["comet"] is None
    assert [len(b) for b in stack.comet.batches] == [3]                    # cả lô một lần, ba câu có tham chiếu
    assert [i["src"] for i in stack.comet.batches[0]] == ["nguon mot", "nguon ba", "nguon nam"]
    assert [i["mt"] for i in stack.comet.batches[0]] == ["abd", "abc", "hello world"]
    assert [i["ref"] for i in stack.comet.batches[0]] == ["abc", "ab", "hello world"]


def test_comet_scores_go_back_to_the_right_sentences(tmp_path):
    _, _, body = scored(tmp_path)
    comet = {s["sentence_id"]: s["comet"] for s in body["sentence_scores"]}
    assert comet == {"t1-1": pytest.approx(0.006), "t1-3": pytest.approx(0.005), "t1-4": None, "t1-5": pytest.approx(0.022)}


def test_terms_are_counted_with_nfc_casefold_and_any_acceptable_form(tmp_path):
    _, _, body = scored(tmp_path)
    terms = {s["sentence_id"]: (s["terms_total"], s["terms_correct"]) for s in body["sentence_scores"]}
    assert terms == {"t1-1": (1, 1), "t1-3": (2, 1), "t1-4": (0, 0), "t1-5": (1, 1)}


def test_a_decomposed_vietnamese_term_matches_the_composed_translation(tmp_path):
    rows = [("v-1", "vi", "nguon", "tham chieu", "en")]
    run = make_run(tmp_path, sentences=rows, translations=[unicodedata.normalize("NFC", "Hòa bình")], translate_ms=[50])
    stack = make_stack(tmp_path, write_meta_file=False)
    write_meta(tmp_path / "meta.jsonl", {"v-1": (False, [("peace", [unicodedata.normalize("NFD", "Hòa bình")])])})
    label, body = stack.router.score_cli(stack.order(run))
    assert label == LABEL_OK and body["sentence_scores"][0]["terms_correct"] == 1


def test_overall_is_the_mean_of_the_sentence_scores_and_the_ms_pairs_drop_index_zero(tmp_path):
    _, _, body = scored(tmp_path)
    overall = body["overall"]
    assert list(overall) == ["sentences", "chrf_plus_plus_mean", "comet_mean", "terms_total", "terms_correct", "translate_ms",
                             "translate_ms_without_first"]
    assert overall["sentences"] == 4
    assert overall["chrf_plus_plus_mean"] == pytest.approx((CHRF_ABD_ABC + CHRF_ABC_AB + 100) / 3)   # câu null không tính
    assert overall["comet_mean"] == pytest.approx((0.006 + 0.005 + 0.022) / 3)
    assert (overall["terms_total"], overall["terms_correct"]) == (4, 3)
    assert overall["translate_ms"] == {"median": 115.0, "p95": 900.0, "sample_count": 4}
    assert overall["translate_ms_without_first"] == {"median": 110.0, "p95": 120.0, "sample_count": 3}


def test_owner_rewritten_covers_only_the_owner_sentences_of_the_run(tmp_path):
    _, _, body = scored(tmp_path)
    owner = body["owner_rewritten"]
    assert owner["sentences"] == 2                                          # t1-3 và t1-5 (t1-2 là chiều khác, bị bỏ qua)
    assert owner["chrf_plus_plus_mean"] == pytest.approx((CHRF_ABC_AB + 100) / 2)
    assert owner["comet_mean"] == pytest.approx((0.005 + 0.022) / 2)
    assert (owner["terms_total"], owner["terms_correct"]) == (3, 2)
    assert [s["owner_reference"] for s in body["sentence_scores"]] == [False, True, False, True]


def test_without_first_drops_index_zero_of_the_whole_run_not_the_first_of_the_subset(tmp_path):
    _, _, body = scored(tmp_path)
    owner = body["owner_rewritten"]
    # tập con owner không chứa index 0: các mẫu (100, 110) giữ nguyên cả hai; bỏ "câu đầu của tập con" sẽ chỉ còn một mẫu.
    assert owner["translate_ms"] == {"median": 105.0, "p95": 110.0, "sample_count": 2}
    assert owner["translate_ms_without_first"] == {"median": 105.0, "p95": 110.0, "sample_count": 2}


def test_a_subset_holding_index_zero_loses_exactly_that_sample(tmp_path):
    meta = {"t1-1": (True, []), "t1-2": (False, []), "t1-3": (False, []), "t1-4": (False, []), "t1-5": (False, [])}
    run = make_run(tmp_path)
    stack = make_stack(tmp_path, write_meta_file=False)
    write_meta(tmp_path / "meta.jsonl", meta)
    _, body = stack.router.score_cli(stack.order(run))
    owner = body["owner_rewritten"]
    assert owner["sentences"] == 1 and owner["translate_ms"] == {"median": 900.0, "p95": 900.0, "sample_count": 1}
    assert owner["translate_ms_without_first"] == {"median": 0.0, "p95": 0.0, "sample_count": 0}


def test_a_one_sentence_subset_has_p95_equal_to_median_and_the_exact_sample_count(tmp_path):
    meta = {"t1-1": (False, []), "t1-2": (False, []), "t1-3": (False, []), "t1-4": (False, []), "t1-5": (True, [])}
    run = make_run(tmp_path)
    stack = make_stack(tmp_path, write_meta_file=False)
    write_meta(tmp_path / "meta.jsonl", meta)
    _, body = stack.router.score_cli(stack.order(run))
    for key in ("translate_ms", "translate_ms_without_first"):
        assert body["owner_rewritten"][key] == {"median": 110.0, "p95": 110.0, "sample_count": 1}


def test_owner_rewritten_is_null_when_no_sentence_of_the_run_is_owner_written(tmp_path):
    meta = {"t1-1": (False, []), "t1-2": (True, []), "t1-3": (False, []), "t1-4": (False, []), "t1-5": (False, [])}
    run = make_run(tmp_path)
    stack = make_stack(tmp_path, write_meta_file=False)
    write_meta(tmp_path / "meta.jsonl", meta)
    _, body = stack.router.score_cli(stack.order(run))
    assert body["owner_rewritten"] is None                                 # t1-2 là owner nhưng thuộc chiều khác


def test_a_sentence_set_with_no_reference_at_all_has_null_means_and_never_starts_comet(tmp_path):
    rows = [("v-1", "vi", "a", None, None), ("v-2", "vi", "b", None, None)]
    run = make_run(tmp_path, sentences=rows, translations=["x", "y"], translate_ms=[10, 20])
    stack = make_stack(tmp_path, write_meta_file=False)
    write_meta(tmp_path / "meta.jsonl", {"v-1": (False, []), "v-2": (False, [])})
    _, body = stack.router.score_cli(stack.order(run))
    assert body["overall"]["chrf_plus_plus_mean"] is None and body["overall"]["comet_mean"] is None
    assert stack.comet.batches == []


def test_matching_is_by_sentence_id_not_by_position(tmp_path):
    run = make_run(tmp_path)
    stack = make_stack(tmp_path, write_meta_file=False)
    # meta trong thứ tự ngược, chen cả hai chiều: owner/thuật ngữ vẫn phải về đúng câu.
    meta = dict(reversed(list(DEFAULT_META.items())))
    write_meta(tmp_path / "meta.jsonl", meta)
    _, body = stack.router.score_cli(stack.order(run))
    rows = {s["sentence_id"]: s for s in body["sentence_scores"]}
    assert rows["t1-3"]["owner_reference"] is True and rows["t1-3"]["terms_total"] == 2
    assert rows["t1-1"]["owner_reference"] is False and rows["t1-1"]["terms_total"] == 1


def test_the_other_direction_scores_its_own_sentences_with_the_same_meta_file(tmp_path):
    run = make_run(tmp_path, source="en", target="vi", translations=["xyz"], translate_ms=[80])
    stack = make_stack(tmp_path)
    label, body = stack.router.score_cli(stack.order(run))
    assert label == LABEL_OK and [s["sentence_id"] for s in body["sentence_scores"]] == ["t1-2"]
    assert body["owner_rewritten"]["sentences"] == 1 and body["overall"]["chrf_plus_plus_mean"] == pytest.approx(100.0)
    assert any("ignored" in n for n in stack.notifier.notes)


def test_ignored_meta_rows_are_reported_once_on_the_notifier_not_in_the_result(tmp_path):
    stack, _, body = scored(tmp_path)
    assert len(stack.notifier.notes) == 1 and stack.notifier.notes[0].startswith("note: 1 meta row")


# ---------------------------------------------------------------- tệp text_score.json
def test_text_score_json_is_written_into_the_run_dir_and_equals_the_returned_body(tmp_path):
    _, run, body = scored(tmp_path)
    written = json.loads((run / "text_score.json").read_text(encoding="utf-8"))
    assert written == body
    assert not [p for p in run.iterdir() if p.name.startswith(".tmp-")]


def test_scoring_again_overwrites_the_previous_text_score_json(tmp_path):
    run = make_run(tmp_path)
    (run / "text_score.json").write_text("old", encoding="utf-8")
    stack = make_stack(tmp_path)
    label, body = stack.router.score_cli(stack.order(run))
    assert label == LABEL_OK
    assert json.loads((run / "text_score.json").read_text(encoding="utf-8")) == body
    label_again, body_again = stack.router.score_cli(stack.order(run))
    assert label_again == LABEL_OK and body_again == body


def test_the_input_files_of_the_run_are_not_changed(tmp_path):
    run = make_run(tmp_path)
    stack = make_stack(tmp_path)
    before = {p.name: p.read_bytes() for p in run.iterdir()}
    stack.router.score_cli(stack.order(run))
    after = {p.name: p.read_bytes() for p in run.iterdir() if p.name != "text_score.json"}
    assert after == before


def test_a_translation_equal_to_the_reference_scores_100_and_an_empty_one_scores_0(tmp_path):
    rows = [("v-1", "vi", "a", "hello", "en"), ("v-2", "vi", "b", "hello", "en")]
    run = make_run(tmp_path, sentences=rows, translations=["hello", ""], translate_ms=[10, 20])
    stack = make_stack(tmp_path, write_meta_file=False)
    write_meta(tmp_path / "meta.jsonl", {"v-1": (False, []), "v-2": (False, [])})
    _, body = stack.router.score_cli(stack.order(run))
    assert [s["chrf_plus_plus"] for s in body["sentence_scores"]] == [pytest.approx(100.0), 0.0]


def test_the_default_run_inputs_are_the_documented_synthetic_ones():
    assert len(SENTENCES) == 5 and len(TRANSLATIONS) == len(TRANSLATE_MS) == 4 and FakeComet().model_label()
