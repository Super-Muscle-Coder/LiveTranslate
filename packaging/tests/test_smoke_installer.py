# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-07#P003
# last_updated_at: 2026-11-07T10:30:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       unittest cho hai thay đổi của P-003 Việc 1 trong smoke_installer.py: (a) thư mục thử còn dư không rỗng thì dừng, báo rõ, không tự xóa
#       (chỉ --clean-work mới xóa, và chỉ dưới thư mục có tệp đánh dấu); (b) tìm trình gỡ bằng mẫu unins*.exe, báo rõ khi không có hoặc có nhiều.
#       Chạy: py -3.11 -m unittest discover packaging\tests
#     written_at: 2026-11-07
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import smoke_installer as si  # noqa: E402


class RefuseDirtyDirsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.work = si.prepare_work(Path(self._tmp.name) / "work")

    def test_missing_and_empty_dirs_pass(self) -> None:
        empty = self.work / "empty"
        empty.mkdir()
        si.refuse_dirty_dirs([self.work / "missing", empty], self.work, clean=False)
        self.assertTrue(empty.is_dir())

    def test_non_empty_dir_stops_with_path_and_listing_and_deletes_nothing(self) -> None:
        dirty = self.work / "Thư mục cài thử"
        (dirty / "Live Translate").mkdir(parents=True)
        (dirty / "Live Translate" / "left.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit) as ctx:
            si.refuse_dirty_dirs([dirty], self.work, clean=False)
        message = str(ctx.exception)
        self.assertIn(str(dirty), message)
        self.assertIn("Live Translate", message)
        self.assertIn("--clean-work", message)
        self.assertTrue((dirty / "Live Translate" / "left.txt").is_file())

    def test_clean_work_deletes_only_dirty_dirs_under_marked_work(self) -> None:
        dirty = self.work / "dirty"
        dirty.mkdir()
        (dirty / "a.txt").write_text("x", encoding="utf-8")
        keep = self.work / "keep"
        keep.mkdir()
        (keep / "b.txt").write_text("y", encoding="utf-8")
        si.refuse_dirty_dirs([dirty], self.work, clean=True)
        self.assertFalse(dirty.exists())
        self.assertTrue((keep / "b.txt").is_file())
        self.assertTrue((self.work / si.MARKER).is_file())

    def test_clean_work_refuses_a_folder_outside_work(self) -> None:
        outside = Path(self._tmp.name) / "outside"
        outside.mkdir()
        (outside / "precious.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            si.refuse_dirty_dirs([outside], self.work, clean=True)
        self.assertTrue((outside / "precious.txt").is_file())


class FindUninstallerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.app = Path(self._tmp.name) / "app"
        self.app.mkdir()

    def test_single_uninstaller_with_any_index_is_found(self) -> None:
        (self.app / "unins001.exe").write_bytes(b"MZ")
        (self.app / "unins001.dat").write_bytes(b"d")
        found, why = si.find_uninstaller(self.app)
        self.assertEqual(found, self.app / "unins001.exe")
        self.assertEqual(why, "")

    def test_none_reports_clear_reason(self) -> None:
        (self.app / "LiveTranslate.exe").write_bytes(b"MZ")
        found, why = si.find_uninstaller(self.app)
        self.assertIsNone(found)
        self.assertIn("no unins*.exe", why)

    def test_missing_folder_reports_reason(self) -> None:
        found, why = si.find_uninstaller(self.app / "nope")
        self.assertIsNone(found)
        self.assertTrue(why)

    def test_several_report_all_names(self) -> None:
        for name in ("unins000.exe", "unins001.exe"):
            (self.app / name).write_bytes(b"MZ")
        found, why = si.find_uninstaller(self.app)
        self.assertIsNone(found)
        self.assertIn("unins000.exe", why)
        self.assertIn("unins001.exe", why)


if __name__ == "__main__":
    unittest.main()
