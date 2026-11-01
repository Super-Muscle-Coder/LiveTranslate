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
#       unittest cho build_guard.py và các hàm thuần của build_portable.py (P-001b Việc 5). Dùng thư mục tạm thật, không động tới kho.
#       Chạy: py -3.11 -m unittest discover packaging\tests. Tệp mẫu tests\fixtures\collect_sample.toc là trích NGUYÊN VĂN (một phần
#       các mục) từ COLLECT-00.toc của lần dựng thật P-001a bằng PyInstaller 6.22.3. Mỗi điều kiện từ chối ở Việc 1.1 và quy tắc nguồn
#       DLL ở Việc 3.3 có một test riêng để phép cắn (gỡ kiểm) làm đúng test đó đỏ.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build_guard as bg  # noqa: E402

FIXTURE = HERE / "fixtures" / "collect_sample.toc"
SYS32 = Path(r"C:\Windows\System32")
PYBASE = Path(r"C:\Users\A\AppData\Local\Programs\Python\Python311")


class TempCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="lt p001b ")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(os.path.realpath(self._tmp.name))
        self.repo = self.base / "repo"
        self.home = self.base / "users" / "me"
        (self.repo / ".git").mkdir(parents=True)
        self.home.mkdir(parents=True)

    def check(self, out: Path) -> Path:
        return bg.check_out_dir(out, self.repo, self.home)

    def make_root(self, name: str = "build") -> Path:
        root = self.base / name
        bg.ensure_marker(root, self.repo)
        return root


class OutDirRefusals(TempCase):
    def test_accepts_new_folder(self) -> None:
        self.assertEqual(self.check(self.base / "new"), self.base / "new")

    def test_accepts_empty_existing_folder(self) -> None:
        (self.base / "empty").mkdir()
        self.check(self.base / "empty")

    def test_accepts_nonempty_with_marker(self) -> None:
        root = self.make_root()
        (root / "x.zip").write_bytes(b"z")
        self.check(root)

    def test_refuses_drive_root(self) -> None:
        with self.assertRaisesRegex(bg.BuildRootError, "drive root"):
            self.check(Path(self.base.anchor))

    def test_refuses_home(self) -> None:
        with self.assertRaisesRegex(bg.BuildRootError, "user profile"):
            self.check(self.home)

    def test_refuses_parent_of_home(self) -> None:
        with self.assertRaisesRegex(bg.BuildRootError, "user profile"):
            self.check(self.home.parent)

    def test_refuses_repo(self) -> None:
        shutil.rmtree(self.repo / ".git")  # để chỉ điều kiện "là kho" phát hiện, không phải điều kiện .git
        with self.assertRaisesRegex(bg.BuildRootError, "is the repository"):
            self.check(self.repo)

    def test_refuses_inside_repo(self) -> None:
        with self.assertRaisesRegex(bg.BuildRootError, "inside the repository"):
            self.check(self.repo / "out")

    def test_refuses_parent_of_repo(self) -> None:
        nested = self.base / "wrap"
        repo = nested / "repo"
        repo.mkdir(parents=True)
        with self.assertRaisesRegex(bg.BuildRootError, "parent of the repository"):
            bg.check_out_dir(nested, repo, self.home)

    def test_refuses_folder_containing_git(self) -> None:
        other = self.base / "other"
        (other / ".git").mkdir(parents=True)
        with self.assertRaisesRegex(bg.BuildRootError, r"\.git"):
            self.check(other)

    def test_refuses_nonempty_without_marker(self) -> None:
        d = self.base / "photos"
        d.mkdir()
        (d / "a.jpg").write_bytes(b"x")
        with self.assertRaisesRegex(bg.BuildRootError, "no valid"):
            self.check(d)

    def test_refuses_nonempty_with_forged_marker(self) -> None:
        d = self.base / "forged"
        d.mkdir()
        (d / "a.jpg").write_bytes(b"x")
        (d / bg.MARKER_NAME).write_text("not json", encoding="utf-8")
        with self.assertRaisesRegex(bg.BuildRootError, "no valid"):
            self.check(d)
        (d / bg.MARKER_NAME).write_text(json.dumps({"tool": "something else"}), encoding="utf-8")
        with self.assertRaisesRegex(bg.BuildRootError, "no valid"):
            self.check(d)

    def test_refuses_a_file(self) -> None:
        f = self.base / "afile"
        f.write_text("x", encoding="utf-8")
        with self.assertRaisesRegex(bg.BuildRootError, "not a directory"):
            self.check(f)

    def test_dotdot_is_resolved(self) -> None:
        with self.assertRaisesRegex(bg.BuildRootError, "inside the repository"):
            self.check(self.base / "x" / ".." / "repo" / "out")

    def test_marker_is_written_once(self) -> None:
        root = self.make_root()
        data = json.loads((root / bg.MARKER_NAME).read_text(encoding="utf-8"))
        self.assertEqual(data["tool"], bg.MARKER_TOOL)
        data["note"] = "written by an earlier run"
        (root / bg.MARKER_NAME).write_text(json.dumps(data), encoding="utf-8")
        bg.ensure_marker(root, self.repo)
        self.assertEqual(json.loads((root / bg.MARKER_NAME).read_text(encoding="utf-8"))["note"], "written by an earlier run")


