"""translate_text: T1-T8 của plan E-005 qua Router, với bộ dịch giả. Không cần mô hình."""
from __future__ import annotations

import json

import pytest

from tt_support import (
    EN_DE,
    EN_VI,
    OTHER_SESSION_ID,
    SESSION_ID,
    TUNING,
    VI_EN,
    FakeModel,
    Harness,
    begin_payload,
    hop,
    make_config,
    make_pack_dir,
    pack_payload,
    request_payload,
    table,
)

ERR_PACK_INVALID = "ERR_PACK_INVALID"
ERR_CONFLICT = "ERR_CONFLICT"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_INTERNAL = "ERR_INTERNAL"


@pytest.fixture
def h(tmp_path):
    return Harness(tmp_path)


def direct(h: Harness, direction=VI_EN, **kwargs):
    return hop(direction, h.pack(**kwargs))


# ---------------------------------------------------------------- T1: begin

@pytest.mark.parametrize("mutate", [
    lambda p: {k: v for k, v in p.items() if k != "tuning"},
    lambda p: {**p, "extra": 1},
    lambda p: {**p, "session_id": "s1"},
    lambda p: {**p, "log_text": "yes"},
    lambda p: {**p, "targets": "none"},
    lambda p: {**p, "tuning": {**TUNING, "mt_threads": "2"}},
    lambda p: {**p, "tuning": {**TUNING, "partials_enabled": 1}},
    lambda p: {**p, "tuning": {k: v for k, v in TUNING.items() if k != "mt_threads"}},
])
def test_begin_rejects_malformed_payload_with_value_error(h, mutate):
    payload = begin_payload([direct(h)])
    with pytest.raises(ValueError):
        h.router.begin_translation(mutate(payload))


def test_begin_with_no_hops_is_value_error(h):
    with pytest.raises(ValueError):
        h.router.begin_translation(begin_payload([]))


def test_begin_with_three_hops_is_value_error(h):
    pack = h.pack()
    hops = [hop(VI_EN, pack), hop(EN_VI, pack), hop(VI_EN, pack)]
    with pytest.raises(ValueError):
        h.router.begin_translation(begin_payload(hops))


def test_begin_with_unchained_hops_is_value_error(h):
    pack = h.pack()
    with pytest.raises(ValueError):
        h.router.begin_translation(begin_payload([hop(VI_EN, pack), hop(VI_EN, pack)]))  # en != vi


def test_begin_rejects_malformed_hop_or_pack(h):
    good = direct(h)
    for broken in (
        {"hop_direction": VI_EN},
        {**good, "extra": 1},
        {**good, "hop_direction": {"source_lang": "VI", "target_lang": "en"}},
        {**good, "pack": {**good["pack"], "kind": "tts"}},
        {**good, "pack": {**good["pack"], "engine_type": "magic"}},
        {**good, "pack": {**good["pack"], "extra": 1}},
        {**good, "pack": {**good["pack"], "directions": "x"}},
        {**good, "pack": {**good["pack"], "recommended_threads": "2"}},
    ):
        with pytest.raises(ValueError):
            h.router.begin_translation(begin_payload([broken]))


def test_begin_ok_returns_200_none_and_loads_one_model(h):
    assert h.begin([direct(h)]) == (200, None)
    assert len(h.loads) == 1


def test_begin_twice_is_409_and_keeps_the_first_run(h):
    h.begin([direct(h)])
    code, body = h.begin([direct(h)], session_id=OTHER_SESSION_ID)
    assert code == 409 and body["code"] == ERR_CONFLICT
    assert h.say("a")[0] == 200


def test_begin_rejects_a_pack_that_is_not_a_translation_pack(h):
    for kwargs in ({"kind": "asr"}, {"engine_type": "sherpa_offline_transducer"}):
        code, body = h.begin([direct(h, **kwargs)])
        assert code == 422 and body["code"] == ERR_PACK_INVALID


