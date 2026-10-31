# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P001b
# last_updated_at: 2026-10-31T14:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       unittest cho phần ghép của build_portable.py (P-001b): PATH tối thiểu cho PyInstaller (F5), tên zip không bao giờ trùng zip cũ
#       (F4), và main() từ chối --out nguy hiểm trước khi làm gì khác. Không chạy PyInstaller, không mạng.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import contextlib
import datetime as dt
import io
import os
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_guard as bg  # noqa: E402
import build_portable as bp  # noqa: E402


class MinimalPath(unittest.TestCase):
    def test_path_has_only_three_entries(self) -> None:
        old = dict(os.environ)
        os.environ["PATH"] = r"C:\Program Files\Microsoft Visual Studio\Insiders\VC\bin;C:\Users\x\bin"
        os.environ["PYTHONPATH"] = r"C:\leak"
        try:
            env = bp.minimal_env(Path(r"E:\b\venv\Scripts"))
        finally:
            os.environ.clear()
            os.environ.update(old)
        parts = env["PATH"].split(os.pathsep)
        root = os.environ.get("SystemRoot") or r"C:\Windows"
        self.assertEqual(parts, [str(Path(root) / "System32"), root, r"E:\b\venv\Scripts"])
        self.assertNotIn("PYTHONPATH", env)
        self.assertNotIn("Visual Studio", env["PATH"])


class ZipName(unittest.TestCase):
    def test_never_reuses_an_existing_zip(self) -> None:
        info = {"git_head": "a" * 40, "dirty_tree": True}
        now = dt.datetime(2026, 10, 31, 15, 0, 0)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            first = bp.unique_zip_path(out, info, now)
            first.write_bytes(b"one")
            second = bp.unique_zip_path(out, info, now)
            self.assertNotEqual(first, second)
            second.write_bytes(b"two")
            self.assertEqual(first.read_bytes(), b"one")
            self.assertIn("-dirty-", first.name)
            self.assertTrue(first.name.startswith("LiveTranslate-portable-aaaaaaa-dirty-20261031-150000"))


class HeadStaging(unittest.TestCase):
    def test_stage_from_head_excludes_tests_and_dev_files(self) -> None:
        import shutil
        bp.TOOLS["git"] = shutil.which("git") or "git"
        with tempfile.TemporaryDirectory() as d:
            n = bp.stage_from_head(Path(d))
            self.assertGreater(n, 50)
            self.assertTrue((Path(d) / "engine" / "main.py").is_file())
            self.assertTrue((Path(d) / "engine" / "requirements.txt").is_file())
            self.assertFalse((Path(d) / "engine" / "tests").exists())
            self.assertFalse((Path(d) / "engine" / "requirements-dev.txt").exists())

    def test_is_excluded(self) -> None:
        self.assertTrue(bp.is_excluded("engine/tests/x.py"))
        self.assertTrue(bp.is_excluded("engine/pytest.ini"))
        self.assertFalse(bp.is_excluded("engine/main.py"))


class MainRefusals(unittest.TestCase):
    def run_main(self, *argv: str) -> tuple[int | str | None, str]:
        err = io.StringIO()
        code = None
        with contextlib.redirect_stderr(err):
            try:
                code = bp.main(list(argv))
            except SystemExit as e:
                code = e.code
        return code, err.getvalue()

    def test_dangerous_out_is_refused_before_anything_is_touched(self) -> None:
        # resolve_tools là bước đầu tiên SAU kiểm --out: nếu kiểm bị gỡ, test dừng ở đây (đỏ) trước khi ghi tệp đánh dấu hay xóa gì.
        with unittest.mock.patch.object(bp, "resolve_tools", side_effect=RuntimeError("passed the --out check")):
            for bad in (Path(bp.REPO), Path(bp.REPO) / "x", Path(bp.REPO).parent, Path.home(), Path(Path.home().anchor)):
                code, err = self.run_main("--out", str(bad), "--clean")
                self.assertEqual(code, 1, bad)
                self.assertIn("refused --out", err)

    def test_dry_run_clean_lists_and_does_not_delete(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "b"
            bg.ensure_marker(out, bp.REPO)
            (out / "dist" / "x").mkdir(parents=True)
            (out / "a.zip").write_bytes(b"z")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = bp.main(["--out", str(out), "--dry-run-clean"])
            self.assertEqual(code, 0)
            self.assertIn("dist", buf.getvalue())
            self.assertNotIn("a.zip", buf.getvalue())
            self.assertTrue((out / "dist" / "x").is_dir())
            self.assertTrue((out / "a.zip").is_file())

    def test_dry_run_clean_does_not_create_the_folder(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "new"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bp.main(["--out", str(out), "--dry-run-clean"]), 0)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