class SafeRemove(TempCase):
    def setUp(self) -> None:
        super().setUp()
        self.out = self.make_root()
        for name in bg.CLEAN_DIRS:
            (self.out / name / "sub").mkdir(parents=True)
            (self.out / name / "sub" / "f.txt").write_text("x", encoding="utf-8")
        self.keep = {
            "LiveTranslate-portable-abc-20261031-100000.zip": b"zip",
            "LiveTranslate-portable-abc-20261031-100000.zip.BUILD_INFO.json": b"{}",
            "index.jsonl": b'{"a":1}\n',
            "BUILD_INFO.json": b"{}",
        }
        for n, b in self.keep.items():
            (self.out / n).write_bytes(b)

    def assert_kept(self) -> None:
        for n, b in self.keep.items():
            self.assertEqual((self.out / n).read_bytes(), b, n)
        self.assertTrue((self.out / bg.MARKER_NAME).is_file())

    def test_removes_known_subfolder(self) -> None:
        self.assertTrue(bg.safe_remove(self.out / "work", self.out))
        self.assertFalse((self.out / "work").exists())
        self.assertTrue((self.out / "dist").exists())

    def test_removes_nested_path_under_known_folder(self) -> None:
        self.assertTrue(bg.safe_remove(self.out / "run" / "sub", self.out))
        self.assertTrue((self.out / "run").exists())

    def test_missing_target_is_not_an_error(self) -> None:
        self.assertFalse(bg.safe_remove(self.out / "dist" / "nope", self.out))

    def test_refuses_zip_and_index_and_marker(self) -> None:
        for n in (*self.keep, bg.MARKER_NAME):
            with self.assertRaises(bg.UnsafeRemoval, msg=n):
                bg.safe_remove(self.out / n, self.out)
        self.assert_kept()

    def test_refuses_unknown_subfolder(self) -> None:
        (self.out / "precious").mkdir()
        with self.assertRaisesRegex(bg.UnsafeRemoval, "not one of the folders"):
            bg.safe_remove(self.out / "precious", self.out)
        self.assertTrue((self.out / "precious").exists())

    def test_refuses_the_build_folder_itself(self) -> None:
        with self.assertRaises(bg.UnsafeRemoval):
            bg.safe_remove(self.out, self.out)
        self.assertTrue(self.out.exists())

    def test_refuses_outside_path(self) -> None:
        outside = self.base / "outside" / "dist"
        outside.mkdir(parents=True)
        with self.assertRaisesRegex(bg.UnsafeRemoval, "not inside"):
            bg.safe_remove(outside, self.out)
        self.assertTrue(outside.exists())

    def test_refuses_sibling_with_same_prefix(self) -> None:
        sibling = self.base / "build2" / "dist"
        sibling.mkdir(parents=True)
        with self.assertRaisesRegex(bg.UnsafeRemoval, "not inside"):
            bg.safe_remove(sibling, self.out)
        self.assertTrue(sibling.exists())

    def test_refuses_dotdot_escape(self) -> None:
        outside = self.base / "outside" / "dist"
        outside.mkdir(parents=True)
        with self.assertRaises(bg.UnsafeRemoval):
            bg.safe_remove(self.out / "dist" / ".." / ".." / "outside" / "dist", self.out)
        self.assertTrue(outside.exists())

    def test_refuses_when_build_folder_has_no_marker(self) -> None:
        (self.out / bg.MARKER_NAME).unlink()
        with self.assertRaisesRegex(bg.UnsafeRemoval, "no valid"):
            bg.safe_remove(self.out / "dist", self.out)
        self.assertTrue((self.out / "dist").exists())

    def test_refuses_junction_to_outside(self) -> None:
        target = self.base / "outside_target"
        target.mkdir()
        (target / "keep.txt").write_text("k", encoding="utf-8")
        link = self.out / "dist" / "link"
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True)
        if r.returncode != 0:
            self.skipTest(f"cannot create a junction here: {r.stderr or r.stdout}")
        with self.assertRaises(bg.UnsafeRemoval):
            bg.safe_remove(link / "keep.txt", self.out)
        with self.assertRaises(bg.UnsafeRemoval):
            bg.safe_remove(link, self.out)
        self.assertEqual((target / "keep.txt").read_text(encoding="utf-8"), "k")
        os.rmdir(link)  # tháo junction trước khi thư mục tạm bị dọn

    def test_refuses_junction_to_another_folder_inside_out(self) -> None:
        # đích của junction nằm TRONG --out và là thư mục hợp lệ: chỉ kiểm "đi qua liên kết" mới chặn được
        link = self.out / "dist" / "link"
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.out / "work")], capture_output=True, text=True)
        if r.returncode != 0:
            self.skipTest(f"cannot create a junction here: {r.stderr or r.stdout}")
        try:
            with self.assertRaisesRegex(bg.UnsafeRemoval, "link/junction"):
                bg.safe_remove(link, self.out)
            self.assertTrue((self.out / "work" / "sub" / "f.txt").is_file())
        finally:
            os.rmdir(link)

    def test_clean_removes_only_known_folders(self) -> None:
        removed = bg.clean(self.out)
        self.assertEqual(sorted(p.name for p in removed), sorted(bg.CLEAN_DIRS))
        for n in bg.CLEAN_DIRS:
            self.assertFalse((self.out / n).exists(), n)
        self.assert_kept()

    def test_dry_run_deletes_nothing(self) -> None:
        listed = bg.clean(self.out, dry_run=True)
        self.assertEqual(len(listed), len(bg.CLEAN_DIRS))
        for n in bg.CLEAN_DIRS:
            self.assertTrue((self.out / n / "sub" / "f.txt").is_file(), n)
        self.assert_kept()


