"""S-027 tests: the explicit opt-in for the one-time test sets (fake ids and fake data only; no real test set is opened)."""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import data_prep as DP  # noqa: E402
import s027_run as S  # noqa: E402

TEST_IDS = ["v5test-vi-longform-v3", "v5test-en-longform-v3", "v5test-ru-longform-v3"]


@pytest.mark.parametrize("val", [None, "", "0", "true", "yes", "2"])
@pytest.mark.parametrize("bad", TEST_IDS)
def test_test_sets_stay_blocked_without_the_exact_opt_in(monkeypatch, val, bad):
    monkeypatch.delenv(DP.ALLOW_TEST_ENV, raising=False)
    if val is not None:
        monkeypatch.setenv(DP.ALLOW_TEST_ENV, val)
    with pytest.raises(ValueError):
        DP.assert_dev_only(bad)


@pytest.mark.parametrize("ok", TEST_IDS)
def test_opt_in_opens_test_sets(monkeypatch, ok):
    monkeypatch.setenv(DP.ALLOW_TEST_ENV, "1")
    DP.assert_dev_only(ok)


@pytest.mark.parametrize("bad", ["v5test-vi-longform", "v5test-vi-longform-v2", "../v5test-vi-longform-v3",
                                 "v5test-vi-longform-v3/../x", "v3test-t5", "ds-clean", "v5dev-vi-longform", "v5test-"])
def test_opt_in_does_not_open_anything_else(monkeypatch, bad):
    monkeypatch.setenv(DP.ALLOW_TEST_ENV, "1")
    with pytest.raises(ValueError):
        DP.assert_dev_only(bad)


def test_dev_sets_pass_with_and_without_the_opt_in(monkeypatch):
    monkeypatch.delenv(DP.ALLOW_TEST_ENV, raising=False)
    DP.assert_dev_only("v5dev-vi-longform-v3")
    monkeypatch.setenv(DP.ALLOW_TEST_ENV, "1")
    DP.assert_dev_only("v5dev-vi-longform-v3")


def test_bite_a_guard_that_ignores_the_flag_is_detected(monkeypatch):
    """Mutant: a test pattern that is always live would pass without the flag; the blocked-without-flag tests above would then fail."""
    monkeypatch.delenv(DP.ALLOW_TEST_ENV, raising=False)
    with pytest.raises(ValueError):
        DP.assert_dev_only(TEST_IDS[0])
    monkeypatch.setattr(DP, "DEV_ID_RE", re.compile(DP.DEV_ID_RE.pattern.replace("v5dev", "v5(?:dev|test)")))
    DP.assert_dev_only(TEST_IDS[0])      # the mutant accepts it; the real guard does not


def fake_entry(tmp_path, name, *, ended="source_ended", err=None, dropped=0, clips=40, source_ended=True, v2=1):
    sess = {"ended_reason": ended, "error_code": err, "chunks_dropped": dropped}
    runs = tmp_path / f"{name}.json"
    runs.write_text(json.dumps([{"session": sess, "clip_offsets": [{}] * clips}]), encoding="utf-8")
    ev = [{"event": "forced_cut", "stream_ms": 1000, "detail": None}]
    ev += [{"event": "sentence_committed", "stream_ms": 1100, "detail": "reason=pause"}] * v2
    if source_ended:
        ev.append({"event": "source_ended", "stream_ms": 9000, "detail": None})
    log = tmp_path / f"{name}.jsonl"
    log.write_text("\n".join(json.dumps(e) for e in ev), encoding="utf-8")
    return {"paths": {"runs_json": str(runs), "log_events": str(log), "run_dir": str(tmp_path)}}


def test_check_run_accepts_a_clean_fake_run(tmp_path):
    r = S.check_run("x", fake_entry(tmp_path, "ok"))
    assert r["clean"] and r["pause_within_200ms_stream"] == 1 and r["forced_cut_n"] == 1


@pytest.mark.parametrize("kw", [{"ended": "error"}, {"err": "E1"}, {"dropped": 1}, {"clips": 39}, {"source_ended": False}])
def test_check_run_rejects_each_missing_condition(tmp_path, kw):
    assert not S.check_run("x", fake_entry(tmp_path, "bad", **kw))["clean"]


def test_check_requires_a_v2_commit_in_en_on(tmp_path):
    b = {f"{lg}_{f}": fake_entry(tmp_path, f"{lg}{f}", v2=1) for lg in S.LANGS3 for f in ("off", "on")}
    assert S.run_check(b)["ok"]
    b["en_on"] = fake_entry(tmp_path, "en_on_none", v2=0)
    res = S.run_check(b)
    assert res["all_clean"] and not res["en_on_has_v2_commit"] and not res["ok"]


def test_build_index_uses_the_b020_paths(tmp_path):
    b = {f"{lg}_{f}": fake_entry(tmp_path, f"{lg}{f}") for lg in S.LANGS3 for f in ("off", "on")}
    idx = S.build_index(b)
    assert set(idx) == set(S.LANGS3)
    assert idx["en"]["flag_on_log"] == b["en_on"]["paths"]["log_events"] and idx["ru"]["flag_off_runs_json"] == b["ru_off"]["paths"]["runs_json"]


def test_write_new_never_overwrites(tmp_path):
    p = tmp_path / "x.json"
    S.write_new(p, {"a": 1})
    with pytest.raises(AssertionError):
        S.write_new(p, {"a": 2})
