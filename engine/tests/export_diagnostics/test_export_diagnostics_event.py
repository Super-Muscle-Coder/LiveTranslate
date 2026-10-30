"""E-009b A6: mỗi lần xuất thành công ghi một sự kiện machine.diagnostics_exported (count = files_included, detail = bytes=<size>)."""
from __future__ import annotations

import json

import pytest
from xd_support import FakeEvents, Rig, event


def _exported(rig):
    return [r for r in rig.events.records if r["event"] == "diagnostics_exported"]


def test_one_event_per_successful_export_with_count_and_bytes(tmp_path):
    rig = Rig(tmp_path)
    rig.write_log("a.jsonl", [json.dumps(event())])
    bundle = rig.export_ok()
    (record,) = _exported(rig)
    assert record == {"stage": "machine", "event": "diagnostics_exported", "count": bundle["files_included"],
                      "detail": f"bytes={bundle['size_bytes']}"}
    rig.export_ok()
    assert len(_exported(rig)) == 2


def test_the_event_names_no_file_and_no_path(tmp_path):
    rig = Rig(tmp_path)
    rig.write_log("a.jsonl", [json.dumps(event())])
    bundle = rig.export_ok()
    (record,) = _exported(rig)
    text = repr(record)
    assert bundle["zip_path"] not in text and ".zip" not in text and str(tmp_path) not in text and "a.jsonl" not in text
    assert set(record) == {"stage", "event", "count", "detail"}


def test_no_event_when_the_export_fails(tmp_path):
    rig = Rig(tmp_path)
    assert rig.export(target_path="/relative/not/accepted")[0] == 400
    assert _exported(rig) == []


def test_no_event_for_a_download(tmp_path):
    rig = Rig(tmp_path)
    rig.write_log("a.jsonl", [json.dumps(event())])
    bundle = rig.export_ok()
    before = len(_exported(rig))
    import os

    rig.router.download_bundle({"file_name": os.path.basename(bundle["zip_path"])})
    assert len(_exported(rig)) == before


def test_a_failing_event_log_does_not_break_the_export_and_warns_once(tmp_path, capsys):
    rig = Rig(tmp_path, event_log=FakeEvents(fail=True))
    rig.write_log("a.jsonl", [json.dumps(event())])
    first = rig.export_ok()
    second = rig.export_ok()
    assert first["files_included"] >= 1 and second["files_included"] >= 1
    err = capsys.readouterr().err
    assert err.count("event log failed") == 1
    assert "bundle exported" not in err, "dòng stderr thay thế của E-009 (D5) đã bỏ"
    assert rig.bundles() and len(rig.bundles()) == 2


@pytest.mark.parametrize("fail", [False, True])
def test_the_event_comes_after_the_zip_is_in_place(tmp_path, fail):
    seen = []

    class Spy(FakeEvents):
        def emit(self, stage, event, **fields):
            seen.append(sorted(p.name for p in rig.exports_dir.iterdir()))
            super().emit(stage, event, **fields)

    rig = Rig(tmp_path, event_log=Spy(fail=fail))
    rig.write_log("a.jsonl", [json.dumps(event())])
    rig.export_ok()
    assert seen and seen[0] == rig.bundles() and len(seen[0]) == 1