class IndexFile(TempCase):
    def test_append_only_keeps_old_bytes(self) -> None:
        out = self.make_root()
        bg.append_index(out, {"zip": "a.zip", "n": 1})
        first = (out / bg.INDEX_NAME).read_bytes()
        bg.append_index(out, {"zip": "b.zip", "n": 2})
        second = (out / bg.INDEX_NAME).read_bytes()
        self.assertTrue(second.startswith(first))
        self.assertEqual(len(second.splitlines()), 2)
        recs, bad = bg.read_index(out)
        self.assertEqual([r["zip"] for r in recs], ["a.zip", "b.zip"])
        self.assertEqual(bad, [])

    def test_survives_missing_trailing_newline_without_touching_old_line(self) -> None:
        out = self.make_root()
        (out / bg.INDEX_NAME).write_bytes(b'{"zip":"old.zip"}')
        bg.append_index(out, {"zip": "new.zip"})
        data = (out / bg.INDEX_NAME).read_bytes()
        self.assertTrue(data.startswith(b'{"zip":"old.zip"}'))
        recs, bad = bg.read_index(out)
        self.assertEqual([r["zip"] for r in recs], ["old.zip", "new.zip"])

    def test_bad_lines_are_reported_not_fatal(self) -> None:
        out = self.make_root()
        (out / bg.INDEX_NAME).write_bytes(b'{"zip":"a"}\nnot json\n[1]\n\n{"zip":"b"}\n')
        recs, bad = bg.read_index(out)
        self.assertEqual([r["zip"] for r in recs], ["a", "b"])
        self.assertEqual(bad, [2, 3])

    def test_missing_index_is_empty(self) -> None:
        self.assertEqual(bg.read_index(self.make_root()), ([], []))


