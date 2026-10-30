"""E-009b A11 (hợp đồng 1.2.0): gỡ hay nhập đè gói đang dùng là 409 ERR_CONFLICT, không đổi gì trên đĩa."""
from __future__ import annotations

from pathlib import Path

import pytest
from mp_support import Events, make_pack, make_stack
from test_manage_packs_store import install, tree


class InUse:
    """Hàm packs_in_use do Main trao: danh sách đổi được giữa các lần gọi."""

    def __init__(self, *pack_ids: str):
        self.ids = list(pack_ids)
        self.calls = 0
        self.result = None

    def __call__(self):
        self.calls += 1
        return self.result if self.result is not None else (200, {"pack_ids": list(self.ids)})


def stack_with(packs_dir: Path, in_use: InUse, events: Events | None = None):
    return make_stack(packs_dir, events=events, packs_in_use=in_use)[1]


def test_removing_a_pack_in_use_is_409_and_nothing_changes(packs_dir, tmp_path):
    in_use = InUse()
    router = stack_with(packs_dir, in_use)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "vad-b", "1.0.0", "vad"))
    in_use.ids = ["vad-a"]
    before = tree(packs_dir)
    label, body = router.remove_pack({"pack_id": "vad-a"})
    assert label == 409 and body["code"] == "ERR_CONFLICT" and body["message"] == "pack in use by the running session"
    assert set(body) == {"code", "message", "details"}
    assert tree(packs_dir) == before and (packs_dir / "vad-a").is_dir()
    assert [p["pack_id"] for p in router.list_installed_http()[1]] == ["vad-a", "vad-b"]


def test_a_pack_that_is_not_in_use_is_removed_while_another_is_in_use(packs_dir, tmp_path, events):
    in_use = InUse()
    router = stack_with(packs_dir, in_use, events)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "vad-b", "1.0.0", "vad"))
    in_use.ids = ["vad-a"]
    assert router.remove_pack({"pack_id": "vad-b"}) == (200, None)
    assert not (packs_dir / "vad-b").exists() and (packs_dir / "vad-a").is_dir()
    assert events.names().count("pack_removed") == 1


def test_after_the_session_ends_the_pack_can_be_removed(packs_dir, tmp_path):
    in_use = InUse()
    router = stack_with(packs_dir, in_use)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    in_use.ids = ["vad-a"]
    assert router.remove_pack({"pack_id": "vad-a"})[0] == 409
    in_use.ids = []
    assert router.remove_pack({"pack_id": "vad-a"}) == (200, None)
    assert not (packs_dir / "vad-a").exists()


def test_the_question_is_asked_at_the_moment_of_removal_not_cached(packs_dir, tmp_path):
    in_use = InUse()
    router = stack_with(packs_dir, in_use)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    asked = in_use.calls
    router.remove_pack({"pack_id": "vad-a"})
    assert in_use.calls == asked + 1
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    in_use.ids = ["vad-a"]
    assert router.remove_pack({"pack_id": "vad-a"})[0] == 409


def test_a_missing_pack_is_404_even_if_named_in_the_list(packs_dir):
    router = stack_with(packs_dir, InUse("ghost"))
    label, body = router.remove_pack({"pack_id": "ghost"})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")


@pytest.mark.parametrize("how", ["path", "upload"])
def test_overwriting_a_pack_in_use_is_409_and_keeps_the_old_version(packs_dir, tmp_path, how):
    in_use = InUse()
    router = stack_with(packs_dir, in_use)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    newer = make_pack(tmp_path, "vad-a", "1.1.0", "vad", zip_name="newer.zip")
    in_use.ids = ["vad-a"]
    before = tree(packs_dir)
    if how == "path":
        label, body = router.import_pack_http({"archive_path": str(newer.path)})
    else:
        label, body = router.import_pack_upload({"file_name": "newer.zip", "content": newer.path.read_bytes()})
    assert (label, body["code"]) == (409, "ERR_CONFLICT") and body["message"] == "pack in use by the running session"
    assert tree(packs_dir) == before
    assert router.list_installed_http()[1][0]["version"] == "1.0.0"
    in_use.ids = []
    assert router.import_pack_http({"archive_path": str(newer.path)})[1]["replaced_version"] == "1.0.0"


def test_importing_a_new_pack_is_allowed_while_other_packs_are_in_use(packs_dir, tmp_path):
    router = stack_with(packs_dir, InUse("vad-a"))
    pack = make_pack(tmp_path, "vad-new", "1.0.0", "vad")
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200 and body["pack_id"] == "vad-new"


def test_the_last_check_is_just_before_the_rename(packs_dir, tmp_path):
    """Gói vào danh sách 'đang dùng' sau khi đã đọc manifest (trong lúc giải nén) vẫn bị chặn trước khi đổi tên thư mục."""
    in_use = InUse()
    router = stack_with(packs_dir, in_use)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    newer = make_pack(tmp_path, "vad-a", "1.1.0", "vad", zip_name="newer.zip")
    answers = iter([(200, {"pack_ids": []}), (200, {"pack_ids": ["vad-a"]})])
    in_use.result = None
    router_service = router._service
    router_service._packs_in_use = lambda: next(answers)
    before = tree(packs_dir)
    label, body = router.import_pack_http({"archive_path": str(newer.path)})
    assert label == 409 and tree(packs_dir) == before


@pytest.mark.parametrize("answer", [(500, {"code": "ERR_INTERNAL", "message": "m", "details": None}), (200, None), (200, {"x": 1})])
def test_a_broken_in_use_port_is_500_and_changes_nothing(packs_dir, tmp_path, answer):
    in_use = InUse()
    router = stack_with(packs_dir, in_use)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    in_use.result = answer
    before = tree(packs_dir)
    label, body = router.remove_pack({"pack_id": "vad-a"})
    assert label == 500 and body["code"] == "ERR_INTERNAL" and tree(packs_dir) == before


def test_cli_without_a_session_never_conflicts(packs_dir, tmp_path):
    router = make_stack(packs_dir)[1]
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    assert router.import_pack_cli({"archive_path": str(make_pack(tmp_path, "vad-a", "1.1.0", "vad", zip_name="n.zip").path)})[0] == 200
    assert router.remove_pack({"pack_id": "vad-a"}) == (200, None)
