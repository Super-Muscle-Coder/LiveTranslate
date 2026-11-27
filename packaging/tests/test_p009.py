# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-27#P013
# last_updated_at: 2026-11-27T16:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: [results/packaging/p009_report.md, results/packaging/p009_unittest_1.txt, results/packaging/p012_unittest_final_1.txt]
#
# NOTES:
#   - content: >
#       Test của P-009: --release luôn npm ci + npm run build, kiểm sạch cây engine (onnxruntime, tokenizers), gom gói, notices diff, danh sách gói của smoke.
#       Không dựng, không mạng. P-009 có 159 test, P-012 164 (sau test biểu tượng); P-013 thêm test cho --prefix ở test_p013.py.
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
"""P-009: release always rebuilds ui/dist, clean check of the engine tree (onnxruntime + tokenizers), pack assembly, notices diff, smoke pack list."""
from __future__ import annotations

import json
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import assemble_packs as ap  # noqa: E402
import build_portable as bp  # noqa: E402
import installer_logic as il  # noqa: E402
import notices_diff as nd  # noqa: E402
import smoke_installer as si  # noqa: E402
from test_installer_logic import make_full_set, make_pack  # noqa: E402


class PlanUiBuild(unittest.TestCase):
    def test_release_always_runs_ci_then_build(self) -> None:
        for fresh in (True, False):
            for match in (True, False):
                self.assertEqual(bp.plan_ui_build(release=True, dist_is_fresh=fresh, node_modules_match=match), ["npm ci", "npm run build"])

    def test_trial_keeps_the_old_shortcuts(self) -> None:
        self.assertEqual(bp.plan_ui_build(release=False, dist_is_fresh=True, node_modules_match=True), [])
        self.assertEqual(bp.plan_ui_build(release=False, dist_is_fresh=False, node_modules_match=True), ["npm run build"])
        self.assertEqual(bp.plan_ui_build(release=False, dist_is_fresh=False, node_modules_match=False), ["npm ci", "npm run build"])


class StepUiRelease(unittest.TestCase):
    """step_ui really calls npm ci and npm run build under --release even when ui/dist is newer than every source."""

    def run_step(self, release: bool) -> tuple[list[list[str]], dict]:
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            (repo / "ui" / "dist").mkdir(parents=True)
            (repo / "ui" / "src").mkdir()
            (repo / "ui" / "src" / "a.ts").write_text("x", encoding="utf-8")
            time.sleep(0.05)
            (repo / "ui" / "dist" / "index.html").write_text("<html>new</html>", encoding="utf-8")  # newer than the sources
            calls: list[list[str]] = []

            def fake_run(cmd, cwd=None, env=None, what="", input_text=None):
                calls.append(list(cmd))
                if what == "npm run build":
                    (repo / "ui" / "dist" / "index.html").write_text("<html>rebuilt</html>", encoding="utf-8")
                return "1.0.0"

            with unittest.mock.patch.object(bp, "REPO", repo), unittest.mock.patch.object(bp, "run", fake_run), \
                    unittest.mock.patch.object(bp, "git", lambda *a: "abc123\n" if a[0] == "log" else ""), \
                    unittest.mock.patch.dict(bp.TOOLS, {"node": "node", "npm": "npm"}), \
                    unittest.mock.patch.object(bp.build_guard, "node_modules_matches_lock", lambda ui: (True, "matches")):
                info = bp.step_ui(release=release)
        return calls, info

    def test_release_rebuilds_even_when_dist_is_newer(self) -> None:
        calls, info = self.run_step(True)
        self.assertIn(["npm", "ci"], calls)
        self.assertIn(["npm", "run", "build"], calls)
        self.assertTrue(info["ui_release_rebuild"])
        self.assertEqual(len(info["ui_dist_tree_sha256"]), 64)
        self.assertEqual(info["ui_source_commit"], "abc123")

    def test_trial_reuses_a_fresh_dist(self) -> None:
        calls, info = self.run_step(False)
        self.assertNotIn(["npm", "run", "build"], calls)
        self.assertFalse(info["ui_release_rebuild"])

    def test_release_with_reuse_ui_dist_is_refused(self) -> None:
        import build_installer as bi
        with self.assertRaises(SystemExit), unittest.mock.patch.object(bp, "die", side_effect=SystemExit(1)):
            bi.main(["--release", "--reuse-ui-dist", "--out", str(Path(tempfile.gettempdir()) / "x_p009")])