def test_begin_rejects_a_direction_the_pack_does_not_translate(h):
    code, body = h.begin([direct(h, direction=EN_DE)])
    assert code == 422 and body["code"] == ERR_PACK_INVALID


def test_begin_rejects_missing_required_files(h):
    for missing in ("model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"):
        code, body = h.begin([direct(h, name=f"no-{missing}", omit=(missing,))])
        assert code == 422 and missing in body["details"], missing


@pytest.mark.parametrize("raw", [
    "not json",
    json.dumps({"source_prefix_template": ""}),
    json.dumps({"source_prefix_template": "", "strip_output_prefix_templates": [], "extra": 1}),
    json.dumps({"source_prefix_template": 5, "strip_output_prefix_templates": []}),
    json.dumps({"source_prefix_template": "{x}", "strip_output_prefix_templates": []}),
    json.dumps([1, 2]),
])
def test_begin_rejects_a_bad_ct2_options_file(h, tmp_path, raw):
    files_dir = make_pack_dir(tmp_path, "badopts", raw_options=raw)
    code, body = h.begin([hop(VI_EN, pack_payload(files_dir))])
    assert code == 422 and body["code"] == ERR_PACK_INVALID


def test_begin_turns_a_persistent_model_load_failure_into_500_and_stays_free(tmp_path):
    attempts = []
    allow_load = False

    class Exploding(Harness):
        def model_factory(self, pack, required_files, threads, config):
            attempts.append(1)
            if not allow_load:
                raise RuntimeError("corrupt weights")      # mọi lần thử đều lỗi
            return FakeModel()

    h = Exploding(tmp_path)
    code, body = h.begin([direct(h)])
    assert code == 500 and body["code"] == "ERR_INTERNAL" and "corrupt" not in json.dumps(body)
    assert len(attempts) == 1 + make_config().model_load_retries
    assert h.say("a")[0] == 409                       # không có phiên dịch nào
    allow_load = True
    assert h.begin([direct(h)]) == (200, None)         # begin lại được ngay


def test_begin_rejects_a_default_glossary_of_the_wrong_shape(h):
    for glossary in ({"direction": VI_EN}, [{"direction": VI_EN}], "x"):
        code, body = h.begin([direct(h, name="g", glossary=glossary)])
        assert code == 422 and body["code"] == ERR_PACK_INVALID


def test_begin_rejects_a_default_glossary_path_that_leaves_the_pack(h, tmp_path):
    pack = h.pack("esc")
    pack["glossary_file"] = "../outside.json"
    (tmp_path / "outside.json").write_text("[]", encoding="utf-8")
    code, body = h.begin([hop(VI_EN, pack)])
    assert code == 422 and body["code"] == ERR_PACK_INVALID


def test_begin_rejects_a_missing_default_glossary_file(h):
    pack = h.pack("noglossary")
    pack["glossary_file"] = "absent.json"
    code, _ = h.begin([hop(VI_EN, pack)])
    assert code == 422


def test_begin_accepts_two_chained_hops(h):
    pack = h.pack()
    assert h.begin([hop(VI_EN, pack), hop(EN_VI, pack)]) == (200, None)


# ---------------------------------------------------------------- T2: bộ đệm mô hình

def test_two_hops_on_one_pack_load_the_model_once(h):
    pack = h.pack()
    h.begin([hop(VI_EN, pack), hop(EN_VI, pack)])
    assert len(h.loads) == 1
    assert len(h.log.of("pack_loaded")) == 1
    event = h.log.of("pack_loaded")[0]
    assert event["stage"] == "pack" and event["session_id"] == SESSION_ID and event["detail"] == "mt-pack@1.0.0"


def test_second_session_reuses_the_cached_model(h):
    pack = h.pack()
    h.begin([hop(VI_EN, pack)])
    h.end()
    h.begin([hop(VI_EN, pack)], session_id=OTHER_SESSION_ID)
    assert len(h.loads) == 1 and len(h.log.of("pack_loaded")) == 1


