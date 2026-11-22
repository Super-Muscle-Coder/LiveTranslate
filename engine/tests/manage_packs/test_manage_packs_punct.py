"""E-026: gói kind='punct' (hợp đồng 2.6.0): nhập/kiểm/gỡ, resolve_route.punct_pack, và gói punct KHÔNG thêm ngôn ngữ phiên. Gói giả."""
from __future__ import annotations

import pytest

from mp_support import make_pack


def install(router, pack):
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200, body


def punct(tmp_path, pack_id="punct-a", version="1.0.0", languages=("aa",), **kw):
    return make_pack(tmp_path, pack_id, version, "punct", languages=languages, **kw)


def base(router, tmp_path):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "asr-aa", "1.0.0", "asr", languages=("aa",), commit_mode="streaming"))
    install(router, make_pack(tmp_path, "mt-a", "1.0.0", "mt", directions=[("aa", "bb"), ("bb", "aa")]))


def route(router, a="aa", b="bb"):
    label, body = router.resolve_route({"source_lang": a, "target_lang": b})
    assert label == 200, body
    return body


# ---------------------------------------------------------------- nhập và ràng buộc
def test_punct_pack_imports_lists_and_removes(router, tmp_path):
    install(router, punct(tmp_path, languages=("aa", "bb")))
    label, items = router.list_installed_http()
    (item,) = items
    assert item["kind"] == "punct" and item["engine_type"] == "onnx_token_classifier"
    assert item["languages"] == ["aa", "bb"] and item["directions"] == []
    assert router.remove_pack({"pack_id": "punct-a"})[0] == 200
    assert router.list_installed_http()[1] == []


@pytest.mark.parametrize("over", [
    {"languages": ()},                                              # languages rỗng
    {"directions": [("aa", "bb")]},                                 # directions không rỗng
    {"commit_mode": "streaming"},                                   # commit_mode khác null
    {"needs_punctuation": True},                                    # needs_punctuation phải false
    {"mutate": lambda m: m.update(engine_type="silero_vad")},       # engine_type không thuộc kind
    {"mutate": lambda m: m.update(engine_type="ct2_seq2seq")},
])
def test_punct_pack_constraints_are_enforced(router, tmp_path, over):
    over = dict(over)
    languages = over.pop("languages", ("aa",))
    pack = punct(tmp_path, languages=languages, **over)
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 422 and body["code"] == "ERR_PACK_INVALID", (label, body)


def test_other_kinds_cannot_use_the_new_engine_type(router, tmp_path):
    pack = make_pack(tmp_path, "vad-x", "1.0.0", "vad", mutate=lambda m: m.update(engine_type="onnx_token_classifier"))
    assert router.import_pack_http({"archive_path": str(pack.path)})[0] == 422


# ---------------------------------------------------------------- punct_pack trong pack_route
def test_route_without_punct_pack_has_null(router, tmp_path):
    base(router, tmp_path)
    assert route(router)["punct_pack"] is None


def test_route_returns_the_punct_pack_for_the_source_language(router, tmp_path):
    base(router, tmp_path)
    install(router, punct(tmp_path, languages=("aa", "zz")))
    pack = route(router)["punct_pack"]
    assert pack["pack_id"] == "punct-a" and pack["kind"] == "punct" and pack["engine_type"] == "onnx_token_classifier"
    assert pack["languages"] == ["aa", "zz"] and pack["commit_mode"] is None
    # chiều ngược: nguồn bb có gói nhận dạng nhưng không có trong languages của gói punct
    install(router, make_pack(tmp_path, "asr-bb", "1.0.0", "asr", languages=("bb",), commit_mode="streaming"))
    assert route(router, "bb", "aa")["punct_pack"] is None


def test_punct_pack_is_chosen_by_source_language_not_by_target(router, tmp_path):
    base(router, tmp_path)
    install(router, punct(tmp_path, languages=("bb",)))
    assert route(router, "aa", "bb")["punct_pack"] is None


def test_punct_pack_selection_follows_the_common_order(router, tmp_path):
    """Luật chung (_order): min_tier thấp hơn trước, rồi pack_id, rồi version cao hơn."""
    base(router, tmp_path)
    install(router, punct(tmp_path, "punct-b", min_tier="minimum"))
    install(router, punct(tmp_path, "punct-c", min_tier="below_minimum"))
    assert route(router)["punct_pack"]["pack_id"] == "punct-c"
    install(router, punct(tmp_path, "punct-a", min_tier="below_minimum"))
    assert route(router)["punct_pack"]["pack_id"] == "punct-a"          # cùng tier: pack_id nhỏ hơn


def test_unusable_punct_pack_is_ignored_not_an_error(router, packs_dir, tmp_path):
    """Gói punct tùy chọn: hỏng băm (đã verify) thì route vẫn thành công, punct_pack null (khác gói vad/asr/mt: 422)."""
    base(router, tmp_path)
    install(router, punct(tmp_path))
    assert route(router)["punct_pack"]["pack_id"] == "punct-a"
    (packs_dir / "punct-a" / "model.bin").write_bytes(b"corrupted")
    router.verify_installed()
    assert route(router)["punct_pack"] is None


# ---------------------------------------------------------------- gói punct không thêm ngôn ngữ phiên
def test_punct_pack_never_adds_session_languages(router, tmp_path):
    base(router, tmp_path)
    before = router.get_language_support()[1]
    install(router, punct(tmp_path, languages=("aa", "bb", "zz")))      # bb, zz không có gói nhận dạng
    after = router.get_language_support()[1]
    assert after == before
    assert after["speech_languages"] == ["aa"]


def test_store_with_only_vad_and_punct_has_no_languages(router, tmp_path):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    install(router, punct(tmp_path, languages=("aa", "bb")))
    assert router.get_language_support()[1] == {"speech_languages": [], "reachable": []}