class VcProvenance(unittest.TestCase):
    def setUp(self) -> None:
        self.entries = bg.parse_collect_toc(FIXTURE.read_text(encoding="utf-8"))
        self.allowed = bg.allowed_vc_dirs(r"C:\Windows", PYBASE)

    def test_parses_real_toc_sample(self) -> None:
        names = [e[0] for e in self.entries]
        self.assertIn("MSVCP140.dll", names)
        self.assertIn("engine.exe", names)
        self.assertTrue(all(len(e) == 3 for e in self.entries))

    def test_real_sample_passes(self) -> None:
        recs, problems = bg.check_vc_provenance(
            ["_internal/MSVCP140.dll", "_internal/VCRUNTIME140.dll", "_internal/VCRUNTIME140_1.dll"], self.entries, self.allowed)
        self.assertEqual(problems, [])
        self.assertEqual(len(recs), 3)
        self.assertTrue(all(r["allowed"] for r in recs))
        self.assertEqual(recs[0]["source"], r"C:\Windows\System32\MSVCP140.dll")

    def test_matching_is_case_insensitive(self) -> None:
        _, problems = bg.check_vc_provenance(["_internal/msvcp140.dll"], self.entries, self.allowed)
        self.assertEqual(problems, [])

    def entries_with(self, source: str) -> list:
        return [("MSVCP140.dll", source, "BINARY")]

    def test_visual_studio_insiders_is_refused(self) -> None:
        src = r"C:\Program Files\Microsoft Visual Studio\18\Insiders\VC\Redist\MSVC\14.50\x64\Microsoft.VC145.CRT\msvcp140.dll"
        _, problems = bg.check_vc_provenance(["_internal/MSVCP140.dll"], self.entries_with(src), self.allowed)
        self.assertEqual(len(problems), 1)
        self.assertIn("Visual Studio", problems[0])

    def test_other_path_is_refused(self) -> None:
        for src in (r"D:\tools\bin\MSVCP140.dll", r"C:\Windows\SysWOW64\MSVCP140.dll", r"C:\Windows\MSVCP140.dll"):
            _, problems = bg.check_vc_provenance(["_internal/MSVCP140.dll"], self.entries_with(src), self.allowed)
            self.assertEqual(len(problems), 1, src)

    def test_lookalike_folder_is_refused(self) -> None:
        for src in (r"C:\Windows\System32x\MSVCP140.dll", r"C:\Windows\System32\drivers\MSVCP140.dll",
                    str(PYBASE) + r"x\VCRUNTIME140.dll"):
            _, problems = bg.check_vc_provenance(["_internal/MSVCP140.dll"], self.entries_with(src), self.allowed)
            self.assertEqual(len(problems), 1, src)

    def test_dotdot_trick_is_refused(self) -> None:
        src = r"C:\Windows\System32\..\..\Program Files\VS\MSVCP140.dll"
        _, problems = bg.check_vc_provenance(["_internal/MSVCP140.dll"], self.entries_with(src), self.allowed)
        self.assertEqual(len(problems), 1)

    def test_python_dlls_folder_is_allowed(self) -> None:
        for src in (str(PYBASE / "VCRUNTIME140.dll"), str(PYBASE / "DLLs" / "VCRUNTIME140.dll")):
            _, problems = bg.check_vc_provenance(["_internal/MSVCP140.dll"], self.entries_with(src), self.allowed)
            self.assertEqual(problems, [], src)

    def test_unknown_source_is_refused_not_guessed(self) -> None:
        _, problems = bg.check_vc_provenance(["_internal/concrt140.dll"], self.entries, self.allowed)
        self.assertEqual(len(problems), 1)
        self.assertIn("not found in COLLECT-00.toc", problems[0])

    def test_vc_name_detection(self) -> None:
        for n in ("msvcp140.dll", "MSVCP140_1.dll", "vcruntime140_1.dll", "concrt140.dll", "vcomp140.dll"):
            self.assertTrue(bg.is_vc_dll(n), n)
        for n in ("python311.dll", "msvcrt.dll", "onnxruntime.dll", "msvcp140.pyd"):
            self.assertFalse(bg.is_vc_dll(n), n)

    def test_bad_toc_is_an_error(self) -> None:
        for text in ("not python (", "5", "([('a', 'b')],)", "([('a', 'b', 3)],)"):
            with self.assertRaises(ValueError, msg=text):
                bg.parse_collect_toc(text)


