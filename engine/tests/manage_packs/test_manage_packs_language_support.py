"""E-014b Việc 2: GET /packs/languages (manage_packs.get_language_support). Chạy được cả Windows lẫn Linux; gói giả, không ngôn ngữ cứng trong mã."""
from __future__ import annotations

from mp_support import make_pack


def install(router, pack):
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200, body


def pair(a, b):
    return {"source_lang": a, "target_lang": b}


def support(router):
    label, body = router.get_language_support()
    assert label == 200, body
    return body


def asr(router, tmp_path, pack_id, lang):
    install(router, make_pack(tmp_path, pack_id, "1.0.0", "asr", languages=(lang,)))


def test_empty_store_has_no_languages(router):
    assert support(router) == {"speech_languages": [], "reachable": []}


def test_speech_languages_need_both_an_asr_pack_and_a_vad_pack(router, tmp_path):
    asr(router, tmp_path, "asr-aa", "aa")
    assert support(router)["speech_languages"] == []  # thiếu gói lọc tiếng nói: resolve_route cũng 404
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    assert support(router) == {"speech_languages": ["aa"], "reachable": []}  # chỉ phụ đề (aa->aa) không liệt kê


def test_direct_and_pivot_directions_are_listed_and_nothing_else(router, tmp_path):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    asr(router, tmp_path, "asr-aa", "aa")
    asr(router, tmp_path, "asr-en", "en")
    install(router, make_pack(tmp_path, "mt-aa-en", "1.0.0", "mt", directions=[("aa", "en"), ("en", "aa")]))
    install(router, make_pack(tmp_path, "mt-en-bb", "1.0.0", "mt", directions=[("en", "bb")]))
    body = support(router)
    assert body["speech_languages"] == ["aa", "en"]
    assert body["reachable"] == [pair("aa", "bb"), pair("aa", "en"), pair("en", "aa"), pair("en", "bb")]  # aa->bb qua tiếng Anh
    assert all(d["source_lang"] != d["target_lang"] for d in body["reachable"])


def test_listing_is_exactly_the_set_of_directions_that_have_a_route(router, tmp_path):
    """Phép cắn (f): liệt kê cặp chưa có pack_route. Mỗi cặp (nguồn nghe được, đích) có mặt khi và chỉ khi resolve_route trả 200."""
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    for pack_id, lang in (("asr-aa", "aa"), ("asr-cc", "cc")):
        asr(router, tmp_path, pack_id, lang)
    install(router, make_pack(tmp_path, "mt-a", "1.0.0", "mt", directions=[("aa", "bb"), ("bb", "aa")]))
    install(router, make_pack(tmp_path, "mt-b", "1.0.0", "mt", directions=[("dd", "en")]))
    body = support(router)
    listed = {(d["source_lang"], d["target_lang"]) for d in body["reachable"]}
    languages = {"aa", "bb", "cc", "dd", "en"}
    for source in body["speech_languages"]:
        for target in sorted(languages - {source}):
            routable = router.resolve_route(pair(source, target))[0] == 200
            assert ((source, target) in listed) == routable, (source, target)
    assert listed == {("aa", "bb")}
    # cc nghe được nhưng không dịch đi đâu; dd có đường dịch nhưng không có gói nhận dạng nên không nghe được
    assert "cc" in body["speech_languages"] and "dd" not in body["speech_languages"]


def test_a_removed_pack_leaves_the_listing(router, tmp_path):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    asr(router, tmp_path, "asr-aa", "aa")
    install(router, make_pack(tmp_path, "mt-a", "1.0.0", "mt", directions=[("aa", "bb")]))
    assert support(router)["reachable"] == [pair("aa", "bb")]
    assert router.remove_pack({"pack_id": "mt-a"})[0] == 200
    assert support(router)["reachable"] == []


def test_a_pack_with_failed_integrity_is_not_offered(router, packs_dir, tmp_path):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    asr(router, tmp_path, "asr-aa", "aa")
    install(router, make_pack(tmp_path, "mt-a", "1.0.0", "mt", directions=[("aa", "bb")]))
    (packs_dir / "mt-a" / "model.bin").write_bytes(b"corrupted")
    router.verify_installed()
    assert support(router)["reachable"] == []