def test_a_different_thread_count_loads_again(h):
    pack = h.pack()
    h.begin([hop(VI_EN, pack)], mt_threads=2)
    h.end()
    h.begin([hop(VI_EN, pack)], mt_threads=3)
    assert [load[2] for load in h.loads] == [2, 3]


def test_cache_keeps_at_most_model_cache_max_models(tmp_path):
    h = Harness(tmp_path, config={"model_cache_max": 2})
    packs = [h.pack(f"p{i}") for i in range(3)]
    for pack in packs:
        h.begin([hop(VI_EN, pack)])
        h.end()
    h.begin([hop(VI_EN, packs[0])])  # đã bị đẩy ra
    assert len(h.loads) == 4


# ---------------------------------------------------------------- T3: dịch một chặng

def test_tokens_get_the_hop_prefix_and_end_with_the_end_token(h):
    h.begin([direct(h)])
    code, body = h.say("xin chào các bạn")
    model = next(iter(h.models.values()))
    assert model.calls == [["vi:", "xin", "chào", "các", "bạn", "</s>"]]
    assert code == 200 and body["text"] == "XIN CHÀO CÁC BẠN"


def test_each_hop_uses_its_own_languages_for_the_prefix(h):
    pack = h.pack()
    h.begin([hop(VI_EN, pack), hop(EN_VI, pack)])
    h.say("xin chào")
    model = h.models["mt-pack"]
    assert model.calls[0][0] == "vi:" and model.calls[1][0] == "en:"  # tiền tố theo chặng, không theo phiên
    assert model.calls[0][-1] == model.calls[1][-1] == "</s>"


def test_an_empty_prefix_template_adds_nothing(h):
    options = {"source_prefix_template": "", "strip_output_prefix_templates": []}
    h.begin([direct(h, options=options)])
    h.say("xin chào")
    assert next(iter(h.models.values())).calls == [["xin", "chào", "</s>"]]


def test_output_prefixes_are_stripped_up_to_the_configured_count(tmp_path):
    model = FakeModel(output_prefix=["en:", "vi:", "en:"])
    h = Harness(tmp_path, models={"mt-pack": model})
    h.begin([direct(h, name="pack")])
    assert h.say("hello")[1]["text"] == "en: HELLO"  # ba tiền tố, chỉ cắt hai


def test_output_prefix_of_the_target_language_is_stripped(tmp_path):
    h = Harness(tmp_path, models={"mt-pack": FakeModel(output_prefix=["en:"])})
    h.begin([direct(h, name="pack")])
    assert h.say("hello")[1]["text"] == "HELLO"


def test_long_sentences_are_translated_in_parts_and_joined_with_one_space(tmp_path):
    model = FakeModel()
    h = Harness(tmp_path, models={"mt-pack": model}, config={"max_input_tokens": 3})
    h.begin([direct(h, name="pack", options={"source_prefix_template": "", "strip_output_prefix_templates": []})])
    code, body = h.say("a b c. d e f. g h")
    assert code == 200 and body["text"] == "A B C. D E F. G H"
    assert [call[:-1] for call in model.calls] == [["a", "b", "c."], ["d", "e", "f."], ["g", "h"]]
    assert all(call[-1] == "</s>" for call in model.calls)


def test_a_sentence_within_the_limit_is_one_call(tmp_path):
    model = FakeModel()
    h = Harness(tmp_path, models={"mt-pack": model}, config={"max_input_tokens": 3})
    h.begin([direct(h, name="pack")])
    h.say("a b c")
    assert len(model.calls) == 1


# ---------------------------------------------------------------- T4: translate_sentence

def test_translate_without_a_session_is_409(h):
    code, body = h.say("hello")
    assert code == 409 and body["code"] == ERR_CONFLICT


