"""manage_glossary: G1 (lưu trữ), G2 (đọc), G3 (lưu) của plan E-005. Không cần mô hình."""
from __future__ import annotations

import json
import os

import pytest

from mg_support import DIR_A, DIR_B, make_router, table

ERR_VALIDATION = "ERR_VALIDATION"


def _file(path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- G1: lưu trữ

def test_missing_file_means_every_direction_is_empty(tmp_path):
    router, path = make_router(tmp_path)
    assert router.get_glossary_http(DIR_A) == (200, table(DIR_A))
    assert router.get_glossary_local(DIR_B) == (200, table(DIR_B))
    assert not path.exists()


def test_saved_tables_survive_a_new_router_instance(tmp_path):
    router, path = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("học máy", "machine learning")))
    again, _ = make_router(tmp_path)
    assert again.get_glossary_http(DIR_A) == (200, table(DIR_A, ("học máy", "machine learning")))
    assert "học máy" in path.read_text(encoding="utf-8")  # UTF-8 thật, không escape


def test_corrupt_json_is_treated_as_empty_and_not_overwritten_by_reads(tmp_path, capsys):
    router, path = make_router(tmp_path)
    path.write_bytes(b"{ not json")
    before = path.read_bytes()
    assert router.get_glossary_http(DIR_A) == (200, table(DIR_A))
    assert router.get_glossary_local(DIR_B) == (200, table(DIR_B))
    assert path.read_bytes() == before
    assert capsys.readouterr().err.count("manage_glossary:") == 1  # cảnh báo một lần


@pytest.mark.parametrize("content", [
    [{"direction": DIR_A}],
    {"direction": DIR_A, "entries": []},
    [{"direction": DIR_A, "entries": [{"source_term": "a"}]}],
    [{"direction": DIR_A, "entries": [], "extra": 1}],
    [table(DIR_A), table(DIR_A)],
    "text",
])
def test_wrong_shape_is_treated_as_empty(tmp_path, content):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps(content), encoding="utf-8")
    assert router.get_glossary_http(DIR_A) == (200, table(DIR_A))


def test_next_save_replaces_a_corrupt_file(tmp_path):
    router, path = make_router(tmp_path)
    path.write_bytes(b"\xff\xfe garbage")
    assert router.save_glossary(table(DIR_A, ("a", "b")))[0] == 200
    assert _file(path) == [table(DIR_A, ("a", "b"))]


def test_write_is_atomic_when_replace_fails(tmp_path, monkeypatch):
    router, path = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("cũ", "old")))
    before = path.read_bytes()

    def boom(src, dst):
        raise OSError("disk went away")

    monkeypatch.setattr(os, "replace", boom)
    code, body = router.save_glossary(table(DIR_A, ("mới", "new")))
    monkeypatch.undo()
    assert code == 500 and body["code"] == "ERR_INTERNAL"
    assert path.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == [path.name]  # không để lại tệp tạm


def test_write_is_atomic_when_dumping_fails_midway(tmp_path, monkeypatch):
    router, path = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("cũ", "old")))
    before = path.read_bytes()
    import json as json_module

    real_dump = json_module.dump

    def partial_dump(obj, fp, **kwargs):
        fp.write('[{"direction": ')  # ghi dở rồi lỗi
        raise OSError("disk full")

    monkeypatch.setattr(json_module, "dump", partial_dump)
    code, _ = router.save_glossary(table(DIR_A, ("mới", "new")))
    monkeypatch.setattr(json_module, "dump", real_dump)
    assert code == 500
    assert path.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == [path.name]


def test_directory_for_the_file_is_created_on_first_save(tmp_path):
    from workflows.manage_glossary.routers import ManageGlossaryRouter
    from mg_support import make_config

    nested = tmp_path / "deep" / "er" / "glossary.json"
    router = ManageGlossaryRouter(make_config(nested))
    assert router.save_glossary(table(DIR_A, ("a", "b")))[0] == 200
    assert nested.is_file()


# ---------------------------------------------------------------- G2: đọc

def test_get_returns_only_the_asked_direction(tmp_path):
    router, _ = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("a", "b")))
    router.save_glossary(table(DIR_B, ("c", "d")))
    assert router.get_glossary_http(DIR_B) == (200, table(DIR_B, ("c", "d")))
    assert router.get_glossary_local(DIR_A) == (200, table(DIR_A, ("a", "b")))
    assert router.get_glossary_http({"source_lang": "de", "target_lang": "fr"})[1]["entries"] == []


BAD_DIRECTIONS = [
    {"source_lang": "vi"},
    {"source_lang": "vi", "target_lang": "en", "extra": "x"},
    {"source_lang": "VI", "target_lang": "en"},
    {"source_lang": "vie", "target_lang": "en"},
    {"source_lang": "vi", "target_lang": 5},
    {"source_lang": "", "target_lang": "en"},
    "vi->en",
    None,
]


@pytest.mark.parametrize("bad", BAD_DIRECTIONS)
def test_bad_direction_is_400_over_http_and_value_error_locally(tmp_path, bad):
    router, _ = make_router(tmp_path)
    code, body = router.get_glossary_http(bad)
    assert code == 400 and body["code"] == ERR_VALIDATION
    with pytest.raises(ValueError):
        router.get_glossary_local(bad)


# ---------------------------------------------------------------- G3: lưu