GOOD_FILES = [
    "LiveTranslate.exe", "engine.exe", "_internal/sherpa_onnx/lib/onnxruntime.dll", "_internal/onnxruntime/capi/onnxruntime.dll",
    "_internal/onnxruntime/capi/onnxruntime_providers_shared.dll", "_internal/onnxruntime/capi/onnxruntime_pybind11_state.pyd",
    "_internal/tokenizers/tokenizers.cp311-win_amd64.pyd", "_internal/msvcp140.dll", "_internal/vcruntime140.dll", "_internal/vcruntime140_1.dll",
]


class EngineTreeCheck(unittest.TestCase):
    def test_good_tree_is_clean(self) -> None:
        self.assertEqual(bp.engine_tree_problems(GOOD_FILES, ["main", "fastapi"]), [])

    def test_each_required_file_is_required(self) -> None:
        for gone in ("sherpa_onnx/lib/onnxruntime.dll", "onnxruntime/capi/onnxruntime.dll", "onnxruntime_providers_shared.dll",
                     "onnxruntime_pybind11_state.pyd", "tokenizers.cp311-win_amd64.pyd"):
            files = [f for f in GOOD_FILES if not f.endswith(gone)]
            self.assertTrue(bp.engine_tree_problems(files, []), gone)

    def test_torch_and_huggingface_hub_are_refused(self) -> None:
        self.assertTrue(any("forbidden" in p for p in bp.engine_tree_problems(GOOD_FILES + ["_internal/torch/lib/x.dll"], [])))
        self.assertTrue(any("forbidden modules" in p for p in bp.engine_tree_problems(GOOD_FILES, ["torch.nn"])))
        self.assertTrue(any("huggingface_hub" in p for p in bp.engine_tree_problems(GOOD_FILES + ["_internal/huggingface_hub/__init__.pyc"], [])))
        self.assertTrue(any("huggingface_hub" in p for p in bp.engine_tree_problems(GOOD_FILES, ["huggingface_hub.utils"])))

    def test_three_onnxruntime_dlls_are_refused(self) -> None:
        self.assertTrue(any("count = 3" in p for p in bp.engine_tree_problems(GOOD_FILES + ["_internal/other/onnxruntime.dll"], [])))

    def test_nodeps_requirement_is_named_and_present(self) -> None:
        self.assertEqual(bp.NODEPS_REQUIREMENTS, "requirements-nodeps.txt")
        self.assertTrue((HERE.parents[1] / "engine" / bp.NODEPS_REQUIREMENTS).is_file())

    def test_venv_installs_nodeps_after_requirements(self) -> None:
        calls: list[list[str]] = []
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(bp, "run", lambda cmd, **kw: calls.append(list(cmd)) or ""), \
                unittest.mock.patch.dict(bp.TOOLS, {"py": "py"}):
            out = Path(d)
            (out / "venv" / "Scripts").mkdir(parents=True)
            (out / "venv" / "Scripts" / "python.exe").write_text("", encoding="utf-8")
            (out / "src" / "engine").mkdir(parents=True)
            (out / "src" / "engine" / "requirements.txt").write_text("x==1\n", encoding="utf-8")
            (out / "src" / "engine" / bp.NODEPS_REQUIREMENTS).write_text("tokenizers==0.23.3\n", encoding="utf-8")
            bp.step_venv(out)
        installs = [c for c in calls if "install" in c]
        self.assertEqual(len(installs), 2)
        self.assertNotIn("--no-deps", installs[0])
        self.assertIn("--no-deps", installs[1])
        self.assertTrue(installs[1][-1].endswith(bp.NODEPS_REQUIREMENTS))