def test_translate_with_another_session_id_is_409(h):
    h.begin([direct(h)])
    code, body = h.say("hello", session_id=OTHER_SESSION_ID)
    assert code == 409 and body["code"] == ERR_CONFLICT


def test_translate_after_end_is_409(h):
    h.begin([direct(h)])
    h.end()
    assert h.say("hello")[0] == 409


@pytest.mark.parametrize("text", ["", "   ", "\n\t "])
def test_blank_text_returns_empty_text_without_calling_the_model_or_logging(h, text):
    h.begin([direct(h)])
    before = len(h.log.events)
    code, body = h.say(text, segment_id=7)
    assert code == 200 and body == {"session_id": SESSION_ID, "lane_id": 1, "segment_id": 7, "target_lang": "en", "text": ""}
    assert next(iter(h.models.values())).calls == [] and len(h.log.events) == before


def test_model_failure_is_500_internal_and_the_run_survives(tmp_path, capsys):
    state = {"fail": True}

    def fn(tokens):
        if state["fail"]:
            raise RuntimeError("kaboom")
        return tokens

    h = Harness(tmp_path, models={"mt-pack": FakeModel(translate_fn=fn)})
    h.begin([direct(h, name="pack")])
    code, body = h.say("hello")
    assert code == 500 and body["code"] == ERR_INTERNAL and "kaboom" not in json.dumps(body)
    state["fail"] = False
    assert h.say("hello", segment_id=2)[0] == 200
    capsys.readouterr()


@pytest.mark.parametrize("payload", [
    {"session_id": SESSION_ID, "segment_id": 1},
    {"session_id": SESSION_ID, "segment_id": 1, "text": "a", "extra": 1},
    {"session_id": SESSION_ID, "segment_id": 0, "text": "a"},
    {"session_id": SESSION_ID, "segment_id": True, "text": "a"},
    {"session_id": SESSION_ID, "segment_id": "1", "text": "a"},
    {"session_id": SESSION_ID, "segment_id": 1, "text": 5},
    {"session_id": "bad", "segment_id": 1, "text": "a"},
])
def test_malformed_request_is_value_error(h, payload):
    h.begin([direct(h)])
    with pytest.raises(ValueError):
        h.router.translate_sentence(payload)


def test_result_has_exactly_the_contract_shape_and_the_final_target_language(h):
    pack = h.pack()
    h.begin([hop(VI_EN, pack), hop(EN_VI, pack)])
    code, body = h.say("xin chào", segment_id=3)
    assert code == 200 and list(body) == ["session_id", "lane_id", "segment_id", "target_lang", "text"]
    assert body["segment_id"] == 3 and body["target_lang"] == "vi"


def test_two_hops_feed_the_first_output_into_the_second(tmp_path):
    outputs = []

    def fn(tokens):
        outputs.append(tokens)
        return ["step%d" % len(outputs)] + tokens[1:]

    h = Harness(tmp_path, models={"mt-pack": FakeModel(translate_fn=fn)})
    pack = h.pack("pack")
    h.begin([hop(VI_EN, pack), hop(EN_VI, pack)])
    assert h.say("a b")[1]["text"] == "step2 step1 a b"
    assert outputs[1] == ["en:", "step1", "a", "b"]


# ---------------------------------------------------------------- T5: thuật ngữ áp dụng

TERM_VI = ("học máy", "machine learning")


def test_user_terms_are_masked_then_restored(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    code, body = h.say("Tôi thích học máy lắm.")
    model = h.models["mt-pack"]
    assert model.calls[0][1:-1] == ["Tôi", "thích", "TERM1", "lắm."]
    assert body["text"] == "TÔI THÍCH machine learning LẮM."


def test_pack_defaults_apply_and_the_user_wins_on_the_same_term(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "en"): [("HỌC MÁY", "user ml")]})
    glossary = [table(VI_EN, ("học máy", "default ml"), ("mạng nơ-ron", "default nn")), table(EN_VI, ("x", "y"))]
    h.begin([direct(h, name="pack", glossary=glossary)])
    text = h.say("học máy và mạng nơ-ron")[1]["text"]
    assert text == "user ml VÀ default nn"


