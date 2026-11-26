"""S-029 tests: the v5chk- prefix passes the guard; one-time sets stay blocked without the flag (fake ids only)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_prep as DP  # noqa: E402


@pytest.mark.parametrize("ok", ["v5chk-de-longform-v3", "v5chk-xx-longform-v3"])
def test_chk_sets_pass_without_flag(monkeypatch, ok):
    monkeypatch.delenv(DP.ALLOW_TEST_ENV, raising=False)
    DP.assert_dev_only(ok)


def test_one_time_sets_still_blocked_without_flag(monkeypatch):
    monkeypatch.delenv(DP.ALLOW_TEST_ENV, raising=False)
    with pytest.raises(ValueError):
        DP.assert_dev_only("v5test-de-longform-v3")


@pytest.mark.parametrize("bad", ["v5chk-de-longform", "v5chk-de-longform-v2", "../v5chk-de-longform-v3", "v5chk-", "x-v5chk-de-longform-v3"])
def test_chk_pattern_is_strict(bad):
    with pytest.raises(ValueError):
        DP.assert_dev_only(bad)