def _rec(name: str, folder: str, version: str | None) -> dict:
    return {"name": name, "path": f"_internal/{name}", "source": folder + "\\" + name, "file_version": version}


class VcConsistency(unittest.TestCase):
    SYS = r"C:\Windows\System32"
    V52 = "14.52.35719.0 built by: cloudtest"
    V38 = "14.38.33135.0 built by: vcwrkspc"

    def test_uniform_set_passes(self) -> None:
        recs = [_rec(n, self.SYS, self.V52) for n in ("MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll")]
        self.assertEqual(bg.check_vc_consistency(recs), [])

    def test_mixed_folders_same_version_is_refused(self) -> None:
        recs = [_rec("MSVCP140.dll", self.SYS, self.V52), _rec("VCRUNTIME140.dll", str(PYBASE), self.V52)]
        problems = bg.check_vc_consistency(recs)
        self.assertEqual(len(problems), 1)
        self.assertIn("different folders", problems[0])

    def test_mixed_versions_same_folder_is_refused(self) -> None:
        recs = [_rec("MSVCP140.dll", self.SYS, self.V52), _rec("VCRUNTIME140.dll", self.SYS, self.V38)]
        problems = bg.check_vc_consistency(recs)
        self.assertEqual(len(problems), 1)
        self.assertIn("different file versions", problems[0])

    def test_audit_case_both_rules_fire(self) -> None:
        recs = [_rec("MSVCP140.dll", self.SYS, self.V52), _rec("VCRUNTIME140.dll", str(PYBASE), self.V38),
                _rec("VCRUNTIME140_1.dll", str(PYBASE), self.V38)]
        self.assertEqual(len(bg.check_vc_consistency(recs)), 2)

    def test_same_numbers_different_build_tail_is_one_version(self) -> None:
        recs = [_rec("MSVCP140.dll", self.SYS, "14.52.35719.0 built by: a"), _rec("VCRUNTIME140.dll", self.SYS, "14.52.35719.0 built by: b")]
        self.assertEqual(bg.check_vc_consistency(recs), [])

    def test_unknown_version_or_source_is_refused_not_guessed(self) -> None:
        self.assertTrue(bg.check_vc_consistency([_rec("MSVCP140.dll", self.SYS, None)]))
        self.assertTrue(bg.check_vc_consistency([_rec("MSVCP140.dll", self.SYS, "garbage")]))
        self.assertTrue(bg.check_vc_consistency([{"name": "a", "path": "a", "source": None, "file_version": self.V52}]))

    def test_empty_is_refused(self) -> None:
        self.assertTrue(bg.check_vc_consistency([]))

    def test_version_ordering_is_numeric_not_text(self) -> None:
        self.assertGreater(bg.version_key("14.100.1.0"), bg.version_key("14.52.35719.0"))
        self.assertEqual(bg.version_key(None), ())