def test_pack_defaults_alone_work_when_the_user_has_none(tmp_path):
    h = Harness(tmp_path)
    h.begin([direct(h, name="pack", glossary=[table(VI_EN, ("học máy", "default ml"))])])
    assert h.say("học máy")[1]["text"] == "default ml"


def test_defaults_of_another_direction_in_the_pack_file_are_ignored(tmp_path):
    h = Harness(tmp_path)
    h.begin([direct(h, name="pack", glossary=[table(EN_VI, ("học máy", "wrong"))])])
    assert h.say("học máy")[1]["text"] == "HỌC MÁY"


def test_lookup_asks_for_the_hop_direction_once_at_begin(tmp_path):
    h = Harness(tmp_path)
    h.begin([direct(h, name="pack")])
    h.say("a")
    h.say("b", segment_id=2)
    assert h.lookups == [VI_EN]


def test_glossary_is_captured_once_so_later_changes_do_not_reach_a_running_session(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    h.user_glossary[("vi", "en")] = []          # người dùng lưu bộ mới giữa phiên
    assert h.say("học máy")[1]["text"] == "machine learning"
    h.end()
    h.begin([direct(h, name="pack")], session_id=OTHER_SESSION_ID)  # phiên sau thấy bộ mới
    assert h.say("học máy", session_id=OTHER_SESSION_ID)[1]["text"] == "HỌC MÁY"


def test_through_a_pivot_the_users_table_is_the_total_direction_and_pack_defaults_apply_per_hop(tmp_path):
    de_en = {"source_lang": "de", "target_lang": "en"}
    h = Harness(tmp_path, user_glossary={
        ("vi", "vi"): [("tên riêng", "Proper Name")],        # chiều tổng (nguồn chặng 1 -> đích chặng 2)
        ("vi", "en"): [("không dùng", "ignored hop 1")],
        ("en", "vi"): [("cũng không", "ignored hop 2")],
    })
    first = h.pack("first", glossary=[table(VI_EN, ("mặc định", "ignored default"))])
    second = h.pack("second", glossary=[table(EN_VI, ("khác", "ignored default"))])
    h.begin([hop(VI_EN, first), hop(EN_VI, second)])
    assert h.lookups == [{"source_lang": "vi", "target_lang": "vi"}]
    text = h.say("gọi tên riêng và không dùng và mặc định")[1]["text"]
    # 2.3.0: bộ mặc định của gói chặng 1 ("mặc định") áp ở chặng 1 (trả ngay, rồi chặng 2 dịch nó); bộ mặc định chặng 2 ("khác") không khớp
    assert text == "GỌI Proper Name VÀ KHÔNG DÙNG VÀ IGNORED DEFAULT"
    # câu gốc đi vào chặng 1 đã che ký hiệu của bộ người dùng (số 1); chặng 2 nhận ký hiệu đó từ chặng 1
    assert h.models["mt-first"].calls[0][1:-1][1] == "TERM1"


def test_a_lookup_that_answers_not_200_is_ignored_with_one_warning(tmp_path, capsys):
    h = Harness(tmp_path, lookup=lambda d: (500, {"code": "ERR_INTERNAL"}))
    h.begin([direct(h, name="pack")])
    h.end()
    h.begin([direct(h, name="pack")], session_id=OTHER_SESSION_ID)
    assert h.say("học máy", session_id=OTHER_SESSION_ID)[1]["text"] == "HỌC MÁY"
    assert capsys.readouterr().err.count("translate_text:") == 1


def test_a_lookup_that_raises_is_ignored(tmp_path, capsys):
    def boom(direction):
        raise RuntimeError("store exploded")

    h = Harness(tmp_path, lookup=boom)
    assert h.begin([direct(h, name="pack")]) == (200, None)
    assert h.say("học máy")[1]["text"] == "HỌC MÁY"
    assert "translate_text:" in capsys.readouterr().err


def test_a_lookup_with_bad_entries_skips_them(tmp_path):
    h = Harness(tmp_path, lookup=lambda d: (200, {"direction": d, "entries": [
        {"source_term": "học máy", "target_term": "ML"}, {"source_term": "x"}, "junk"]}))
    h.begin([direct(h, name="pack")])
    assert h.say("học máy")[1]["text"] == "ML"


# ---------------------------------------------------------------- T6: che, kiểm, dịch lại

def test_a_term_inside_a_longer_word_is_not_masked(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    assert h.say("học máyxyz")[1]["text"] == "HỌC MÁYXYZ"
    assert h.models["mt-pack"].calls[0][1:-1] == ["học", "máyxyz"]


def test_symbols_are_numbered_per_occurrence_and_restored_to_their_own_term(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "en"): [("a", "AA"), ("b", "BB")]})
    h.begin([direct(h, name="pack")])
    assert h.say("b a b")[1]["text"] == "BB AA BB"


