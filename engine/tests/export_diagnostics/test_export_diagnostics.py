"""export_diagnostics (E-009): gói zip không chữ, không âm thanh; giới hạn; giữ gói; tên tải về; ghi nguyên tử."""
from __future__ import annotations

import json
import os
import zipfile

import pytest
from xd_support import SECRET_WORDS, Rig, StepNames, event, line, zip_lines

from workflows.export_diagnostics.entities import sanitize_log_line


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


# ---- nội dung gói ----

def test_the_zip_has_exactly_the_log_files_and_settings(rig):
    rig.write_log("engine-20261025T090000Z-111.jsonl", [line(stage="machine", event="hardware_inspected")])
    rig.write_log("s20261025T100000-ab12.jsonl", [line(), line()])
    (rig.log_dir / "notes.txt").write_text("not a log", encoding="utf-8")
    (rig.log_dir / "sub.jsonl").mkdir()  # thư mục tên .jsonl không phải tệp nhật ký
    bundle = rig.export_ok()
    assert set(bundle) == {"zip_path", "size_bytes", "files_included"}
    with zipfile.ZipFile(bundle["zip_path"]) as z:
        assert sorted(z.namelist()) == [
            "logs/engine-20261025T090000Z-111.jsonl", "logs/s20261025T100000-ab12.jsonl", "settings.json",
        ]
    assert bundle["files_included"] == 3
    assert bundle["size_bytes"] == os.path.getsize(bundle["zip_path"])
    assert bundle["zip_path"] == str(rig.exports_dir / "diagnostics-20261025T100001-0001.zip")


def test_settings_json_is_what_manage_settings_returns(rig):
    label, saved = rig.settings.save_settings({**rig.settings.get_settings_local()[1], "subtitle_font_scale": 1.5})
    assert label == 200
    bundle = rig.export_ok()
    with zipfile.ZipFile(bundle["zip_path"]) as z:
        assert json.loads(z.read("settings.json")) == saved


