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
# EVIDENCE: [results/packaging/p012_report.md]
#
# NOTES:
#   - content: >
#       unittest cho --prefix của p010_app_smoke.py và p010_upgrade_check.py (P-013, D12): mặc định vẫn ra tên p010_..., --prefix p014 ra p014_...,
#       tiền tố sai bị từ chối. Chỉ dựng đường dẫn và đọc tham số; không chạy app, không cài, không ghi tệp kết quả.
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import p010_app_smoke as sm  # noqa: E402
import p010_upgrade_check as uc  # noqa: E402


class SmokePrefix(unittest.TestCase):
    def test_default_keeps_old_file_name(self) -> None:
        self.assertEqual(sm.DEFAULT_PREFIX, "p010")
        self.assertEqual(sm.result_path(sm.DEFAULT_PREFIX, "oneway", "20261127_142802"), sm.RESULTS / "p010_app_oneway_20261127_142802.json")

    def test_custom_prefix_gives_new_name(self) -> None:
        self.assertEqual(sm.result_path("p014", "lanes3", "S").name, "p014_app_lanes3_S.json")

    def test_save_uses_prefix_and_default(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            old = sm.RESULTS
            sm.RESULTS = Path(d)
            try:
                self.assertEqual(sm.save("x", {"a": 1}).name, f"p010_app_x_{sm.STAMP}.json")
                self.assertEqual(sm.save("x", {"a": 1}, "p014").name, f"p014_app_x_{sm.STAMP}.json")
            finally:
                sm.RESULTS = old

    def test_bad_prefix_rejected(self) -> None:
        for bad in ("", "../x", "a b", "p0/14", "-p"):
            with self.assertRaises(argparse.ArgumentTypeError):
                sm.prefix_arg(bad)
        self.assertEqual(sm.prefix_arg("p014"), "p014")


class UpgradePrefix(unittest.TestCase):
    def test_default_and_custom(self) -> None:
        self.assertEqual(uc.default_out("p010", "before", "S"), sm.RESULTS / "p010_upgrade_before_S.json")
        self.assertEqual(uc.default_out("p014", "after", "S").name, "p014_upgrade_after_S.json")


if __name__ == "__main__":
    unittest.main()