@pytest.mark.parametrize("damage", [
    lambda t: [x for x in t if x != "TERM1"],                        # mất ký hiệu
    lambda t: t + ["TERM1"],                                         # nhân đôi
    lambda t: ["term1" if x == "TERM1" else x for x in t],           # đổi hoa/thường
    lambda t: ["TERM", "1"] + [x for x in t if x != "TERM1"],        # tách rời
    lambda t: t + ["TERM2"],                                         # ký hiệu lạ
])
def test_a_broken_symbol_logs_and_retranslates_the_original_without_masking(tmp_path, damage):
    def fn(tokens):
        if "TERM1" in tokens:
            return damage(tokens[1:])
        return [t.upper() for t in tokens[1:]]

    model = FakeModel(translate_fn=fn)
    h = Harness(tmp_path, models={"mt-pack": model}, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    code, body = h.say("Tôi thích học máy lắm", segment_id=4)
    assert code == 200 and body["text"] == "TÔI THÍCH HỌC MÁY LẮM"       # không chèn thuật ngữ
    assert len(model.calls) == 2                                          # đúng một lần dịch lại
    assert model.calls[1][1:-1] == ["Tôi", "thích", "học", "máy", "lắm"]  # câu gốc, không che
    broken = h.log.of("placeholder_broken")
    assert len(broken) == 1 and broken[0]["stage"] == "mt" and broken[0]["segment_id"] == 4
    assert broken[0]["count"] >= 1 and broken[0]["session_id"] == SESSION_ID
    assert len(h.log.of("translate_done")) == 1


def test_a_duplicated_symbol_alone_counts_as_broken(tmp_path):
    model = FakeModel(translate_fn=lambda t: ["TERM1", "TERM1"])
    h = Harness(tmp_path, models={"mt-pack": model}, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    h.say("học máy")
    assert len(model.calls) == 2 and len(h.log.of("placeholder_broken")) == 1


def test_intact_symbols_cost_no_retranslation_and_no_event(tmp_path):
    model = FakeModel()
    h = Harness(tmp_path, models={"mt-pack": model}, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    h.say("học máy")
    assert len(model.calls) == 1 and h.log.of("placeholder_broken") == []


def test_no_glossary_match_means_no_masking_and_no_check(tmp_path):
    model = FakeModel(translate_fn=lambda t: ["TERM1"] + t[1:])  # một ký hiệu lạ sẽ không bị coi là hỏng khi không che
    h = Harness(tmp_path, models={"mt-pack": model}, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")])
    h.say("không có gì")
    assert len(model.calls) == 1 and h.log.of("placeholder_broken") == []


# ---------------------------------------------------------------- T7: nhật ký

def test_translate_done_fields(tmp_path):
    h = Harness(tmp_path, models={"mt-pack": FakeModel(delay=None)})
    model = h.models["mt-pack"]
    model.delay = lambda: h.clock.advance(0.25)
    pack = h.pack("pack")
    h.begin([hop(VI_EN, pack), hop(EN_VI, pack)], log_text=True)
    h.log.events.clear()
    h.say("xin chào", segment_id=9)
    (done,) = h.log.of("translate_done")
    assert done["stage"] == "mt" and done["session_id"] == SESSION_ID and done["segment_id"] == 9
    assert done["count"] == 2 and done["text"] == "XIN CHÀO"
    assert done["value_ms"] == pytest.approx(500.0)        # hai chặng x 0,25 s


def test_text_is_null_when_log_text_is_false_and_the_source_is_never_logged(tmp_path):
    h = Harness(tmp_path, user_glossary={("vi", "en"): [TERM_VI]})
    h.begin([direct(h, name="pack")], log_text=False)
    h.say("Một câu bí mật về học máy", segment_id=2)
    for event in h.log.events:
        assert event.get("text") is None
        assert "bí mật" not in json.dumps(event, ensure_ascii=False)
    assert h.log.of("translate_done")[0]["text"] is None


def test_source_text_is_never_logged_even_when_log_text_is_true(tmp_path):
    h = Harness(tmp_path)
    h.begin([direct(h, name="pack")], log_text=True)
    h.say("Một câu bí mật", segment_id=2)
    assert all("bí mật" not in json.dumps(e, ensure_ascii=False) for e in h.log.events)


def test_event_log_failure_does_not_break_translation(tmp_path, capsys):
    h = Harness(tmp_path, log_fail=True)
    assert h.begin([direct(h, name="pack")]) == (200, None)
    assert h.say("hello")[0] == 200
    assert capsys.readouterr().err.count("event log failed") == 1


def test_events_used_are_declared_names(tmp_path):
    from contract_types import shared_values

    names = shared_values()["log_event_names"]["value"]
    h = Harness(tmp_path, user_glossary={("vi", "en"): [TERM_VI]})
    h.models["mt-pack"] = FakeModel(translate_fn=lambda t: [])  # làm hỏng ký hiệu
    h.begin([direct(h, name="pack")])
    h.say("học máy")
    seen = {(e["stage"], e["event"]) for e in h.log.events}
    assert seen == {("pack", "pack_loaded"), ("mt", "placeholder_broken"), ("mt", "translate_done")}
    assert all(event in names[stage] for stage, event in seen)


# ---------------------------------------------------------------- T8: end

def test_end_with_another_session_is_404_and_keeps_the_run(h):
    h.begin([direct(h)])
    code, body = h.end(OTHER_SESSION_ID)
    assert code == 404 and body["code"] == ERR_NOT_FOUND
    assert h.say("a")[0] == 200


def test_end_without_a_run_is_404(h):
    assert h.end()[0] == 404


def test_end_ok_then_translate_is_409_and_a_new_begin_works(h):
    h.begin([direct(h)])
    assert h.end() == (200, None)
    assert h.end()[0] == 404
    assert h.say("a")[0] == 409
    assert h.begin([direct(h)], session_id=OTHER_SESSION_ID) == (200, None)
    assert len(h.loads) == 1                                  # mô hình vẫn ở bộ đệm


def test_end_validates_its_payload(h):
    with pytest.raises(ValueError):
        h.router.end_translation({"session_id": SESSION_ID, "lane_id": 1, "extra": 1})
    with pytest.raises(ValueError):
        h.router.end_translation({"session_id": "x", "lane_id": 1})
    with pytest.raises(ValueError):
        h.router.end_translation({"session_id": SESSION_ID})
    with pytest.raises(ValueError):
        h.router.end_translation({"session_id": SESSION_ID, "lane_id": 0})