class ChooseVcFolder(unittest.TestCase):
    NEEDED = ["MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll"]

    def full(self, v: str) -> dict:
        return {n.lower(): v for n in self.NEEDED}

    def test_picks_newest_complete_uniform_folder(self) -> None:
        c = {"A": self.full("14.38.1.0"), "B": self.full("14.52.1.0")}
        self.assertEqual(bg.choose_vc_folder(self.NEEDED, c), "B")

    def test_folder_missing_a_dll_is_skipped_even_if_newer(self) -> None:
        partial = self.full("14.60.1.0")
        del partial["vcruntime140_1.dll"]
        self.assertEqual(bg.choose_vc_folder(self.NEEDED, {"A": self.full("14.38.1.0"), "B": partial}), "A")

    def test_folder_with_mixed_versions_is_skipped(self) -> None:
        mixed = self.full("14.60.1.0")
        mixed["vcruntime140.dll"] = "14.38.1.0"
        self.assertIsNone(bg.choose_vc_folder(self.NEEDED, {"A": mixed}))

    def test_unknown_version_folder_is_skipped(self) -> None:
        self.assertIsNone(bg.choose_vc_folder(self.NEEDED, {"A": self.full("")}))

    def test_none_when_no_candidates(self) -> None:
        self.assertIsNone(bg.choose_vc_folder(self.NEEDED, {}))

    def test_extra_dlls_in_folder_do_not_matter(self) -> None:
        have = self.full("14.52.1.0")
        have["concrt140.dll"] = "9.9.9.9"
        self.assertEqual(bg.choose_vc_folder(self.NEEDED, {"A": have}), "A")


class NodeModules(TempCase):
    def write(self, lock: dict, hidden: dict | None) -> Path:
        ui = self.base / "ui"
        (ui / "node_modules").mkdir(parents=True, exist_ok=True)
        (ui / "package-lock.json").write_text(json.dumps({"packages": lock}), encoding="utf-8")
        if hidden is not None:
            (ui / "node_modules" / ".package-lock.json").write_text(json.dumps({"packages": hidden}), encoding="utf-8")
        return ui

    def test_matching(self) -> None:
        pk = {"": {}, "node_modules/a": {"version": "1.0.0"}, "node_modules/win": {"version": "1", "optional": True, "os": ["win32"]}}
        ui = self.write(pk, {"node_modules/a": {"version": "1.0.0"}})
        self.assertTrue(bg.node_modules_matches_lock(ui)[0])

    def test_version_differs(self) -> None:
        ui = self.write({"": {}, "node_modules/a": {"version": "1.0.0"}}, {"node_modules/a": {"version": "1.0.1"}})
        self.assertFalse(bg.node_modules_matches_lock(ui)[0])

    def test_package_not_installed(self) -> None:
        ui = self.write({"": {}, "node_modules/a": {"version": "1.0.0"}, "node_modules/b": {"version": "2.0.0"}}, {"node_modules/a": {"version": "1.0.0"}})
        ok, why = bg.node_modules_matches_lock(ui)
        self.assertFalse(ok)
        self.assertIn("node_modules/b", why)

    def test_no_node_modules(self) -> None:
        ui = self.write({"": {}}, None)
        self.assertFalse(bg.node_modules_matches_lock(ui)[0])


if __name__ == "__main__":
    unittest.main()
