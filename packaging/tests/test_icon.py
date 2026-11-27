# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-27#P011
# last_updated_at: 2026-11-27T12:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       unittest cho biểu tượng logo (P-011): tệp .ico tồn tại và là ICO hợp lệ; .iss khai SetupIconFile và UninstallDisplayIcon;
#       engine.spec đặt icon= cho cả hai exe; build_installer dừng khi thiếu tệp và chép tệp vào thư mục stage cạnh .iss.
#       Không dựng gì, không mạng.
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import contextlib
import io
import sys
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))
import build_installer as bi  # noqa: E402

ICO = PKG / "installer" / "livetranslate.ico"


class IconRules(unittest.TestCase):
    def test_icon_file_is_a_valid_ico_with_expected_sizes(self) -> None:
        data = ICO.read_bytes()
        self.assertEqual(data[:4], b"\x00\x00\x01\x00")
        count = int.from_bytes(data[4:6], "little")
        self.assertEqual(count, 9)

    def test_iss_declares_setup_and_uninstall_icon(self) -> None:
        iss = (PKG / "installer" / "LiveTranslate.iss").read_text(encoding="utf-8-sig")
        self.assertIn("SetupIconFile=livetranslate.ico", iss)
        self.assertIn("UninstallDisplayIcon={app}\\LiveTranslate.exe", iss)

    def test_spec_sets_icon_on_both_executables(self) -> None:
        spec = (PKG / "engine.spec").read_text(encoding="utf-8")
        self.assertEqual(spec.count("icon=str(ICON)"), 2)
        self.assertIn('"installer" / "livetranslate.ico"', spec)

    def test_build_installer_points_at_the_same_file(self) -> None:
        self.assertEqual(bi.ICON_FILE.resolve(), ICO.resolve())

    def test_build_installer_stops_when_icon_is_missing(self) -> None:
        with unittest.mock.patch.object(bi, "ICON_FILE", PKG / "installer" / "absent.ico"), \
             unittest.mock.patch.object(bi.build_guard, "check_out_dir", return_value=PKG), \
             contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                bi.main(["--out", str(PKG)])
        self.assertNotEqual(cm.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