class AssemblePacks(unittest.TestCase):
    def test_copies_never_overwrites_and_records_sums(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            a, b, dest, full = root / "a", root / "b", root / "dest", root / "full"
            for p in (a, b, full):
                p.mkdir()
            make_full_set(full)
            for f in full.glob("*.zip"):
                target = b if "-de" in f.name or "de-" in f.name else a
                (target / f.name).write_bytes(f.read_bytes())
            make_pack(b, "punct-horizon-small", "1.0.0", "punct", languages=["vi", "en", "ru", "de"])
            self.assertEqual(ap.main(["--source", str(a), "--source", str(b), "--dest", str(dest), "--list-out", str(root / "l.txt")]), 0)
            sums = (dest / ap.SUMS_NAME).read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(sums), 11)
            self.assertEqual((root / "l.txt").read_text(encoding="utf-8").splitlines(), sums)
            self.assertTrue(all(len(line.split("  ")[0]) == 64 for line in sums))
            self.assertEqual(len(list(a.glob("*.zip"))) + len(list(b.glob("*.zip"))), 11)  # sources untouched
            self.assertEqual(ap.main(["--source", str(a), "--source", str(b), "--dest", str(dest)]), 0)  # rerun is idempotent
            self.assertEqual(ap.main(["--source", str(a), "--source", str(b), "--dest", str(dest), "--list-out", str(root / "l.txt")]), 1)  # log kept

    def test_different_existing_file_stops_the_copy(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src, dest = root / "src", root / "dest"
            src.mkdir()
            dest.mkdir()
            make_pack(src, "vad-silero", "1.0.0", "vad")
            (dest / "vad-silero-1.0.0.zip").write_bytes(b"different")
            with self.assertRaises(il.PackSetError):
                ap.copy_packs([src], dest)
            self.assertEqual((dest / "vad-silero-1.0.0.zip").read_bytes(), b"different")

    def test_incomplete_set_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            src = root / "src"
            src.mkdir()
            make_full_set(src)
            (src / "asr-de-fastconformer-1.0.0.zip").unlink()
            self.assertEqual(ap.main(["--source", str(src), "--dest", str(root / "dest")]), 1)


class NoticesDiff(unittest.TestCase):
    OLD = ("1. PACKS\n* mt-x 1.0.0 (kind: mt)\n    License: MIT\n2. RUNTIME\n* Python 3.11\n    License: PSF\n"
           "3. PY\n* numpy 1.26.4\n    License: BSD\n* gone 1\n    License: MIT\n")
    NEW = ("1. PACKS\n* mt-x 1.0.0 (kind: mt)\n    License: MIT\n* asr-de 1.0.0 (kind: asr)\n    License: CC-BY-4.0\n2. RUNTIME\n* Python 3.11\n"
           "    License: PSF\n3. PY\n* numpy 2.0.0\n    License: BSD-3\n* onnxruntime 1.32.0\n    License: MIT\n")

    def test_added_removed_changed(self) -> None:
        d = nd.diff_notices(nd.parse_notices(self.OLD), nd.parse_notices(self.NEW))
        self.assertEqual([k for k, _ in d["added"]], [("1", "asr-de"), ("3", "onnxruntime")])
        self.assertEqual([k for k, _ in d["removed"]], [("3", "gone")])
        self.assertEqual([k for k, *_ in d["version_changed"]], [("3", "numpy")])
        self.assertEqual([k for k, *_ in d["license_changed"]], [("3", "numpy")])


class SmokeExpectedPacks(unittest.TestCase):
    def test_pack_list_comes_from_the_installer_build_info(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "LiveTranslate-Setup-x.exe"
            exe.write_bytes(b"")
            with self.assertRaises(SystemExit):
                si.expected_packs(exe)
            info = {"packs": [{"pack_id": "vad-silero"}, {"pack_id": "asr-de-fastconformer"}]}
            (Path(d) / (exe.name + ".BUILD_INFO.json")).write_text(json.dumps(info), encoding="utf-8")
            self.assertEqual(si.expected_packs(exe), ("vad-silero", "asr-de-fastconformer"))

    def test_running_setup_process_stops_the_smoke_before_touching_anything(self) -> None:
        """N4 guard: an Inno second-stage Setup still running (overlapping install) must stop the smoke before it creates any folder."""
        with tempfile.TemporaryDirectory() as d:
            args = unittest.mock.Mock(installer=Path(d) / "x.exe", work=Path(d) / "work", clean_work=False, results=None)
            with unittest.mock.patch.object(si, "expected_packs", lambda p: ("vad-silero",)), \
                    unittest.mock.patch.object(si, "uninstall_key_exists", lambda: False), \
                    unittest.mock.patch.object(si, "processes_mentioning", lambda t: ["1 Setup.tmp"] if t == "/SL5=" else []):
                with self.assertRaisesRegex(SystemExit, "still running"):
                    si.mode_installer(args)
            self.assertFalse((Path(d) / "work").exists())

    def test_no_hard_coded_pack_names(self) -> None:
        self.assertEqual(si.EXPECTED_PACKS, ())


if __name__ == "__main__":
    unittest.main()
