"""Test cho check_scope.py. Chạy: py -3.11 -m pytest .reviews\\tools -q"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import check_scope as cs  # noqa: E402

LANES = """
[repo]
ignore = ["**/.venv/**", "**/__pycache__/**"]
always_forbidden = ["README.md", "results/**"]
orchestrator_zone = [".plans/**", ".contracts/**"]
[lanes.A]
title = "A"
allow = ["engine/workflows/a/**", "engine/main.py"]
[lanes.B]
title = "B"
allow = ["engine/workflows/b/**", "engine/requirements.txt"]
"""


@pytest.fixture
def repo(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".plans").mkdir()
    (tmp_path / ".plans" / "lanes.toml").write_text(LANES, encoding="utf-8")
    for p in ("engine/main.py", "engine/requirements.txt", "engine/workflows/a/x.py",
              "engine/workflows/b/y.py", "README.md", "results/r.jsonl", "engine/.venv/lib/z.py"):
        f = tmp_path / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("v0", encoding="utf-8")
    return tmp_path


def run(repo, *args):
    return cs.main(["--root", str(repo), *args])


def test_glob_basics():
    assert cs.glob_to_regex("a/**").match("a/b/c.py")
    assert cs.glob_to_regex("a/**/c.py").match("a/c.py")
    assert cs.glob_to_regex("a/**/c.py").match("a/x/y/c.py")
    assert cs.glob_to_regex("a/*.py").match("a/b.py")
    assert not cs.glob_to_regex("a/*.py").match("a/b/c.py")
    assert cs.glob_to_regex("tests/test_x*.py").match("tests/test_xyz.py")
    assert not cs.glob_to_regex("engine/main.py").match("engine/main_py")


def test_clean_after_snapshot(repo, capsys):
    assert run(repo, "snapshot") == 0
    assert run(repo, "check") == 0


def test_changes_inside_lanes_ok(repo, capsys):
    run(repo, "snapshot")
    (repo / "engine/workflows/a/new.py").write_text("n", encoding="utf-8")
    (repo / "engine/requirements.txt").write_text("v1", encoding="utf-8")
    capsys.readouterr()
    assert run(repo, "check") == 0
    first = json.loads(capsys.readouterr().out.splitlines()[0])
    assert first["per_lane"] == {"A": 1, "B": 1}


def test_outside_lane_is_violation(repo, capsys):
    run(repo, "snapshot")
    (repo / "engine/workflows/c").mkdir()
    (repo / "engine/workflows/c/z.py").write_text("n", encoding="utf-8")
    capsys.readouterr()
    assert run(repo, "check") == 1
    assert "engine/workflows/c/z.py" in json.loads(capsys.readouterr().out.splitlines()[0])["outside_lanes"]


def test_forbidden_even_if_nobody_owns(repo, capsys):
    run(repo, "snapshot")
    (repo / "README.md").write_text("edited", encoding="utf-8")
    (repo / "results/r.jsonl").unlink()
    capsys.readouterr()
    assert run(repo, "check") == 1
    out = json.loads(capsys.readouterr().out.splitlines()[0])
    assert set(out["forbidden"]) == {"README.md", "results/r.jsonl"}


def test_cross_lane_write_is_detected_by_path_not_by_who(repo, capsys):
    """Làn B sửa main.py (của A): không phân biệt được người ghi, nhưng đường dẫn tách làn
    nên đủ để A chịu trách nhiệm; kiểm tra: tệp được tính cho A, và 'paths --lane B' không chứa nó."""
    run(repo, "snapshot")
    (repo / "engine/main.py").write_text("v1", encoding="utf-8")
    capsys.readouterr()
    run(repo, "paths", "--lane", "B")
    assert capsys.readouterr().out.strip() == ""
    run(repo, "paths", "--lane", "A")
    assert capsys.readouterr().out.split() == ["engine/main.py"]


def test_orchestrator_zone_reported_not_violation(repo, capsys):
    run(repo, "snapshot")
    (repo / ".plans/roadmap.md").write_text("n", encoding="utf-8")
    capsys.readouterr()
    assert run(repo, "check") == 0
    assert ".plans/roadmap.md" in json.loads(capsys.readouterr().out.splitlines()[0])["orchestrator_zone"]


def test_ignored_dirs_not_seen(repo, capsys):
    run(repo, "snapshot")
    (repo / "engine/.venv/lib/z.py").write_text("changed", encoding="utf-8")
    (repo / "engine/workflows/a/__pycache__").mkdir()
    (repo / "engine/workflows/a/__pycache__/q.pyc").write_text("x", encoding="utf-8")
    assert run(repo, "check") == 0


def test_deleted_tracked_in_lane_and_not_in_paths(repo, capsys):
    run(repo, "snapshot")
    (repo / "engine/workflows/b/y.py").unlink()
    capsys.readouterr()
    assert run(repo, "check") == 0
    assert json.loads(capsys.readouterr().out.splitlines()[0])["per_lane"]["B"] == 1
    run(repo, "paths", "--lane", "B")
    assert capsys.readouterr().out.strip() == ""


def test_ambiguous_config_detected(repo, capsys):
    (repo / ".plans/lanes.toml").write_text(LANES + '\n[lanes.C]\ntitle="C"\nallow=["engine/main.py"]\n', encoding="utf-8")
    assert run(repo, "lint") == 1
    run(repo, "snapshot")
    (repo / "engine/main.py").write_text("v1", encoding="utf-8")
    capsys.readouterr()
    assert run(repo, "check") == 1
    out = json.loads(capsys.readouterr().out.splitlines()[0])
    assert out["ambiguous"] == [{"path": "engine/main.py", "lanes": ["A", "C"]}]
    assert out["outside_lanes"] == []


def test_no_baseline_is_error(repo):
    assert run(repo, "check") == 2


def test_real_lanes_file_has_no_overlap():
    """lanes.toml thật của kho: không có hai làn trùng mẫu, mọi làn có allow."""
    real = Path(__file__).resolve().parents[2] / ".plans" / "lanes.toml"
    if not real.is_file():
        pytest.skip("không chạy trong kho")
    import tomllib
    data = tomllib.loads(real.read_text(encoding="utf-8"))
    cfg = cs.Config(real.parents[1], data)
    seen = {}
    for lid, s in cfg.lanes.items():
        assert s["allow_patterns"], lid
        for pat in s["allow_patterns"]:
            assert seen.setdefault(pat, lid) == lid, f"{pat} trùng giữa các làn"