def test_save_replaces_the_whole_table_of_that_direction_only(tmp_path):
    router, path = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("a", "1"), ("b", "2")))
    router.save_glossary(table(DIR_B, ("x", "y")))
    code, body = router.save_glossary(table(DIR_A, ("c", "3")))
    assert (code, body) == (200, table(DIR_A, ("c", "3")))
    assert router.get_glossary_http(DIR_A)[1] == table(DIR_A, ("c", "3"))
    assert router.get_glossary_http(DIR_B)[1] == table(DIR_B, ("x", "y"))
    assert len(_file(path)) == 2


def test_empty_entries_deletes_the_table_of_that_direction(tmp_path):
    router, path = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("a", "1")))
    router.save_glossary(table(DIR_B, ("x", "y")))
    assert router.save_glossary(table(DIR_A)) == (200, table(DIR_A))
    assert router.get_glossary_http(DIR_A)[1]["entries"] == []
    assert [t["direction"] for t in _file(path)] == [DIR_B]


def test_terms_are_stored_trimmed(tmp_path):
    router, path = make_router(tmp_path)
    code, body = router.save_glossary(table(DIR_A, ("  học máy \t", "\n machine learning  ")))
    assert code == 200 and body == table(DIR_A, ("học máy", "machine learning"))
    assert _file(path) == [body]


def test_same_language_direction_is_stored_like_any_other(tmp_path):
    router, _ = make_router(tmp_path)
    same = {"source_lang": "vi", "target_lang": "vi"}
    assert router.save_glossary(table(same, ("a", "b")))[0] == 200
    assert router.get_glossary_http(same)[1] == table(same, ("a", "b"))


@pytest.mark.parametrize("pairs", [
    [("Học Máy", "x"), ("học máy", "y")],        # trùng sau casefold
    [("STRASSE", "x"), ("straße", "y")],         # casefold đầy đủ
    [("a", "x"), (" a ", "y")],                  # trùng sau bỏ khoảng trắng
])
def test_duplicate_source_terms_are_rejected(tmp_path, pairs):
    router, path = make_router(tmp_path)
    router.save_glossary(table(DIR_A, ("giữ", "keep")))
    before = path.read_bytes()
    code, body = router.save_glossary(table(DIR_A, *pairs))
    assert code == 400 and body["code"] == ERR_VALIDATION
    assert path.read_bytes() == before


@pytest.mark.parametrize("pair", [("", "x"), ("x", ""), ("   ", "x"), ("x", "\t\n")])
def test_empty_terms_after_trim_are_rejected(tmp_path, pair):
    router, path = make_router(tmp_path)
    assert router.save_glossary(table(DIR_A, pair))[0] == 400
    assert not path.exists()


def test_term_length_limit_counts_after_trim(tmp_path):
    router, _ = make_router(tmp_path, max_term_chars=5)
    assert router.save_glossary(table(DIR_A, ("abcde", "  fghij  ")))[0] == 200
    assert router.save_glossary(table(DIR_A, ("abcdef", "x")))[0] == 400
    assert router.save_glossary(table(DIR_A, ("x", "abcdef")))[0] == 400


def test_entry_count_limit(tmp_path):
    router, _ = make_router(tmp_path, max_entries=3)
    assert router.save_glossary(table(DIR_A, ("a", "1"), ("b", "2"), ("c", "3")))[0] == 200
    assert router.save_glossary(table(DIR_A, ("a", "1"), ("b", "2"), ("c", "3"), ("d", "4")))[0] == 400


def test_default_limits_come_from_configs(tmp_path):
    router, _ = make_router(tmp_path)
    assert router.save_glossary(table(DIR_A, ("x" * 100, "y" * 100)))[0] == 200
    assert router.save_glossary(table(DIR_A, ("x" * 101, "y")))[0] == 400
    many = [(f"term{i}", "t") for i in range(500)]
    assert router.save_glossary(table(DIR_A, *many))[0] == 200
    assert router.save_glossary(table(DIR_A, *many, ("one-more", "t")))[0] == 400


BAD_TABLES = [
    None,
    [],
    {"direction": DIR_A},
    {"entries": []},
    {"direction": DIR_A, "entries": [], "extra": 1},
    {"direction": {"source_lang": "vi"}, "entries": []},
    {"direction": {"source_lang": "VI", "target_lang": "en"}, "entries": []},
    {"direction": DIR_A, "entries": "none"},
    {"direction": DIR_A, "entries": [{"source_term": "a"}]},
    {"direction": DIR_A, "entries": [{"source_term": "a", "target_term": "b", "note": "x"}]},
    {"direction": DIR_A, "entries": [{"source_term": "a", "target_term": 3}]},
    {"direction": DIR_A, "entries": ["a"]},
]


@pytest.mark.parametrize("bad", BAD_TABLES)
def test_bad_shape_is_400_and_stores_nothing(tmp_path, bad):
    router, path = make_router(tmp_path)
    code, body = router.save_glossary(bad)
    assert code == 400 and body["code"] == ERR_VALIDATION and set(body) == {"code", "message", "details"}
    assert not path.exists()


def test_save_returns_exactly_the_contract_shape(tmp_path):
    router, _ = make_router(tmp_path)
    _, body = router.save_glossary(table(DIR_A, ("a", "b")))
    assert set(body) == {"direction", "entries"}
    assert set(body["direction"]) == {"source_lang", "target_lang"}
    assert all(set(e) == {"source_term", "target_term"} for e in body["entries"])