def test_every_text_field_becomes_null_even_for_a_measurement_session(rig):
    rig.write_log("s20261025T100000-ab12.jsonl", [
        line(event="final_emitted", text=SECRET_WORDS), line(event="translate_done", text="the secret words"),
        line(event="session_start", detail="engine_version=1"), line(text=""),
    ])
    bundle = rig.export_ok()
    rows = zip_lines(bundle["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert len(rows) == 4 and all(row["text"] is None for row in rows)
    assert rows[2]["detail"] == "engine_version=1" and rows[0]["event"] == "final_emitted"
    raw = open(bundle["zip_path"], "rb").read()
    with zipfile.ZipFile(bundle["zip_path"]) as z:
        everything = b"".join(z.read(n) for n in z.namelist())
    assert SECRET_WORDS.encode() not in everything and b"the secret words" not in everything
    assert raw  # có nội dung


def test_a_line_without_a_text_key_is_kept_without_inventing_one(rig):
    rig.write_log("s20261025T100000-ab12.jsonl", ['{"v":1,"event":"x"}'])
    rows = zip_lines(rig.export_ok()["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert rows == [{"v": 1, "event": "x"}]


def test_unreadable_lines_are_dropped_not_copied(rig, capsys):
    rig.write_log("s20261025T100000-ab12.jsonl", [
        line(event="good_1", text="x"), "this is not json " + SECRET_WORDS, "[1,2,3]", '"just a string"', "42",
        '{"value_ms": NaN, "text": "x"}', "", line(event="good_2"),
    ], trailing_newline=False)
    rows = zip_lines(rig.export_ok()["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert [r["event"] for r in rows] == ["good_1", "good_2"]
    assert "dropped 5 unreadable" in capsys.readouterr().err


def test_a_half_written_last_line_of_a_running_session_is_dropped(rig):
    rig.write_log("s20261025T100000-ab12.jsonl", [line(event="a"), line(event="b")[:25]], trailing_newline=False)
    rows = zip_lines(rig.export_ok()["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert [r["event"] for r in rows] == ["a"]


def test_a_log_being_appended_to_can_be_exported(rig):
    path = rig.write_log("s20261025T100000-ab12.jsonl", [line(event="first")])
    with open(path, "a", encoding="utf-8", newline="\n") as handle:  # phiên đang mở tệp ghi
        handle.write(line(event="second") + "\n")
        handle.write(line(event="third")[:30])
        handle.flush()
        rows = zip_lines(rig.export_ok()["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert [r["event"] for r in rows] == ["first", "second"]


def test_no_logs_still_gives_a_bundle_with_settings(rig):
    bundle = rig.export_ok()
    assert bundle["files_included"] == 1
    with zipfile.ZipFile(bundle["zip_path"]) as z:
        assert z.namelist() == ["settings.json"]


def test_a_missing_log_dir_still_gives_a_bundle(tmp_path):
    rig = Rig(tmp_path)
    rig.log_dir.rmdir()
    assert rig.export_ok()["files_included"] == 1


def test_non_utf8_bytes_in_a_log_do_not_break_the_export(rig):
    (rig.log_dir / "s20261025T100000-ab12.jsonl").write_bytes(line(event="ok").encode() + b"\n\xff\xfe broken\n")
    rows = zip_lines(rig.export_ok()["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert [r["event"] for r in rows] == ["ok"]


def test_sanitize_is_pure_and_keeps_unicode(rig):
    out = sanitize_log_line(line(text="xin chào", detail="tiếng Việt"), "text")
    assert json.loads(out)["text"] is None and json.loads(out)["detail"] == "tiếng Việt" and "\\u" not in out
    assert sanitize_log_line("   ", "text") is None


def test_no_token_or_machine_profile_in_the_bundle(rig):
    rig.write_log("s20261025T100000-ab12.jsonl", [line()])
    with zipfile.ZipFile(rig.export_ok()["zip_path"]) as z:
        names = z.namelist()
        text = b"".join(z.read(n) for n in names).decode("utf-8")
    assert "token" not in text.lower() and not any("profile" in n or "hardware" in n for n in names)


# ---- giới hạn ----

def test_logs_newest_first_until_the_size_limit_then_the_tail_of_the_last_one(tmp_path):
    rig = Rig(tmp_path, max_bundle_bytes=600)
    rows = [line(event=f"e{i:02d}") for i in range(10)]
    row_size = len(rows[0].encode()) + 1
    rig.write_log("old.jsonl", rows, mtime=1_000_000)
    rig.write_log("mid.jsonl", rows, mtime=2_000_000)
    rig.write_log("new.jsonl", rows[:1], mtime=3_000_000)
    with zipfile.ZipFile(rig.export_ok()["zip_path"]) as z:
        names = z.namelist()
        assert "logs/old.jsonl" not in names and "logs/new.jsonl" in names and "logs/mid.jsonl" in names
        mid = [json.loads(r)["event"] for r in z.read("logs/mid.jsonl").decode().splitlines()]
    budget_after_new = 600 - row_size
    expected_rows = budget_after_new // row_size
    assert 0 < expected_rows < 10
    assert mid == [f"e{i:02d}" for i in range(10 - expected_rows, 10)]  # phần CUỐI, nguyên dòng


def test_a_single_huge_log_is_cut_to_its_tail_at_a_line_boundary(tmp_path):
    rig = Rig(tmp_path, max_bundle_bytes=1000)
    rows = [line(event=f"e{i:03d}") for i in range(40)]
    rig.write_log("s20261025T100000-ab12.jsonl", rows)
    got = zip_lines(rig.export_ok()["zip_path"], "logs/s20261025T100000-ab12.jsonl")
    assert 0 < len(got) < 40 and [r["event"] for r in got] == [f"e{i:03d}" for i in range(40 - len(got), 40)]
    assert sum(len(r.encode()) + 1 for r in rows[-len(got):]) <= 1000


def test_the_size_limit_binds_even_when_a_line_straddles_the_cut(tmp_path):
    rig = Rig(tmp_path, max_bundle_bytes=300)
    rows = [line(event=f"e{i:03d}") for i in range(10)]
    rig.write_log("a.jsonl", rows)
    got = zip_lines(rig.export_ok()["zip_path"], "logs/a.jsonl")
    assert len(got) == 300 // (len(rows[0].encode()) + 1)


# ---- nơi lưu, tên, giữ gói ----

def test_bundles_are_written_in_exports_dir_with_the_pattern_name(tmp_path):
    rig = Rig(tmp_path, names=None)
    rig.router = rig.router.__class__(rig.config, rig.settings.get_settings_local, rig.events)  # tên thật theo đồng hồ
    path = rig.export_ok()["zip_path"]
    assert os.path.dirname(path) == str(rig.exports_dir)
    assert rig.config.name_re.fullmatch(os.path.basename(path))


def test_only_the_five_newest_bundles_are_kept_and_the_new_one_is_among_them(rig):
    paths = [rig.export_ok()["zip_path"] for _ in range(8)]
    kept = rig.bundles()
    assert len(kept) == 5
    assert kept == sorted(os.path.basename(p) for p in paths)[-5:]
    assert os.path.basename(paths[-1]) in kept


def test_pruning_never_touches_other_files_in_exports_dir(rig):
    rig.exports_dir.mkdir()
    (rig.exports_dir / "mine.zip").write_bytes(b"x")
    (rig.exports_dir / "diagnostics-notes.txt").write_bytes(b"x")
    for _ in range(7):
        rig.export_ok()
    assert (rig.exports_dir / "mine.zip").exists() and (rig.exports_dir / "diagnostics-notes.txt").exists()
    assert len([n for n in rig.bundles() if n.startswith("diagnostics-2")]) == 5


def test_the_new_bundle_is_kept_even_if_older_names_sort_after_it(tmp_path):
    rig = Rig(tmp_path, names=StepNames())
    rig.exports_dir.mkdir()
    for i in range(5):
        (rig.exports_dir / f"diagnostics-29991231T23595{i}-aaa{i}.zip").write_bytes(b"x")
    path = rig.export_ok()["zip_path"]
    assert os.path.basename(path) in rig.bundles() and len(rig.bundles()) == 5


# ---- target_path ----

@pytest.mark.parametrize("target", ["C:\\Users\\x\\out.zip", "/tmp/out.zip", "relative.zip", "..\\x.zip"])
def test_target_path_is_refused_in_web_mode(rig, target):
    label, body = rig.export(target)
    assert label == 400 and body["code"] == "ERR_VALIDATION" and body["details"] == "target_path is only accepted in desktop mode"
    assert not rig.exports_dir.exists() or rig.bundles() == []


def test_an_empty_target_path_is_a_shape_error(rig):
    label, body = rig.export("")
    assert label == 400 and body["code"] == "ERR_VALIDATION"


def test_target_path_in_web_mode_never_writes_outside_exports_dir(rig, tmp_path):
    outside = tmp_path / "outside.zip"
    assert rig.export(str(outside))[0] == 400
    assert not outside.exists()


def test_desktop_mode_writes_to_the_chosen_file_and_does_not_prune(tmp_path):
    rig = Rig(tmp_path, accept_target_path=True)
    target = tmp_path / "chosen.zip"
    bundle = rig.export_ok(str(target))
    assert bundle["zip_path"] == str(target) and zipfile.is_zipfile(target)
    assert not rig.exports_dir.exists()


def test_desktop_mode_refuses_a_relative_missing_folder_or_directory_target(tmp_path):
    rig = Rig(tmp_path, accept_target_path=True)
    assert rig.export("out.zip")[0] == 400
    assert rig.export(str(tmp_path / "no_such" / "out.zip"))[0] == 400
    assert rig.export(str(tmp_path))[0] == 400


# ---- hình dạng yêu cầu ----

@pytest.mark.parametrize("payload", [{}, {"target_path": None, "x": 1}, {"x": None}, None, [], "x", {"target_path": 5}, {"target_path": True}])
def test_bad_export_request_is_400(rig, payload):
    label, body = rig.router.export_bundle(payload)
    assert label == 400 and body["code"] == "ERR_VALIDATION" and set(body) == {"code", "message", "details"}


# ---- tải về ----

def test_download_returns_the_bundle_bytes(rig):
    bundle = rig.export_ok()
    name = os.path.basename(bundle["zip_path"])
    label, body = rig.router.download_bundle({"file_name": name})
    assert label == 200 and set(body) == {"file_name", "content"} and body["file_name"] == name
    assert body["content"] == open(bundle["zip_path"], "rb").read()


@pytest.mark.parametrize("name", [
    "..", "../mine.zip", "..\\mine.zip", "../diagnostics-20261025T100001-0001.zip", "..\\diagnostics-20261025T100001-0001.zip", "sub/diagnostics-20261025T100001-0001.zip",
    "C:\\diagnostics-20261025T100001-0001.zip", "/diagnostics-20261025T100001-0001.zip", "diagnostics-20261025T100001-0001.zip/..",
    "..%2fdiagnostics-20261025T100001-0001.zip", "diagnostics-20261025T100001-0001.zip\n", "diagnostics-20261025T100001-0001.zip\x00",
    "diagnostics-20261025T100001-0001.ZIP", "diagnostics-20261025T100001-000g.zip", "settings.json", "", "mine.zip",
    "diagnostics-2026102T100001-0001.zip", " diagnostics-20261025T100001-0001.zip",
])
def test_download_names_outside_the_pattern_are_400(rig, name):
    (rig.exports_dir.parent / "mine.zip").write_bytes(b"secret")
    label, body = rig.router.download_bundle({"file_name": name})
    assert label == 400 and body["code"] == "ERR_VALIDATION"


def test_download_of_a_well_formed_name_without_a_file_is_404(rig):
    label, body = rig.router.download_bundle({"file_name": "diagnostics-20261025T100001-0001.zip"})
    assert label == 404 and body["code"] == "ERR_NOT_FOUND" and set(body) == {"code", "message", "details"}


def test_a_directory_with_a_bundle_name_is_404_not_a_crash(rig):
    (rig.exports_dir).mkdir()
    (rig.exports_dir / "diagnostics-20261025T100001-0001.zip").mkdir()
    assert rig.router.download_bundle({"file_name": "diagnostics-20261025T100001-0001.zip"})[0] == 404


@pytest.mark.parametrize("payload", [{}, {"file_name": "x", "token": "t"}, {"file_name": 5}, {"file_name": None}, None])
def test_bad_bundle_ref_shape_is_400(rig, payload):
    assert rig.router.download_bundle(payload)[0] == 400


# ---- ghi nguyên tử và lỗi ----

def test_a_failure_while_writing_leaves_no_bundle_and_no_temp_file(rig):
    rig.write_log("s20261025T100000-ab12.jsonl", [line()])
    first = rig.export_ok()["zip_path"]
    before = rig.bundles()

    class Boom(Exception):
        pass

    def broken(*_args):
        raise Boom()

    service_logs = rig.router._service._logs
    service_logs.read_lines = broken
    label, body = rig.export()
    assert label == 500 and body["code"] == "ERR_INTERNAL" and body["details"] == "Boom"
    assert rig.bundles() == before and os.path.exists(first)
    assert [p.name for p in rig.exports_dir.iterdir() if p.name.endswith(".tmp")] == []
    assert not any(".tmp" in p.name for p in rig.exports_dir.iterdir())


def test_the_final_name_appears_only_after_the_zip_is_complete(rig, monkeypatch):
    seen = {}
    real_replace = os.replace

    def spy(src, dst):
        seen["zip_ok_before_replace"] = zipfile.is_zipfile(src)
        seen["dst_existed"] = os.path.exists(dst)
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", spy)
    rig.export_ok()
    assert seen == {"zip_ok_before_replace": True, "dst_existed": False}


def test_settings_unavailable_is_500_and_no_file_is_created(rig):
    rig.router = rig.router.__class__(rig.config, lambda: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None}), rig.events, names=StepNames())
    label, body = rig.export()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    assert not rig.exports_dir.exists() or rig.bundles() == []


def test_settings_with_extra_keys_keep_only_the_user_settings_keys(rig):
    full = rig.settings.get_settings_local()[1]
    rig.router = rig.router.__class__(rig.config, lambda: (200, {**full, "secret_extra": "boom"}), rig.events, names=StepNames())
    with zipfile.ZipFile(rig.export_ok()["zip_path"]) as z:
        assert set(json.loads(z.read("settings.json"))) == set(full)


def test_concurrent_exports_each_produce_a_whole_bundle(rig):
    import threading

    rig.write_log("s20261025T100000-ab12.jsonl", [line() for _ in range(50)])
    results = []
    threads = [threading.Thread(target=lambda: results.append(rig.export())) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert [label for label, _ in results] == [200] * 4
    assert len({body["zip_path"] for _, body in results}) == 4
    for _, body in results:
        assert zipfile.is_zipfile(body["zip_path"])


def test_event_is_a_helper_matching_the_contract_keys():
    from contract_types import object_keys

    assert list(event()) == object_keys("log_event")


def test_settings_json_in_the_bundle_has_the_13_keys_including_ui_theme(rig):
    rig.settings.save_settings({**rig.settings.get_settings_local()[1], "ui_theme": "dark"})
    with zipfile.ZipFile(rig.export_ok()["zip_path"]) as z:
        saved = json.loads(z.read("settings.json"))
    assert len(saved) == 13 and saved["ui_theme"] == "dark"
